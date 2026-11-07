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

from ingesta.almacenamiento import (
    AlmacenTrabajosSQLite,
    Repositorio,
    RepositorioAvisos,
    RepositorioOrigenes,
)
from ingesta.catalogo import calcular_salud
from ingesta.nucleo import (
    DependenciasEjecucion,
    Programador,
    TrabajosApscheduler,
    id_trabajo,
    registrar_dependencias,
)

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


def _nada() -> None:
    """Función importable (el job store serializa por ruta) para trabajos ajenos de prueba."""
    return None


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


def test_inicio_programacion_del_puerto_con_store_real(montaje):
    """B60 ronda 2, criterios 1 y 3: ``inicio_programacion`` sale del ``IntervalTrigger``
    persistido (``start_date - intervalo``) —sin SQL nuevo ni migración—, es ``None`` si
    el trabajo no existe o no tiene trigger de intervalo, la pausa del trabajo ni lo
    inventa ni lo adelanta y el reinicio sin reemplazarlo lo conserva."""
    repo, fabricar = montaje
    origen = crear_activo(repo, "a")
    montado1 = fabricar()
    assert montado1.trabajos.inicio_programacion(id_trabajo(origen.id)) is None  # ausente

    antes = datetime.now(UTC)
    montado1.gestor.iniciar()  # alta del trabajo: el trigger nace del reloj del scheduler
    despues = datetime.now(UTC)
    inicio1 = montado1.trabajos.inicio_programacion(id_trabajo(origen.id))
    assert inicio1 is not None
    assert inicio1.tzinfo is not None  # consciente: comparable con el reloj de la salud
    assert antes <= inicio1 <= despues  # el instante de la programación, ni antes ni después

    # pausa del TRABAJO (next_run_time a None, trigger intacto): la referencia no cambia
    montado1.scheduler.pause_job(id_trabajo(origen.id))
    assert montado1.trabajos.inicio_programacion(id_trabajo(origen.id)) == inicio1
    montado1.scheduler.resume_job(id_trabajo(origen.id))
    # un trabajo sin trigger de intervalo no acredita inicio alguno
    montado1.scheduler.add_job(
        _nada, "date", run_date=despues + timedelta(hours=1), id="ajeno:date"
    )
    assert montado1.trabajos.inicio_programacion("ajeno:date") is None

    montado1.gestor.cerrar()
    montado2 = fabricar()
    montado2.gestor.iniciar()  # mismo intervalo: no reemplaza el trabajo

    inicio2 = montado2.trabajos.inicio_programacion(id_trabajo(origen.id))
    assert inicio2 == inicio1  # conservado: el trigger deserializado trae su start_date

    # al mismo instante de reloj, la salud deriva lo mismo antes y después del reinicio
    ahora = datetime.now(UTC) + timedelta(seconds=300)  # aún sin vencer la cadencia

    def salud_de(inicio):
        return calcular_salud(
            origen_id=origen.id,
            programacion_activa=True,
            frecuencia="600",
            creado_en=origen.creado_en,
            inicio_programacion=inicio,
            ahora=ahora,
            umbral_retraso=300,
        )

    previa, posterior = salud_de(inicio1), salud_de(inicio2)
    assert (posterior.referencia, posterior.retraso_segundos, posterior.estado) == (
        previa.referencia,
        previa.retraso_segundos,
        previa.estado,
    )


def _anclar_reloj_del_scheduler(reloj, monkeypatch):
    """El scheduler APScheduler real vive en el reloj del fixture (criterio 3): sus
    ``datetime.now`` —scheduler, trigger y executor— se sustituyen por una subclase que
    devuelve ``reloj.momento``, así el vencimiento y su procesamiento se controlan sin
    esperar nada: la prueba mueve el reloj y llama a ``_process_jobs`` como su hilo."""

    class DateTimeControlado(datetime):
        """``now``/``fromtimestamp`` anclados al reloj del fixture; devuelven ``datetime``
        base para que el pickle del job store serialice la clase estándar (los
        constructores heredados de una clase local no se pueden deserializar)."""

        @classmethod
        def _base(cls, momento):
            return datetime(
                momento.year,
                momento.month,
                momento.day,
                momento.hour,
                momento.minute,
                momento.second,
                momento.microsecond,
                momento.tzinfo,
            )

        @classmethod
        def now(cls, tz=None):
            momento = reloj.momento if tz is None else reloj.momento.astimezone(tz)
            return cls._base(momento)

        @classmethod
        def fromtimestamp(cls, timestamp, tz=None):
            # interval.py:91 deriva cada próxima ejecución así: que vuelva en base
            return cls._base(datetime.fromtimestamp(timestamp, tz=tz))

    for modulo in (
        "apscheduler.schedulers.base",
        "apscheduler.triggers.interval",
        "apscheduler.executors.base",
    ):
        monkeypatch.setattr(f"{modulo}.datetime", DateTimeControlado)
    return DateTimeControlado


