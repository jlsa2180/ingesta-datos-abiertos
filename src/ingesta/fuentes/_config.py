# Configuración declarativa del conector json_api: errores, protocolos y la validación
# de una pasada que debe agotar antes del primer HTTP. Es módulo privado de json_api:
# la API pública vive en el paquete `fuentes` y en `json_api.py` (FuenteJsonApi).

import math
import re
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any, Protocol
from urllib.parse import urlsplit

import httpx

TIPO_ORIGEN = "json_api"

_CLAVES_CONFIG = ("metodo", "ruta_registros", "parametros", "paginacion", "mapeo")
_CLAVES_PAGINACION = (
    "parametro_pagina",
    "parametro_tamano",
    "tamano_pagina",
    "primera_pagina",
    "paginas_max",
)
# Un nombre técnico acaba siendo columna del destino (CONTRACT-identificadores-sql):
# se restringe desde aquí a lo que normaliza sin ambigüedad.
_CLAVE_TECNICA = re.compile(r"[A-Za-z0-9_]+")
# Un paso de ruta es una clave de objeto o un índice entre corchetes: «country[0].value».
_PASO = re.compile(r"\[(\d+)\]|[^.\[\]]+")


class ErrorConfiguracion(ValueError):
    """La configuración declarativa del origen no es válida; se detecta antes de HTTP."""


class ErrorLectura(Exception):
    """Base de los fallos de extracción: la ejecución queda en error, sin datos parciales."""


class ErrorRed(ErrorLectura):
    """La petición no llegó o no se pudo completar (timeout, conexión)."""


class ErrorHttp(ErrorLectura):
    """La API respondió un estado HTTP no exitoso.

    ``estado`` y ``retry_after`` (el texto crudo de la cabecera) son opcionales y
    alimentan la política común de reintentos (B51): sin ellos el fallo no es
    transitorio y no hay espera negociada. Quien levanta el error los rellena con
    lo que vio en la respuesta; la interpretación la hace solo la política.
    """

    def __init__(
        self,
        mensaje: str,
        *,
        estado: int | None = None,
        retry_after: str | None = None,
    ) -> None:
        super().__init__(mensaje)
        self.estado = estado
        self.retry_after = retry_after


class ErrorRespuesta(ErrorLectura):
    """La respuesta llegó pero no tiene la forma que declara la configuración."""


class ErrorDato(ErrorLectura):
    """Un valor de la respuesta no puede entregarse como JSON estándar."""


class ErrorPaginacion(ErrorLectura):
    """Se superó ``paginas_max`` sin llegar a una página vacía: la paginación no termina."""


@dataclass(frozen=True)
class Paginacion:
    """Paginación por número de página, declarada en la configuración del origen.

    ``paginas_max`` limita el total de peticiones del recorrido, incluida la página
    vacía final: un origen con N páginas de datos necesita ``paginas_max`` ≥ N+1
    para terminar sin ``ErrorPaginacion``.
    """

    parametro_pagina: str
    parametro_tamano: str | None = None
    tamano_pagina: int | None = None
    primera_pagina: int = 1
    paginas_max: int | None = None


@dataclass(frozen=True)
class ConfiguracionJsonApi:
    """La configuración declarativa ya validada y resuelta a pasos de ruta."""

    url: str
    ruta_registros: tuple[str | int, ...]
    parametros: dict[str, str | int | float | bool | None]
    paginacion: Paginacion | None
    mapeo: dict[str, tuple[str | int, ...]] | None
    timeout: httpx.Timeout | None = None
    rate_limit: float | None = None  # peticiones máximas por segundo, por dominio


class OrigenJsonApi(Protocol):
    """Lo que el conector lee de un origen registrado (la forma de ``OrigenRegistro``)."""

    id: str
    tipo: str
    url: str
    configuracion_extraccion: Mapping[str, Any]
    cortesia: Mapping[str, Any]


def validar_configuracion(origen: OrigenJsonApi) -> ConfiguracionJsonApi:
    """Valida de una pasada toda la configuración declarativa del origen, antes de HTTP.

    Rechaza URL no http(s), métodos distintos de GET, rutas mal formadas, parámetros
    no escalares, paginación incoherente y mapeos con nombres técnicos ambiguos.
    """
    if origen.tipo != TIPO_ORIGEN:
        raise ErrorConfiguracion(
            f"el conector {TIPO_ORIGEN} no gestiona el tipo de origen {origen.tipo!r}"
        )
    _rechazar_claves_desconocidas(
        origen.configuracion_extraccion, _CLAVES_CONFIG, "configuracion_extraccion"
    )
    _metodo_de(origen.configuracion_extraccion)
    return ConfiguracionJsonApi(
        url=_url_de(origen.url),
        ruta_registros=_ruta_registros_de(origen.configuracion_extraccion),
        parametros=_parametros_de(origen.configuracion_extraccion),
        paginacion=_paginacion_de(origen.configuracion_extraccion),
        mapeo=_mapeo_de(origen.configuracion_extraccion),
        timeout=_timeout_de(origen),
        rate_limit=_rate_limit_de(origen),
    )


