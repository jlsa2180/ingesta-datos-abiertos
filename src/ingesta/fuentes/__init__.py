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
from ._sobre_ckan import DatasetDescubierto, RecursoDescubierto
from .archivo import (
    ConfiguracionArchivo,
    ErrorTamano,
    FuenteArchivo,
    OrigenArchivo,
)
from .ckan import (
    ConfiguracionCkan,
    ErrorRecurso,
    FuenteCkan,
    OrigenCkan,
)
from .json_api import MOTIVACION_AUTOMATICA, FuenteJsonApi

__all__ = [
    "ConfiguracionArchivo",
    "ConfiguracionCkan",
    "ConfiguracionJsonApi",
    "DatasetDescubierto",
    "ErrorConfiguracion",
    "ErrorDato",
    "ErrorHttp",
    "ErrorLectura",
    "ErrorPaginacion",
    "ErrorRed",
    "ErrorRespuesta",
    "ErrorRecurso",
    "ErrorTamano",
    "FuenteArchivo",
    "FuenteCkan",
    "FuenteJsonApi",
    "MOTIVACION_AUTOMATICA",
    "OrigenArchivo",
    "OrigenCkan",
    "OrigenJsonApi",
    "Paginacion",
    "RecursoDescubierto",
    "validar_configuracion",
]
