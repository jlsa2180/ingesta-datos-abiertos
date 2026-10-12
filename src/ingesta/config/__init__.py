"""Configuración parametrizable (NFR6), i18n (NFR2) y credenciales cifradas (NFR5, B25).

Límites, umbrales y textos de UI viven aquí, nunca en el código. Este paquete no toca
SQL ni HTTP: quien lo use inyecta su lector de claves (``Repositorio.configuracion``)
y aporta la clave de cifrado explícitamente (``secretos.leer_clave_cifrados``).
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
    CLAVE_RATE_LIMIT_POR_DOMINIO,
    CLAVE_TAMANO_MAXIMO_FUENTE,
    ErrorConfiguracion,
    LimitesFrecuencia,
    entero_positivo,
    frecuencia_canonica,
    leer_limites_frecuencia,
    leer_misfire_gracia,
    leer_rate_limit_por_dominio,
    leer_tamano_maximo_fuente,
    numero_positivo,
    validar_intervalo_frecuencia,
)
from .secretos import (
    VARIABLE_CLAVE_CIFRADO,
    VERSION_FORMATO,
    ErrorClaveCifrados,
    ErrorCredencial,
    ErrorSecretos,
    cifrar_credenciales,
    descifrar_credenciales,
    generar_clave,
    leer_clave_cifrados,
    validar_clave,
)

__all__ = [
    "CLAVE_FRECUENCIA_MAXIMA",
    "CLAVE_FRECUENCIA_MINIMA",
    "CLAVE_MISFIRE_GRACIA",
    "CLAVE_RATE_LIMIT_POR_DOMINIO",
    "CLAVE_TAMANO_MAXIMO_FUENTE",
    "ErrorClaveCifrados",
    "ErrorConfiguracion",
    "ErrorCredencial",
    "ErrorSecretos",
    "ErrorTextoNoTraducido",
    "IDIOMA_POR_DEFECTO",
    "IDIOMAS_DISPONIBLES",
    "LimitesFrecuencia",
    "VARIABLE_CLAVE_CIFRADO",
    "VERSION_FORMATO",
    "catalogo",
    "cifrar_credenciales",
    "descifrar_credenciales",
    "entero_positivo",
    "frecuencia_canonica",
    "generar_clave",
    "leer_clave_cifrados",
    "leer_limites_frecuencia",
    "leer_misfire_gracia",
    "leer_rate_limit_por_dominio",
    "leer_tamano_maximo_fuente",
    "numero_positivo",
    "resolver_idioma",
    "texto",
    "validar_clave",
    "validar_intervalo_frecuencia",
]