class NotificadorSilenciosoDePrueba:
    """El canal de F02 en la integración: registra la disponibilidad y no hace nada."""

    def entregar(self, aviso) -> None:
        return None


def test_un_disparo_sin_ejecucion_completada_no_mueve_el_inicio_y_acaba_retrasado(
    montaje, tmp_path, reloj, monkeypatch
):
    """B60 ronda 2, criterio 3 con el scheduler REAL (reloj y procesamiento controlados,
    sin sleep): un disparo que no produce una ejecución completada —la regresión de la
    ronda 1: ``next_run_time`` avanza en cada vencimiento aunque nadie ejecute— no mueve
    el inicio de la programación y el origen acaba ``retrasado`` tras ``cadencia +
    umbral``; ``programar()``/``reactivar()`` que reemplazan renuevan el inicio y
    reiniciar lo conserva."""
    repo, fabricar = montaje
    repo.poner_configuracion("umbral_retraso_segundos", "300")
    origen = crear_activo(repo, "a", "600")
    _anclar_reloj_del_scheduler(reloj, monkeypatch)

    montado = fabricar()
    alta = reloj.momento
    montado.gestor.iniciar()  # el trigger nace del reloj anclado: start_date = alta + 600
    trabajo = id_trabajo(origen.id)
    assert montado.trabajos.inicio_programacion(trabajo) == alta

    # el disparo NO producirá ejecución completada: el catálogo cae antes de abrirla
    def catalogo_caido():
        raise RuntimeError("catálogo caído antes de abrir la ejecución")

    registrar_dependencias(
        CLAVE,
        DependenciasEjecucion(
            repositorio_fabrica=catalogo_caido,
            factoria_fuentes=lambda o, r: FuenteDeFilas([{"a": 1}]),
        ),
    )
    reloj.avanzar(timedelta(seconds=601))  # vence la primera ejecución esperada
    montado.scheduler._process_jobs()  # procesa el vencimiento como lo haría su hilo
    assert repo.conexion.execute("SELECT COUNT(*) FROM ejecucion").fetchone()[0] == 0
    job = montado.scheduler.get_job(trabajo)
    assert job.next_run_time == alta + timedelta(seconds=1200)  # next_run_time SÍ avanzó
    assert montado.trabajos.inicio_programacion(trabajo) == alta  # el inicio NO se movió

    # la salud por el puerto real: el disparo sin ejecución acaba en retrasado (600+300+1)
    reloj.avanzar(timedelta(seconds=600 + 300 + 1))
    ruta_bd = tmp_path / "control.sqlite"
    avisos = RepositorioAvisos(lambda: Repositorio(ruta_bd, reloj=reloj.ahora))
    saludes = RepositorioOrigenes(
        lambda: Repositorio(ruta_bd, reloj=reloj.ahora),
        inicio_programacion=lambda oid: montado.trabajos.inicio_programacion(id_trabajo(oid)),
        avisos=avisos,
        notificador=NotificadorSilenciosoDePrueba(),
    ).salud()
    (salud,) = saludes
    assert salud.estado == "retrasado"
    assert salud.referencia == alta  # desde el alta, no desde el disparo consumido
    assert salud.retraso_segundos == 601 + 600 + 300 + 1
    (aviso,) = avisos.avisos(origen.id)  # la vigilancia (B60 criterio 5) lo abre una vez
    assert (aviso.origen_id, aviso.categoria) == (origen.id, "retraso")
    assert aviso.cerrado_en is None

    # reactivar tras pausa reemplaza el trabajo: el inicio se renueva
    montado.gestor.pausar(origen.id)
    reloj.avanzar(timedelta(seconds=2000))
    reactivacion = reloj.momento
    montado.gestor.reactivar(origen.id)
    assert montado.trabajos.inicio_programacion(trabajo) == reactivacion

    # programar con otra frecuencia también reemplaza: vuelve a renovarse
    reloj.avanzar(timedelta(seconds=100))
    reprogramacion = reloj.momento
    montado.gestor.programar(origen.id, "120")
    assert montado.trabajos.inicio_programacion(trabajo) == reprogramacion

    # reinicio sin reemplazar (mismo intervalo 120): el inicio persistido se conserva
    montado.gestor.cerrar()
    reloj.avanzar(timedelta(seconds=10))  # la próxima (reprogramacion+120) aún no vence
    montado2 = fabricar()
    montado2.gestor.iniciar()
    assert montado2.trabajos.inicio_programacion(trabajo) == reprogramacion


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
