# Job store persistente de APScheduler 3.x sobre la SQLite interna: la misma BD del plano
# de control, con conexión propia (el bucle del scheduler dispara desde su hilo) y cerrojo.
# El SQL sigue viviendo solo aquí: `nucleo` ve este almacén a través de `PuertoTrabajos`.

import pickle
import sqlite3
import threading
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path

from apscheduler.job import Job
from apscheduler.jobstores.base import BaseJobStore, ConflictingIdError, JobLookupError
from apscheduler.util import datetime_to_utc_timestamp, utc_timestamp_to_datetime

from .migraciones import aplicar_migraciones


class AlmacenTrabajosSQLite(BaseJobStore):
    """Job store de APScheduler 3.x en la tabla ``job_programado`` (migración 3, B22).

    Cada trabajo guarda su id, la próxima ejecución como marca temporal UTC y el estado
    serializado del ``Job`` (función por ruta de importación y argumentos primitivos:
    criterio 5 de B22). Al reconstruir, APScheduler resuelve la función importándola por
    su ruta; las dependencias de ejecución las aporta el proceso vivo, no el almacén.

    Abre conexión propia (``check_same_thread=False`` + cerrojo) para que el hilo del
    scheduler pueda usarla sin compartir la conexión del ``Repositorio``; ambas conviven
    en WAL sobre el mismo fichero. Si la BD aún no tiene la tabla, aplica las migraciones
    (idempotente, CONTRACT-esquema-versionado); nunca edita una ya aplicada.

    Ciclo de vida (B36): APScheduler cierra sus job stores antes de unir su hilo, así que
    ``shutdown()`` no cierra la conexión; la cierra ``close()`` cuando el propietario
    sabe que el bucle del scheduler ya no puede consultar (idempotente, con cerrojo).
    """

    def __init__(
        self,
        ruta: str | Path,
        *,
        protocolo_pickle: int = pickle.HIGHEST_PROTOCOL,
        ahora: Callable[[], datetime] | None = None,
    ) -> None:
        super().__init__()
        self._protocolo = protocolo_pickle
        self._cerrojo = threading.Lock()
        self._conexion = sqlite3.connect(str(ruta), isolation_level=None, check_same_thread=False)
        self._conexion.row_factory = sqlite3.Row
        self._conexion.execute("PRAGMA synchronous=NORMAL")
        self._cerrada = False
        instante = ahora or (lambda: datetime.now(UTC))
        aplicar_migraciones(self._conexion, ahora=lambda: instante().isoformat())

    def shutdown(self) -> None:
        """Fin del job store ante APScheduler (B36): idempotente y SIN cerrar la conexión.

        ``BaseScheduler.shutdown`` llama a este método antes de unir su hilo de fondo, y
        ``BlockingScheduler.shutdown`` marca el evento de despertar justo después de cerrar
        los job stores: el hilo del scheduler hace todavía una última pasada
        (``_process_jobs``) que consulta el almacén. Cerrar aquí la conexión reproduce la
        carrera heredada de B22 («Cannot operate on a closed database» en
        ``get_due_jobs``). Por eso este método solo acota el ciclo de vida APScheduler;
        la conexión la cierra ``close()``, que el propietario invoca cuando
        ``scheduler.shutdown()`` ya devolvió y ningún bucle puede volver a consultar.
        """

    def close(self) -> None:
        """Cierra la conexión (idempotente): precondición, scheduler ya parado y unido.

        Es el paso «cerrar el job store» del orden único de apagado de la composición,
        después de ``TrabajosApscheduler.close`` (que espera al hilo del scheduler) y
        antes de cerrar el ``Repositorio`` del plano de control. Tras él, cualquier
        acceso al almacén levanta el ``ProgrammingError`` canónico de sqlite3.
        """
        with self._cerrojo:
            if self._cerrada:
                return
            self._cerrada = True
            self._conexion.close()

    # -- operaciones del job store

    def lookup_job(self, job_id: str) -> Job | None:
        with self._cerrojo:
            fila = self._conexion.execute(
                "SELECT estado FROM job_programado WHERE id = ?", (job_id,)
            ).fetchone()
        return self._reconstruir(fila["estado"]) if fila else None

    def get_due_jobs(self, now: datetime) -> list[Job]:
        marca = datetime_to_utc_timestamp(now)
        return self._consultar(
            "WHERE proxima_ejecucion IS NOT NULL AND proxima_ejecucion <= ?"
            " ORDER BY proxima_ejecucion",
            (marca,),
        )

    def get_next_run_time(self) -> datetime | None:
        with self._cerrojo:
            fila = self._conexion.execute(
                "SELECT MIN(proxima_ejecucion) FROM job_programado"
                " WHERE proxima_ejecucion IS NOT NULL"
            ).fetchone()
        return utc_timestamp_to_datetime(fila[0]) if fila and fila[0] is not None else None

    def get_all_jobs(self) -> list[Job]:
        # los pausados (proxima_ejecucion NULL) al final, como pide la interfaz
        trabajos = self._consultar("ORDER BY (proxima_ejecucion IS NULL), proxima_ejecucion")
        self._fix_paused_jobs_sorting(trabajos)
        return trabajos

    def add_job(self, job: Job) -> None:
        with self._cerrojo:
            try:
                self._conexion.execute(
                    "INSERT INTO job_programado (id, proxima_ejecucion, estado) VALUES (?, ?, ?)",
                    (
                        job.id,
                        datetime_to_utc_timestamp(job.next_run_time),
                        pickle.dumps(job.__getstate__(), self._protocolo),
                    ),
                )
            except sqlite3.IntegrityError as error:
                raise ConflictingIdError(job.id) from error

    def update_job(self, job: Job) -> None:
        with self._cerrojo:
            cursor = self._conexion.execute(
                "UPDATE job_programado SET proxima_ejecucion = ?, estado = ? WHERE id = ?",
                (
                    datetime_to_utc_timestamp(job.next_run_time),
                    pickle.dumps(job.__getstate__(), self._protocolo),
                    job.id,
                ),
            )
            if cursor.rowcount == 0:
                raise JobLookupError(job.id)

    def remove_job(self, job_id: str) -> None:
        with self._cerrojo:
            cursor = self._conexion.execute("DELETE FROM job_programado WHERE id = ?", (job_id,))
            if cursor.rowcount == 0:
                raise JobLookupError(job_id)

    def remove_all_jobs(self) -> None:
        with self._cerrojo:
            self._conexion.execute("DELETE FROM job_programado")

    # -- reconstrucción de trabajos

    def _reconstruir(self, estado: bytes) -> Job:
        job = Job.__new__(Job)
        job.__setstate__(pickle.loads(estado))
        job._scheduler = self._scheduler
        job._jobstore_alias = self._alias
        return job

    def _consultar(self, clausula: str, parametros: tuple = ()) -> list[Job]:
        """Devuelve los trabajos de la consulta, y elimina los que no se puedan restaurar.

        Un trabajo corrupto no puede bloquear el scheduler para siempre: se registra y
        se quita (misma política que el job store de referencia de APScheduler).
        """
        with self._cerrojo:
            filas = self._conexion.execute(
                f"SELECT id, estado FROM job_programado {clausula}", parametros
            ).fetchall()
        trabajos: list[Job] = []
        irrecuperables: list[str] = []
        for fila in filas:
            try:
                trabajos.append(self._reconstruir(fila["estado"]))
            except BaseException:
                self._logger.exception('Unable to restore job "%s" -- removing it', fila["id"])
                irrecuperables.append(fila["id"])
        if irrecuperables:
            with self._cerrojo:
                self._conexion.executemany(
                    "DELETE FROM job_programado WHERE id = ?",
                    [(id_trabajo,) for id_trabajo in irrecuperables],
                )
        return trabajos
