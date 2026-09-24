# El plano de control: migraciones versionadas en WAL, entidades persistidas y destino por defecto.

from datetime import timedelta

import pytest
from ayudas import origen_simple, version_de

from ingesta.almacenamiento import (
    MIGRACIONES,
    Repositorio,
    abrir_destino,
    normalizar_identificador,
    publicar_version,
    tabla_datos,
    tabla_historico,
)


def test_migraciones_en_wal_son_idempotentes(tmp_path):
    ruta = tmp_path / "control.sqlite"
    with Repositorio(ruta) as primera:
        versiones = [
            f["version"] for f in primera.conexion.execute("SELECT version FROM _migracion")
        ]
        assert primera.conexion.execute("PRAGMA journal_mode").fetchone()[0] == "wal"
    with Repositorio(ruta) as segunda:
        al_reabrir = [
            f["version"] for f in segunda.conexion.execute("SELECT version FROM _migracion")
        ]
    esperadas = [version for version, _ in MIGRACIONES]
    assert versiones == al_reabrir == esperadas


def test_crea_exactamente_un_destino_sqlite_interna_por_defecto(repo):
    por_defecto = repo.destino_por_defecto()
    assert (por_defecto.tipo, por_defecto.por_defecto) == ("sqlite_interna", True)
    conteo = repo.conexion.execute(
        "SELECT COUNT(*) AS n FROM destino WHERE por_defecto = 1 OR tipo = 'sqlite_interna'"
    ).fetchone()
    assert conteo["n"] == 1


def test_persiste_las_entidades_del_modelo(repo):
    carpeta = repo.crear_carpeta("Economía")
    destino = repo.crear_destino(
        "Exportación local", "csv", configuracion={"carpeta": "/tmp/export"}
    )
    origen = repo.crear_origen(
        "worldbank",
        "json_api",
        url="https://api.worldbank.org/v2",
        descripcion="Indicadores",
        carpeta_id=carpeta.id,
        configuracion_extraccion={"pagina": "tamaño"},
        programacion_activa=True,
        frecuencia="daily",
        politica_versiones="historico",
        cortesia={"rate_limit": 100, "timeout": 30, "reintentos": 3},
        destino_id=destino.id,
        clave=["pais", "anio"],
        versiones_max=4,
    )
    campo = repo.crear_campo(
        origen.id, "poblacion", "Población", tipo_dato="entero", ruta_extraccion="$.valor"
    )
    ejecucion = repo.iniciar_ejecucion(origen.id, "programada")
    repo.poner_configuracion("versiones_max", "3")

    assert (origen.carpeta_id, origen.destino_id, origen.clave, origen.versiones_max) == (
        carpeta.id,
        destino.id,
        ("pais", "anio"),
        4,
    )
    assert repo.origen(origen.id).cortesia["timeout"] == 30
    assert repo.campo(campo.id).nombre_visible == "Población"
    assert [c.nombre_tecnico for c in repo.campos_de(origen.id)] == ["poblacion"]
    assert repo.configuracion("versiones_max") == "3"

    cerrada = repo.cerrar_ejecucion(ejecucion.id, "ok_con_cambios", filas_nuevas=2)
    assert (cerrada.terminada == repo.ahora(), cerrada.duracion_ms is not None) == (True, True)
    assert repo.ejecucion(ejecucion.id).resultado == "ok_con_cambios"


def test_rechaza_politica_origen_y_tipo_destino_invalidos(repo):
    with pytest.raises(ValueError, match="Política"):
        repo.crear_origen("malo", "json_api", politica_versiones="todo")
    with pytest.raises(ValueError, match="Tipo de destino"):
        repo.crear_destino("malo", "nas")
    with pytest.raises(ValueError, match="nombre"):
        repo.crear_origen("", "json_api")


def test_versiones_max_del_origen_pisa_la_global(repo):
    repo.poner_configuracion("versiones_max", "2")
    con_override = origen_simple(repo, "con_override", versiones_max=7)
    sin_override = origen_simple(repo, "sin_override")
    assert repo.versiones_max_de(con_override.id) == 7
    assert repo.versiones_max_de(sin_override.id) == 2
    sin_ninguna = origen_simple(repo, "sin_ninguna")
    repo.conexion.execute("DELETE FROM configuracion WHERE clave = 'versiones_max'")
    with pytest.raises(ValueError, match="versiones_max"):
        repo.versiones_max_de(sin_ninguna.id)


