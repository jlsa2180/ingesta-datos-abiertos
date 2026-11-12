# Programador B22 con scheduler y reloj falsos: disparo determinista, sin sleep.
# Comporta los criterios 2-7 de la tarjeta: id estable, idempotencia, reconciliación,
# compensación entre catálogo y job store, serializabilidad y aislamiento de fallos.
# Desde B58 también el disparo programado de avisos, con el `RepositorioAvisos` real
# sobre la SQLite del fixture.

import logging
import sqlite3
from datetime import datetime, timedelta

import pytest

from ingesta.almacenamiento import Repositorio, RepositorioAvisos
from ingesta.nucleo import (
    PREFIJO_TRABAJO,
    DependenciasEjecucion,
    Programador,
    dependencias_registradas,
    ejecutar_ingesta_programada,
    id_trabajo,
    registrar_dependencias,
)

CLAVE = "prueba-unitaria"


class FuenteDeFilas:
    """``Fuente`` falsa: devuelve siempre las filas que le dan (sin red)."""

    def __init__(self, filas: list[dict]) -> None:
        self._filas = filas

    def leer(self, origen):
        return iter(self._filas)


class TrabajosFalsos:
    """Doble de ``PuertoTrabajos``: altas en memoria con inicio de programación del reloj
    falso (el instante del alta, como ``start_date - intervalo`` del trigger real).

    ``disparar`` simula un vencimiento (una llamada, una ejecución; la política de coalescencia
    se comprueba sobre el trabajo real, no aquí) y traga la excepción como hace
    el scheduler real, que la registra por su log y sigue con los demás trabajos.
    """

    def __init__(self, reloj) -> None:
        self.reloj = reloj
        self.intervalos: dict[str, int] = {}
        self.inicios: dict[str, object] = {}
        self.fallar_al_añadir: set[str] = set()
        self.iniciado = False
        self.reanudado = False

    def start(self) -> None:
        self.iniciado = True

    def reanudar(self) -> None:
        self.reanudado = True

    def close(self) -> None:
        self.iniciado = False

    def añadir(self, id_trabajo: str, intervalo_segundos: int) -> None:
        if id_trabajo in self.fallar_al_añadir:
            raise RuntimeError(f"job store caído para {id_trabajo}")
        self.intervalos[id_trabajo] = intervalo_segundos
        self.inicios[id_trabajo] = self.reloj.ahora()  # el reemplazo renueva el inicio

    def quitar(self, id_trabajo: str) -> None:
        self.intervalos.pop(id_trabajo, None)
        self.inicios.pop(id_trabajo, None)

    def intervalo(self, id_trabajo: str) -> int | None:
        return self.intervalos.get(id_trabajo)

    def inicio_programacion(self, id_trabajo: str) -> datetime | None:
        # ausente o retirado (pausa del programador): sin inicio acreditado
        return self.inicios.get(id_trabajo)

    def ids(self) -> set[str]:
        return set(self.intervalos)

    def disparar(self, id_trabajo: str) -> None:
        try:
            ejecutar_ingesta_programada(CLAVE, id_trabajo.removeprefix(PREFIJO_TRABAJO))
        except Exception as error:
            logging.getLogger(__name__).warning("trabajo %s falló: %s", id_trabajo, error)


def programador(repo, fabrica_repo, trabajos, factoria=None, avisos=None, notificador=None):
    return Programador(
        repositorio_fabrica=fabrica_repo,
        factoria_fuentes=factoria or (lambda origen, repositorio: FuenteDeFilas([{"a": 1}])),
        trabajos=trabajos,
        clave_dependencias=CLAVE,
        avisos=avisos,
        notificador=notificador,
    )


@pytest.fixture
def repo(tmp_path, reloj):
    repositorio = Repositorio(tmp_path / "control.sqlite", reloj=reloj.ahora)
    repositorio.poner_configuracion("versiones_max", "5")
    repositorio.poner_configuracion("frecuencia_minima", "60")
    repositorio.poner_configuracion("frecuencia_maxima", "3600")
    with repositorio:
        yield repositorio


@pytest.fixture
def fabrica_repo(tmp_path, reloj):
    """Conexiones dedicadas sobre la misma BD del fixture ``repo`` (patrón de B36).

    El programador abre y cierra una conexión por operación y por ejecución; ninguna de
    ellas es la del fixture, que queda abierta para preparar y comprobar el estado.
    """
    return lambda: Repositorio(tmp_path / "control.sqlite", reloj=reloj.ahora)


