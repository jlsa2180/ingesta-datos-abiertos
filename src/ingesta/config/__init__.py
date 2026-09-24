"""Configuración parametrizable (NFR6) e i18n (NFR2).

Límites, umbrales y textos de UI viven aquí, nunca en el código. Este paquete no toca
SQL: quien lo use inyecta su lector de claves (``Repositorio.configuracion``). La
lectura de textos de UI (i18n, NFR2) llega en su tarjeta.
"""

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
    "LimitesFrecuencia",
    "entero_positivo",
    "frecuencia_canonica",
    "leer_limites_frecuencia",
    "leer_misfire_gracia",
    "leer_tamano_maximo_fuente",
    "validar_intervalo_frecuencia",
]