def test_registrar_version_marca_la_anterior_y_reemplaza_el_estado(repo, reloj):
    origen = origen_simple(repo)
    destino_interno = abrir_destino(repo.destino(origen.destino_id), repo)
    publicar_version(
        repo, destino_interno, version_de(origen, "v1", ("pais", "poblacion"), ["es", "fr"])
    )
    reloj.avanzar(timedelta(minutes=1))
    publicar_version(
        repo, destino_interno, version_de(origen, "v2", ("pais", "poblacion"), ["fr", "de"])
    )

    versiones = repo.versiones(origen.id)  # de más antigua a más reciente
    assert [v.hash_archivo for v in versiones] == ["hash-v1", "hash-v2"]
    assert [v.vigente for v in versiones] == [False, True]
    vigente = repo.version_vigente(origen.id)
    assert vigente.id == versiones[1].id
    assert set(repo.estado_fila(origen.id)) == {"fr", "de"}
    assert repo.estado_fila(origen.id)["de"] == ("h-de", vigente.id)
    assert versiones[0].n_filas == 2
    assert versiones[0].ubicacion == tabla_datos(origen.nombre)


def test_normalizar_identificador_valida_y_convierte():
    assert normalizar_identificador("Año Fiscal 2024") == "ano_fiscal_2024"
    assert normalizar_identificador("  nación;-- ") == "nacion"
    with pytest.raises(ValueError):
        normalizar_identificador("///")
    with pytest.raises(ValueError):
        normalizar_identificador(123)  # type: ignore[arg-type]


def test_nombre_de_origen_hostil_no_inyecta_sql(repo):
    origen = origen_simple(repo, 'Origen"; DROP TABLE origen;--')
    destino_interno = abrir_destino(repo.destino(origen.destino_id), repo)
    avisos = publicar_version(repo, destino_interno, version_de(origen, "v1", ("pais",), ["es"]))
    assert avisos == []
    nombres = [
        f["name"]
        for f in repo.conexion.execute(
            "SELECT name FROM pragma_table_info(?)", (tabla_datos(origen.nombre),)
        )
    ]
    assert nombres == ["_clave", "_hash", "_version", "pais"]
    filas = repo.conexion.execute(f'SELECT * FROM "{tabla_datos(origen.nombre)}"').fetchall()
    assert len(filas) == 1 and filas[0]["_clave"] == "es"
    origen_sanidad = repo.conexion.execute("SELECT COUNT(*) AS n FROM origen").fetchone()
    assert origen_sanidad["n"] == 1  # la tabla «origen» sobrevivió al intento de inyección


def test_rechaza_origenes_cuya_forma_normalizada_ya_existe(repo):
    año = origen_simple(repo, "Año")
    carpeta = repo.crear_destino("Carpeta", "csv", configuracion={"carpeta": "/tmp/export"})
    origen_simple(repo, "Máquina", destino_id=carpeta.id)

    with pytest.raises(ValueError, match="colisiona"):  # sqlite: misma tabla datos_ano
        repo.crear_origen("ano", "json_api")
    with pytest.raises(ValueError, match="colisiona"):  # csv: misma carpeta maquina/
        repo.crear_origen("maquina", "json_api", destino_id=carpeta.id)
    with pytest.raises(ValueError, match="colisiona"):
        repo.crear_origen("AÑO", "json_api")

    assert repo.origen(año.id).nombre == "Año"  # el primero no se vio afectado
    assert repo.conexion.execute("SELECT COUNT(*) AS n FROM origen").fetchone()["n"] == 2


def test_aislamiento_entre_origenes_parecidos_en_ambos_destinos(tmp_path, repo):
    COLUMNAS = ("pais", "poblacion")
    carpeta = repo.crear_destino(
        "Carpeta", "csv", configuracion={"carpeta": str(tmp_path / "datos")}
    )
    singular = origen_simple(repo, "Año")  # tabla datos_ano
    plural = origen_simple(repo, "Años")  # tabla datos_anos
    canon = origen_simple(repo, "Cañón", destino_id=carpeta.id)  # carpeta canon/
    canones = origen_simple(repo, "cañones", destino_id=carpeta.id)  # carpeta canones/

    for origen, clave in ((singular, "es"), (plural, "fr"), (canon, "it"), (canones, "de")):
        destino = abrir_destino(repo.destino(origen.destino_id), repo)
        publicar_version(repo, destino, version_de(origen, f"v-{clave}", COLUMNAS, [clave]))

    # cada uno escribe y lee en su tabla y en su carpeta; publicar uno no borra al otro
    assert {
        f["_clave"] for f in repo.conexion.execute(f'SELECT * FROM "{tabla_datos("Año")}"')
    } == {"es"}
    assert {
        f["_clave"] for f in repo.conexion.execute(f'SELECT * FROM "{tabla_datos("Años")}"')
    } == {"fr"}
    assert set(repo.estado_fila(singular.id)) == {"es"}
    assert set(repo.estado_fila(plural.id)) == {"fr"}
    assert (tmp_path / "datos" / "canon" / "vigente.csv").read_text(encoding="utf-8").splitlines()[
        1:
    ] == ["pais-it,poblacion-it"]
    lineas_canones = (
        (tmp_path / "datos" / "canones" / "vigente.csv").read_text(encoding="utf-8").splitlines()
    )
    assert lineas_canones[1:] == ["pais-de,poblacion-de"]


