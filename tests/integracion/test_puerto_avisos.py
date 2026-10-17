# RepositorioAvisos (B54) sobre SQLite real en disco, con reloj inyectado y sin red:
# creación, repetición deduplicada por transición, cierre único por recuperación,
# historial, evidencia saneada al persistir, entrega y reintento en la misma fila, y la
# migración 4 aplicándose sobre una base existente y sobreviviendo al reinicio.

import sqlite3
from datetime import timedelta

import pytest
from ayudas import origen_simple

from ingesta.almacenamiento import MIGRACIONES, Repositorio, RepositorioAvisos
from ingesta.catalogo import AvisoConsulta, ErrorAviso, PuertoAvisos, entregar_pendientes


class NotificadorFalso:
    """Canal de prueba: falla las primeras N entregas y registra las que completó."""

    def __init__(self, fallos: int = 0) -> None:
        self.fallos_restantes = fallos
        self.entregados: list[str] = []

    def entregar(self, aviso: AvisoConsulta) -> None:
        if self.fallos_restantes > 0:
            self.fallos_restantes -= 1
            raise RuntimeError("el canal de prueba está caído")
        self.entregados.append(aviso.id)


@pytest.fixture
def fabrica(tmp_path, reloj):
    ruta = tmp_path / "control.sqlite"
    with Repositorio(ruta, reloj=reloj.ahora) as arranque:
        arranque.poner_configuracion("versiones_max", "5")  # retención global (NFR6)
    return lambda: Repositorio(ruta, reloj=reloj.ahora)


@pytest.fixture
def puerto(fabrica):
    repositorio = RepositorioAvisos(fabrica)
    assert isinstance(repositorio, PuertoAvisos)  # implementa el protocolo del catálogo
    return repositorio


@pytest.fixture
def origen(fabrica):
    with fabrica() as repo:
        return origen_simple(repo, "Población")


def test_un_fallo_abre_un_aviso_unico_pendiente_de_entrega(puerto, origen, reloj):
    aviso = puerto.registrar_fallo(origen.id, "fallo", detalle="timeout", ejecucion_id="ej-1")
    assert isinstance(aviso, AvisoConsulta)
    assert (aviso.origen_id, aviso.categoria, aviso.detalle) == (origen.id, "fallo", "timeout")
    assert aviso.ejecucion_id == "ej-1"
    assert aviso.ocurrencias == 1
    assert aviso.primera_ocurrencia == aviso.ultima_ocurrencia == reloj.momento
    assert aviso.cerrado_en is None  # abierto
    assert aviso.estado_entrega == "pendiente"
    assert (aviso.intentos_entrega, aviso.ultimo_intento_entrega) == (0, None)
    assert puerto.avisos() == [aviso]  # el puerto devuelve el DTO congelado, no filas


def test_la_categoria_invalida_se_rechaza_antes_de_escribir_nada(puerto, origen):
    with pytest.raises(ErrorAviso) as error:
        puerto.registrar_fallo(origen.id, "recuperacion")
    assert error.value.codigo == "avisos_error_categoria"
    assert puerto.avisos() == []
    with pytest.raises(ErrorAviso):
        puerto.registrar_recuperacion(origen.id, "error")
    assert puerto.avisos() == []


def test_un_origen_inexistente_es_el_keyerror_estable_del_catalogo(puerto):
    with pytest.raises(KeyError):
        puerto.registrar_fallo("origen-fantasma", "fallo")
    with pytest.raises(KeyError):
        puerto.registrar_recuperacion("origen-fantasma", "fallo")
    with pytest.raises(KeyError):
        puerto.avisos(origen_id="origen-fantasma")


def test_el_detalle_se_persiste_ya_saneado_sin_secretos(puerto, origen, fabrica):
    puerto.registrar_fallo(
        origen.id,
        "rotura_estructural",
        detalle="ErrorEstructura: la cabecera cambió en https://u:secreto@ejemplo.test/api?token=abc123",
    )
    (aviso,) = puerto.avisos()
    assert aviso.detalle == ("ErrorEstructura: la cabecera cambió en https://ejemplo.test/api")
    with fabrica() as repo:  # la fila cruda del plano de control tampoco los guarda
        fila = repo.conexion.execute("SELECT detalle FROM aviso").fetchone()
        assert "secreto" not in fila["detalle"]
        assert "abc123" not in fila["detalle"]


