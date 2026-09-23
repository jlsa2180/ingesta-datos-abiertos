# El plano de control: migraciones versionadas en WAL, entidades persistidas y destino por defecto.

from datetime import timedelta

import pytest
from ayudas import origen_simple, version_de

from ingesta.almacenamiento import (
    Repositorio,
    abrir_destino,
    normalizar_identificador,
    publicar_version,
    tabla_datos,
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
    assert versiones == al_reabrir == [1]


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
