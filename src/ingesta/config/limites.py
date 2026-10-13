# Límites y umbrales de producto (NFR6): se leen de la entidad Configuracion, nunca en
# duro. Este módulo no toca SQL ni HTTP: recibe un lector de claves (el puerto que
# aporta `Repositorio.configuracion`, inyectable en pruebas).

import math
import re
from collections.abc import Callable
from dataclasses import dataclass

CLAVE_FRECUENCIA_MINIMA = "frecuencia_minima"
CLAVE_FRECUENCIA_MAXIMA = "frecuencia_maxima"
CLAVE_TAMANO_MAXIMO_FUENTE = "tamano_maximo_fuente"
CLAVE_MISFIRE_GRACIA = "misfire_gracia_segundos"
CLAVE_UMBRAL_RETRASO = "umbral_retraso_segundos"
CLAVE_RATE_LIMIT_POR_DOMINIO = "rate_limit_default_por_dominio"
CLAVE_REINTENTOS_DEFECTO = "reintentos_default"
CLAVE_REINTENTO_BASE = "reintento_base_segundos"
CLAVE_REINTENTO_TOPE = "reintento_tope_segundos"
CLAVE_REINTENTO_PRESUPUESTO = "reintento_presupuesto_segundos"

# El intervalo canónico es texto decimal ASCII: sin signo, sin decimales, sin espacios
# (un "3600.0" o un " 60 " no son canónicos).
_DECIMAL = re.compile(r"[0-9]+")

# Un número positivo canónico admite parte decimal: "1" o "0.5"; sin signo, sin
# espacios y sin exponente (un "1e-3" o un " 1 " no son canónicos).
_DECIMAL_REAL = re.compile(r"[0-9]+(?:\.[0-9]+)?")


class ErrorConfiguracion(ValueError):
    """Un límite o umbral de Configuracion falta o no vale; el mensaje nombra la clave."""


def _entero_canonico(clave: str, valor: object) -> int:
    """El entero canónico (propio o texto decimal) de ``valor``; sin acotar el signo.

    Rechaza ausentes, booleanos, decimales y texto no decimal con un error que nombra
    la clave. ``bool`` se comprueba antes que ``int`` porque en Python ``True`` es un
    entero.
    """
    if valor is None:
        raise ErrorConfiguracion(f"{clave}: falta en Configuracion (NFR6: nada en duro)")
    if isinstance(valor, bool):
        raise ErrorConfiguracion(f"{clave}: un booleano no es un entero: {valor!r}")
    if isinstance(valor, float):
        raise ErrorConfiguracion(f"{clave}: no se admiten decimales, solo enteros: {valor!r}")
    if isinstance(valor, int):
        return valor
    if isinstance(valor, str) and _DECIMAL.fullmatch(valor):
        return int(valor)
    raise ErrorConfiguracion(f"{clave}: se esperaba un entero (texto decimal), no {valor!r}")


def entero_positivo(clave: str, valor: object) -> int:
    """Convierte un valor canónico (entero positivo, texto decimal) a entero de dominio.

    Rechaza ausentes, booleanos, decimales, cero, negativos y texto no decimal con un
    error que nombra la clave (criterio 1 de B22).
    """
    entero = _entero_canonico(clave, valor)
    if entero <= 0:
        raise ErrorConfiguracion(f"{clave}: debe ser un entero positivo, no {entero}")
    return entero


def entero_no_negativo(clave: str, valor: object) -> int:
    """Convierte un valor canónico a entero de dominio admitiendo el cero.

    Para recuentos donde cero expresa «ninguno» (p. ej. ``reintentos_default``, B51:
    cero reintentos adicionales). Mismos rechazos que ``entero_positivo`` salvo el
    cero, que es válido; los negativos siguen fuera.
    """
    entero = _entero_canonico(clave, valor)
    if entero < 0:
        raise ErrorConfiguracion(f"{clave}: no puede ser negativo, no {entero}")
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


