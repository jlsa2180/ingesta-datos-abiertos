"""Configuración parametrizable (NFR6) e i18n (NFR2).

Límites, umbrales y textos de UI viven aquí, nunca en el código. Este paquete no toca
SQL: quien lo use inyecta su lector de claves (``Repositorio.configuracion``).
"""

from .i18n import (
    IDIOMA_POR_DEFECTO,
    IDIOMAS_DISPONIBLES,
    ErrorTextoNoTraducido,
    catalogo,
    resolver_idioma,
    texto,
)
from .limites import (
    CLAVE_FRECUENCIA_MAXIMA,
    CLAVE_FRECUENCIA_MINIMA,
    CLAVE_MISFIRE_GRACIA,
    CLAVE_TAMANO_MAXIMO_FUENTE,
    ErrorConfiguracion,
    LimitesFrecuencia,
    entero_positivo,
    frecuencia_canonica,
    leer_limites_frecuencia,
    leer_misfire_gracia,
    leer_tamano_maximo_fuente,
    validar_intervalo_frecuencia,
)

__all__ = [
    "CLAVE_FRECUENCIA_MAXIMA",
    "CLAVE_FRECUENCIA_MINIMA",
    "CLAVE_MISFIRE_GRACIA",
    "CLAVE_TAMANO_MAXIMO_FUENTE",
    "ErrorConfiguracion",
    "ErrorTextoNoTraducido",
    "IDIOMA_POR_DEFECTO",
    "IDIOMAS_DISPONIBLES",
    "LimitesFrecuencia",
    "catalogo",
    "entero_positivo",
    "frecuencia_canonica",
    "leer_limites_frecuencia",
    "leer_misfire_gracia",
    "leer_tamano_maximo_fuente",
    "resolver_idioma",
    "texto",
    "validar_intervalo_frecuencia",
]
