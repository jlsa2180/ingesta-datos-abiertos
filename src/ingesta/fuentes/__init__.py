"""Conectores que leen cada tipo de origen (json_api, ckan, socrata, archivo, tabla_html).

Nunca persisten: escribir datos es responsabilidad de almacenamiento.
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
    ReceptorCampos,
    validar_configuracion,
)
from .json_api import FuenteJsonApi

__all__ = [
    "ConfiguracionJsonApi",
    "ErrorConfiguracion",
    "ErrorDato",
    "ErrorHttp",
    "ErrorLectura",
    "ErrorPaginacion",
    "ErrorRed",
    "ErrorRespuesta",
    "FuenteJsonApi",
    "OrigenJsonApi",
    "Paginacion",
    "ReceptorCampos",
    "validar_configuracion",
]
