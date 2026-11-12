# P18 (B61): los avisos de `fallo`, `rotura_estructural` y `retraso` de extremo a extremo,
# con SQLite real, reloj controlado y la fixture sintética de tabla HTML alterada en
# memoria (como P16). Acredita un aviso abierto por episodio, la repetición absorbida,
# la recuperación con cierre único y la persistencia tras reiniciar. Cada vencimiento lo
# procesa el scheduler REAL (reloj anclado como en test_programador_persistente.py) y la
# prueba espera su ejecución con una señal, sin sleep: al MIRAR el panel (`GET /origenes`
# mide la salud y vigila la cadencia) se abre el aviso de retraso, no al cruzar el umbral.
# No repite las variantes temporales de B60 (reactivación tardía, alta en pausa, base
# temporal): viven en test_programador_persistente.py y test_web.py.

import threading
from datetime import UTC, datetime, timedelta
from pathlib import Path

from apscheduler.events import EVENT_JOB_ERROR, EVENT_JOB_EXECUTED
from apscheduler.schedulers.background import BackgroundScheduler
from fastapi.testclient import TestClient
from httpx import Response

from ingesta.almacenamiento import (
    AlmacenTrabajosSQLite,
    Repositorio,
    RepositorioAvisos,
    RepositorioCarpetas,
    RepositorioEjecuciones,
    RepositorioOrigenes,
)
from ingesta.config import CLAVE_UMBRAL_RETRASO
from ingesta.fuentes import FuenteTablaHtml
from ingesta.nucleo import Programador, TrabajosApscheduler, id_trabajo
from ingesta.web import crear_app

URL = "https://wikipedia.test/wiki/Lista_de_pa%C3%ADses_por_PIB"
URL_ROBOTS = "https://wikipedia.test/robots.txt"
FIXTURES = Path(__file__).parent.parent / "fixtures" / "wikipedia_tabla"
HTML = (FIXTURES / "tabla.html").read_bytes()
# P16: una cabecera necesaria renombrada — el mapeo ya no resuelve: rotura estructural
ESTRUCTURA_ROTA = HTML.replace("<th>País</th>".encode(), "<th>País de nacimiento</th>".encode())
DECLARADA = {
    "selector": "#tabla_pib",
    "mapeo": {"pais": "País", "pib_millones": "PIB (millones USD)", "anio": "Año"},
}

CLAVE = "e2e-p18"
CADENCIA = 600
UMBRAL = 300
MISFIRE = 60


class DespachadorFalso:
    """Doble de ``PuertoDespacho``: la primera ingesta del alta no arranca hilos aquí."""

    def despachar(self, origen_id: str, *, tipo: str = "manual") -> bool:
        return True

    def cerrar(self) -> None:
        pass


class NotificadorSilencioso:
    """El canal real de F02 (composición): «entregar» es declarar disponibilidad web."""

    def entregar(self, aviso) -> None:
        return None


def _anclar_reloj_del_scheduler(reloj, monkeypatch):
    """El reloj del scheduler APScheduler real anclado al del fixture (mismo artefacto
    que test_programador_persistente.py): el vencimiento, su procesamiento y el misfire
    del executor se controlan sin esperar nada; el fondo de los ``datetime`` es la clase
    estándar para que el pickle del job store siga deserializándose."""

    class DateTimeControlado(datetime):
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
            return cls._base(datetime.fromtimestamp(timestamp, tz=tz))

    for modulo in (
        "apscheduler.schedulers.base",
        "apscheduler.triggers.interval",
        "apscheduler.executors.base",
    ):
        monkeypatch.setattr(f"{modulo}.datetime", DateTimeControlado)


class Montaje:
    """Un arranque completo sobre la BD compartida: scheduler real, programador, avisos
    y la app web — todo por los puertos reales, como hace la composición."""

    def __init__(self, ruta_bd, reloj) -> None:
        self.ruta_bd = ruta_bd
        self.reloj = reloj
        self.ejecutado = threading.Event()
        fabrica = lambda: Repositorio(ruta_bd, reloj=reloj.ahora)  # noqa: E731
        self.avisos = RepositorioAvisos(fabrica)
        self.almacen = AlmacenTrabajosSQLite(ruta_bd)
        self.scheduler = BackgroundScheduler(jobstores={"default": self.almacen}, timezone=UTC)
        self.trabajos = TrabajosApscheduler(self.scheduler, CLAVE, misfire_gracia=MISFIRE)
        self.gestor = Programador(
            repositorio_fabrica=fabrica,
            factoria_fuentes=lambda origen, repo: FuenteTablaHtml(
                tamano_maximo_fuente=1_000_000,
                user_agent="ingesta-datos-abiertos-e2e/0.1",
                catalogo=repo,
            ),
            trabajos=self.trabajos,
            clave_dependencias=CLAVE,
            avisos=self.avisos,
            notificador=NotificadorSilencioso(),
        )
        self.app = crear_app(
            origenes=RepositorioOrigenes(
                fabrica,
                inicio_programacion=lambda origen_id: self.trabajos.inicio_programacion(
                    id_trabajo(origen_id)
                ),
                avisos=self.avisos,
                notificador=NotificadorSilencioso(),
            ),
            ejecuciones=RepositorioEjecuciones(fabrica),
            carpetas=RepositorioCarpetas(fabrica),
            despachador=DespachadorFalso(),
            avisos=self.avisos,
        )
        # la señal de que un vencimiento corrió de verdad (el scheduler despacha al pool
        # y su evento llega desde allí): sin sleep y sin sondear la base
        self.scheduler.add_listener(
            lambda _evento: self.ejecutado.set(), EVENT_JOB_EXECUTED | EVENT_JOB_ERROR
        )

    def cliente(self) -> TestClient:
        return TestClient(self.app)

    def cerrar(self) -> None:
        """El orden único de B36: scheduler (esperando lo aceptado) y luego el almacén."""
        self.gestor.cerrar()
        self.almacen.close()


