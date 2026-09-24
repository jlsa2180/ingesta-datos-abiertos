"""Conectores que leen cada tipo de origen (json_api, ckan, socrata, archivo, tabla_html).

Nunca persisten: escribir datos es responsabilidad de almacenamiento.
"""

from .json_api import (
    ConfiguracionJsonApi,
    ErrorConfiguracion,
    ErrorDato,
    ErrorHttp,
    ErrorLectura,
    ErrorPaginacion,
    ErrorRed,
    ErrorRespuesta,
    FuenteJsonApi,
    OrigenJsonApi,
    Paginacion,
    ReceptorCampos,
    validar_configuracion,
)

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