@pytest.fixture
def trabajos(reloj):
    return TrabajosFalsos(reloj)


def crear_activo(repo, nombre="a", frecuencia="600"):
    return repo.crear_origen(
        nombre,
        "json_api",
        url="https://example.org",
        programacion_activa=True,
        frecuencia=frecuencia,
    )


# -- sincronización: un trabajo por origen activo, id estable, idempotencia


def test_sincronizar_crea_un_trabajo_por_activo_y_deja_al_inactivo_fuera(
    repo, fabrica_repo, trabajos
):
    a = crear_activo(repo, "a")
    b = crear_activo(repo, "b", "1200")
    repo.crear_origen("inactivo", "json_api")  # sin programacion_activa: sin trabajo

    resumen = programador(repo, fabrica_repo, trabajos).sincronizar()

    assert trabajos.ids() == {id_trabajo(a.id), id_trabajo(b.id)}
    assert trabajos.intervalo(id_trabajo(a.id)) == 600
    assert trabajos.intervalo(id_trabajo(b.id)) == 1200
    assert resumen.altas == (id_trabajo(a.id), id_trabajo(b.id))
    assert resumen.retiradas == ()
    assert resumen.descartadas == ()


def test_segunda_pasada_no_toca_los_trabajos_sin_cambio(repo, fabrica_repo, trabajos):
    origen = crear_activo(repo, "a")
    programador(repo, fabrica_repo, trabajos).sincronizar()
    inicio_antes = trabajos.inicios[id_trabajo(origen.id)]

    resumen = programador(repo, fabrica_repo, trabajos).sincronizar()

    assert resumen.altas == resumen.reprogramadas == resumen.retiradas == ()
    # conserva el inicio de la programación: la definición no cambió, no se reprograma
    assert trabajos.inicios[id_trabajo(origen.id)] == inicio_antes
    assert len(trabajos.ids()) == 1  # sin duplicados


def test_pausar_y_reactivar_mueven_el_trabajo_de_forma_idempotente(repo, fabrica_repo, trabajos):
    origen = crear_activo(repo, "a")
    gestor = programador(repo, fabrica_repo, trabajos)
    gestor.sincronizar()

    pausado = gestor.pausar(origen.id)
    assert pausado.programacion_activa is False
    assert trabajos.ids() == set()
    gestor.pausar(origen.id)  # idempotente
    assert trabajos.ids() == set()

    restaurado = gestor.reactivar(origen.id)
    assert restaurado.programacion_activa is True
    assert trabajos.intervalo(id_trabajo(origen.id)) == 600


def test_el_doble_del_puerto_acredita_el_inicio_de_programacion(
    repo, fabrica_repo, trabajos, reloj
):
    """B60, criterio 1 con el doble conforme al puerto nuevo: ausente no acredita nada,
    el alta fija el inicio en el instante del reloj, el disparo no lo mueve y reactivar
    tras una pausa lo renueva (la pausa del programador retira el trabajo)."""
    origen = crear_activo(repo, "a")
    gestor = programador(repo, fabrica_repo, trabajos)
    assert trabajos.inicio_programacion(id_trabajo(origen.id)) is None  # trabajo ausente

    gestor.iniciar()
    alta = reloj.momento
    assert trabajos.inicio_programacion(id_trabajo(origen.id)) == alta

    reloj.avanzar(timedelta(seconds=600))
    trabajos.disparar(id_trabajo(origen.id))
    assert trabajos.inicio_programacion(id_trabajo(origen.id)) == alta  # el disparo no lo mueve

    gestor.pausar(origen.id)
    assert trabajos.inicio_programacion(id_trabajo(origen.id)) is None  # retirado
    reloj.avanzar(timedelta(days=30))
    gestor.reactivar(origen.id)
    assert trabajos.inicio_programacion(id_trabajo(origen.id)) == reloj.momento  # renovado