def _paginas_de(contenido: bytes):
    """El mock de la página: sirve `contenido` con su content-length real."""
    return Response(200, content=contenido, headers={"content-length": str(len(contenido))})


def test_p18_fallo_rotura_y_retraso_abren_un_aviso_por_episodio_y_persisten(
    tmp_path, reloj, monkeypatch, respx_mock
):
    _anclar_reloj_del_scheduler(reloj, monkeypatch)
    ruta_bd = tmp_path / "control.sqlite"
    with Repositorio(ruta_bd, reloj=reloj.ahora) as arranque:
        arranque.poner_configuracion("versiones_max", "5")
        arranque.poner_configuracion(CLAVE_UMBRAL_RETRASO, str(UMBRAL))
        arranque.poner_configuracion("frecuencia_minima", "60")
        arranque.poner_configuracion("frecuencia_maxima", "86400")
    with Repositorio(ruta_bd, reloj=reloj.ahora) as repo:
        origen = repo.crear_origen(
            "wikipedia_pib",
            "tabla_html",
            url=URL,
            configuracion_extraccion=DECLARADA,
            clave=("pais",),
            programacion_activa=True,
            frecuencia=str(CADENCIA),
        )
    respx_mock.get(URL_ROBOTS).mock(return_value=Response(404))
    url_mock = respx_mock.get(URL)

    montado = Montaje(ruta_bd, reloj)
    montado.gestor.iniciar()
    trabajo = id_trabajo(origen.id)
    t0 = reloj.momento
    assert montado.trabajos.inicio_programacion(trabajo) == t0  # la base del retraso

    def vencer(delta: timedelta = timedelta(seconds=CADENCIA)):
        """Procesa UN vencimiento del scheduler real: avanza al instante debido, procesa
        como su hilo y espera la señal de que la ejecución terminó (a tiempo, dentro de
        la gracia de misfire)."""
        montado.ejecutado.clear()
        reloj.avanzar(delta)
        montado.scheduler._process_jobs()
        assert montado.ejecutado.wait(timeout=5), "el vencimiento no ejecutó a tiempo"

    def ejecuciones():
        with Repositorio(ruta_bd, reloj=reloj.ahora) as repo:
            return repo.conexion.execute(
                "SELECT id, resultado, detalle_error FROM ejecucion WHERE origen_id = ?"
                " ORDER BY iniciada",
                (origen.id,),
            ).fetchall()

    # sin episodios: la sección existe y presenta sus dos estados vacíos
    url_mock.mock(return_value=_paginas_de(HTML))
    vencer()
    (primera,) = ejecuciones()
    assert primera["resultado"] == "ok_con_cambios"
    with montado.cliente() as client:
        r_vacio = client.get("/avisos")
        assert r_vacio.status_code == 200
        assert "No hay avisos abiertos." in r_vacio.text
        assert "Todavía no hay avisos registrados." in r_vacio.text

    # episodio 1 — fallo: la página responde 500; el aviso abre con la ejecución enlazada
    url_mock.mock(return_value=Response(500))
    vencer()
    (fallo_ejecucion,) = [e for e in ejecuciones() if e["resultado"] == "error"]
    (aviso_fallo,) = montado.avisos.avisos(origen.id)
    assert aviso_fallo.categoria == "fallo"
    assert aviso_fallo.ejecucion_id == fallo_ejecucion["id"]
    assert aviso_fallo.ocurrencias == 1 and aviso_fallo.cerrado_en is None

    # la repetición del fallo se absorbe en el mismo aviso: sin reaviso
    vencer()
    (aviso_fallo,) = montado.avisos.avisos(origen.id)
    assert aviso_fallo.ocurrencias == 2  # una fila, dos ocurrencias

    # recuperación: la ejecución correcta cierra UNA vez el episodio de fallo
    url_mock.mock(return_value=_paginas_de(HTML))
    vencer()
    cierre_fallo = reloj.momento
    (aviso_fallo,) = montado.avisos.avisos(origen.id)
    assert aviso_fallo.cerrado_en == cierre_fallo
    assert len(montado.avisos.avisos(origen.id)) == 1

    # episodio 2 — rotura estructural: la cabecera renombrada de la fixture alterada
    url_mock.mock(return_value=_paginas_de(ESTRUCTURA_ROTA))
    vencer()
    avisos = {a.categoria: a for a in montado.avisos.avisos(origen.id)}
    assert set(avisos) == {"fallo", "rotura_estructural"}
    rotura = avisos["rotura_estructural"]
    assert rotura.detalle is not None and rotura.detalle.startswith("ErrorEstructura:")
    assert rotura.cerrado_en is None and rotura.ejecucion_id is not None

    # y su recuperación cierra también una sola vez
    url_mock.mock(return_value=_paginas_de(HTML))
    vencer()
    avisos = montado.avisos.avisos(origen.id)
    assert len(avisos) == 2 and all(a.cerrado_en is not None for a in avisos)

    # episodio 3 — retraso: cadencia + umbral + 1 sin ejecución completada. El
    # vencimiento acumulado lo procesa el scheduler REAL: vencido hace más que la
    # gracia de misfire, se consume SIN ejecutar nada (next_run_time avanza)
    reloj.avanzar(timedelta(seconds=CADENCIA + UMBRAL + 1))
    ejecuciones_antes = len(ejecuciones())
    for _ in range(100):  # tope defensivo: cada pasada consume lo vencido
        if montado.scheduler.get_job(trabajo).next_run_time > reloj.momento:
            break
        montado.scheduler._process_jobs()
    else:
        raise AssertionError("los vencimientos del scheduler no avanzan")
    assert len(ejecuciones()) == ejecuciones_antes  # misfire: nada se ejecutó

    # el aviso NO está: la vigilancia solo corre al pedir la salud (mirar el panel)
    with montado.cliente() as client:
        r_antes = client.get("/avisos")
        assert r_antes.status_code == 200
        assert "Retraso" not in r_antes.text

        # al MIRAR el panel se mide la salud, se ve «Retrasado» y se abre el aviso
        r_origenes = client.get("/origenes")
        assert r_origenes.status_code == 200
        assert "Retrasado" in r_origenes.text

        r_avisos = client.get("/avisos")
        assert r_avisos.status_code == 200
        assert r_avisos.text.index("Retraso") < r_avisos.text.index("Historial de avisos")
        (fila_retraso,) = [f for f in r_avisos.text.split("<tr>") if "<td>Retraso</td>" in f]
        assert "/ejecuciones/" not in fila_retraso  # sin ejecución: sin enlace
        assert "<td>—</td>" in fila_retraso
    avisos = {a.categoria: a for a in montado.avisos.avisos(origen.id)}
    assert set(avisos) == {"fallo", "rotura_estructural", "retraso"}
    assert avisos["retraso"].ejecucion_id is None  # sin ejecución: sin enlace inventado

    # recuperación del retraso: el vencimiento siguiente corre a tiempo por el scheduler
    # real y su ejecución cierra el episodio una sola vez
    proximo = montado.scheduler.get_job(trabajo).next_run_time
    vencer(proximo - reloj.momento)
    assert len(ejecuciones()) == ejecuciones_antes + 1
    avisos = montado.avisos.avisos(origen.id)
    assert len(avisos) == 3 and all(a.cerrado_en is not None for a in avisos)
    montado.cerrar()  # orden único de B36: lo aceptado ya está resuelto

    # persistencia tras reiniciar: la misma SQLite, nada en memoria, y el retraso ya
    # cerrado no vuelve a abrirse aunque se mire el panel de nuevo
    reloj.avanzar(timedelta(seconds=10))  # aún dentro de la cadencia de la última prueba
    reiniciado = Montaje(ruta_bd, reloj)
    reiniciado.gestor.iniciar()
    with reiniciado.cliente() as client:
        r_origenes = client.get("/origenes")
        assert r_origenes.status_code == 200
        assert "Retrasado" not in r_origenes.text
        r_avisos = client.get("/avisos")
        assert r_avisos.status_code == 200
        assert "No hay avisos abiertos." in r_avisos.text
        assert r_avisos.text.count("<td>Fallo</td>") == 1
        assert r_avisos.text.count("<td>Rotura estructural</td>") == 1
        assert r_avisos.text.count("<td>Retraso</td>") == 1
    reiniciado.cerrar()
    assert [a.ocurrencias for a in reiniciado.avisos.avisos(origen.id)] == [1, 1, 2]
