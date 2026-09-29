# Puerto de alta y listado de orígenes (B23, INTF-catalogo-origenes): DTOs inmutables,
# reglas de validación puras y protocolo de acceso, sin SQL ni HTTP. `almacenamiento` lo
# implementa sobre `Repositorio`; `web` solo conoce este módulo.

import json
from dataclasses import dataclass, field
from typing import Protocol, runtime_checkable

# Conectores realmente disponibles para el alta manual (subconjunto de
# almacenamiento.modelos.TIPOS_FUENTE): "socrata" aún no tiene conector (queda para su
# propia tarjeta), así que no se ofrece aquí (criterio 6 de B23).
TIPOS_ORIGEN_DISPONIBLES = ("json_api", "ckan", "archivo_csv", "archivo_excel", "tabla_html")

# Destinos que el alta manual puede elegir; "bd_externa" no aparece (criterio 3 de B23, F03).
TIPOS_DESTINO_DISPONIBLES = ("sqlite_interna", "csv")

# Estados derivados que puede mostrar el listado (criterio 1 de B23).
ESTADOS_ORIGEN = ("nunca_ejecutado", "ok", "ok_con_cambios", "error", "pausado")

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
