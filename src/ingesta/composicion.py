# Raíz de composición de la aplicación local (B23, criterio 9; B36): la única pieza que
# conecta `web` con `almacenamiento`, `fuentes` y el scheduler real. `web` nunca importa
# este módulo ni al revés en el sentido prohibido: aquí sí se importa `web.crear_app` y
# se le inyectan los puertos ya montados, cumpliendo "la composición puede conectar esos
# puertos con `almacenamiento` y `fuentes`, pero no introduce SQL ni HTTP en `web`".
#
# `make run` arranca uvicorn sobre `ingesta.composicion:app`. Importar el módulo es
# inerte (como `ingesta.web`); `app` se construye al pedirse el atributo (uvicorn hace
# exactamente eso con `modulo:app`), y construir es lo que abre el plano de control.

import os
import threading
from collections.abc import Mapping
from datetime import UTC
from pathlib import Path

from apscheduler.schedulers.background import BackgroundScheduler
from fastapi import FastAPI

from ingesta.almacenamiento import (
    AlmacenTrabajosSQLite,
    OrigenRegistro,
    Repositorio,
    RepositorioAvisos,
    RepositorioCarpetas,
    RepositorioEjecuciones,
    RepositorioOrigenes,
)
from ingesta.catalogo import AvisoConsulta
from ingesta.config import (
    CLAVE_FRECUENCIA_MAXIMA,
    CLAVE_FRECUENCIA_MINIMA,
    CLAVE_MISFIRE_GRACIA,
    CLAVE_RATE_LIMIT_POR_DOMINIO,
    CLAVE_REINTENTO_BASE,
    CLAVE_REINTENTO_PRESUPUESTO,
    CLAVE_REINTENTO_TOPE,
    CLAVE_REINTENTOS_DEFECTO,
    CLAVE_TAMANO_MAXIMO_FUENTE,
    CLAVE_UMBRAL_RETRASO,
    leer_clave_cifrados,
    leer_rate_limit_por_dominio,
    leer_reintento_base,
    leer_reintento_presupuesto,
    leer_reintento_tope,
    leer_reintentos_defecto,
)
from ingesta.fuentes import (
    CortesiaPorDominio,
    FuenteArchivo,
    FuenteCkan,
    FuenteJsonApi,
    FuenteTablaHtml,
    PoliticaReintentos,
)
from ingesta.nucleo import (
    Despachador,
    Fuente,
    Programador,
    TrabajosApscheduler,
    id_trabajo,
)
from ingesta.web import crear_app

CLAVE_DEPENDENCIAS = "app-local"
USER_AGENT_TABLA_HTML = "ingesta-datos-abiertos/0.1 (+local)"


class NotificadorSilencioso:
    """El canal de F02 que compone B58 (decisión de reintentos de la tarjeta).

    El único canal real de esta fase es consultar la entidad persistida en la web local
    (B61): el aviso ya está disponible en cuanto `RepositorioAvisos` lo persiste, sin
    push, red ni dependencia alguna. «Entregar» es declarar esa disponibilidad y dejar
    el estado de entrega registrado; la tarjeta que añada escritorio, webhook, correo u
    otro canal sustituye aquí el notificador y define su política bajo NFR6.
    """

    def entregar(self, aviso: AvisoConsulta) -> None:
        return None


