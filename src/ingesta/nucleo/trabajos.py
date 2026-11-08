# Puerto de trabajos sobre un scheduler APScheduler 3.x real (B22; cierre B36): lo que el
# programador le pide al job store sin conocer APScheduler. El trabajo siempre apunta a
# `ejecutar_ingesta_programada` (función por ruta de importación, en `programador.py`:
# los trabajos ya persistidos siguen resolviéndose igual tras el relevo de B36). `close`
# detiene el scheduler ESPERANDO a su hilo y solo después cierra el propietario la
# conexión del job store: el orden de apagado vive entre este puerto, el almacén y la
# composición.

from contextlib import suppress
from datetime import UTC, datetime
from typing import Protocol

from apscheduler.jobstores.base import JobLookupError
from apscheduler.schedulers.base import STATE_STOPPED, BaseScheduler
from apscheduler.triggers.interval import IntervalTrigger

from .programador import PREFIJO_TRABAJO, ejecutar_ingesta_programada

# -- puerto de trabajos -------------------------------------------------------------------


class PuertoTrabajos(Protocol):
    """Lo que el programador le pide al job store/scheduler, sin conocer APScheduler.

    ``start`` arranca sin aceptar disparos y ``reanudar`` los acepta: la reconciliación
    (criterio 4) ocurre entre ambos. ``close`` detiene el puerto y espera a que su bucle
    termine; repetido es no-op, y solo después de él puede cerrarse el job store
    persistente (orden de apagado de B36). ``añadir`` crea o reemplaza; ``intervalo``
    devuelve los segundos del disparo periódico vigente o ``None`` si el trabajo no
    existe; ``quitar`` es idempotente. ``inicio_programacion`` (B60) devuelve el inicio
    de la programación vigente del trabajo como fecha consciente, o ``None`` si no
    existe o no tiene un trigger de intervalo: es la evidencia estable con la que la
    salud mide el retraso, sin SQL nuevo. La composición aporta ``TrabajosApscheduler``;
    las pruebas un doble con reloj falso que dispara bajo demanda, sin esperas.
    """

    def start(self) -> None: ...
    def reanudar(self) -> None: ...
    def close(self) -> None: ...
    def añadir(self, id_trabajo: str, intervalo_segundos: int) -> None: ...
    def quitar(self, id_trabajo: str) -> None: ...
    def intervalo(self, id_trabajo: str) -> int | None: ...
    def inicio_programacion(self, id_trabajo: str) -> datetime | None: ...
    def ids(self) -> set[str]: ...


class TrabajosApscheduler:
    """Adaptación de un scheduler APScheduler 3.x real al ``PuertoTrabajos``.

    ``scheduler`` llega montado con el job store persistente que componga el proceso
    (``AlmacenTrabajosSQLite``); este adaptador solo traduce altas, bajas y consulta de
    intervalos. Política de ejecución (criterio 6): ``max_instances=1`` por origen (sin
    solapamientos), ``coalesce=True`` (vencimientos acumulados, una ejecución) y
    ``misfire_gracia`` en segundos leído de ``Configuracion`` por la composición — nada
    de umbrales en duro (NFR6).
    """

    def __init__(
        self,
        scheduler: BaseScheduler,
        clave_dependencias: str,
        *,
        misfire_gracia: int,
    ) -> None:
        self._scheduler = scheduler
        self._clave = clave_dependencias
        self._misfire_gracia = misfire_gracia

    def start(self) -> None:
        self._scheduler.start(paused=True)

    def reanudar(self) -> None:
        self._scheduler.resume()

    def close(self) -> None:
        """Detiene el scheduler y ESPERA a que su hilo termine; repetido es no-op.

        Precondición cubierta: si nunca arrancó o ya está parado (``STATE_STOPPED``),
        no hace nada, así el cierre repetido del ciclo de vida ASGI es seguro.

        Respeto del ciclo de APScheduler 3.x (B36): ``BaseScheduler.shutdown`` cierra los
        job stores (aquí solo marca el fin: ``AlmacenTrabajosSQLite.shutdown``) y
        ``BlockingScheduler.shutdown`` despierta el hilo para su última pasada ANTES de
        unirlo; con ``wait=True`` este método no devuelve hasta que el hilo terminó y los
        ejecutores resolvieron lo ya aceptado. Por eso la conexión del job store se
        cierra después (``AlmacenTrabajosSQLite.close``, paso aparte del propietario) y
        nunca compite con una consulta del bucle: sin «Cannot operate on a closed
        database» ni pérdida de trabajos persistidos.
        """
        if self._scheduler.state == STATE_STOPPED:
            return
        self._scheduler.shutdown(wait=True)

    def añadir(self, id_trabajo: str, intervalo_segundos: int) -> None:
        self._scheduler.add_job(
            ejecutar_ingesta_programada,
            "interval",
            seconds=intervalo_segundos,
            kwargs={
                "clave_dependencias": self._clave,
                "origen_id": id_trabajo.removeprefix(PREFIJO_TRABAJO),
            },
            id=id_trabajo,
            replace_existing=True,  # mismo id → reemplazo idempotente, sin duplicados
            max_instances=1,
            coalesce=True,
            misfire_grace_time=self._misfire_gracia,
        )

    def quitar(self, id_trabajo: str) -> None:
        # ya no existe también vale: quitar es idempotente
        with suppress(JobLookupError):
            self._scheduler.remove_job(id_trabajo)

    def intervalo(self, id_trabajo: str) -> int | None:
        job = self._scheduler.get_job(id_trabajo)
        if job is None:
            return None
        if not isinstance(job.trigger, IntervalTrigger):
            raise TypeError(
                f"El trabajo {id_trabajo!r} no es de intervalo: {type(job.trigger).__name__}"
            )
        return int(job.trigger.interval_length)

    def inicio_programacion(self, id_trabajo: str) -> datetime | None:
        """El inicio de la programación vigente como fecha consciente (B60), o ``None``.

        Lo acredita el ``IntervalTrigger`` persistido — su ``start_date`` es el instante
        de programación más el intervalo, así que aquí se deriva como
        ``start_date - interval`` — y NO avanza al disparar: APScheduler recalcula
        ``next_run_time`` en cada vencimiento (consumido o no por una ejecución
        completada, incluidos misfire y ``max_instances``), pero el trigger se
        re-serializa intacto, de modo que esta referencia no enmascara los disparos que
        no producen ejecución (hallazgo 1 de la ronda 1). ``añadir`` con
        ``replace_existing`` la renueva en cada ``programar()``/``reactivar()`` que
        reemplaza, y el reinicio la conserva al deserializarla del job store, sin SQL
        nuevo ni migración (la persistencia sigue siendo el pickle de
        ``job_programado``).

        ``None`` si el trabajo no existe o no tiene un trigger de intervalo. Un trabajo
        en pausa conserva su ``start_date``: la pausa ni inventa ni adelanta la
        referencia (``next_run_time`` a ``None``, trigger intacto).
        """
        job = self._scheduler.get_job(id_trabajo)
        if job is None or not isinstance(job.trigger, IntervalTrigger):
            return None
        inicio = job.trigger.start_date - job.trigger.interval
        if inicio.tzinfo is None:  # defensiva: APScheduler 3.x trabaja consciente
            inicio = inicio.replace(tzinfo=UTC)
        return inicio

    def ids(self) -> set[str]:
        return {job.id for job in self._scheduler.get_jobs()}
