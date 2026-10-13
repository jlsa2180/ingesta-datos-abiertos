# Política común de reintentos acotados (B51): clasifica qué fallos admiten reintento
# (solo timeout, fallo de conexión y HTTP 429/5xx), resuelve los intentos ADICIONALES
# —el `cortesia.reintentos` del origen manda sobre el global `reintentos_default`, y
# cero es válido— y calcula las esperas: backoff exponencial acotado por tope y por
# presupuesto total, sustituido por un `Retry-After` válido en 429/503 (sin duplicar
# esperas). Cada intento, incluido el primero, reserva turno en la `CortesiaPorDominio`
# compartida de B50. Módulo privado: la API pública vive en el paquete `fuentes`; la
# petición es la acción que le inyectan (aquí no hay HTTP ni persistencia). B56 integra
# esta política en los cuatro conectores, la composición la construye con los valores
# leídos de `Configuracion` (NFR6: nada en duro).

import re
import time
from collections.abc import Callable, Mapping
from math import isfinite
from typing import TypeVar

from ._config import ErrorConfiguracion, ErrorHttp, ErrorRed
from ._cortesia import CortesiaPorDominio

_CLAVE_DEFECTO = "reintentos_default"

# El Retry-After negociado por segundos (RFC 7231 delay-seconds) es texto decimal ASCII
# sin signo ni decimales: un "1.5", una fecha HTTP o "pronto" no son válidos.
_SEGUNDOS = re.compile(r"[0-9]+")

_TURNOS = TypeVar("_TURNOS")


def es_transitorio(error: BaseException) -> bool:
    """True solo si el fallo admite reintento: timeout o conexión (``ErrorRed``) y 429/5xx.

    Los demás 4xx, robots denegado, configuración inválida, estructura inválida y los
    límites de tamaño fallan en el primer intento: reintentarlos reproduce el mismo
    resultado (criterio 1 de B51). Un ``ErrorHttp`` sin ``estado`` no es transitorio:
    sin el estado no se sabe si el servidor pide calma.
    """
    if isinstance(error, ErrorRed):
        return True
    if isinstance(error, ErrorHttp):
        estado = error.estado
        return estado is not None and (estado == 429 or 500 <= estado <= 599)
    return False


def retry_after_segundos(error: BaseException) -> float | None:
    """Los segundos de un ``Retry-After`` válido en 429/503; ``None`` si no hay que respetarlo.

    Válido: delay-seconds canónico (dígitos decimales, p. ej. ``"90"``). No se negocia
    si falta, viaja en otro estado (solo 429 y 503 lo declaran) o llega en otra forma
    (fecha HTTP, decimales): entonces el reintento cae al backoff.
    """
    if not isinstance(error, ErrorHttp) or error.estado not in (429, 503):
        return None
    texto = error.retry_after
    if texto is None or not _SEGUNDOS.fullmatch(texto):
        return None
    return float(texto)


def _reintentos_validado(clave: str, valor: object) -> int | None:
    """Los reintentos adicionales declarados; ``None`` si no se declaran (heredan el global).

    Cero es válido (no se reintenta); un recuento es un entero: se rechazan booleanos,
    decimales, texto y negativos con un error que nombra la clave, ANTES del primer
    HTTP. ``bool`` se comprueba antes que ``int`` porque en Python ``True`` es un entero.
    """
    if valor is None:
        return None
    if isinstance(valor, bool):
        raise ErrorConfiguracion(f"{clave}: un booleano no es un recuento de reintentos: {valor!r}")
    if not isinstance(valor, int):
        raise ErrorConfiguracion(
            f"{clave}: debe ser un entero ≥ 0 (intentos adicionales), no {valor!r}"
        )
    if valor < 0:
        raise ErrorConfiguracion(f"{clave}: no puede ser negativo, no {valor}")
    return valor


def reintentos_de(cortesia: Mapping[str, object] | None, defecto: int) -> int:
    """Los reintentos adicionales vigentes: el declarado en el origen manda sobre el global.

    ``cortesia`` es la sección del origen; sin ``reintentos`` propio hereda ``defecto``
    (el global ``reintentos_default``). Valida el valor del origen ANTES del primer HTTP.
    """
    propio = _reintentos_validado("cortesia.reintentos", (cortesia or {}).get("reintentos"))
    return defecto if propio is None else propio


def _segundos_validado(clave: str, valor: object) -> float:
    """Un lapso de configuración: número > 0 y finito; otra cosa es un error con su clave.

    La composición lo lee con los límites de `config`, pero la política es pública en la
    fachada de `fuentes` y no depende de que quien la construya pase por ahí: con una
    base ≤ 0 el backoff no crece (0·2 = 0, un negativo se aleja) y la serie acotada por
    tope no terminaría de calcularse. ``bool`` se rechaza antes que ``int`` porque en
    Python ``True`` es un entero.
    """
    if isinstance(valor, bool) or not isinstance(valor, (int, float)):
        raise ErrorConfiguracion(f"{clave}: debe ser un número de segundos, no {valor!r}")
    if not isfinite(valor) or valor <= 0:
        raise ErrorConfiguracion(f"{clave}: debe ser > 0 y finito, no {valor!r}")
    return float(valor)


