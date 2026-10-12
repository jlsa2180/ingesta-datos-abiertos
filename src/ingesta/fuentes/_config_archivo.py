# Configuración declarativa del conector archivo: errores, protocolos y la validación
# de una pasada que debe agotar antes del primer HTTP. Es módulo privado de archivo:
# la API pública vive en el paquete `fuentes` y en `archivo.py` (FuenteArchivo).

import codecs
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any, Protocol
from urllib.parse import urlsplit

import httpx

from ._config import (
    _CLAVE_TECNICA,
    ErrorConfiguracion,
    ErrorLectura,
    _rate_limit_de,
    _rechazar_claves_desconocidas,
    _timeout_de,
)

FORMATO_CSV = "csv"
FORMATO_EXCEL = "xlsx"
_TIPOS = {"archivo_csv": FORMATO_CSV, "archivo_excel": FORMATO_EXCEL}
_CLAVES_CSV = ("separador", "codificacion", "fila_cabecera", "mapeo")
_CLAVES_EXCEL = ("hoja", "fila_cabecera", "mapeo")
_EXCLUSIVAS_CSV = ("separador", "codificacion")


class ErrorTamano(ErrorLectura):
    """La descarga supera ``tamano_maximo_fuente``: se aborta antes de parsear."""


@dataclass(frozen=True)
class ConfiguracionArchivo:
    """La configuración declarativa ya validada, con el formato derivado del tipo."""

    url: str
    formato: str  # FORMATO_CSV | FORMATO_EXCEL, derivado de Origen.tipo
    fila_cabecera: int
    mapeo: dict[str, str] | None
    separador: str = ","
    codificacion: str = "utf-8"
    hoja: str | int | None = None  # solo XLSX: nombre o índice; None = primera hoja
    timeout: httpx.Timeout | None = None
    rate_limit: float | None = None  # peticiones máximas por segundo, por dominio


class OrigenArchivo(Protocol):
    """Lo que el conector lee de un origen registrado (la forma de ``OrigenRegistro``)."""

    id: str
    tipo: str
    url: str
    configuracion_extraccion: Mapping[str, Any]
    cortesia: Mapping[str, Any]


def validar_configuracion(origen: OrigenArchivo) -> ConfiguracionArchivo:
    """Valida de una pasada toda la configuración declarativa del origen, antes de HTTP.

    El tipo del origen fija el formato (``archivo_csv`` o ``archivo_excel``): las
    claves exclusivas del otro formato se rechazan por su nombre y las desconocidas
    también. En CSV se valida el separador (un carácter) y la codificación (existe);
    en XLSX, la hoja (nombre no vacío o índice ≥ 0). El URL admite query string: no
    hay parámetros declarativos que la pisen.
    """
    formato = _TIPOS.get(origen.tipo)
    if formato is None:
        raise ErrorConfiguracion(
            f"el conector archivo no gestiona el tipo de origen {origen.tipo!r} "
            "(solo archivo_csv y archivo_excel)"
        )
    declarada = origen.configuracion_extraccion
    _rechazar_exclusivas(declarada, formato)
    _rechazar_claves_desconocidas(
        declarada,
        _CLAVES_CSV if formato == FORMATO_CSV else _CLAVES_EXCEL,
        "configuracion_extraccion",
    )
    es_csv = formato == FORMATO_CSV
    return ConfiguracionArchivo(
        url=_url_de(origen.url),
        formato=formato,
        fila_cabecera=_fila_cabecera_de(declarada),
        mapeo=_mapeo_de(declarada),
        separador=_separador_de(declarada) if es_csv else ",",
        codificacion=_codificacion_de(declarada) if es_csv else "utf-8",
        hoja=_hoja_de(declarada) if not es_csv else None,
        timeout=_timeout_de(origen),
        rate_limit=_rate_limit_de(origen),
    )


def _rechazar_exclusivas(declarada: Mapping[str, Any], formato: str) -> None:
    """Las opciones del otro formato se rechazan por su nombre, no como «desconocidas»."""
    exclusivas = _EXCLUSIVAS_CSV if formato == FORMATO_EXCEL else ("hoja",)
    formato_otro = FORMATO_CSV if formato == FORMATO_EXCEL else FORMATO_EXCEL
    for clave in exclusivas:
        if clave in declarada:
            raise ErrorConfiguracion(
                f"la clave {clave!r} es exclusiva del formato {formato_otro} y este origen no lo es"
            )


def _url_de(url: str) -> str:
    if not isinstance(url, str) or not url or any(c.isspace() for c in url):
        raise ErrorConfiguracion(f"URL no válida: {url!r}")
    partes = urlsplit(url)
    if partes.scheme not in ("http", "https") or not partes.netloc:
        raise ErrorConfiguracion(f"URL no válida: {url!r} (se requiere http o https)")
    return url


def _fila_cabecera_de(config: Mapping[str, Any]) -> int:
    valor = config.get("fila_cabecera", 0)
    if isinstance(valor, bool) or not isinstance(valor, int) or valor < 0:
        raise ErrorConfiguracion(f"fila_cabecera debe ser un entero ≥ 0: {valor!r}")
    return valor


def _separador_de(config: Mapping[str, Any]) -> str:
    separador = config.get("separador", ",")
    if not isinstance(separador, str) or len(separador) != 1:
        raise ErrorConfiguracion(
            f"separador debe ser un carácter, no {separador!r} (sin autodetección)"
        )
    return separador


def _codificacion_de(config: Mapping[str, Any]) -> str:
    codificacion = config.get("codificacion", "utf-8")
    if not isinstance(codificacion, str) or not codificacion.strip():
        raise ErrorConfiguracion(f"codificacion debe ser el nombre de un codec: {codificacion!r}")
    try:
        codecs.lookup(codificacion)
    except LookupError as error:
        raise ErrorConfiguracion(
            f"codificacion desconocida: {codificacion!r} (sin autodetección)"
        ) from error
    return codificacion


def _hoja_de(config: Mapping[str, Any]) -> str | int | None:
    hoja = config.get("hoja")
    if hoja is None:
        return None
    if isinstance(hoja, str):
        if not hoja.strip():
            raise ErrorConfiguracion(f"hoja no puede ser un nombre vacío: {hoja!r}")
        return hoja
    if isinstance(hoja, bool) or not isinstance(hoja, int) or hoja < 0:
        raise ErrorConfiguracion(f"hoja debe ser un nombre o un índice entero ≥ 0: {hoja!r}")
    return hoja


def _mapeo_de(config: Mapping[str, Any]) -> dict[str, str] | None:
    if "mapeo" not in config:
        return None
    mapeo = config["mapeo"]
    if not isinstance(mapeo, Mapping):
        raise ErrorConfiguracion("mapeo debe ser un objeto campo_técnico → columna")
    if not mapeo:
        raise ErrorConfiguracion("mapeo vacío: omítelo para pasar todas las columnas")
    vistos: dict[str, str] = {}
    resuelto: dict[str, str] = {}
    for tecnico, columna in mapeo.items():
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
        if not isinstance(columna, str) or not columna.strip():
            raise ErrorConfiguracion(
                f"la columna de {tecnico!r} debe ser el nombre de la cabecera, no {columna!r}"
            )
        resuelto[tecnico] = columna
    return resuelto


def _entero_de(valor: str | None) -> int | None:
    """El entero de una cabecera HTTP, o ``None`` si falta o miente (no es número)."""
    if valor is None:
        return None
    try:
        return int(valor)
    except ValueError:
        return None
