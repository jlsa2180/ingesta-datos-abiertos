# Configuración declarativa del conector ckan: errores, protocolos y la validación
# de una pasada que debe agotar antes del primer HTTP. Es módulo privado de ckan:
# la API pública vive en el paquete `fuentes` y en `ckan.py` (FuenteCkan).

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any, Protocol
from urllib.parse import urlsplit

import httpx

from ._config import (
    ErrorConfiguracion,
    ErrorRespuesta,
    _rate_limit_de,
    _rechazar_claves_desconocidas,
    _timeout_de,
)
from ._config_archivo import (
    _codificacion_de,
    _fila_cabecera_de,
    _hoja_de,
    _mapeo_de,
    _separador_de,
)

TIPO_ORIGEN = "ckan"

_CLAVES_CONFIG = ("dataset_id", "resource_id", "archivo")
# La sección `archivo` delega en B13: admite las claves de ambos formatos (las
# exclusivas de cada uno las rechazará el propio conector archivo al conocer el
# formato del recurso, tras resolverlo en CKAN).
_CLAVES_ARCHIVO = ("separador", "codificacion", "fila_cabecera", "mapeo", "hoja")
# El endpoint de la acción de CKAN: la URL base del origen NO debe incluirlo
# (lo construye el conector); si lo trae, la base se duplicaría.
_SEGMENTOS_API = ("api", "3", "action")


class ErrorRecurso(ErrorRespuesta):
    """El recurso resuelto en CKAN no sirve para la ingesta: ausente o duplicado,
    sin URL absoluta o con un formato que no es CSV ni XLSX."""


@dataclass(frozen=True)
class ConfiguracionDescubrimiento:
    """Los parámetros de una búsqueda (`package_search`) ya validados."""

    url_base: str
    consulta: str
    limite: int
    timeout: httpx.Timeout | None = None


@dataclass(frozen=True)
class ConfiguracionCkan:
    """La configuración declarativa del origen ckan ya validada.

    El dataset y el recurso se identifican por sus ids estables de CKAN, nunca
    por posición, título ni URL volátil; ``archivo`` es la sección declarativa
    que delega en el conector archivo (B13).
    """

    url_base: str
    dataset_id: str
    resource_id: str
    archivo: dict[str, Any]
    timeout: httpx.Timeout | None = None
    rate_limit: float | None = None  # peticiones máximas por segundo, por dominio


class OrigenCkan(Protocol):
    """Lo que el conector lee de un origen registrado (la forma de ``OrigenRegistro``)."""

    id: str
    tipo: str
    url: str
    configuracion_extraccion: Mapping[str, Any]
    cortesia: Mapping[str, Any]


def validar_descubrimiento(
    *, url_base: str, consulta: str, limite: int, timeout: httpx.Timeout | None = None
) -> ConfiguracionDescubrimiento:
    """Valida los parámetros de una búsqueda antes del primer HTTP.

    La URL base es http(s) y sin el endpoint ``/api/3/action`` (lo construye el
    conector); la consulta no queda vacía; el límite de resultados es un entero
    positivo que aporta el llamador.
    """
    return ConfiguracionDescubrimiento(
        url_base=_url_base_de(url_base),
        consulta=_consulta_de(consulta),
        limite=_limite_de(limite),
        timeout=timeout,
    )