def test_rechaza_origen_que_ocuparia_la_historica_de_otro_publicado(repo):
    # orden 1: «x» (histórico) ya publicó y su tabla histórica es datos_x__historico
    base = origen_simple(repo, "x", politica="historico")
    destino_interno = abrir_destino(repo.destino(base.destino_id), repo)
    publicar_version(repo, destino_interno, version_de(base, "v1", ("pais",), ["es", "fr"]))
    historica = tabla_historico(base.nombre)

    # crear «x__historico» ocuparía esa misma tabla como vigente: rechazado
    with pytest.raises(ValueError, match="colisiona"):
        origen_simple(repo, "x__historico")

    # el histórico publicado de «x» queda intacto y el intruso no existe en el plano
    assert {f["_clave"] for f in repo.conexion.execute(f'SELECT * FROM "{historica}"')} == {
        "es",
        "fr",
    }
    assert set(repo.estado_fila(base.id)) == {"es", "fr"}
    assert repo.conexion.execute("SELECT COUNT(*) AS n FROM origen").fetchone()["n"] == 1
    publicar_version(repo, destino_interno, version_de(base, "v2", ("pais",), ["de"]))
    assert set(repo.estado_fila(base.id)) == {"de"}  # «x» sigue publicando con normalidad


def test_rechaza_origen_cuya_historica_ocuparia_la_tabla_de_otro_publicado(repo):
    # orden 2: primero existe y publica «x__historico»…
    publicado = origen_simple(repo, "x__historico")
    destino_interno = abrir_destino(repo.destino(publicado.destino_id), repo)
    publicar_version(repo, destino_interno, version_de(publicado, "w1", ("pais",), ["es"]))

    # …y crear «x» con histórico sería rechazado: su tabla histórica (datos_x__historico)
    # es la tabla vigente del que ya está publicado; la reserva vale aunque «x» use otro destino
    carpeta = repo.crear_destino("Carpeta", "csv", configuracion={"carpeta": "/tmp/export"})
    with pytest.raises(ValueError, match="colisiona"):
        origen_simple(repo, "x", politica="historico", destino_id=carpeta.id)

    assert {
        f["_clave"] for f in repo.conexion.execute(f'SELECT * FROM "{tabla_datos("x__historico")}"')
    } == {"es"}
    assert set(repo.estado_fila(publicado.id)) == {"es"}
    assert repo.conexion.execute("SELECT COUNT(*) AS n FROM origen").fetchone()["n"] == 1


def test_id_de_version_que_colisiona_al_normalizar_se_rechaza(repo):
    origen = origen_simple(repo, "ids_version")
    destino_interno = abrir_destino(repo.destino(origen.destino_id), repo)
    publicar_version(repo, destino_interno, version_de(origen, "A-1", ("pais",), ["es"]))

    with pytest.raises(ValueError, match="colisiona"):  # «a_1» acabaría en el mismo fichero
        publicar_version(repo, destino_interno, version_de(origen, "a_1", ("pais",), ["fr"]))
    assert set(repo.estado_fila(origen.id)) == {"es"}  # el rechazo no dejó nada a medias

    publicar_version(repo, destino_interno, version_de(origen, "a-2", ("pais",), ["de"]))
    assert [v.id for v in repo.versiones(origen.id)] == ["A-1", "a-2"]


def test_id_de_version_duplicado_en_el_plano_se_rechaza(repo):
    uno = origen_simple(repo, "id_repetido_1")
    otro = origen_simple(repo, "id_repetido_2")
    destino = abrir_destino(repo.destino(uno.destino_id), repo)
    publicar_version(repo, destino, version_de(uno, "v1", ("pais",), ["es"]))

    with pytest.raises(ValueError, match="ya está registrado"):
        publicar_version(repo, destino, version_de(otro, "v1", ("pais",), ["fr"]))
    assert repo.estado_fila(otro.id) == {}