# Semillas de un plano de control nuevo: los límites viven en `Configuracion` (NFR6), no
# en el código de negocio; esto solo los siembra una vez para que una instalación limpia
# tenga con qué arrancar. Un despliegue real los reajusta escribiendo la tabla.
_CONFIGURACION_INICIAL = {
    CLAVE_FRECUENCIA_MINIMA: "60",
    CLAVE_FRECUENCIA_MAXIMA: "86400",
    CLAVE_MISFIRE_GRACIA: "60",
    CLAVE_UMBRAL_RETRASO: "3600",  # gracia adicional a la cadencia antes de «retrasado» (B53)
    CLAVE_TAMANO_MAXIMO_FUENTE: "104857600",  # 100 MiB
    CLAVE_RATE_LIMIT_POR_DOMINIO: "1",  # 1 petición/segundo por dominio
    CLAVE_REINTENTOS_DEFECTO: "2",  # intentos adicionales por petición (B51/B56)
    CLAVE_REINTENTO_BASE: "0.5",  # el primer reintento espera la base (segundos)
    CLAVE_REINTENTO_TOPE: "10",  # tope de cualquier espera de reintento
    CLAVE_REINTENTO_PRESUPUESTO: "60",  # suma máxima de esperas de reintento/petición
    "versiones_max": "5",
}


def ruta_bd_por_defecto() -> Path:
    return Path(os.environ.get("INGESTA_BD", "data/control.sqlite"))


def clave_cifrados(entorno: Mapping[str, str] | None = None) -> bytes:
    """La clave local de credenciales, leída de ``INGESTA_CLAVE_CIFRADO`` (B25, NFR5).

    La composición la obtiene del entorno SOLO cuando alguien guarda o lee
    credenciales: arrancar sin la variable es normal (ninguna credencial en uso) y no
    existe valor por defecto. Una clave ausente o mal formada falla cerrado con
    ``ErrorClaveCifrados`` sin incluir el valor leído.
    """
    return leer_clave_cifrados(os.environ if entorno is None else entorno)


def _sembrar_configuracion(repositorio: Repositorio) -> None:
    for clave, valor in _CONFIGURACION_INICIAL.items():
        if repositorio.configuracion(clave) is None:
            repositorio.poner_configuracion(clave, valor)


def construir_fuente(
    origen: OrigenRegistro,
    repositorio: Repositorio,
    *,
    tamano_maximo: int,
    cortesia: CortesiaPorDominio | None = None,
    reintentos: PoliticaReintentos | None = None,
) -> Fuente:
    """El mapeo tipo → conector real (criterio 6 de B23): el único sitio que ata `catalogo`
    (vía el propio ``Repositorio``, que satisface ``PuertoRutasExtraccion``) a `fuentes`.

    Recibe siempre el ``Repositorio`` de quien la llama (nunca uno propio guardado en un
    cierre): así el despachador le da la conexión de su tarea y el programador la de su
    operación o ejecución, y ningún conector que hable con el catálogo cruza de hilo.
    La cortesía por dominio (B50) llega compartida: una sola ``CortesiaPorDominio``
    para todos los conectores del proceso, de modo que los orígenes concurrentes del
    mismo dominio —con su ``rate_limit`` propio o con el global heredado— respeten el
    turno del dominio aunque cada ingesta construya el suyo. La política de reintentos
    (B56) llega igual de compartida: una sola ``PoliticaReintentos`` construida con los
    valores de ``Configuracion``, que lleva dentro la cortesía y viaja también a la
    ``FuenteArchivo`` delegada de ckan.
    """
    if origen.tipo == "json_api":
        return FuenteJsonApi(catalogo=repositorio, cortesia=cortesia, reintentos=reintentos)
    if origen.tipo == "ckan":
        return FuenteCkan(
            tamano_maximo_fuente=tamano_maximo,
            catalogo=repositorio,
            cortesia=cortesia,
            reintentos=reintentos,
        )
    if origen.tipo in ("archivo_csv", "archivo_excel"):
        return FuenteArchivo(
            tamano_maximo_fuente=tamano_maximo,
            catalogo=repositorio,
            cortesia=cortesia,
            reintentos=reintentos,
        )
    if origen.tipo == "tabla_html":
        return FuenteTablaHtml(
            tamano_maximo_fuente=tamano_maximo,
            user_agent=USER_AGENT_TABLA_HTML,
            catalogo=repositorio,
            cortesia=cortesia,
            reintentos=reintentos,
        )
    raise NotImplementedError(f"Sin conector compuesto para el tipo {origen.tipo!r}")


