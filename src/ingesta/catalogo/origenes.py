# Puerto de alta y listado de orígenes (B23, INTF-catalogo-origenes): DTOs inmutables,
# reglas de validación puras y protocolo de acceso, sin SQL ni HTTP. `almacenamiento` lo
# implementa sobre `Repositorio`; `web` solo conoce este módulo.

import json
from dataclasses import dataclass, field
from datetime import datetime
from typing import Protocol, runtime_checkable

# Conectores realmente disponibles para el alta manual (subconjunto de
# almacenamiento.modelos.TIPOS_FUENTE): "socrata" aún no tiene conector (queda para su
# propia tarjeta), así que no se ofrece aquí (criterio 6 de B23).
TIPOS_ORIGEN_DISPONIBLES = ("json_api", "ckan", "archivo_csv", "archivo_excel", "tabla_html")

# Destinos que el alta manual puede elegir; "bd_externa" no aparece (criterio 3 de B23, F03).
TIPOS_DESTINO_DISPONIBLES = ("sqlite_interna", "csv")

# Estados derivados que puede mostrar el listado (criterio 1 de B23).
ESTADOS_ORIGEN = ("nunca_ejecutado", "ok", "ok_con_cambios", "error", "pausado")

# Estados del cálculo de salud (B53, criterio 1): los cinco del listado más
# "retrasado" (D1 de estudio-changedetection.md §6): un origen activo cuya próxima
# ejecución esperada lleva más de umbral_retraso_segundos sin producirse.
ESTADOS_SALUD = (*ESTADOS_ORIGEN, "retrasado")

# Señal contractual de F02 (criterio 3 de B53): ``_cerrar_en_error`` (nucleo/ejecutor)
# antepone ``type(error).__name__`` al detalle persistido, de modo que una rotura
# estructural de B52 (``ErrorEstructura``) queda con este prefijo exacto al inicio de
# ``detalle_error``. Se reconoce con el prefijo completo, nunca por subcadenas: una
# tabla que conserva la cabecera y pierde las filas cierra en «entrada vacía: ...»
# (error genérico) y NO recibe esta categoría.
PREFIJO_ERROR_ESTRUCTURA = "ErrorEstructura:"

_ESTADOS_POR_RESULTADO = {
    "ok_sin_cambios": "ok",
    "ok_con_cambios": "ok_con_cambios",
    "error": "error",
}


class ErrorAltaOrigen(ValueError):
    """El alta de un origen no puede completarse; ``codigo`` explica cuál fue el motivo.

    No transporta texto de usuario: ``codigo`` es una clave estable de los catálogos i18n
    y ``parametros`` aporta los valores para interpolar en la plantilla de cada idioma,
    que resuelve `web` al presentar el error (criterio 8 de B23). Así ni `catalogo` ni
    `almacenamiento` conocen idioma alguno.

    Se lanza siempre antes de escribir nada en el catálogo y antes de cualquier HTTP
    (criterio 6 de B23): tipo de conector desconocido, JSON de configuración inválido o
    destino no soportado.
    """

    def __init__(self, codigo: str, /, **parametros: str) -> None:
        super().__init__(codigo)
        self.codigo = codigo
        self.parametros: dict[str, str] = {clave: str(valor) for clave, valor in parametros.items()}


@dataclass(frozen=True)
class SolicitudDestino:
    """El destino que el formulario de alta pide: sqlite_interna o csv con su carpeta."""

    tipo: str
    carpeta: str | None = None


@dataclass(frozen=True)
class SolicitudAltaOrigen:
    """Los datos de un alta manual, tal como los conserva el formulario ante un error.

    ``configuracion_extraccion_json`` llega como texto: el puerto la valida y convierte,
    nunca la web (que no sabe qué forma es válida para cada conector).
    """

    nombre: str
    tipo: str
    url: str
    configuracion_extraccion_json: str = "{}"
    clave: tuple[str, ...] = ()
    politica_versiones: str = "solo_ultima"
    descripcion: str = ""
    destino: SolicitudDestino = field(default_factory=lambda: SolicitudDestino("sqlite_interna"))


