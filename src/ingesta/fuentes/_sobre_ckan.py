# El sobre de la API CKAN: validación de `success`/`result`, parseo de los datasets
# y recursos que devuelve `package_search` y tabla de compatibilidad de formatos.
# Es módulo privado de ckan: la API pública vive en el paquete `fuentes` y en
# `ckan.py` (FuenteCkan).

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from ._config import ErrorRespuesta

# Los formatos que CKAN declara en `format` (texto libre, hay portales que usan
# mayúsculas, minúsculas o variantes) y sus MIME habituales, mapeados al tipo del
# conector archivo. Todo lo demás (SHP, ZIP, GeoJSON, XLS heredado…) se muestra
# en el descubrimiento como no compatible y se rechaza al seleccionar.
_COMPATIBLES: tuple[tuple[str, frozenset[str]], ...] = (
    (
        "archivo_csv",
        frozenset(
            {
                "csv",
                "text/csv",
                "application/csv",
                "text/comma-separated-values",
            }
        ),
    ),
    (
        "archivo_excel",
        frozenset(
            {
                "xlsx",
                "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            }
        ),
    ),
)
ACCION_BUSCAR = "package_search"
ACCION_MOSTRAR = "package_show"


@dataclass(frozen=True)
class RecursoDescubierto:
    """Un recurso de un dataset encontrado: inmutable, compatible o no.

    ``tipo_archivo`` es ``archivo_csv`` o ``archivo_excel`` si el formato es
    ingerible (CSV/XLSX) y ``None`` si no: los no compatibles se conservan para
    mostrarlos, pero solo los compatibles pueden seleccionarse para ingesta.
    """

    dataset_id: str
    id: str
    nombre: str
    titulo: str
    formato: str
    url: str
    tipo_archivo: str | None

    @property
    def compatible(self) -> bool:
        return self.tipo_archivo is not None


@dataclass(frozen=True)
class DatasetDescubierto:
    """Un dataset encontrado por la búsqueda, con sus recursos y el total del portal."""

    id: str
    nombre: str
    titulo: str
    total: int  # result.count de la búsqueda: cuántos datasets hay en el portal
    recursos: tuple[RecursoDescubierto, ...]


def datasets_de(documento: Any) -> tuple[DatasetDescubierto, ...]:
    """Valida el sobre de `package_search` completo y devuelve los datasets.

    ``success`` true, ``result.count`` entero (el total del portal) y
    ``result.results`` lista; cualquier otra forma es ``ErrorRespuesta`` con la
    causa útil, sin el cuerpo entero.
    """
    resultado = sobre_de(documento, ACCION_BUSCAR)
    total = resultado.get("count")
    if isinstance(total, bool) or not isinstance(total, int):
        raise ErrorRespuesta(f"{ACCION_BUSCAR} no trae 'result.count' entero: {total!r}")
    encontrados = resultado.get("results")
    if not isinstance(encontrados, list):
        raise ErrorRespuesta(f"{ACCION_BUSCAR} no trae 'result.results' como lista")
    return tuple(_dataset_de(item, posicion, total) for posicion, item in enumerate(encontrados))


def sobre_de(documento: Any, accion: str) -> Mapping[str, Any]:
    """El `result` del sobre CKAN: ``success`` true y objeto; si no, error claro."""
    if not isinstance(documento, Mapping):
        raise ErrorRespuesta(f"la respuesta de {accion} no es un objeto JSON")
    if documento.get("success") is not True:
        raise ErrorRespuesta(
            f"la API de {accion} devolvió success=false: {_detalle_ckan(documento)}"
        )
    resultado = documento.get("result")
    if not isinstance(resultado, Mapping):
        raise ErrorRespuesta(f"la respuesta de {accion} no trae 'result' como objeto")
    return resultado


def _detalle_ckan(documento: Mapping[str, Any]) -> str:
    """El mensaje de error del sobre CKAN, si lo trae; nunca el cuerpo completo."""
    error = documento.get("error")
    if isinstance(error, Mapping):
        mensaje = error.get("message")
        if isinstance(mensaje, str) and mensaje.strip():
            return mensaje
    return "sin detalle en la respuesta"


def _dataset_de(item: Any, posicion: int, total: int) -> DatasetDescubierto:
    if not isinstance(item, Mapping):
        raise ErrorRespuesta(f"el dataset {posicion} de {ACCION_BUSCAR} no es un objeto JSON")
    recursos = item.get("resources", [])
    if not isinstance(recursos, list):
        raise ErrorRespuesta(f"los recursos del dataset {posicion} no son una lista")
    identificador = _texto_de(item, "id", f"dataset {posicion} de {ACCION_BUSCAR}")
    return DatasetDescubierto(
        id=identificador,
        nombre=_texto_de(item, "name", f"dataset {identificador!r}"),
        titulo=_texto_de(item, "title", f"dataset {identificador!r}", vacio_si_falta=True),
        total=total,
        recursos=tuple(
            _recurso_descubierto_de(recurso, identificador, indice)
            for indice, recurso in enumerate(recursos)
        ),
    )


def _recurso_descubierto_de(item: Any, dataset_id: str, posicion: int) -> RecursoDescubierto:
    if not isinstance(item, Mapping):
        raise ErrorRespuesta(
            f"el recurso {posicion} del dataset {dataset_id!r} no es un objeto JSON"
        )
    identificador = _texto_de(item, "id", f"recurso {posicion} del dataset {dataset_id!r}")
    formato = _texto_de(item, "format", f"recurso {identificador!r}", vacio_si_falta=True)
    mime = _texto_de(item, "mimetype", f"recurso {identificador!r}", vacio_si_falta=True)
    return RecursoDescubierto(
        dataset_id=dataset_id,
        id=identificador,
        nombre=_texto_de(item, "name", f"recurso {identificador!r}", vacio_si_falta=True),
        titulo=_texto_de(item, "title", f"recurso {identificador!r}", vacio_si_falta=True),
        formato=formato or mime,
        url=_texto_de(item, "url", f"recurso {identificador!r}", vacio_si_falta=True),
        tipo_archivo=tipo_archivo_de(formato, mime),
    )


def _texto_de(item: Mapping[str, Any], clave: str, de: str, *, vacio_si_falta: bool = False) -> str:
    """Un campo texto del sobre; si falta y el campo es prescindible, vacío."""
    valor = item.get(clave)
    if valor is None and vacio_si_falta:
        return ""
    if not isinstance(valor, str) or (not valor.strip() and not vacio_si_falta):
        raise ErrorRespuesta(f"el campo {clave!r} de {de} no es texto: {valor!r}")
    return valor


def tipo_archivo_de(formato: str, mime: str) -> str | None:
    """`archivo_csv`/`archivo_excel` si el formato o el MIME es CSV/XLSX; si no, None."""
    declarados = {texto.strip().lower() for texto in (formato, mime) if texto}
    for tipo, conocidos in _COMPATIBLES:
        if declarados & conocidos:
            return tipo
    return None
