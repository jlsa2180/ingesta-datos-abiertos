# Configuración declarativa del conector tabla_html: errores, protocolos y la
# validación de una pasada que debe agotar antes del primer HTTP. Es módulo privado
# de tabla_html: la API pública vive en el paquete `fuentes` y en `tabla_html.py`
# (FuenteTablaHtml).

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any, Protocol
from urllib.parse import urlsplit

import httpx

from ._config import (
    ErrorConfiguracion,
    ErrorLectura,
    ErrorRespuesta,
    _rate_limit_de,
    _rechazar_claves_desconocidas,
    _timeout_de,
)
from ._config_archivo import _mapeo_de

TIPO_ORIGEN = "tabla_html"
_CLAVES_CONFIG = ("selector", "mapeo")


class ErrorRobots(ErrorLectura):
    """El robots.txt del origen deniega la URL declarada: no se pide la página."""


class ErrorEstructura(ErrorRespuesta):
    """La tabla de la página cambió de estructura: fallo de ingesta diagnosticable.

    Categoría estable (B52) para el monitor y las alertas: el selector ya no
    resuelve una única ``<table>`` sencilla, las cabeceras necesarias cambiaron,
    hay celdas o filas incompatibles o el mapeo ya no se puede resolver. Es un
    ``ErrorRespuesta`` (la respuesta llegó, pero sin la forma declarada) y NO es
    transitorio: reintentar la petición reproduce el mismo resultado, así que la
    política de reintentos (B51) no lo vuelve a intentar.
    """


@dataclass(frozen=True)
class ConfiguracionTablaHtml:
    """La configuración declarativa ya validada."""

    url: str
    selector: str
    mapeo: dict[str, str]  # nombre técnico → cabecera visible (texto normalizado al resolver)
    timeout: httpx.Timeout | None = None
    rate_limit: float | None = None  # peticiones máximas por segundo, por dominio


class OrigenTablaHtml(Protocol):
    """Lo que el conector lee de un origen registrado (la forma de ``OrigenRegistro``)."""

    id: str
    tipo: str
    url: str
    configuracion_extraccion: Mapping[str, Any]
    cortesia: Mapping[str, Any]


def validar_configuracion(origen: OrigenTablaHtml) -> ConfiguracionTablaHtml:
    """Valida de una pasada toda la configuración declarativa del origen, antes de HTTP.

    Rechaza el tipo ajeno, URL no http(s) o con credenciales, selector vacío y
    mapeos ausentes, vacíos o con nombres técnicos ambiguos (el validador del
    mapeo es el de B13: mismas reglas, mismos errores). La cortesía del origen
    —``timeout`` y ``rate_limit`` en peticiones máximas por segundo— también se
    valida aquí: nada llega a la red sin validar.
    """
    if origen.tipo != TIPO_ORIGEN:
        raise ErrorConfiguracion(
            f"el conector {TIPO_ORIGEN} no gestiona el tipo de origen {origen.tipo!r}"
        )
    declarada = origen.configuracion_extraccion
    _rechazar_claves_desconocidas(declarada, _CLAVES_CONFIG, "configuracion_extraccion")
    selector = _selector_de(declarada)
    mapeo = _mapeo_de(declarada)
    if mapeo is None:
        raise ErrorConfiguracion(
            "falta mapeo: tabla_html exige nombre_tecnico → cabecera visible "
            "(la cabecera define qué columnas se extraen)"
        )
    return ConfiguracionTablaHtml(
        url=_url_de(origen.url),
        selector=selector,
        mapeo=mapeo,
        timeout=_timeout_de(origen),
        rate_limit=_rate_limit_de(origen),
    )


def _url_de(url: str) -> str:
    if not isinstance(url, str) or not url or any(c.isspace() for c in url):
        raise ErrorConfiguracion(f"URL no válida: {url!r}")
    partes = urlsplit(url)
    if partes.scheme not in ("http", "https") or not partes.netloc:
        raise ErrorConfiguracion(f"URL no válida: {url!r} (se requiere http o https)")
    if partes.username is not None or partes.password is not None:
        raise ErrorConfiguracion(
            f"la URL no puede incluir credenciales (usuario o usuario:contraseña): {url!r}"
        )
    return url


def _selector_de(config: Mapping[str, Any]) -> str:
    if "selector" not in config:
        raise ErrorConfiguracion(
            "falta selector: el selector CSS que resuelve la única <table> a extraer"
        )
    selector = config["selector"]
    if not isinstance(selector, str) or not selector.strip():
        raise ErrorConfiguracion(f"selector debe ser un selector CSS no vacío: {selector!r}")
    return selector