def test_huerfanos_y_frecuencias_distintas_se_reconcilian(repo, fabrica_repo, trabajos):
    origen = crear_activo(repo, "a", "600")
    programador(repo, fabrica_repo, trabajos).sincronizar()
    trabajos.añadir("ingesta:fantasma", 60)  # trabajo sin origen (p. ej. origen eliminado)
    repo.cambiar_programacion(origen.id, programacion_activa=True, frecuencia="1200")

    resumen = programador(repo, fabrica_repo, trabajos).sincronizar()

    assert resumen.retiradas == ("ingesta:fantasma",)
    assert resumen.reprogramadas == (id_trabajo(origen.id),)
    assert trabajos.intervalo(id_trabajo(origen.id)) == 1200
    assert "ingesta:fantasma" not in trabajos.ids()


def test_activo_con_frecuencia_no_reconciliable_no_bloquea_a_los_demas(
    repo, fabrica_repo, trabajos
):
    bueno = crear_activo(repo, "bueno", "600")
    roto = crear_activo(repo, "roto", "diaria")  # forma no canónica (texto no decimal)
    gestor = programador(repo, fabrica_repo, trabajos)

    resumen = gestor.sincronizar()

    assert [origen for origen, _ in resumen.descartadas] == [roto.id]
    assert trabajos.ids() == {id_trabajo(bueno.id)}

    # si los límites cambian y dejan fuera a un activo ya programado, su trabajo se retira
    repo.poner_configuracion("frecuencia_minima", "700")
    resumen = gestor.sincronizar()
    assert trabajos.ids() == set()
    assert any(origen == bueno.id for origen, _ in resumen.descartadas)


# -- programar/pausar: validación previa y compensación (criterio 2)


def test_programar_valida_los_limites_antes_de_escribir_el_catalogo(repo, fabrica_repo, trabajos):
    origen = crear_activo(repo, "a")
    repo.cambiar_programacion(origen.id, programacion_activa=False, frecuencia=None)

    with pytest.raises(ValueError, match="límites vigentes"):
        programador(repo, fabrica_repo, trabajos).programar(
            origen.id, "10"
        )  # por debajo del mínimo

    vigente = repo.origen(origen.id)
    assert vigente.programacion_activa is False
    assert vigente.frecuencia is None
    assert trabajos.ids() == set()


def test_programar_persiste_canonica_y_crea_el_trabajo(repo, fabrica_repo, trabajos):
    origen = crear_activo(repo, "a")
    repo.cambiar_programacion(origen.id, programacion_activa=False, frecuencia=None)

    nuevo = programador(repo, fabrica_repo, trabajos).programar(origen.id, 120)

    assert nuevo.programacion_activa is True
    assert nuevo.frecuencia == "120"  # forma canónica, texto decimal
    assert trabajos.intervalo(id_trabajo(origen.id)) == 120


def test_si_el_job_store_falla_se_compensa_el_catalogo(repo, fabrica_repo, trabajos):
    origen = repo.crear_origen("a", "json_api", programacion_activa=False, frecuencia=None)
    trabajos.fallar_al_añadir.add(id_trabajo(origen.id))

    with pytest.raises(RuntimeError, match="job store caído"):
        programador(repo, fabrica_repo, trabajos).programar(origen.id, "600")

    vigente = repo.origen(origen.id)
    assert vigente.programacion_activa is False  # compensación: nada anunciado sin trabajo
    assert vigente.frecuencia is None
    assert trabajos.ids() == set()


def test_pausar_tambien_compensa_si_el_job_store_falla(repo, fabrica_repo, trabajos):
    origen = crear_activo(repo, "a")
    programador(repo, fabrica_repo, trabajos).sincronizar()

    def quitar_roto(id_trabajo):
        raise RuntimeError("job store caído")

    quitar_original = trabajos.quitar
    trabajos.quitar = quitar_roto
    try:
        with pytest.raises(RuntimeError):
            programador(repo, fabrica_repo, trabajos).pausar(origen.id)
    finally:
        trabajos.quitar = quitar_original

    vigente = repo.origen(origen.id)
    assert vigente.programacion_activa is True  # restaurado el estado previo


def test_reactivar_valida_la_frecuencia_guardada_contra_los_limites_hoy(
    repo, fabrica_repo, trabajos
):
    origen = crear_activo(repo, "a", "600")
    gestor = programador(repo, fabrica_repo, trabajos)
    gestor.sincronizar()
    gestor.pausar(origen.id)
    repo.poner_configuracion("frecuencia_minima", "700")

    with pytest.raises(ValueError, match="límites vigentes"):
        gestor.reactivar(origen.id)

    assert repo.origen(origen.id).programacion_activa is False  # sigue pausado, sin cambios
    assert trabajos.ids() == set()