def test_un_fallo_repetido_se_absorbe_sin_reaviso(puerto, origen, reloj):
    primero = puerto.registrar_fallo(origen.id, "fallo", detalle="timeout")
    reloj.avanzar(timedelta(minutes=10))
    segundo = puerto.registrar_fallo(origen.id, "fallo", detalle="ahora 502")

    assert segundo.id == primero.id  # deduplicación por transición: un aviso por episodio
    assert segundo.ocurrencias == 2
    assert segundo.ultima_ocurrencia == reloj.momento
    assert segundo.ultima_ocurrencia > primero.ultima_ocurrencia
    assert segundo.primera_ocurrencia == primero.primera_ocurrencia  # el episodio no se mueve
    assert segundo.detalle == "ahora 502"  # evidencia de la ocurrencia más reciente
    assert len(puerto.avisos()) == 1


def test_la_absorcion_no_reabre_la_entrega_de_un_aviso_ya_entregado(puerto, origen):
    aviso = puerto.registrar_fallo(origen.id, "fallo")
    puerto.registrar_intento_entrega(aviso.id, entregado=True)

    repetido = puerto.registrar_fallo(origen.id, "fallo", detalle="otra vez")

    assert repetido.ocurrencias == 2
    assert repetido.estado_entrega == "entregado"  # sin reaviso mientras continúa abierto
    assert puerto.pendientes_de_entrega() == []


def test_categorias_y_origenes_distintos_no_comparten_aviso(puerto, origen, fabrica):
    with fabrica() as repo:
        otro = origen_simple(repo, "Clima")

    a = puerto.registrar_fallo(origen.id, "fallo")
    b = puerto.registrar_fallo(origen.id, "retraso")
    c = puerto.registrar_fallo(otro.id, "fallo")

    assert len({a.id, b.id, c.id}) == 3
    assert [(a.origen_id, a.categoria), (b.origen_id, b.categoria), (c.origen_id, c.categoria)] == [
        (origen.id, "fallo"),
        (origen.id, "retraso"),
        (otro.id, "fallo"),
    ]


def test_la_recuperacion_cierra_una_vez_y_queda_registrada(puerto, origen, reloj):
    puerto.registrar_fallo(origen.id, "fallo")

    reloj.avanzar(timedelta(hours=1))
    cerrado = puerto.registrar_recuperacion(origen.id, "fallo")

    assert cerrado is not None
    assert cerrado.cerrado_en == reloj.momento  # la recuperación queda registrada
    reloj.avanzar(timedelta(hours=1))
    assert puerto.registrar_recuperacion(origen.id, "fallo") is None  # no hay segunda

    (aviso,) = puerto.avisos()
    assert aviso.cerrado_en == cerrado.cerrado_en  # el cierre no se reescribe


def test_sin_aviso_abierto_no_hay_recuperacion_fantasma(puerto, origen):
    assert puerto.registrar_recuperacion(origen.id, "fallo") is None
    assert puerto.registrar_recuperacion(origen.id, "retraso") is None
    assert puerto.avisos() == []


def test_tras_recuperar_un_fallo_nuevo_abre_otro_episodio(puerto, origen, reloj):
    primero = puerto.registrar_fallo(origen.id, "fallo")
    puerto.registrar_recuperacion(origen.id, "fallo")
    reloj.avanzar(timedelta(days=1))

    segundo = puerto.registrar_fallo(origen.id, "fallo")

    assert segundo.id != primero.id  # episodio nuevo, historial conservado
    assert segundo.ocurrencias == 1
    assert segundo.cerrado_en is None
    historial = puerto.avisos()
    assert len(historial) == 2
    assert historial[0].id == segundo.id  # más reciente primero