def construir_app(ruta_bd: Path) -> FastAPI:
    """Ensambla repositorio, despachador y programador reales, y monta la app sobre ellos.

    El apagado sigue el ORDEN ÚNICO de B36 (``_apagar``): dejar de aceptar ingestas,
    resolver lo aceptado, detener y esperar al scheduler, cerrar el job store y cerrar el
    repositorio. ``_apagar`` es idempotente: repetir el cierre (o cerrar tras un arranque
    que falló) no vuelve a cerrar nada ni lanza. La precondición es la del ciclo de vida
    ASGI: una app construida sirve un único ciclo arrancar/apagar (uvicorn no re-ejecuta
    el lifespan); re-arrancar tras ``_apagar`` queda fuera de contrato.
    """
    ruta_bd.parent.mkdir(parents=True, exist_ok=True)
    with Repositorio(ruta_bd) as arranque:  # siembra transitoria: abre, siembra, cierra
        _sembrar_configuracion(arranque)
        tamano_maximo = int(arranque.configuracion(CLAVE_TAMANO_MAXIMO_FUENTE))
        misfire_gracia = int(arranque.configuracion(CLAVE_MISFIRE_GRACIA))
        rate_limit = leer_rate_limit_por_dominio(arranque.configuracion)
        reintentos_defecto = leer_reintentos_defecto(arranque.configuracion)
        reintento_base = leer_reintento_base(arranque.configuracion)
        reintento_tope = leer_reintento_tope(arranque.configuracion)
        reintento_presupuesto = leer_reintento_presupuesto(arranque.configuracion)

    # una sola cortesía para todo el proceso (B50): los turnos por dominio se
    # comparten entre el despachador, el programador y todos los conectores
    cortesia = CortesiaPorDominio(rate_limit_por_defecto=rate_limit)
    # y una sola política de reintentos (B56) construida con los valores de
    # Configuracion, que lleva dentro esa cortesía: el tiempo acumulado es uno
    politicas_reintentos = PoliticaReintentos(
        cortesia=cortesia,
        base_segundos=reintento_base,
        tope_segundos=reintento_tope,
        presupuesto_segundos=reintento_presupuesto,
        reintentos_defecto=reintentos_defecto,
    )

    # B58: el mismo puerto de avisos para el disparo manual y el programado — la regla
    # (`disparar_avisos`) es una sola; este adaptador abre conexión nueva por llamada.
    avisos = RepositorioAvisos(lambda: Repositorio(ruta_bd))
    notificador = NotificadorSilencioso()

    despachador = Despachador(
        repositorio_fabrica=lambda: Repositorio(ruta_bd),
        factoria_fuentes=lambda origen, repo: construir_fuente(
            origen,
            repo,
            tamano_maximo=tamano_maximo,
            cortesia=cortesia,
            reintentos=politicas_reintentos,
        ),
        avisos=avisos,
        notificador=notificador,
    )

    almacen = AlmacenTrabajosSQLite(ruta_bd)
    scheduler = BackgroundScheduler(jobstores={"default": almacen}, timezone=UTC)
    trabajos = TrabajosApscheduler(scheduler, CLAVE_DEPENDENCIAS, misfire_gracia=misfire_gracia)
    programador = Programador(
        repositorio_fabrica=lambda: Repositorio(ruta_bd),
        factoria_fuentes=lambda origen, repo: construir_fuente(
            origen,
            repo,
            tamano_maximo=tamano_maximo,
            cortesia=cortesia,
            reintentos=politicas_reintentos,
        ),
        trabajos=trabajos,
        clave_dependencias=CLAVE_DEPENDENCIAS,
        avisos=avisos,
        notificador=notificador,
    )

    cerrojo_apagado = threading.Lock()
    plano: list[Repositorio] = []  # la conexión propia del ciclo de vida (ver _iniciar)

    def _iniciar() -> None:
        """Arranque del ciclo de vida: programador reconciliado + conexión del plano.

        La conexión del plano de control de la composición nace aquí, en el hilo que
        ejecuta el lifespan (el bucle de eventos de uvicorn o el portal de ``TestClient``),
        para que ``_apagar`` pueda cerrarla sin cruzar de hilo: sqlite3 solo deja usar una
        conexión desde el hilo que la creó. Si ``programador.iniciar`` falla, no se abre.
        """
        programador.iniciar()
        plano.append(Repositorio(ruta_bd))

    def _apagar() -> None:
        """Orden único de apagado (B36, criterio 3); repetido es seguro por construcción.

        Cada paso es idempotente (el executor del despachador tolera un segundo
        ``shutdown``, el puerto del programador no-op con el scheduler ya parado, el
        almacén cierra bajo cerrojo una sola vez y la conexión propia se consume con
        ``pop``), así que llamar al apagado dos veces —o cerrar tras un arranque que
        falló— no re-cierra nada ni lanza.

        1. Impedir nuevas ingestas: ``despachador.cerrar()`` rechaza lo nuevo a partir
           de ese instante.
        2. Resolver lo ya aceptado según su contrato: el mismo cierre espera a que cada
           ingesta en marcha termine exactamente en ``ok_*``/``error`` (con su conexión
           propia, que cada tarea cierra).
        3. Detener y esperar al scheduler: ``programador.cerrar()`` apaga APScheduler con
           espera — el hilo del scheduler termina antes de devolver y sus ejecutores
           resuelven lo aceptado; el job store queda marcado como agotado por el propio
           ciclo de APScheduler 3.x, sin cerrar aún su conexión.
        4. Cerrar el job store: ``almacen.close()`` cierra la conexión cuando ya no hay
           bucle que pueda consultarla (sin la carrera «Cannot operate on a closed
           database» heredada de B22).
        5. Cerrar el repositorio del plano de control: la conexión propia del ciclo de
           vida, la última en morir. Las demás conexiones del plano ya se cerraron por
           sí mismas (el puerto de orígenes abre y cierra una por llamada, y cada tarea
           y operación del programador la suya).
        """
        with cerrojo_apagado:
            despachador.cerrar()  # pasos 1 y 2
            programador.cerrar()  # paso 3
            almacen.close()  # paso 4
            if plano:  # paso 5 (ausente si el arranque falló antes de abrirla)
                plano.pop().close()

    return crear_app(
        # B60: la salud consulta el inicio de la programación vigente SOLO por el puerto
        # de trabajos (sin SQL nuevo) y vigila el retraso con el MISMO RepositorioAvisos
        # y Notificador de B58, así la regla es una sola también para `retraso`. B61: la
        # web presenta los avisos por ese MISMO puerto, sin canal nuevo.
        origenes=RepositorioOrigenes(
            lambda: Repositorio(ruta_bd),
            inicio_programacion=lambda origen_id: trabajos.inicio_programacion(
                id_trabajo(origen_id)
            ),
            avisos=avisos,
            notificador=notificador,
        ),
        ejecuciones=RepositorioEjecuciones(lambda: Repositorio(ruta_bd)),
        carpetas=RepositorioCarpetas(lambda: Repositorio(ruta_bd)),
        despachador=despachador,
        avisos=avisos,
        al_iniciar=_iniciar,
        al_apagar=_apagar,
    )


def __getattr__(nombre: str) -> FastAPI:
    """`app` perezoso (B36): construir al pedirlo, no al importar.

    uvicorn resuelve `ingesta.composicion:app` pidiendo el atributo al módulo justo
    antes de servir, así que el contrato de `modulo:app` se conserva; la diferencia es
    que importar el módulo (p. ej. en pruebas o herramientas) no abre la base, no
    arranca hilos ni escribe ficheros.
    """
    if nombre == "app":
        return construir_app(ruta_bd_por_defecto())
    raise AttributeError(f"El módulo {__name__!r} no tiene el atributo {nombre!r}")