def _metodo_de(config: Mapping[str, Any]) -> str:
    """El método declarado; solo GET (no-objetivos de B09: sin POST ni autenticación)."""
    metodo = config.get("metodo", "GET")
    if not isinstance(metodo, str) or metodo.upper() != "GET":
        raise ErrorConfiguracion(f"metodo debe ser GET, no {metodo!r}")
    return "GET"


def _url_de(url: str) -> str:
    if not isinstance(url, str) or not url or any(c.isspace() for c in url):
        raise ErrorConfiguracion(f"URL no válida: {url!r}")
    partes = urlsplit(url)
    if partes.scheme not in ("http", "https") or not partes.netloc:
        raise ErrorConfiguracion(f"URL no válida: {url!r} (se requiere http o https)")
    if partes.query:
        # httpx sustituye la query al añadir parámetros: esos valores se perderían
        # en silencio (hallazgo 1 de la ronda 1); el sitio de los valores es `parametros`.
        raise ErrorConfiguracion(
            f"la URL no puede llevar query string: {partes.query!r}; decláralos en "
            "parametros de configuracion_extraccion para que se envíen en todas las páginas"
        )
    return url


def _ruta_registros_de(config: Mapping[str, Any]) -> tuple[str | int, ...]:
    if "ruta_registros" not in config:
        raise ErrorConfiguracion("falta ruta_registros: la clave donde está la lista de registros")
    ruta = config["ruta_registros"]
    if not isinstance(ruta, str):
        raise ErrorConfiguracion(f"ruta_registros debe ser texto, no {type(ruta).__name__}")
    return _pasos(ruta, "ruta_registros")


def _parametros_de(config: Mapping[str, Any]) -> dict[str, str | int | float | bool | None]:
    parametros = config.get("parametros", {})
    if not isinstance(parametros, Mapping):
        raise ErrorConfiguracion("parametros debe ser un objeto de valores escalares")
    for clave, valor in parametros.items():
        if not isinstance(clave, str) or not clave:
            raise ErrorConfiguracion(f"nombre de parámetro no válido: {clave!r}")
        if not _es_escalar(valor):
            raise ErrorConfiguracion(f"el parámetro {clave!r} no es un valor escalar: {valor!r}")
        if isinstance(valor, float) and not math.isfinite(valor):
            raise ErrorConfiguracion(f"el parámetro {clave!r} no es finito: {valor!r}")
    return dict(parametros)


def _paginacion_de(config: Mapping[str, Any]) -> Paginacion | None:
    if "paginacion" not in config:
        return None
    paginacion = config["paginacion"]
    if not isinstance(paginacion, Mapping):
        raise ErrorConfiguracion("paginacion debe ser un objeto declarativo")
    _rechazar_claves_desconocidas(paginacion, _CLAVES_PAGINACION, "paginacion")
    parametro_pagina = paginacion.get("parametro_pagina")
    if not isinstance(parametro_pagina, str) or not parametro_pagina:
        raise ErrorConfiguracion("paginacion necesita parametro_pagina (el nombre del parámetro)")
    parametro_tamano = paginacion.get("parametro_tamano")
    tamano_pagina = paginacion.get("tamano_pagina")
    if (parametro_tamano is None) != (tamano_pagina is None):
        raise ErrorConfiguracion(
            "parametro_tamano y tamano_pagina se declaran juntos o no se declaran"
        )
    _entero_de(paginacion, "tamano_pagina", minimo=1)
    _entero_de(paginacion, "primera_pagina", minimo=0)
    _entero_de(paginacion, "paginas_max", minimo=1)
    return Paginacion(
        parametro_pagina=parametro_pagina,
        parametro_tamano=parametro_tamano,
        tamano_pagina=tamano_pagina,
        primera_pagina=paginacion.get("primera_pagina", 1),
        paginas_max=paginacion.get("paginas_max"),
    )


def _mapeo_de(config: Mapping[str, Any]) -> dict[str, tuple[str | int, ...]] | None:
    if "mapeo" not in config:
        return None
    mapeo = config["mapeo"]
    if not isinstance(mapeo, Mapping):
        raise ErrorConfiguracion("mapeo debe ser un objeto campo_técnico → ruta")
    if not mapeo:
        raise ErrorConfiguracion("mapeo vacío: omítelo para pasar los registros tal cual")
    vistos: dict[str, str] = {}
    resuelto: dict[str, tuple[str | int, ...]] = {}
    for tecnico, ruta in mapeo.items():
        if not isinstance(tecnico, str) or not _CLAVE_TECNICA.fullmatch(tecnico):
            raise ErrorConfiguracion(
                f"nombre técnico de campo no válido: {tecnico!r} (letras, dígitos y _)"
            )
        forma = tecnico.lower()
        if forma in vistos:
            raise ErrorConfiguracion(
                f"los campos {vistos[forma]!r} y {tecnico!r} normalizan a la misma columna"
            )
        vistos[forma] = tecnico
        if not isinstance(ruta, str):
            raise ErrorConfiguracion(
                f"la ruta de {tecnico!r} debe ser texto, no {type(ruta).__name__}"
            )
        resuelto[tecnico] = _pasos(ruta, f"mapeo[{tecnico}]")
    return resuelto


