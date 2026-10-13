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
from ._config_tabla_html import (
    ConfiguracionTablaHtml,
    ErrorEstructura,
    ErrorRobots,
    OrigenTablaHtml,
)
from ._cortesia import CortesiaPorDominio
from ._reintentos import PoliticaReintentos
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
from .tabla_html import FuenteTablaHtml

__all__ = [
    "ConfiguracionArchivo",
    "ConfiguracionCkan",
    "ConfiguracionJsonApi",
    "ConfiguracionTablaHtml",
    "CortesiaPorDominio",
    "DatasetDescubierto",
    "ErrorConfiguracion",
    "ErrorDato",
    "ErrorEstructura",
    "ErrorHttp",
    "ErrorLectura",
    "ErrorPaginacion",
    "ErrorRed",
    "ErrorRespuesta",
    "ErrorRecurso",
    "ErrorRobots",
    "ErrorTamano",
    "FuenteArchivo",
    "FuenteCkan",
    "FuenteJsonApi",
    "FuenteTablaHtml",
    "MOTIVACION_AUTOMATICA",
    "OrigenArchivo",
    "OrigenCkan",
    "OrigenJsonApi",
    "OrigenTablaHtml",
    "Paginacion",
    "PoliticaReintentos",
    "RecursoDescubierto",
    "validar_configuracion",
]
