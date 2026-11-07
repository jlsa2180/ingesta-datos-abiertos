# Implementación de PuertoOrigenes (B23, INTF-catalogo-origenes) sobre Repositorio: única
# vía por la que `web`, a través de `catalogo`, da de alta y lista orígenes sin SQL propio.
#
# Abre una conexión nueva por llamada (``repositorio_fabrica``) en vez de compartir una
# sola: sqlite3 exige que cada conexión se use desde el hilo que la creó, y el hilo que
# atiende una petición ASGI (uvicorn o `TestClient`) no tiene por qué ser el que montó la
# composición. Es el mismo patrón que ya usa el despachador (nucleo/despachador.py).

import logging
from collections.abc import Callable
from datetime import datetime

from ingesta.catalogo import (
    TIPOS_DESTINO_DISPONIBLES,
    TIPOS_ORIGEN_DISPONIBLES,
    ErrorAltaOrigen,
    Notificador,
    PuertoAvisos,
    ResumenOrigen,
    SaludOrigen,
    SolicitudAltaOrigen,
    SolicitudDestino,
    calcular_estado_origen,
    calcular_salud,
    validar_configuracion_extraccion,
    vigilar_retrasos,
)
from ingesta.config import leer_umbral_retraso

from .identificadores import normalizar_identificador
from .modelos import ErrorNombreColisiona, OrigenRegistro
from .repositorio import Repositorio

REGISTRO = logging.getLogger(__name__)


