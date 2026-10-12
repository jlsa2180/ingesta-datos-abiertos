# Cortesía HTTP por dominio compartida (B50): espacia las peticiones de TODOS los
# conectores (json_api, archivo, ckan y tabla_html) según el rate limit vigente —
# el declarado en el origen o el global `rate_limit_default_por_dominio` que llega
# inyectado desde `Configuracion`—. El estado se comparte inyectando la MISMA
# instancia desde la composición: orígenes concurrentes del mismo dominio respetan
# el turno bajo un cerrojo. Módulo privado: la API pública vive en el paquete
# `fuentes`; no toca HTTP ni persistencia.

import threading
import time
from collections.abc import Callable
from urllib.parse import urlsplit

from ._config import _rate_limit_validado


def dominio_de(url: str) -> str:
    """El dominio que cuenta para la cortesía: host en minúsculas, sin credenciales ni puerto.

    La cortesía se debe al dominio, no al endpoint: `HTTPS://User@DATOS.ejemplo.es:443/`
    y `https://datos.ejemplo.es/` molestan al mismo servidor y comparten turno.
    ``hostname`` ya hace esa normalización (minúsculas, sin userinfo, sin puerto,
    IPv6 sin corchetes); sin autoridad (`file:///tmp/x.csv`) la clave vacía las
    agrupa entre sí, como antes hacía el ``netloc`` vacío.
    """
    return urlsplit(url).hostname or ""


class CortesiaPorDominio:
    """Espacia por dominio las peticiones según su rate limit (peticiones/segundo).

    Cada dominio lleva la marca del último turno concedido; quien llega antes de
    que venza el intervalo espera la diferencia con el reloj y la espera
    inyectados (``time.monotonic``/``time.sleep`` por defecto). El turno se
    RESERVA bajo cerrojo antes de dormir: dos orígenes concurrentes del mismo
    dominio obtienen turnos consecutivos separados un intervalo, aunque esperen
    en hilos distintos. Un origen con ``cortesia.rate_limit`` propio manda sobre
    el global; sin ninguno no hay espera artificial.
    """

    def __init__(
        self,
        *,
        rate_limit_por_defecto: float | None = None,
        reloj: Callable[[], float] | None = None,
        espera: Callable[[float], None] | None = None,
    ) -> None:
        # el global heredado se valida al construir (NFR6: la composición lo lee
        # de `Configuracion`; aquí no hay valor en duro que lo sustituya)
        self._por_defecto = _rate_limit_validado(
            "rate_limit_default_por_dominio", rate_limit_por_defecto
        )
        self._reloj = reloj or time.monotonic
        self._espera = espera or time.sleep
        self._cerrojo = threading.Lock()
        self._turno_por_dominio: dict[str, float] = {}

    def esperar_turno(self, url: str, rate_limit: float | None) -> None:
        """Concede a ``url`` su turno según el rate limit declarado o el heredado.

        Con ``rate_limit`` declarado manda él; si no, el global con el que se
        construyó la cortesía; sin ninguno, no hay espera artificial. La marca
        del dominio pasa al momento concedido (no al real de la petición): así
        la siguiente petición del mismo dominio —en este hilo o en otro— espera
        detrás de un turno ya reservado.
        """
        vigente = rate_limit if rate_limit is not None else self._por_defecto
        if vigente is None:
            return
        dominio = dominio_de(url)
        intervalo = 1.0 / vigente
        with self._cerrojo:
            ahora = self._reloj()
            ultimo = self._turno_por_dominio.get(dominio)
            turno = ahora if ultimo is None else max(ahora, ultimo + intervalo)
            self._turno_por_dominio[dominio] = turno
        falta = turno - ahora
        if falta > 0:
            self._espera(falta)