def test_avisos_de_un_origen_filtran_su_historial(puerto, origen, fabrica):
    with fabrica() as repo:
        otro = origen_simple(repo, "Clima")
    puerto.registrar_fallo(origen.id, "fallo")
    puerto.registrar_fallo(otro.id, "retraso")

    solo_origen = puerto.avisos(origen_id=origen.id)

    assert [a.origen_id for a in solo_origen] == [origen.id]
    assert [a.categoria for a in solo_origen] == ["fallo"]


def test_entregar_pendientes_con_el_repositorio_real_y_notificador_falso(puerto, origen, reloj):
    aviso = puerto.registrar_fallo(origen.id, "fallo")

    primera = entregar_pendientes(puerto, NotificadorFalso(fallos=1))

    (fallido,) = primera
    assert fallido.estado_entrega == "fallida"  # no perdido: sigue para reintento
    assert fallido.intentos_entrega == 1
    assert fallido.ultimo_intento_entrega == reloj.momento

    reloj.avanzar(timedelta(minutes=5))
    segunda = entregar_pendientes(puerto, NotificadorFalso())

    (entregado,) = segunda
    assert entregado.id == aviso.id
    assert entregado.estado_entrega == "entregado"
    assert entregado.intentos_entrega == 2
    assert entregado.ultimo_intento_entrega == reloj.momento
    assert puerto.pendientes_de_entrega() == []  # el entregado no vuelve


def test_el_intento_de_entrega_solo_toca_la_misma_fila(puerto, origen):
    aviso = puerto.registrar_fallo(origen.id, "fallo")
    otro = puerto.registrar_fallo(origen.id, "retraso")

    actualizado = puerto.registrar_intento_entrega(aviso.id, entregado=False)

    assert actualizado.estado_entrega == "fallida"
    intacto = {a.id: a for a in puerto.avisos()}[otro.id]
    assert (intacto.estado_entrega, intacto.intentos_entrega) == ("pendiente", 0)


def test_el_intento_de_entrega_de_un_aviso_inexistente_es_keyerror(puerto):
    with pytest.raises(KeyError):
        puerto.registrar_intento_entrega("aviso-fantasma", entregado=True)


def test_el_esquema_impide_dos_abiertos_de_la_misma_pareja(fabrica, origen):
    with fabrica() as repo:
        repo.conexion.execute(
            "INSERT INTO aviso (id, origen_id, categoria, primera_ocurrencia, "
            "ultima_ocurrencia, ocurrencias) VALUES ('x1', ?, 'fallo', 't', 't', 1)",
            (origen.id,),
        )
        with pytest.raises(sqlite3.IntegrityError):  # el índice único parcial de la migración 4
            repo.conexion.execute(
                "INSERT INTO aviso (id, origen_id, categoria, primera_ocurrencia, "
                "ultima_ocurrencia, ocurrencias) VALUES ('x2', ?, 'fallo', 't', 't', 1)",
                (origen.id,),
            )


def test_los_avisos_sobreviven_al_cerrar_y_reabrir_la_base(puerto, fabrica, origen, reloj):
    creado = puerto.registrar_fallo(origen.id, "retraso", detalle="sin ejecutar desde hace días")
    reloj.avanzar(timedelta(minutes=30))
    puerto.registrar_fallo(origen.id, "retraso")
    puerto.registrar_intento_entrega(creado.id, entregado=False)

    # cada llamada del puerto abre y cierra su propia conexión sobre el mismo fichero:
    # consultar de nuevo ya es reapertura
    (aviso,) = puerto.avisos()

    assert aviso.id == creado.id
    assert aviso.ocurrencias == 2
    assert aviso.estado_entrega == "fallida"  # el reintento pendiente también sobrevive
    assert aviso.ultima_ocurrencia == reloj.momento