class RepositorioOrigenes:
    """Adaptación de `Repositorio` al `PuertoOrigenes` que consume `web` (criterio 4 de B23).

    Cada alta válida es una única operación del catálogo: si el destino es `csv` y no
    existe uno ya registrado con esa carpeta, se registra antes del origen; si el alta
    del origen falla después (p. ej. nombre duplicado), ese destino csv queda disponible
    para un intento posterior con la misma carpeta en vez de perderse.

    Los rechazos del formulario salen como `ErrorAltaOrigen` con código estable de i18n
    (criterio 8 de B23): aquí no se compone ningún texto visible.

    Desde B60, ``salud()`` puede vigilar la cadencia: ``inicio_programacion`` es el
    callable del ``PuertoTrabajos`` (la composición lo cablea con ``id_trabajo``; aquí
    no se consulta SQL nuevo) y ``avisos``/``notificador`` son los mismos de B58. Sin
    ellos, el cálculo funciona igual (composiciones mínimas y pruebas).
    """

    def __init__(
        self,
        repositorio_fabrica: Callable[[], Repositorio],
        *,
        inicio_programacion: Callable[[str], datetime | None] | None = None,
        avisos: PuertoAvisos | None = None,
        notificador: Notificador | None = None,
    ) -> None:
        self._fabrica = repositorio_fabrica
        self._inicio_programacion = inicio_programacion
        self._avisos = avisos
        self._notificador = notificador

    def listar(self) -> list[ResumenOrigen]:
        with self._fabrica() as repo:
            return [self._resumen(repo, origen) for origen in repo.origenes()]

    def salud(self) -> list[SaludOrigen]:
        """La salud persistida de todos los orígenes (B53; base temporal y vigilancia B60).

        Solo evidencia existente: `origen` (``creado_en``, ``programacion_activa``,
        ``frecuencia``), su última ejecución COMPLETADA (una abierta no cuenta, como en
        ``listar``), el inicio de la programación vigente del trabajo —exclusivamente
        por el callable del ``PuertoTrabajos`` inyectado, cuando lo hay— y
        `umbral_retraso_segundos` de Configuracion (NFR6: sin la clave, el error la
        nombra; nada en duro). El reloj es el del `Repositorio` de esta llamada —
        inyectable en pruebas —, así que el mismo estado se reproduce tras cerrar y
        reabrir la aplicación: no hay memoria entre llamadas.

        La vigilancia de retrasos (B60) corre DESPUÉS de cerrar la conexión del cálculo,
        como el disparo de B58: el puerto de avisos abre las suyas y por contrato
        ``vigilar_retrasos`` jamás lanza, así que la transición, la entrega y cualquier
        fallo del puerto quedan fuera del cálculo y no impiden devolver la salud.
        """
        with self._fabrica() as repo:
            umbral = leer_umbral_retraso(repo.configuracion)
            ahora = repo.ahora()
            saludes = [
                calcular_salud(
                    origen_id=origen.id,
                    programacion_activa=origen.programacion_activa,
                    frecuencia=origen.frecuencia,
                    creado_en=origen.creado_en,
                    inicio_programacion=self._inicio_de(origen.id),
                    iniciada=ultima.iniciada if ultima else None,
                    terminada=ultima.terminada if ultima else None,
                    resultado=ultima.resultado if ultima else None,
                    detalle_error=ultima.detalle_error if ultima else None,
                    ahora=ahora,
                    umbral_retraso=umbral,
                )
                for origen in repo.origenes()
                for ultima in (repo.ultima_ejecucion_completada(origen.id),)
            ]
        vigilar_retrasos(saludes, self._avisos, self._notificador)
        return saludes

    def _inicio_de(self, origen_id: str) -> datetime | None:
        """El inicio de programación de un origen por el puerto; su fallo degrada, no tumba.

        Si la consulta al ``PuertoTrabajos`` falla (p. ej. el job store no puede
        deserializar el trabajo en ``lookup_job``), el error queda en el log y el origen
        se mide «sin inicio de programación» — la base de B53: última ejecución
        completada o ``creado_en``—, sin tumbar la salud ni la vista de orígenes
        (criterio 4 de B60).
        """
        if self._inicio_programacion is None:
            return None
        try:
            return self._inicio_programacion(origen_id)
        except Exception:
            REGISTRO.exception(
                "La consulta del inicio de programación del origen %s falló: se degrada "
                "a «sin inicio de programación» y la salud usa la base de B53",
                origen_id,
            )
            return None

    def dar_de_alta(self, solicitud: SolicitudAltaOrigen) -> ResumenOrigen:
        if solicitud.tipo not in TIPOS_ORIGEN_DISPONIBLES:
            raise ErrorAltaOrigen("alta_error_tipo_desconocido", tipo=solicitud.tipo)
        configuracion = validar_configuracion_extraccion(solicitud.configuracion_extraccion_json)
        # antes de crear destino alguno: un nombre del que no se puede derivar tabla o
        # carpeta nunca llegará a registrarse
        try:
            normalizar_identificador(solicitud.nombre)
        except ValueError:
            raise ErrorAltaOrigen(
                "alta_error_nombre_no_normalizable", nombre=solicitud.nombre
            ) from None
        with self._fabrica() as repo:
            destino_id = self._resolver_destino(repo, solicitud.destino)
            try:
                origen = repo.crear_origen(
                    solicitud.nombre,
                    solicitud.tipo,
                    url=solicitud.url,
                    descripcion=solicitud.descripcion,
                    configuracion_extraccion=configuracion,
                    politica_versiones=solicitud.politica_versiones,
                    destino_id=destino_id,
                    clave=solicitud.clave,
                )
            except ErrorNombreColisiona as error:
                raise ErrorAltaOrigen(
                    "alta_error_nombre_colisiona",
                    nombre=error.nombre,
                    existente=error.existente,
                ) from error
            return self._resumen(repo, origen)

    def _resolver_destino(self, repo: Repositorio, destino: SolicitudDestino) -> str:
        if destino.tipo not in TIPOS_DESTINO_DISPONIBLES:
            raise ErrorAltaOrigen("alta_error_destino_no_soportado", destino=destino.tipo)
        if destino.tipo == "sqlite_interna":
            return repo.destino_por_defecto().id
        carpeta = (destino.carpeta or "").strip()
        if not carpeta:
            raise ErrorAltaOrigen("alta_error_destino_csv_sin_carpeta")
        for existente in repo.destinos():
            if existente.tipo == "csv" and existente.configuracion.get("carpeta") == carpeta:
                return existente.id
        nuevo = repo.crear_destino(f"csv:{carpeta}", "csv", configuracion={"carpeta": carpeta})
        return nuevo.id

    def _resumen(self, repo: Repositorio, origen: OrigenRegistro) -> ResumenOrigen:
        destino = repo.destino(origen.destino_id)
        ultima = repo.ultima_ejecucion_completada(origen.id)
        estado = calcular_estado_origen(
            programacion_activa=origen.programacion_activa,
            frecuencia=origen.frecuencia,
            resultado_ultima_ejecucion=ultima.resultado if ultima else None,
        )
        return ResumenOrigen(
            id=origen.id,
            nombre=origen.nombre,
            tipo=origen.tipo,
            destino_tipo=destino.tipo,
            estado=estado,
            carpeta_id=origen.carpeta_id,
        )
