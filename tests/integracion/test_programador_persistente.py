# Integración B22 con el job store SQLite real (AlmacenTrabajosSQLite) y un scheduler
# APScheduler real: abre, cierra y reabre la misma BD para comprobar persistencia,
# reconciliación, unicidad, política del trabajo y aislamiento. Sin sleep: los intervalos
# quedan en el futuro y los vencimientos se disparan a mano vía el trabajo persistido.
# B36 añade la sonda determinista de la carrera de cierre: el apagado del scheduler debe
# terminar ANTES de cerrar la conexión del job store, sin consultarla después.

import logging
import threading
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

import pytest
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.interval import IntervalTrigger

from ingesta.almacenamiento import AlmacenTrabajosSQLite, Repositorio
from ingesta.catalogo import calcular_salud
from ingesta.nucleo import Programador, TrabajosApscheduler, id_trabajo

CLAVE = "integracion-b22"


class FuenteDeFilas:
    """``Fuente`` falsa: filas fijas, sin red."""

    def __init__(self, filas: list[dict]) -> None:
        self._filas = filas

    def leer(self, origen):
        return iter(self._filas)


class AlmacenEspiado(AlmacenTrabajosSQLite):
    """Doble de control (B36, criterio 4): anota todo acceso posterior al cierre real.

    La conexión se cierra con ``close()``; cualquier consulta del job store después de
    ese instante (la carrera heredada de B22: la última pasada del hilo del scheduler
    sobre un almacén ya cerrado) queda registrada en ``accesos_tras_cierre`` y la prueba
    falla. Nunca usa ``sleep``: la secuencia la fija el propio ciclo de APScheduler
    (``BaseScheduler.shutdown`` marca el almacén, ``BlockingScheduler.shutdown`` despierta
    el hilo para su última pasada y ``BackgroundScheduler.shutdown`` lo une).
    """

    def __init__(self, ruta, **kwargs) -> None:
        super().__init__(ruta, **kwargs)
        self.accesos_tras_cierre: list[str] = []

    def _anotar(self, nombre: str) -> None:
        if self._cerrada:
            self.accesos_tras_cierre.append(nombre)

    def lookup_job(self, job_id):
        self._anotar("lookup_job")
        return super().lookup_job(job_id)

    def get_due_jobs(self, now):
        self._anotar("get_due_jobs")
        return super().get_due_jobs(now)

    def get_next_run_time(self):
        self._anotar("get_next_run_time")
        return super().get_next_run_time()

    def get_all_jobs(self):
        self._anotar("get_all_jobs")
        return super().get_all_jobs()

    def add_job(self, job):
        self._anotar("add_job")
        return super().add_job(job)

    def update_job(self, job):
        self._anotar("update_job")
        return super().update_job(job)

    def remove_job(self, job_id):
        self._anotar("remove_job")
        return super().remove_job(job_id)

    def remove_all_jobs(self):
        self._anotar("remove_all_jobs")
        return super().remove_all_jobs()


@dataclass
class Montaje:
    """Un scheduler real montado sobre la BD temporal, su puerto y su programador."""

    scheduler: BackgroundScheduler
    trabajos: TrabajosApscheduler
    gestor: Programador
    almacen: AlmacenTrabajosSQLite


@pytest.fixture
def montaje(tmp_path, reloj):
    """BD temporal compartida y una fábrica de schedulers sobre ella; cierra todo al salir."""
    repo = Repositorio(tmp_path / "control.sqlite", reloj=reloj.ahora)
    repo.poner_configuracion("versiones_max", "5")
    repo.poner_configuracion("frecuencia_minima", "60")
    repo.poner_configuracion("frecuencia_maxima", "3600")
    repo.poner_configuracion("misfire_gracia_segundos", "60")
    montados: list[BackgroundScheduler] = []

    def fabricar(factoria=None, almacen_cls=None) -> Montaje:
        almacen = (almacen_cls or AlmacenTrabajosSQLite)(tmp_path / "control.sqlite")
        scheduler = BackgroundScheduler(jobstores={"default": almacen}, timezone=UTC)
        trabajos = TrabajosApscheduler(scheduler, CLAVE, misfire_gracia=60)
        gestor = Programador(
            repositorio_fabrica=lambda: Repositorio(tmp_path / "control.sqlite", reloj=reloj.ahora),
            factoria_fuentes=factoria or (lambda origen, repo: FuenteDeFilas([{"a": 1}])),
            trabajos=trabajos,
            clave_dependencias=CLAVE,
        )
        montados.append(scheduler)
        return Montaje(scheduler=scheduler, trabajos=trabajos, gestor=gestor, almacen=almacen)

    yield repo, fabricar
    for scheduler in montados:
        if scheduler.running:
            scheduler.shutdown(wait=False)
    repo.close()


