# Integración B22 con el job store SQLite real (AlmacenTrabajosSQLite) y un scheduler
# APScheduler real: abre, cierra y reabre la misma BD para comprobar persistencia,
# reconciliación, unicidad, política del trabajo y aislamiento. Sin sleep: los intervalos
# quedan en el futuro y los vencimientos se disparan a mano vía el trabajo persistido.

from dataclasses import dataclass
from datetime import UTC

import pytest
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.interval import IntervalTrigger

from ingesta.almacenamiento import AlmacenTrabajosSQLite, Repositorio
from ingesta.nucleo import Programador, TrabajosApscheduler, id_trabajo

CLAVE = "integracion-b22"


class FuenteDeFilas:
    """``Fuente`` falsa: filas fijas, sin red."""

    def __init__(self, filas: list[dict]) -> None:
        self._filas = filas

    def leer(self, origen):
        return iter(self._filas)


@dataclass
class Montaje:
    """Un scheduler real montado sobre la BD temporal, su puerto y su programador."""

    scheduler: BackgroundScheduler
    trabajos: TrabajosApscheduler
    gestor: Programador


@pytest.fixture
def montaje(tmp_path, reloj):
    """BD temporal compartida y una fábrica de schedulers sobre ella; cierra todo al salir."""
    repo = Repositorio(tmp_path / "control.sqlite", reloj=reloj.ahora)
    repo.poner_configuracion("versiones_max", "5")
    repo.poner_configuracion("frecuencia_minima", "60")
    repo.poner_configuracion("frecuencia_maxima", "3600")
    repo.poner_configuracion("misfire_gracia_segundos", "60")
    montados: list[BackgroundScheduler] = []

    def fabricar(factoria=None) -> Montaje:
        scheduler = BackgroundScheduler(
            jobstores={"default": AlmacenTrabajosSQLite(tmp_path / "control.sqlite")},
            timezone=UTC,
        )
        trabajos = TrabajosApscheduler(scheduler, CLAVE, misfire_gracia=60)
        gestor = Programador(
            repositorio=repo,
            factoria_fuentes=factoria or (lambda origen: FuenteDeFilas([{"a": 1}])),
            trabajos=trabajos,
            clave_dependencias=CLAVE,
        )
        montados.append(scheduler)
        return Montaje(scheduler=scheduler, trabajos=trabajos, gestor=gestor)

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

    def factoria(origen):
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