# -- disparo: dependencias registradas, ejecución única, aislamiento (criterios 5-7)


def test_iniciar_registra_dependencias_arranca_reconcilia_y_reanuda(repo, fabrica_repo, trabajos):
    origen = crear_activo(repo, "a")
    gestor = programador(repo, fabrica_repo, trabajos)

    gestor.iniciar()

    assert trabajos.iniciado and trabajos.reanudado
    dependencias = dependencias_registradas(CLAVE)
    assert dependencias.repositorio_fabrica is fabrica_repo  # la fábrica del programador
    assert dependencias.factoria_fuentes is not None
    assert trabajos.ids() == {id_trabajo(origen.id)}


def test_sin_dependencias_registradas_el_error_lo_dice():
    with pytest.raises(KeyError, match="registrarlas"):
        dependencias_registradas("clave-que-no-existe")


def test_disparar_ejecuta_exactamente_una_ingesta_programada(repo, fabrica_repo, trabajos):
    origen = crear_activo(repo, "a")
    programador(repo, fabrica_repo, trabajos).iniciar()

    trabajos.disparar(id_trabajo(origen.id))

    filas = repo.conexion.execute(
        "SELECT tipo, resultado FROM ejecucion WHERE origen_id = ?", (origen.id,)
    ).fetchall()
    assert [(fila["tipo"], fila["resultado"]) for fila in filas] == [
        ("programada", "ok_con_cambios")
    ]  # una llamada al vencimiento, una ejecución (la coalescencia real: test de integración)


def test_fallo_de_la_factoria_queda_en_ejecucion_y_no_afecta_a_otros(repo, fabrica_repo, trabajos):
    bueno = crear_activo(repo, "bueno", "600")
    otro = repo.crear_origen("otro", "json_api", programacion_activa=True, frecuencia="600")

    def factoria(origen, repositorio):
        if origen.id == bueno.id:
            raise RuntimeError("conector roto")
        return FuenteDeFilas([{"a": 1}])

    gestor = programador(repo, fabrica_repo, trabajos, factoria=factoria)
    gestor.iniciar()

    trabajos.disparar(id_trabajo(bueno.id))  # falla: registrado, el trabajo sigue
    trabajos.disparar(id_trabajo(otro.id))  # los demás no se enteran

    filas = repo.conexion.execute(
        "SELECT origen_id, resultado FROM ejecucion ORDER BY origen_id"
    ).fetchall()
    assert {fila["origen_id"]: fila["resultado"] for fila in filas} == {
        bueno.id: "error",
        otro.id: "ok_con_cambios",
    }
    assert trabajos.ids() == {id_trabajo(bueno.id), id_trabajo(otro.id)}  # nadie perdió su trabajo


def test_origen_eliminado_lanza_y_la_reconciliacion_retira_el_huerfano(
    repo, fabrica_repo, trabajos
):
    origen = crear_activo(repo, "a")
    gestor = programador(repo, fabrica_repo, trabajos)
    gestor.iniciar()
    repo.conexion.execute("DELETE FROM origen WHERE id = ?", (origen.id,))

    with pytest.raises(KeyError):
        ejecutar_ingesta_programada(CLAVE, origen.id)  # sube al scheduler (log sin secretos)

    assert id_trabajo(origen.id) in trabajos.ids()  # un fallo no elimina el trabajo
    assert repo.conexion.execute("SELECT COUNT(*) FROM ejecucion").fetchone()[0] == 0
    gestor.sincronizar()
    assert trabajos.ids() == set()  # la reconciliación retira al huérfano


def test_registrar_dependencias_reemplaza_por_clave(repo):
    dependencias = DependenciasEjecucion(
        repositorio_fabrica=lambda: repo, factoria_fuentes=lambda o, r: None
    )
    registrar_dependencias(CLAVE, dependencias)
    assert dependencias_registradas(CLAVE) is dependencias


def test_si_la_reconciliacion_inicial_falla_el_puerto_no_queda_arrancado(
    repo, fabrica_repo, trabajos
):
    crear_activo(repo, "a")
    repo.conexion.execute("DELETE FROM configuracion WHERE clave = 'frecuencia_minima'")

    with pytest.raises(ValueError, match="frecuencia_minima"):
        programador(repo, fabrica_repo, trabajos).iniciar()

    assert trabajos.iniciado is False  # cerrado en el except: sin scheduler huérfano
    assert trabajos.reanudado is False