def validar_configuracion(origen: OrigenCkan) -> ConfiguracionCkan:
    """Valida de una pasada toda la configuración declarativa del origen, antes de HTTP.

    Exige ids estables de dataset y recurso (texto no vacío) y valida la sección
    ``archivo`` con las reglas del conector archivo que no dependen del formato
    (claves conocidas, fila de cabecera, mapeo, separador, codificación y hoja);
    las claves exclusivas del formato que no sea el recurso se rechazan al
    delegar, cuando CKAN ha dicho el formato. Nada se consulta a CKAN con la
    configuración a medias.
    """
    if origen.tipo != TIPO_ORIGEN:
        raise ErrorConfiguracion(
            f"el conector {TIPO_ORIGEN} no gestiona el tipo de origen {origen.tipo!r}"
        )
    declarada = origen.configuracion_extraccion
    _rechazar_claves_desconocidas(declarada, _CLAVES_CONFIG, "configuracion_extraccion")
    return ConfiguracionCkan(
        url_base=_url_base_de(origen.url),
        dataset_id=_id_de(declarada, "dataset_id"),
        resource_id=_id_de(declarada, "resource_id"),
        archivo=_archivo_de(declarada),
        timeout=_timeout_de(origen),
        rate_limit=_rate_limit_de(origen),
    )


def _url_base_de(url: str) -> str:
    if not isinstance(url, str) or not url or any(c.isspace() for c in url):
        raise ErrorConfiguracion(f"URL base no válida: {url!r}")
    partes = urlsplit(url)
    if partes.scheme not in ("http", "https") or not partes.netloc:
        raise ErrorConfiguracion(f"URL base no válida: {url!r} (se requiere http o https)")
    segmentos = [tramo for tramo in partes.path.split("/") if tramo]
    if any(
        tuple(segmentos[inicio : inicio + len(_SEGMENTOS_API)]) == _SEGMENTOS_API
        for inicio in range(len(segmentos) - len(_SEGMENTOS_API) + 1)
    ):
        raise ErrorConfiguracion(
            f"la URL base no debe incluir el endpoint /{'/'.join(_SEGMENTOS_API)}: "
            f"{url!r}; declara solo la raíz del portal (p. ej. https://datos.test)"
        )
    if partes.query:
        # httpx sustituye la query al añadir id/q/rows: esos valores se perderían
        raise ErrorConfiguracion(
            f"la URL base no puede llevar query string: {partes.query!r} (el conector "
            "añade él los parámetros de cada acción)"
        )
    return url.rstrip("/")


def _consulta_de(consulta: str) -> str:
    if not isinstance(consulta, str) or not consulta.strip():
        raise ErrorConfiguracion(f"la consulta no puede quedar vacía: {consulta!r}")
    return consulta


def _limite_de(limite: int) -> int:
    if isinstance(limite, bool) or not isinstance(limite, int) or limite <= 0:
        raise ErrorConfiguracion(f"el límite debe ser un entero positivo, no {limite!r}")
    return limite


def _id_de(declarada: Mapping[str, Any], clave: str) -> str:
    valor = declarada.get(clave)
    if not isinstance(valor, str) or not valor.strip():
        raise ErrorConfiguracion(
            f"falta {clave}: el identificador estable de CKAN, no {valor!r} "
            "(nunca una posición, un título ni una URL)"
        )
    return valor


def _archivo_de(declarada: Mapping[str, Any]) -> dict[str, Any]:
    """La sección declarativa que se delega en el conector archivo (B13).

    Se valida aquí lo que no depende del formato, reutilizando los validadores
    de B13 tal cual; la exclusividad de claves entre CSV y XLSX la comprueba el
    conector archivo al construir su vista, cuando ya se conoce el formato.
    """
    if "archivo" not in declarada:
        return {}
    seccion = declarada["archivo"]
    if not isinstance(seccion, Mapping):
        raise ErrorConfiguracion(
            "la sección 'archivo' debe ser un objeto con las opciones declarativas "
            "del conector archivo (cabecera, codificación/separador u hoja y mapeo)"
        )
    _rechazar_claves_desconocidas(seccion, _CLAVES_ARCHIVO, "archivo")
    _fila_cabecera_de(seccion)
    _mapeo_de(seccion)
    if "separador" in seccion:
        _separador_de(seccion)
    if "codificacion" in seccion:
        _codificacion_de(seccion)
    if "hoja" in seccion:
        _hoja_de(seccion)
    return dict(seccion)