def crear_activo(repo, nombre, frecuencia="600"):
    return repo.crear_origen(
        nombre,
        "json_api",
        url="https://example.org",
        programacion_activa=True,
        frecuencia=frecuencia,
    )


def filas_job(repo) -> dict[str, float]:
    return {
        fila["id"]: fila["proxima_ejecucion"]
        for fila in repo.conexion.execute(
            "SELECT id, proxima_ejecucion FROM job_programado ORDER BY id"
        ).fetchall()
    }


def test_persistencia_unicidad_y_proxima_conservada_tras_reabrir(montaje):
    repo, fabricar = montaje
    a = crear_activo(repo, "a")
    b = crear_activo(repo, "b", "1200")
    montado1 = fabricar()
    montado1.gestor.iniciar()

    antes = filas_job(repo)
    assert set(antes) == {id_trabajo(a.id), id_trabajo(b.id)}  # exactamente uno por activo
    montado1.gestor.cerrar()

    # reinicio sobre la misma SQLite: definiciones sin cambio → mismas próximas ejecuciones
    montado2 = fabricar()
    resumen = montado2.gestor.iniciar()
    despues = filas_job(repo)
    assert set(despues) == set(antes)  # sin duplicados
    assert despues == antes  # la próxima ejecución se conserva, no se reprograma
    assert resumen.altas == () and resumen.retiradas == ()


def test_proxima_ejecucion_del_puerto_con_store_real(montaje):
    """B60, criterios 1 y 3: ``proxima_ejecucion`` sale del ``Job`` (consciente) que ya
    respalda ``job_programado.proxima_ejecucion`` —sin SQL nuevo—, es ``None`` si el
    trabajo no existe, y el reinicio sin reemplazarlo conserva la referencia de salud."""
    repo, fabricar = montaje
    origen = crear_activo(repo, "a")
    montado1 = fabricar()
    assert montado1.trabajos.proxima_ejecucion(id_trabajo(origen.id)) is None  # ausente

    montado1.gestor.iniciar()
    proxima1 = montado1.trabajos.proxima_ejecucion(id_trabajo(origen.id))
    assert proxima1 is not None
    assert proxima1.tzinfo is not None  # consciente: comparable con el reloj de la salud
    fila = repo.conexion.execute(
        "SELECT proxima_ejecucion FROM job_programado WHERE id = ?", (id_trabajo(origen.id),)
    ).fetchone()
    assert proxima1.timestamp() == pytest.approx(fila["proxima_ejecucion"], abs=1.0)

    montado1.gestor.cerrar()
    montado2 = fabricar()
    montado2.gestor.iniciar()

    proxima2 = montado2.trabajos.proxima_ejecucion(id_trabajo(origen.id))
    assert proxima2 is not None
    assert abs((proxima2 - proxima1).total_seconds()) < 1.0  # conservada, no reprogramada

    # al mismo instante de reloj, la salud deriva lo mismo antes y después del reinicio
    ahora = datetime.now(UTC) + timedelta(seconds=600 + 300 - 100)  # aún sin vencer

    def salud_de(proxima):
        return calcular_salud(
            origen_id=origen.id,
            programacion_activa=True,
            frecuencia="600",
            creado_en=origen.creado_en,
            proxima_ejecucion=proxima,
            ahora=ahora,
            umbral_retraso=300,
        )

    antes, despues = salud_de(proxima1), salud_de(proxima2)
    assert (despues.referencia, despues.retraso_segundos, despues.estado) == (
        antes.referencia,
        antes.retraso_segundos,
        antes.estado,
    )