def test_si_la_compensacion_tambien_falla_sube_el_error_original(
    repo, fabrica_repo, trabajos, monkeypatch, caplog
):
    origen = repo.crear_origen("a", "json_api", programacion_activa=False, frecuencia=None)
    trabajos.fallar_al_añadir.add(id_trabajo(origen.id))

    gestor = programador(repo, fabrica_repo, trabajos)
    cambiar = Repositorio.cambiar_programacion
    llamadas = []

    def cambiar_y_romper(instancia, *args, **kwargs):
        llamadas.append(1)
        if len(llamadas) == 2:  # la segunda es la compensación (conexión dedicada)
            raise OSError("catálogo caído")
        return cambiar(instancia, *args, **kwargs)

    # B36: el programador usa conexiones dedicadas, así que el parche es de clase
    monkeypatch.setattr(Repositorio, "cambiar_programacion", cambiar_y_romper)
    with caplog.at_level(logging.ERROR), pytest.raises(RuntimeError, match="job store caído"):
        gestor.programar(origen.id, "600")

    assert any("compensación" in r.getMessage() for r in caplog.records)


# -- disparo de avisos tras la ingesta programada (B58) -------------------------------------


class NotificadorNulo:
    """Canal de prueba que siempre completa: registra los avisos que recibió."""

    def __init__(self) -> None:
        self.entregados: list[str] = []

    def entregar(self, aviso) -> None:
        self.entregados.append(aviso.id)


class PuertoAvisosBloqueado:
    """El ``RepositorioAvisos`` real envuelto para romper UN método, como con la base
    bloqueada (criterio 2 de B58): el fallo se inyecta sobre el adaptador real.
    ``llamadas`` cuenta cada invocación ANTES de romper (espía de B61), para afirmar
    que el método configurado como roto fue efectivamente invocado."""

    def __init__(self, base: RepositorioAvisos, metodo_roto: str) -> None:
        self._base = base
        self._metodo_roto = metodo_roto
        self.llamadas: dict[str, int] = dict.fromkeys(
            (
                "registrar_fallo",
                "registrar_recuperacion",
                "pendientes_de_entrega",
                "registrar_intento_entrega",
            ),
            0,
        )

    def _romper_si_toca(self, metodo: str) -> None:
        if metodo == self._metodo_roto:
            raise sqlite3.OperationalError("database is locked")

    def registrar_fallo(self, *args, **kwargs):
        self.llamadas["registrar_fallo"] += 1
        self._romper_si_toca("registrar_fallo")
        return self._base.registrar_fallo(*args, **kwargs)

    def registrar_recuperacion(self, *args, **kwargs):
        self.llamadas["registrar_recuperacion"] += 1
        self._romper_si_toca("registrar_recuperacion")
        return self._base.registrar_recuperacion(*args, **kwargs)

    def pendientes_de_entrega(self):
        self.llamadas["pendientes_de_entrega"] += 1
        self._romper_si_toca("pendientes_de_entrega")
        return self._base.pendientes_de_entrega()

    def registrar_intento_entrega(self, *args, **kwargs):
        self.llamadas["registrar_intento_entrega"] += 1
        self._romper_si_toca("registrar_intento_entrega")
        return self._base.registrar_intento_entrega(*args, **kwargs)


def test_la_ingesta_programada_correcta_cierra_el_aviso_abierto_y_lo_entrega(
    repo, fabrica_repo, trabajos, reloj
):
    """Recuperación (criterio 1 de B58): un ``fallo`` abierto se cierra una sola vez tras
    una ejecución correcta, y la entrega de lo pendiente queda registrada."""
    origen = crear_activo(repo, "a")
    puerto = RepositorioAvisos(fabrica_repo)
    abierto = puerto.registrar_fallo(origen.id, "fallo", detalle="timeout")
    reloj.avanzar(timedelta(minutes=10))
    notificador = NotificadorNulo()
    programador(repo, fabrica_repo, trabajos, avisos=puerto, notificador=notificador).iniciar()

    trabajos.disparar(id_trabajo(origen.id))

    filas = repo.conexion.execute(
        "SELECT resultado FROM ejecucion WHERE origen_id = ?", (origen.id,)
    ).fetchall()
    assert [fila["resultado"] for fila in filas] == ["ok_con_cambios"]
    (cerrado,) = puerto.avisos(origen_id=origen.id)
    assert cerrado.id == abierto.id
    assert cerrado.cerrado_en == reloj.momento  # la recuperación queda registrada
    assert notificador.entregados == [abierto.id]  # lo pendiente se entregó al disparar
    assert cerrado.estado_entrega == "entregado"


