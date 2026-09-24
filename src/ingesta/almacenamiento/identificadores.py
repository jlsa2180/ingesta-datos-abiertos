# Única puerta de entrada para formar identificadores SQL (tablas, columnas) desde texto libre.

import re
import unicodedata

_PROHIBIDOS = re.compile(r"[^a-z0-9_]+")

# Reservado al histórico del destino sqlite_interna: si un origen normaliza a la forma de
# otro más este sufijo (o a la inversa), la tabla de datos de uno sería la histórica del otro.
SUFIJO_HISTORICO = "__historico"


def normalizar_identificador(nombre: str) -> str:
    """Valida y normaliza texto libre a identificador SQL seguro ``[a-z0-9_]+``.

    Quita acentos, pasa a minúsculas y sustituye todo carácter no alfanumérico por «_».
    Lanza ValueError si el resultado queda vacío. Ninguna interpolación de nombres en
    SQL (tablas ``datos_<origen>``, columnas de la fuente) debe saltarse esta función:
    el resultado se usa siempre entrecomillado.
    """
    if not isinstance(nombre, str):
        raise ValueError(f"Se esperaba texto, no {type(nombre).__name__}: {nombre!r}")
    forma_canonica = unicodedata.normalize("NFKD", nombre)
    sin_diacriticos = "".join(c for c in forma_canonica if not unicodedata.combining(c))
    identificador = _PROHIBIDOS.sub("_", sin_diacriticos.lower()).strip("_")
    if not identificador:
        raise ValueError(f"El texto {nombre!r} no produce un identificador SQL válido")
    if identificador[0].isdigit():
        identificador = f"_{identificador}"
    return identificador


def tabla_datos(origen_nombre: str) -> str:
    """Tabla de filas vigentes de un origen: ``datos_<origen>``."""
    return f"datos_{normalizar_identificador(origen_nombre)}"


def tabla_historico(origen_nombre: str) -> str:
    """Tabla de versiones históricas de un origen: ``datos_<origen>__historico``."""
    return f"{tabla_datos(origen_nombre)}{SUFIJO_HISTORICO}"