@dataclass(frozen=True)
class ResumenOrigen:
    """Un origen listo para presentar: nada de tipos de almacenamiento ni filas SQL.

    ``carpeta_id`` (B16) dice en qué carpeta está organizado; ``None`` es la raíz.
    """

    id: str
    nombre: str
    tipo: str
    destino_tipo: str
    estado: str
    carpeta_id: str | None = None


@runtime_checkable
class PuertoOrigenes(Protocol):
    """Lo que `web` consume para listar y dar de alta orígenes (INTF-catalogo-origenes).

    `almacenamiento` lo implementa sobre `Repositorio`: cada alta válida confirma el
    origen (y, si hace falta, un destino csv nuevo o reutilizado) en una operación del
    catálogo; el listado vuelve a leerlo siempre del catálogo persistido, nunca de un
    estado en memoria de la sesión (criterio 7 de B23).
    """

    def listar(self) -> list[ResumenOrigen]: ...

    def dar_de_alta(self, solicitud: SolicitudAltaOrigen) -> ResumenOrigen: ...


def validar_configuracion_extraccion(texto: str) -> dict:
    """Convierte el texto del formulario en un objeto JSON válido, o falla explicando por qué.

    Vacío o solo espacios equivale a `{}` (ningún parámetro extra). Cualquier JSON que no
    sea un objeto (una lista, un número...) se rechaza: la configuración de un conector
    siempre es un mapa de claves a valores.
    """
    if texto is None or not texto.strip():
        return {}
    try:
        valor = json.loads(texto)
    except json.JSONDecodeError as error:
        # ``detalle`` es el diagnóstico técnico de la librería json (en inglés, igual que
        # cualquier mensaje de excepción de Python), no un texto de interfaz nuestro.
        raise ErrorAltaOrigen(
            "alta_error_configuracion_json_invalido", detalle=str(error)
        ) from None
    if not isinstance(valor, dict):
        raise ErrorAltaOrigen("alta_error_configuracion_no_objeto")
    return valor


def calcular_estado_origen(
    *,
    programacion_activa: bool,
    frecuencia: str | None,
    resultado_ultima_ejecucion: str | None,
) -> str:
    """Deriva el estado de salud de un origen (criterio 1 de B23; definicion-tecnica.md).

    Un origen que tuvo programación y ahora está inactivo se ve `pausado`, sea cual sea
    su última ejecución. Si no, sin ejecuciones es `nunca_ejecutado`; con ejecuciones,
    el resultado de la última completada se traduce a `ok` / `ok_con_cambios` / `error`.
    """
    if frecuencia is not None and not programacion_activa:
        return "pausado"
    if resultado_ultima_ejecucion is None:
        return "nunca_ejecutado"
    return _ESTADOS_POR_RESULTADO.get(resultado_ultima_ejecucion, "nunca_ejecutado")


def es_error_estructural(detalle_error: str | None) -> bool:
    """¿Cierra esta ejecución en una rotura estructural (contrato de F02, criterio 3 de B53)?

    Solo el prefijo exacto `ErrorEstructura:` al INICIO del detalle cuenta (B52 persiste
    `type(error).__name__: ...` en `_cerrar_en_error`); nunca una subcadena interior:
    «xErrorEstructura: ...» o «... ErrorEstructura: ...» no lo son. El error genérico de
    entrada vacía (una tabla que conserva la cabecera y pierde las filas) tampoco.
    """
    return detalle_error is not None and detalle_error.startswith(PREFIJO_ERROR_ESTRUCTURA)


def cadencia_segundos(frecuencia: str | None) -> int | None:
    """La frecuencia configurada como segundos, o ``None`` si no hay cadencia derivable.

    La forma persistida es la canónica (`frecuencia_canonica`: texto decimal de segundos
    enteros); una frecuencia ausente, no positiva o no canónica no permite esperar nada
    de un origen y aquí no explota: la reconciliación del programador ya la descarta.
    """
    if frecuencia is None:
        return None
    try:
        intervalo = int(frecuencia)
    except ValueError:
        return None
    return intervalo if intervalo > 0 else None