def test_la_ingesta_programada_fallida_abre_el_aviso_con_la_ejecucion_enlazada(
    repo, fabrica_repo, trabajos
):
    origen = crear_activo(repo, "a")

    def factoria(origen, repositorio):
        raise RuntimeError("conector roto")

    puerto = RepositorioAvisos(fabrica_repo)
    programador(
        repo,
        fabrica_repo,
        trabajos,
        factoria=factoria,
        avisos=puerto,
        notificador=NotificadorNulo(),
    ).iniciar()

    trabajos.disparar(id_trabajo(origen.id))

    (aviso,) = puerto.avisos(origen_id=origen.id)
    assert aviso.categoria == "fallo"  # "RuntimeError: conector roto" no es estructural
    assert aviso.detalle == "RuntimeError: conector roto"
    assert aviso.cerrado_en is None  # abierto: un aviso basta hasta la recuperación
    ejecucion = repo.conexion.execute(
        "SELECT id, resultado FROM ejecucion WHERE origen_id = ?", (origen.id,)
    ).fetchone()
    assert (aviso.ejecucion_id, ejecucion["resultado"]) == (ejecucion["id"], "error")


# Solo combinaciones ALCANZABLES (refuerzo de B61 sobre los hallazgos 1-2 de la ronda 1
# de B58): con ejecución fallida la regla registra el fallo y jamás llama a
# `registrar_recuperacion`; con ejecución correcta cierra recuperaciones y jamás llama a
# `registrar_fallo`. Antes de disparar se siembra un aviso abierto, para que la entrega
# pendiente haga alcanzables `pendientes_de_entrega` y `registrar_intento_entrega`.
COMBINACIONES_ALCANZABLES = [
    pytest.param("registrar_fallo", False, id="fallo-error"),
    pytest.param("pendientes_de_entrega", False, id="pendientes-error"),
    pytest.param("registrar_intento_entrega", False, id="intento-error"),
    pytest.param("registrar_recuperacion", True, id="recuperacion-ok"),
    pytest.param("pendientes_de_entrega", True, id="pendientes-ok"),
    pytest.param("registrar_intento_entrega", True, id="intento-ok"),
]


@pytest.mark.parametrize(("metodo", "correcta"), COMBINACIONES_ALCANZABLES)
def test_un_fallo_del_puerto_al_disparar_conserva_el_resultado_cerrado(
    repo, fabrica_repo, trabajos, metodo, correcta
):
    """Criterio 2 de B58 en el disparo programado: SQLite bloqueada en el puerto —al
    registrar, consultar pendientes o registrar el intento— conserva el ``ok_*``/``error``
    ya persistido, sin segundo cierre ni excepción al scheduler."""
    origen = crear_activo(repo, "a")

    def factoria(origen_llamado, repositorio):
        if not correcta:
            raise RuntimeError("conector roto")
        return FuenteDeFilas([{"a": 1}])

    esperado = "ok_con_cambios" if correcta else "error"
    base = RepositorioAvisos(fabrica_repo)
    base.registrar_fallo(origen.id, "fallo", detalle="timeout")  # pendiente que entregar
    puerto = PuertoAvisosBloqueado(base, metodo)
    programador(
        repo,
        fabrica_repo,
        trabajos,
        factoria=factoria,
        avisos=puerto,
        notificador=NotificadorNulo(),
    ).iniciar()

    trabajos.disparar(id_trabajo(origen.id))  # traga el fallo del puerto como el scheduler

    filas = repo.conexion.execute(
        "SELECT resultado FROM ejecucion WHERE origen_id = ?", (origen.id,)
    ).fetchall()
    assert [fila["resultado"] for fila in filas] == [esperado]  # una ejecución, intacta
    assert puerto.llamadas[metodo] >= 1  # el método roto fue invocado: nada pasa en vacío