def _pasos(ruta: str, de: str) -> tuple[str | int, ...]:
    """Convierte «country[0].value» en pasos; la cadena vacía es la raíz del documento.

    Un paso se separa del anterior por un punto, salvo el índice entre corchetes,
    que va pegado a lo que acota («country[0]», «[0][1]»).
    """
    pasos: list[str | int] = []
    posicion = 0
    reconocido = False
    for coincidencia in _PASO.finditer(ruta):
        es_indice = coincidencia.group(1) is not None
        if reconocido:
            pegado = coincidencia.start() == posicion
            con_punto = coincidencia.start() == posicion + 1 and ruta[posicion] == "."
            if (pegado and not es_indice) or (not pegado and not con_punto):
                # «a..b», «[1]x» o «.a»: ni pegado a un índice ni tras punto
                raise ErrorConfiguracion(f"ruta {de} no válida: {ruta!r}")
        elif coincidencia.start() != 0:
            raise ErrorConfiguracion(f"ruta {de} no válida: {ruta!r}")
        reconocido = True
        posicion = coincidencia.end()
        pasos.append(int(coincidencia.group(1)) if es_indice else coincidencia.group(0))
    if not reconocido and ruta != "":
        raise ErrorConfiguracion(f"ruta {de} no válida: {ruta!r}")
    if reconocido and posicion != len(ruta):  # p. ej. «a.»: separador sin paso que lo siga
        raise ErrorConfiguracion(f"ruta {de} no válida: {ruta!r}")
    return tuple(pasos)


def _ruta_texto(pasos: tuple[str | int, ...]) -> str:
    """Reconstruye la ruta declarativa («country.value», «[1]») para ruta_extraccion."""
    partes: list[str] = []
    for paso in pasos:
        partes.append(
            f"[{paso}]" if isinstance(paso, int) else (paso if not partes else f".{paso}")
        )
    return "".join(partes)


def _timeout_de(origen: OrigenJsonApi) -> httpx.Timeout | None:
    """El timeout de cortesía del origen; sin él manda el valor por defecto de httpx.

    Nada de valores de producto en duro (NFR6): el global lo definirá Configuracion
    (B22) y llegará por la cortesía del origen.
    """
    timeout = (origen.cortesia or {}).get("timeout")
    if timeout is None:
        return None
    if isinstance(timeout, bool) or not isinstance(timeout, (int, float)) or timeout <= 0:
        raise ErrorConfiguracion(f"cortesia.timeout no válido: {timeout!r}")
    return httpx.Timeout(timeout)


def _rate_limit_validado(clave: str, valor: object) -> float | None:
    """Un rate limit de cortesía (peticiones máximas por segundo); ``None`` si no se declara.

    Común a los cuatro conectores HTTP: la misma regla para el ``rate_limit``
    declarado en el origen y para el global ``rate_limit_default_por_dominio``
    que la composición inyecta (el que falta lo hereda, nada en duro).
    """
    if valor is None:
        return None
    if (
        isinstance(valor, bool)
        or not isinstance(valor, (int, float))
        or not math.isfinite(valor)
        or valor <= 0
    ):
        raise ErrorConfiguracion(
            f"{clave} debe ser un número positivo de peticiones por segundo: {valor!r}"
        )
    return float(valor)


def _rate_limit_de(origen: OrigenJsonApi) -> float | None:
    """El rate limit de cortesía declarado en el origen; sin él, hereda el global."""
    return _rate_limit_validado("cortesia.rate_limit", (origen.cortesia or {}).get("rate_limit"))


def _es_escalar(valor: Any) -> bool:
    return valor is None or isinstance(valor, (str, bool, int, float))


def _entero_de(paginacion: Mapping[str, Any], clave: str, *, minimo: int) -> int | None:
    valor = paginacion.get(clave)
    if valor is None:
        return None
    if isinstance(valor, bool) or not isinstance(valor, int) or valor < minimo:
        raise ErrorConfiguracion(f"paginacion.{clave} debe ser un entero ≥ {minimo}: {valor!r}")
    return valor


def _rechazar_claves_desconocidas(
    declarado: Mapping[str, Any], validas: tuple[str, ...], de: str
) -> None:
    desconocidas = sorted(set(declarado) - set(validas))
    if desconocidas:
        raise ErrorConfiguracion(
            f"claves no reconocidas en {de}: {desconocidas} (válidas: {list(validas)})"
        )