def test_reconciliacion_al_reiniciar_crea_actualiza_y_elimina(montaje):
    repo, fabricar = montaje
    a = crear_activo(repo, "a")
    b = crear_activo(repo, "b")
    montado1 = fabricar()
    montado1.gestor.iniciar()
    montado1.trabajos.añadir(id_trabajo("fantasma"), 60)  # huérfano en el store real
    # ediciones externas al programador: pausa de b y cambio de frecuencia de a
    repo.cambiar_programacion(b.id, programacion_activa=False, frecuencia="600")
    repo.cambiar_programacion(a.id, programacion_activa=True, frecuencia="120")
    montado1.gestor.cerrar()

    montado2 = fabricar()
    resumen = montado2.gestor.iniciar()

    assert id_trabajo(b.id) in resumen.retiradas  # inactivo → retirado
    assert id_trabajo("fantasma") in resumen.retiradas  # huérfano → eliminado
    assert id_trabajo(a.id) in resumen.reprogramadas  # frecuencia distinta → reprogramada
    assert montado2.scheduler.get_job(id_trabajo(a.id)).trigger.interval.total_seconds() == 120
    assert montado2.scheduler.get_job(id_trabajo(b.id)) is None
    assert set(filas_job(repo)) == {id_trabajo(a.id)}


def test_la_politica_del_trabajo_real_es_coalesce_una_instancia_y_misfire_de_config(montaje):
    repo, fabricar = montaje
    origen = crear_activo(repo, "a")
    montado = fabricar()

    montado.gestor.iniciar()

    job = montado.scheduler.get_job(id_trabajo(origen.id))
    assert job.func_ref == "ingesta.nucleo.programador:ejecutar_ingesta_programada"
    assert job.kwargs == {"clave_dependencias": CLAVE, "origen_id": origen.id}
    assert job.args == ()
    assert isinstance(job.trigger, IntervalTrigger)
    assert job.trigger.interval.total_seconds() == 600
    assert job.coalesce is True  # vencimientos acumulados → una ejecución
    assert job.max_instances == 1  # sin solapamientos por origen
    assert job.misfire_grace_time == 60  # leído de Configuracion por la composición


def test_el_despacho_del_trabajo_persistido_deja_ejecucion_programada(montaje):
    repo, fabricar = montaje
    origen = crear_activo(repo, "a")
    montado = fabricar()
    montado.gestor.iniciar()

    job = montado.scheduler.get_job(id_trabajo(origen.id))
    job.func(**job.kwargs)  # dispara el vencimiento a mano: sin esperas

    filas = repo.conexion.execute(
        "SELECT tipo, resultado FROM ejecucion WHERE origen_id = ?", (origen.id,)
    ).fetchall()
    assert [(fila["tipo"], fila["resultado"]) for fila in filas] == [
        ("programada", "ok_con_cambios")
    ]


def test_aislamiento_de_fallos_con_el_store_real(montaje):
    repo, fabricar = montaje
    a = crear_activo(repo, "a")

    def factoria(origen, repositorio):
        if origen.id == a.id:
            raise RuntimeError("conector roto")
        return FuenteDeFilas([{"a": 1}])

    b = repo.crear_origen("b", "json_api", programacion_activa=True, frecuencia="600")
    montado = fabricar(factoria)
    montado.gestor.iniciar()

    job_a = montado.scheduler.get_job(id_trabajo(a.id))
    job_a.func(**job_a.kwargs)  # falla: queda en Ejecucion error
    job_b = montado.scheduler.get_job(id_trabajo(b.id))
    job_b.func(**job_b.kwargs)  # los demás siguen funcionando

    filas = repo.conexion.execute(
        "SELECT origen_id, resultado FROM ejecucion ORDER BY origen_id"
    ).fetchall()
    assert {fila["origen_id"]: fila["resultado"] for fila in filas} == {
        a.id: "error",
        b.id: "ok_con_cambios",
    }
    # y ningún fallo elimina trabajos del store real
    assert montado.scheduler.get_job(id_trabajo(a.id)) is not None
    assert montado.scheduler.get_job(id_trabajo(b.id)) is not None


def test_programar_pausar_y_reactivar_con_el_store_real(montaje):
    repo, fabricar = montaje
    origen = repo.crear_origen("a", "json_api", programacion_activa=False, frecuencia=None)
    montado = fabricar()
    montado.gestor.iniciar()  # el scheduler ya corre (en producción: al arrancar la app)

    montado.gestor.programar(origen.id, "120")
    assert set(filas_job(repo)) == {id_trabajo(origen.id)}

    montado.gestor.pausar(origen.id)
    assert filas_job(repo) == {}  # retirado del store persistente

    montado.gestor.reactivar(origen.id)
    assert set(filas_job(repo)) == {id_trabajo(origen.id)}  # restaurado, sin duplicados


