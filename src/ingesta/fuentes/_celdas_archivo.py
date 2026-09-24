# Helpers de celdas y del temporal del conector archivo: lo que CSV y XLSX
# comparten a la hora de convertir una celda en un valor JSON y de dejar el
# fichero descargado donde el parser lo lee. Módulo privado de archivo: la
# política (cuándo se llama a cada uno) vive en FuenteArchivo.

import math
import os
import tempfile
from typing import Any

from ._config import ErrorDato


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