def leer_umbral_retraso(leer_clave: Callable[[str], object]) -> int:
    """Segundos de gracia ADICIONALES a la cadencia antes de ver un origen retrasado (B53, D1).

    Es un umbral de salud, no de disparo: ``misfire_gracia_segundos`` gobierna el margen
    con que APScheduler aún ejecuta un trabajo atrasado; este decide, con reloj aparte y
    sobre la evidencia persistida, que la cadencia esperada de un origen activo ya no se
    cumple (``retraso > cadencia + umbral``). Sin valor en duro: una clave ausente o mal
    formada es un error que la nombra (NFR6).
    """
    return entero_positivo(CLAVE_UMBRAL_RETRASO, leer_clave(CLAVE_UMBRAL_RETRASO))


def numero_positivo(clave: str, valor: object) -> float:
    """Convierte un número positivo canónico a flotante de dominio (unidades en la clave).

    Para límites que no son enteros (p. ej. ``rate_limit_default_por_dominio``, en
    peticiones por segundo, admite 0.5). Acepta enteros, flotantes finitos y su texto
    decimal ASCII; rechaza ausentes, booleanos, cero, negativos, NaN/Infinity y texto
    no canónico con un error que nombra la clave. ``bool`` se comprueba antes que
    ``int`` porque en Python ``True`` es un entero.
    """
    if valor is None:
        raise ErrorConfiguracion(f"{clave}: falta en Configuracion (NFR6: nada en duro)")
    if isinstance(valor, bool):
        raise ErrorConfiguracion(f"{clave}: un booleano no es un número positivo: {valor!r}")
    if isinstance(valor, int):
        numero = float(valor)
    elif isinstance(valor, float):
        if not math.isfinite(valor):
            raise ErrorConfiguracion(f"{clave}: no se admiten NaN ni infinitos: {valor!r}")
        numero = valor
    elif isinstance(valor, str) and _DECIMAL_REAL.fullmatch(valor):
        numero = float(valor)
    else:
        raise ErrorConfiguracion(f"{clave}: se esperaba un número positivo, no {valor!r}")
    if numero <= 0:
        raise ErrorConfiguracion(f"{clave}: debe ser un número positivo, no {numero}")
    return numero


def leer_rate_limit_por_dominio(leer_clave: Callable[[str], object]) -> float:
    """El rate limit global por dominio (peticiones máximas por segundo, NFR6).

    Es el valor que hereda todo origen sin ``cortesia.rate_limit`` propio y llega
    inyectado a los conectores: aquí no hay valor por defecto; una clave ausente o
    mal formada es un error que la nombra.
    """
    return numero_positivo(CLAVE_RATE_LIMIT_POR_DOMINIO, leer_clave(CLAVE_RATE_LIMIT_POR_DOMINIO))


def leer_reintentos_defecto(leer_clave: Callable[[str], object]) -> int:
    """Los reintentos ADICIONALES que hereda todo origen sin ``cortesia.reintentos`` (B51).

    Cero es válido (no se reintenta); una clave ausente o mal formada es un error que
    la nombra (NFR6).
    """
    return entero_no_negativo(CLAVE_REINTENTOS_DEFECTO, leer_clave(CLAVE_REINTENTOS_DEFECTO))


def leer_reintento_base(leer_clave: Callable[[str], object]) -> float:
    """La base del backoff exponencial entre reintentos, en segundos (B51, NFR6).

    El primer reintento espera la base, el siguiente el doble, y así hasta el tope.
    """
    return numero_positivo(CLAVE_REINTENTO_BASE, leer_clave(CLAVE_REINTENTO_BASE))


def leer_reintento_tope(leer_clave: Callable[[str], object]) -> float:
    """El tope de cualquier espera de reintento (backoff o Retry-After), en segundos (B51)."""
    return numero_positivo(CLAVE_REINTENTO_TOPE, leer_clave(CLAVE_REINTENTO_TOPE))


def leer_reintento_presupuesto(leer_clave: Callable[[str], object]) -> float:
    """El presupuesto total de esperas de reintento de una petición, en segundos (B51).

    Acota la suma del backoff y los ``Retry-After`` de un mismo intento lógico: no
    incluye las esperas de cortesía (esas las gobierna el rate limit de B50).
    """
    return numero_positivo(CLAVE_REINTENTO_PRESUPUESTO, leer_clave(CLAVE_REINTENTO_PRESUPUESTO))