def test_la_migracion_4_se_aplica_sobre_una_base_existente(tmp_path, reloj):
    ruta = tmp_path / "control.sqlite"
    conexion = sqlite3.connect(ruta, isolation_level=None)
    conexion.execute(
        "CREATE TABLE _migracion (version INTEGER PRIMARY KEY, aplicada TEXT NOT NULL)"
    )
    for version, sentencias in MIGRACIONES:  # una base que se quedó en la versión 3
        if version >= 4:
            break
        for sentencia in sentencias:
            conexion.execute(sentencia)
        conexion.execute(
            "INSERT INTO _migracion (version, aplicada) VALUES (?, '2026-01-01T00:00:00+00:00')",
            (version,),
        )
    # la v3 no está vacía (hallazgo 2 de la revisión de B54): un destino, un origen y una
    # ejecución cerrada que deben cruzar la migración 4 con ids y datos intactos
    conexion.execute(
        "INSERT INTO destino (id, nombre, tipo) VALUES ('dest-1', 'Datos abiertos', 'csv')"
    )
    conexion.execute(
        "INSERT INTO origen (id, nombre, tipo, url, destino_id, creado_en, actualizado_en) "
        "VALUES ('orig-1', 'Población', 'json_api', 'https://ejemplo.test/datos', 'dest-1', "
        "'2026-01-01T00:00:00+00:00', '2026-01-01T00:00:00+00:00')"
    )
    conexion.execute(
        "INSERT INTO ejecucion (id, origen_id, tipo, iniciada, terminada, duracion_ms, "
        "resultado, detalle_error) VALUES ('ejec-1', 'orig-1', 'manual', "
        "'2026-01-01T00:00:00+00:00', '2026-01-01T00:00:05+00:00', 5000, 'error', "
        "'RuntimeError: boom')"
    )
    with pytest.raises(sqlite3.OperationalError):
        conexion.execute("SELECT 1 FROM aviso")  # aún sin la tabla de avisos
    conexion.close()

    with Repositorio(ruta, reloj=reloj.ahora) as repo:  # reabrir aplica la 4 y ya no falla
        versiones = [
            fila["version"] for fila in repo.conexion.execute("SELECT version FROM _migracion")
        ]
        assert sorted(versiones) == [v for v, _ in MIGRACIONES]
        repo.conexion.execute("SELECT 1 FROM aviso")
        assert repo.configuracion("versiones_max") is None  # lo existente sigue intacto
        destino = repo.destino("dest-1")  # ids y datos conservados
        assert (destino.nombre, destino.tipo) == ("Datos abiertos", "csv")
        origen = repo.origen("orig-1")
        assert (origen.nombre, origen.tipo, origen.url, origen.destino_id) == (
            "Población",
            "json_api",
            "https://ejemplo.test/datos",
            "dest-1",
        )
        ejecucion = repo.conexion.execute(
            "SELECT resultado, detalle_error, duracion_ms FROM ejecucion WHERE id = 'ejec-1'"
        ).fetchone()
        assert (ejecucion["resultado"], ejecucion["detalle_error"]) == (
            "error",
            "RuntimeError: boom",
        )
        assert ejecucion["duracion_ms"] == 5000

        # el puerto de avisos abre y consulta sobre ese origen (criterio 5 de B58) sin
        # tocar la ejecución cerrada que queda como evidencia enlazada
        avisos = RepositorioAvisos(lambda: Repositorio(ruta, reloj=reloj.ahora))
        aviso = avisos.registrar_fallo("orig-1", "fallo", detalle="timeout", ejecucion_id="ejec-1")
        (consultado,) = avisos.avisos(origen_id="orig-1")
        assert consultado.id == aviso.id
        assert (consultado.origen_id, consultado.categoria, consultado.ejecucion_id) == (
            "orig-1",
            "fallo",
            "ejec-1",
        )
        tras_el_aviso = repo.conexion.execute(
            "SELECT resultado, detalle_error FROM ejecucion WHERE id = 'ejec-1'"
        ).fetchone()
        assert (tras_el_aviso["resultado"], tras_el_aviso["detalle_error"]) == (
            "error",
            "RuntimeError: boom",
        )  # la ejecución no se modifica

    with Repositorio(ruta, reloj=reloj.ahora) as repo:  # y es idempotente al reabrir otra vez
        de_nuevo = [
            fila["version"] for fila in repo.conexion.execute("SELECT version FROM _migracion")
        ]
        assert sorted(de_nuevo) == sorted(versiones)
