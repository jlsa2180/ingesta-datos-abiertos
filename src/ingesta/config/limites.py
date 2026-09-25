# Límites y umbrales de producto (NFR6): se leen de la entidad Configuracion, nunca en
# duro. Este módulo no toca SQL ni HTTP: recibe un lector de claves (el puerto que
# aporta `Repositorio.configuracion`, inyectable en pruebas).

import re
from collections.abc import Callable
from dataclasses import dataclass

CLAVE_FRECUENCIA_MINIMA = "frecuencia_minima"
CLAVE_FRECUENCIA_MAXIMA = "frecuencia_maxima"
CLAVE_TAMANO_MAXIMO_FUENTE = "tamano_maximo_fuente"
CLAVE_MISFIRE_GRACIA = "misfire_gracia_segundos"

# El intervalo canónico es texto decimal ASCII: sin signo, sin decimales, sin espacios
# (un "3600.0" o un " 60 " no son canónicos).
_DECIMAL = re.compile(r"[0-9]+")


class ErrorConfiguracion(ValueError):
    """Un límite o umbral de Configuracion falta o no vale; el mensaje nombra la clave."""


def entero_positivo(clave: str, valor: object) -> int:
    """Convierte un valor canónico (entero positivo, texto decimal) a entero de dominio.

    Rechaza ausentes, booleanos, decimales, cero, negativos y texto no decimal con un
    error que nombra la clave (criterio 1 de B22). ``bool`` se comprueba antes que
    ``int`` porque en Python ``True`` es un entero.
    """
    if valor is None:
        raise ErrorConfiguracion(f"{clave}: falta en Configuracion (NFR6: nada en duro)")
    if isinstance(valor, bool):
        raise ErrorConfiguracion(f"{clave}: un booleano no es un entero positivo: {valor!r}")
    if isinstance(valor, float):
        raise ErrorConfiguracion(f"{clave}: no se admiten decimales, solo enteros: {valor!r}")
    if isinstance(valor, int):
        entero = valor
    elif isinstance(valor, str) and _DECIMAL.fullmatch(valor):
        entero = int(valor)
    else:
        raise ErrorConfiguracion(
            f"{clave}: se esperaba un entero positivo (texto decimal), no {valor!r}"
        )
    if entero <= 0:
        raise ErrorConfiguracion(f"{clave}: debe ser un entero positivo, no {entero}")
    return entero


def frecuencia_canonica(clave: str, valor: object) -> str:
    """La forma canónica de una frecuencia: segundos enteros como texto decimal.

    Es la forma en que `Origen.frecuencia` y las claves de `Configuracion` guardan y
    comparan intervalos; cualquier entrada válida se reduce a ella.
    """
    return str(entero_positivo(clave, valor))


@dataclass(frozen=True)
class LimitesFrecuencia:
    """Límites vigentes de programación, en segundos; inclusivos por ambos extremos."""

    minima: int
    maxima: int


def leer_limites_frecuencia(leer_clave: Callable[[str], object]) -> LimitesFrecuencia:
    """Lee y valida `frecuencia_minima` y `frecuencia_maxima` del Configuracion dado.

    ``leer_clave`` es el puerto de lectura (``Repositorio.configuracion``); aquí no hay
    valores por defecto: una clave ausente o mal formada es un error que la nombra.
    """
    minima = entero_positivo(CLAVE_FRECUENCIA_MINIMA, leer_clave(CLAVE_FRECUENCIA_MINIMA))
    maxima = entero_positivo(CLAVE_FRECUENCIA_MAXIMA, leer_clave(CLAVE_FRECUENCIA_MAXIMA))
    if minima > maxima:
        raise ErrorConfiguracion(
            f"{CLAVE_FRECUENCIA_MINIMA} ({minima}) no puede ser mayor que "
            f"{CLAVE_FRECUENCIA_MAXIMA} ({maxima})"
        )
    return LimitesFrecuencia(minima=minima, maxima=maxima)


def validar_intervalo_frecuencia(intervalo: int, limites: LimitesFrecuencia) -> None:
    """Comprueba un intervalo (segundos) contra los límites vigentes, inclusivos.

    Ambos extremos valen exactos; un segundo por debajo o por encima no (criterio 8).
    """
    if intervalo < limites.minima or intervalo > limites.maxima:
        raise ErrorConfiguracion(
            f"La frecuencia ({intervalo} s) queda fuera de los límites vigentes: "
            f"{CLAVE_FRECUENCIA_MINIMA}={limites.minima} s, "
            f"{CLAVE_FRECUENCIA_MAXIMA}={limites.maxima} s"
        )


def leer_tamano_maximo_fuente(leer_clave: Callable[[str], object]) -> int:
    """Límite de tamaño (bytes) que se inyecta en los conectores de archivo (P09)."""
    return entero_positivo(CLAVE_TAMANO_MAXIMO_FUENTE, leer_clave(CLAVE_TAMANO_MAXIMO_FUENTE))


def leer_misfire_gracia(leer_clave: Callable[[str], object]) -> int:
    """Margen en segundos que un trabajo programado puede llegar tarde y seguir ejecutándose.

    Lo consume el scheduler (``misfire_grace_time``); no hay valor en duro: si falta la
    clave, el arranque del programador falla nombrándola (NFR6).
    """
    return entero_positivo(CLAVE_MISFIRE_GRACIA, leer_clave(CLAVE_MISFIRE_GRACIA))