@dataclass(frozen=True)
class SaludOrigen:
    """La salud persistida de un origen, lista para presentar (B53); nada de filas SQL.

    ``iniciada``/``terminada``/``resultado``/``detalle_error`` son exactamente la última
    ejecución COMPLETADA (una abierta no sustituye ni completa la evidencia); sin
    completadas, todo ello es ``None`` y la ausencia de ejecuciones nunca equivale a
    éxito. ``referencia`` es la base del retraso (el inicio de esa ejecución, o
    ``creado_en`` si nunca se ejecutó); ``retraso_segundos``, los segundos que la
    evidencia lleva sin renovarse al reloj de la consulta (solo con programación activa
    y cadencia derivable). ``estado`` es uno de `ESTADOS_SALUD` y ``error_estructural``
    sale del prefijo exacto del contrato de F02; saneado y presentación quedan en B57.
    """

    origen_id: str
    estado: str
    frecuencia: str | None
    cadencia_segundos: int | None
    referencia: datetime | None
    iniciada: datetime | None
    terminada: datetime | None
    resultado: str | None
    detalle_error: str | None
    error_estructural: bool
    retraso_segundos: int | None


def calcular_salud(
    *,
    origen_id: str,
    programacion_activa: bool,
    frecuencia: str | None,
    creado_en: datetime,
    ahora: datetime,
    umbral_retraso: int,
    iniciada: datetime | None = None,
    terminada: datetime | None = None,
    resultado: str | None = None,
    detalle_error: str | None = None,
) -> SaludOrigen:
    """Deriva la salud completa de un origen desde evidencia primitiva (B53, criterios 1-3).

    Función pura y de reloj inyectable (``ahora``; D1 del estudio): todo lo que usa entra
    como argumento y nada persiste. Precedencia del estado: `pausado` (inactivo con
    frecuencia, como `calcular_estado_origen`); después `retrasado`, porque la evidencia
    más fresca de un origen activo cuya cadencia venció es que la programación no se
    cumple, sea cual fuera el último resultado — que queda íntegro en el DTO para quien
    presente; si no, el resultado de la última completada traducido (`ok`,
    `ok_con_cambios`, `error`) o `nunca_ejecutado`. El retraso (D1) compara la última
    ejecución completada — su ``iniciada``, que es como mide el scheduler — o ``creado_en``
    si nunca se ejecutó, contra ``cadencia + umbral_retraso``: igualar el límite no es
    retraso; un segundo más, sí. Una evidencia sin ``resultado`` no cuenta como
    completada: no aporta inicio, fin ni error (una abierta jamás sustituye ni completa
    la última evidencia) y la referencia vuelve a ``creado_en``.
    """
    completada = resultado is not None
    if not completada:
        iniciada = terminada = detalle_error = None
    cadencia = cadencia_segundos(frecuencia)
    programada = programacion_activa and cadencia is not None
    referencia = iniciada if completada else creado_en
    retraso = max(0, int((ahora - referencia).total_seconds())) if programada else None
    if frecuencia is not None and not programacion_activa:
        estado = "pausado"
    elif retraso is not None and retraso > cadencia + umbral_retraso:
        estado = "retrasado"
    elif not completada:
        estado = "nunca_ejecutado"
    else:
        estado = _ESTADOS_POR_RESULTADO.get(resultado, "nunca_ejecutado")
    return SaludOrigen(
        origen_id=origen_id,
        estado=estado,
        frecuencia=frecuencia,
        cadencia_segundos=cadencia,
        referencia=referencia,
        iniciada=iniciada,
        terminada=terminada,
        resultado=resultado,
        detalle_error=detalle_error,
        error_estructural=es_error_estructural(detalle_error),
        retraso_segundos=retraso,
    )
