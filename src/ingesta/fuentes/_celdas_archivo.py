# Helpers de celdas, de hoja y del temporal del conector archivo: lo que CSV y
# XLSX comparten a la hora de convertir una celda en un valor JSON, de resolver
# la hoja que pide la configuración y de dejar el fichero descargado donde el
# parser lo lee. Módulo privado de archivo: la política (cuándo se llama a cada
# uno) vive en FuenteArchivo.

import math
import os
import tempfile
from typing import Any

from ._config import ErrorDato, ErrorRespuesta
from ._config_archivo import ConfiguracionArchivo


def valor_csv(celda: str, numero: int, posicion: int) -> object:
    """La celda vacía de un CSV es un nulo: así coincide con la celda vacía de XLSX."""
    return None if celda == "" else celda


def valor_xlsx(celda: Any, numero: int, posicion: int) -> object:
    """Conserva tipos y nulos JSON tal cual y rechaza lo que JSON no permite.

    El número 1 y el texto "1" siguen siendo distintos: nada se coerciona (así
    son equivalentes un CSV y un XLSX con el mismo contenido textual). NaN e
    Infinity no son JSON (RFC 8259) y las fechas de Excel no serializan: se
    rechazan con error explícito (``data_only=True`` ya entrega el valor
    calculado de las fórmulas, no la fórmula).
    """
    if celda is None or isinstance(celda, (str, bool, int)):
        return celda
    if isinstance(celda, float):
        if not math.isfinite(celda):
            raise ErrorDato(
                f"la celda {posicion} de la fila {numero} es {celda}: JSON no "
                "permite NaN ni Infinity"
            )
        return celda
    raise ErrorDato(
        f"la celda {posicion} de la fila {numero} es de tipo "
        f"{type(celda).__name__}: no es serializable a JSON"
    )


def temporal(formato: str) -> str:
    """Un fichero temporal vacío para la descarga; ``_recorrer`` lo borra siempre."""
    descriptor, ruta = tempfile.mkstemp(suffix=f".{formato}")
    os.close(descriptor)
    return ruta


def sin_relleno(fila: tuple[Any, ...]) -> tuple[Any, ...]:
    """Recorta los ``None`` finales que read_only añade hasta el ancho de la hoja."""
    final = len(fila)
    while final and fila[final - 1] is None:
        final -= 1
    return fila[:final]


def hoja_de(libro: Any, config: ConfiguracionArchivo) -> Any:
    """La hoja del libro que pide la configuración: la primera si no se declaró,
    por nombre o por índice; lo que no cuadra es ``ErrorRespuesta``."""
    if config.hoja is None:
        return libro.worksheets[0]
    if isinstance(config.hoja, str):
        if config.hoja not in libro.sheetnames:
            raise ErrorRespuesta(f"la hoja {config.hoja!r} no existe (hojas: {libro.sheetnames})")
        return libro[config.hoja]
    if config.hoja >= len(libro.worksheets):
        raise ErrorRespuesta(
            f"el índice de hoja {config.hoja} está fuera de rango ({len(libro.worksheets)} hojas)"
        )
    return libro.worksheets[config.hoja]
