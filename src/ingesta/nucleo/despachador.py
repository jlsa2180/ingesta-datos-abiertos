# Despacho no bloqueante de una ingesta (B23, criterio 5): la web entrega un origen y
# vuelve enseguida; la extracción corre en un hilo aparte. Como máximo una ejecución en
# curso por origen; una cola local en proceso, nunca distribuida, y sin cambiar B22
# (el scheduler periódico sigue viviendo en Programador). Sin SQL ni HTTP directo: cada
# tarea abre su propia conexión al plano de control, porque sqlite3 exige que cada
# conexión se use desde el hilo que la creó.

import logging
import threading
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from typing import Protocol

from ingesta.almacenamiento import OrigenRegistro, Repositorio
from ingesta.catalogo import Notificador, PuertoAvisos

from .ejecutor import Fuente, disparar_avisos, ejecutar_ingesta

REGISTRO = logging.getLogger(__name__)


class PuertoDespacho(Protocol):
    """Lo que `web` (a través de `catalogo`/la composición) usa para lanzar una ingesta.

    Recibe solo el id del origen, nunca un ``OrigenRegistro``: así ninguna capa por
    encima de `nucleo` necesita conocer ese tipo de `almacenamiento` (regla de
    dependencias de `web`). El despachador resuelve el origen vigente con su propia
    conexión al plano de control, en el hilo que lo ejecuta.
    """

    def despachar(self, origen_id: str, *, tipo: str = "manual") -> bool: ...

    def cerrar(self) -> None: ...


class Despachador:
    """Ejecuta ``ejecutar_ingesta`` en un hilo del pool, sin bloquear al llamador.

    ``repositorio_fabrica`` abre una conexión nueva por tarea (nunca la del hilo que
    atiende peticiones HTTP): así ninguna llamada de la web toca SQL ni espera a que la
    extracción real termine. ``despachar`` rechaza una segunda ejecución mientras el
    origen ya tiene una en curso (devuelve ``False`` sin encolar nada): el límite es "como
    máximo una simultánea por origen", no una cola que las acumule. Un fallo de la
    extracción lo captura y audita ``ejecutar_ingesta`` (cierra la ``Ejecucion`` en
    ``error``); esta clase solo añade una red de seguridad para que un error inesperado
    fuera de ese contrato no deje el origen marcado como "en curso" para siempre.
    """

    def __init__(
        self,
        repositorio_fabrica: Callable[[], Repositorio],
        factoria_fuentes: Callable[[OrigenRegistro, Repositorio], Fuente],
        *,
        avisos: PuertoAvisos | None = None,
        notificador: Notificador | None = None,
        max_trabajadores: int = 4,
    ) -> None:
        """``factoria_fuentes`` recibe también la conexión de la tarea (no la del proceso):
        un conector que hable con `catalogo` (p. ej. para declarar campos) debe hacerlo
        contra la misma conexión que usa esa ejecución, nunca contra la de otro hilo.

        ``avisos``/``notificador`` (B58) disparan las transiciones de avisos tras cada
        ingesta despachada; sin ellos no hay disparo (composiciones mínimas y pruebas).
        """
        self._repositorio_fabrica = repositorio_fabrica
        self._factoria_fuentes = factoria_fuentes
        self._avisos = avisos
        self._notificador = notificador
        self._executor = ThreadPoolExecutor(max_workers=max_trabajadores)
        self._lock = threading.Lock()
        self._en_curso: set[str] = set()

    def despachar(self, origen_id: str, *, tipo: str = "manual") -> bool:
        """Encola la ingesta del origen; ``False`` si ya hay una suya en curso."""
        with self._lock:
            if origen_id in self._en_curso:
                return False
            self._en_curso.add(origen_id)
        self._executor.submit(self._ejecutar, origen_id, tipo)
        return True

    def en_curso(self, origen_id: str) -> bool:
        with self._lock:
            return origen_id in self._en_curso

    def _ejecutar(self, origen_id: str, tipo: str) -> None:
        try:
            repositorio = self._repositorio_fabrica()
        except Exception:
            REGISTRO.exception("No se pudo abrir el plano de control para %s", origen_id)
            with self._lock:
                self._en_curso.discard(origen_id)
            return
        try:
            origen = repositorio.origen(origen_id)
            fuente = self._factoria_fuentes(origen, repositorio)
            resumen = ejecutar_ingesta(repositorio, origen, fuente, tipo=tipo)
        except Exception:
            REGISTRO.exception("Fallo inesperado despachando el origen %s", origen_id)
        else:
            # B58: el disparo de avisos va DESPUÉS de que la ejecución esté cerrada y
            # fuera del camino que decide y persiste el resultado: por contrato
            # `disparar_avisos` jamás lanza ni reabre la ejecución.
            disparar_avisos(resumen, self._avisos, self._notificador)
        finally:
            repositorio.close()
            with self._lock:
                self._en_curso.discard(origen_id)

    def cerrar(self) -> None:
        """Cierre ordenado (criterio 5/9 de B23): espera lo que esté en curso y libera el pool."""
        self._executor.shutdown(wait=True)