def test_fuera_de_limites_el_store_real_no_recibe_nada(montaje):
    repo, fabricar = montaje
    origen = repo.crear_origen("a", "json_api", programacion_activa=False, frecuencia=None)
    montado = fabricar()
    montado.gestor.iniciar()

    with pytest.raises(ValueError, match="límites vigentes"):
        montado.gestor.programar(origen.id, "10")

    assert filas_job(repo) == {}
    vigente = repo.origen(origen.id)
    assert vigente.programacion_activa is False
    assert vigente.frecuencia is None


def test_el_almacen_actualiza_limpia_irrecuperables_y_vacia(montaje):
    repo, fabricar = montaje
    a = crear_activo(repo, "a")
    b = crear_activo(repo, "b")
    montado = fabricar()
    montado.gestor.iniciar()
    almacen = montado.scheduler._lookup_jobstore("default")

    job = montado.scheduler.get_job(id_trabajo(a.id))
    job.modify(max_instances=1, misfire_grace_time=30)  # pasa por update_job
    assert almacen.lookup_job(id_trabajo(a.id)).misfire_grace_time == 30

    repo.conexion.execute(
        "UPDATE job_programado SET estado = ? WHERE id = ?", (b"no es un pickle", id_trabajo(b.id))
    )
    assert {j.id for j in almacen.get_all_jobs()} == {id_trabajo(a.id)}
    assert set(filas_job(repo)) == {id_trabajo(a.id)}  # el corrupto se borró de la tabla

    almacen.remove_all_jobs()
    assert filas_job(repo) == {}


# -- cierre determinista (B36): la ventana heredada de B22 no vuelve ----------------------


def test_el_cierre_espera_al_scheduler_y_no_consulta_el_store_tras_cerrarlo(montaje, caplog):
    """Reproduce la carrera de B22 de forma determinista (sin sleep) y prueba la corrección.

    El ciclo de APScheduler 3.x la provocaba SIEMPRE: ``BaseScheduler.shutdown`` cerraba
    la conexión del job store y a continuación ``BlockingScheduler.shutdown`` marcaba el
    evento con el que el hilo de fondo hacía su última pasada (``_process_jobs``), que
    consultaba una BD ya cerrada y dejaba en el log «Error getting due jobs from job
    store 'default': Cannot operate on a closed database». Con el orden de B36 el
    apagado une primero al hilo (``TrabajosApscheduler.close`` con espera) y la conexión
    se cierra después (``AlmacenTrabajosSQLite.close``): la última pasada consulta un
    almacén sano, no hay acceso tras el cierre y no queda ningún hilo del scheduler.
    """
    repo, fabricar = montaje
    origen = crear_activo(repo, "a")
    with caplog.at_level(logging.WARNING, logger="apscheduler"):
        montado = fabricar(almacen_cls=AlmacenEspiado)
        # dos ciclos completos de arranque y cierre sobre la misma BD: la ventana de B22
        # se habría reproducido en el apagado de cada ciclo; el reinicio no pierde ni
        # duplica el trabajo persistido (CONTRACT-programacion-persistente)
        montado.gestor.iniciar()
        for _ in range(2):
            montado.gestor.cerrar()
            montado.gestor.iniciar()
        montado.gestor.cerrar()

        montado.gestor.cerrar()  # cierre repetido: no-op (precondición del puerto)
        montado.almacen.close()  # paso 4 del orden único: ya no hay bucle que consulte
        montado.almacen.close()  # cierre repetido: no-op

    assert montado.almacen.accesos_tras_cierre == []
    mensajes = [registro.getMessage() for registro in caplog.records]
    assert not any("Error getting due jobs" in mensaje for mensaje in mensajes)
    assert not any("Cannot operate on a closed database" in mensaje for mensaje in mensajes)
    assert all(hilo.name != "APScheduler" for hilo in threading.enumerate())
    assert set(filas_job(repo)) == {id_trabajo(origen.id)}  # el trabajo sigue ahí, una vez
