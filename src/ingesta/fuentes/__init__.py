"""Conectores que leen cada tipo de origen (json_api, ckan, socrata, archivo, tabla_html).

Nunca persisten: escribir datos es responsabilidad de almacenamiento. El catálogo se
toca solo por su puerto público `PuertoRutasExtraccion` (ingesta.catalogo), que el
ensamblado inyecta a los conectores.
"""

from ._config import (
    ConfiguracionJsonApi,
    ErrorConfiguracion,
    ErrorDato,
    ErrorHttp,
    ErrorLectura,
    ErrorPaginacion,
    ErrorRed,
    ErrorRespuesta,
    OrigenJsonApi,
    Paginacion,
    validar_configuracion,
)
from .archivo import (
    ConfiguracionArchivo,
    ErrorTamano,
    FuenteArchivo,
    OrigenArchivo,
)
from .json_api import MOTIVACION_AUTOMATICA, FuenteJsonApi

__all__ = [
    "ConfiguracionArchivo",
    "ConfiguracionJsonApi",
    "ErrorConfiguracion",
    "ErrorDato",
    "ErrorHttp",
    "ErrorLectura",
    "ErrorPaginacion",
    "ErrorRed",
    "ErrorRespuesta",
    "ErrorTamano",
    "FuenteArchivo",
    "FuenteJsonApi",
    "MOTIVACION_AUTOMATICA",
    "OrigenArchivo",
    "OrigenJsonApi",
    "Paginacion",
    "validar_configuracion",
]