class PoliticaReintentos:
    """Ejecuta una petición reintentando solo sus fallos transitorios, con esperas acotadas.

    En cada intento —el primero y cada repetición— reserva turno en la cortesía
    compartida (B50) y llama a la acción; un fallo transitorio espera y vuelve a
    intentarlo hasta agotar los reintentos adicionales, y el último error se eleva tal
    cual. La espera es el ``Retry-After`` válido de un 429/503 (SUSTITUYE al backoff,
    no se suman) o el backoff exponencial desde ``base_segundos`` (la base, el doble,
    el cuádruple…); en ambos casos acotada por ``tope_segundos`` y por lo que reste de
    ``presupuesto_segundos``, que limita la SUMA de esperas de reintento de la petición
    —no las de cortesía, que gobierna el rate limit—. Con el presupuesto agotado la
    espera es cero: cuántos intentos hay lo decide solo la configuración de reintentos.
    El reloj vive en la cortesía; aquí solo la espera es inyectable, y la composición
    pasa el MISMO par (reloj y espera) a ambas para que el tiempo acumulado sea uno.
    """

    def __init__(
        self,
        *,
        cortesia: CortesiaPorDominio,
        base_segundos: float,
        tope_segundos: float,
        presupuesto_segundos: float,
        reintentos_defecto: int,
        espera: Callable[[float], None] | None = None,
    ) -> None:
        self._cortesia = cortesia
        self._presupuesto = presupuesto_segundos
        # el global heredado se valida al construir, como el rate limit en la cortesía:
        # la composición lo leyó de `Configuracion`; aquí no hay valor en duro que lo
        # sustituya
        defecto = _reintentos_validado(_CLAVE_DEFECTO, reintentos_defecto)
        if defecto is None:
            raise ErrorConfiguracion(f"{_CLAVE_DEFECTO}: falta en Configuracion (NFR6)")
        self._reintentos_defecto = defecto
        # base y tope positivos y finitos ANTES de la serie: con base ≤ 0 el bucle de
        # abajo no terminaría y un tope no finito no acota nada (NFR6)
        self._base = _segundos_validado("reintento_base_segundos", base_segundos)
        self._tope = _segundos_validado("reintento_tope_segundos", tope_segundos)
        self._espera = espera or time.sleep
        # Backoff por duplicación (criterio 4 de B56): la serie base·2^e crece hasta
        # alcanzar el tope y a partir de ahí toda espera equivale al tope (o a lo que
        # reste de presupuesto). Acotar el exponente a esa serie evita exponenciar sin
        # cota: un recuento de reintentos cualquiera, incluso > 1023, no desborda.
        esperas = [float(self._base)]
        while esperas[-1] < self._tope:
            esperas.append(esperas[-1] * 2)  # float: satura a inf, nunca OverflowError
        self._esperas_backoff = tuple(esperas)

    def ejecutar(
        self,
        accion: Callable[[], _TURNOS],
        *,
        url: str,
        rate_limit: float | None = None,
        cortesia: Mapping[str, object] | None = None,
    ) -> _TURNOS:
        """Reserva turno y llama a ``accion``; reintenta solo los fallos transitorios.

        ``url`` y ``rate_limit`` son los del intento (el turno es por dominio);
        ``cortesia`` es la sección del origen, de la que salen los reintentos vigentes
        —resueltos y validados ANTES del primer turno, de modo que un
        ``cortesia.reintentos`` inválido falla sin hacer ninguna petición—.
        """
        intentos = reintentos_de(cortesia, self._reintentos_defecto)
        intento = 0
        consumido = 0.0
        while True:
            self._cortesia.esperar_turno(url, rate_limit)
            try:
                return accion()
            except Exception as error:
                if not es_transitorio(error) or intento >= intentos:
                    raise
                espera = self._espera_de(error, intento, consumido)
                if espera > 0:
                    self._espera(espera)
                    consumido += espera
                intento += 1

    def _espera_de(self, error: BaseException, intento: int, consumido: float) -> float:
        """La espera acotada del reintento: ``Retry-After`` válido o backoff exponencial.

        El backoff se indexa en la serie precalculada con el exponente ACOTADO a su
        longitud (criterio 4 de B56): a partir del exponente que alcanza el tope, toda
        la serie da esperas ≥ tope y ``min`` recorta igual, sin exponenciar nunca sin
        cota.
        """
        restante = self._presupuesto - consumido
        negociada = retry_after_segundos(error)
        if negociada is not None:
            calculada = negociada
        else:
            tope_exponente = len(self._esperas_backoff) - 1
            calculada = self._esperas_backoff[min(intento, tope_exponente)]
        return max(0.0, min(calculada, self._tope, restante))
