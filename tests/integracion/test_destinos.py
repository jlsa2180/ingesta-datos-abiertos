# P13 (parte atómica de B21): destinos equivalentes, evolución de columnas, retención y volumen.

from datetime import timedelta

import pytest
from ayudas import origen_simple, version_de
from test_transaccion import DestinoQueCorta

from ingesta.almacenamiento import (
    abrir_destino,
    publicar_version,
    tabla_datos,
    tabla_historico,
)

COLUMNAS = ("pais", "poblacion")


def destino_de(repo, origen):
    return abrir_destino(repo.destino(origen.destino_id), repo)


def publicar(repo, origen, version_id, columnas=COLUMNAS, claves=("es", "fr")):
    return publicar_version(
        repo, destino_de(repo, origen), version_de(origen, version_id, columnas, list(claves))
    )


def exportar_a_texto(repo, origen, tmp_path, nombre):
    ruta = tmp_path / f"{nombre}.csv"
    filas = destino_de(repo, origen).exportar(origen.nombre, ruta)
    return filas, ruta.read_text(encoding="utf-8")


def test_exportacion_identica_con_cualquier_destino(tmp_path, repo):
    en_sqlite = origen_simple(repo, "en_sqlite")
    registro_csv = repo.crear_destino(
        "Carpeta", "csv", configuracion={"carpeta": str(tmp_path / "datos")}
    )
    en_csv = origen_simple(repo, "en_csv", destino_id=registro_csv.id)
    # los ids de versión son únicos en todo el plano de control (B20 genera uuids)
    publicar(repo, en_sqlite, "sql-v1")
    publicar(repo, en_csv, "csv-v1")

    filas_sqlite, texto_sqlite = exportar_a_texto(repo, en_sqlite, tmp_path, "sqlite")
    filas_csv, texto_csv = exportar_a_texto(repo, en_csv, tmp_path, "csv")
    assert (filas_sqlite, filas_csv) == (2, 2)
    assert sorted(texto_sqlite.splitlines()) == sorted(texto_csv.splitlines())
    assert texto_sqlite.splitlines()[0] == "pais,poblacion"


def test_un_corte_a_mitad_no_rompe_la_equivalencia_de_destinos(tmp_path, repo, reloj):
    en_sqlite = origen_simple(repo, "par_sqlite")
    registro_csv = repo.crear_destino(
        "Carpeta", "csv", configuracion={"carpeta": str(tmp_path / "datos")}
    )
    en_csv = origen_simple(repo, "par_csv", destino_id=registro_csv.id)
    publicar(repo, en_sqlite, "sql-v1")
    publicar(repo, en_csv, "csv-v1")
    _, texto_antes = exportar_a_texto(repo, en_csv, tmp_path, "antes")
    reloj.avanzar(timedelta(minutes=1))

    destino_roto = DestinoQueCorta(destino_de(repo, en_csv))
    with pytest.raises(RuntimeError, match="corte"):
        publicar_version(repo, destino_roto, version_de(en_csv, "csv-v2", COLUMNAS, ["de", "it"]))

    filas, texto_despues = exportar_a_texto(repo, en_csv, tmp_path, "despues")
    assert (filas, texto_despues) == (2, texto_antes)
    _, texto_sqlite = exportar_a_texto(repo, en_sqlite, tmp_path, "sqlite")
    assert sorted(texto_sqlite.splitlines()) == sorted(texto_despues.splitlines())
    assert set(repo.estado_fila(en_csv.id)) == {"es", "fr"}


def test_columna_nueva_y_desaparecida_en_sqlite_con_historico(repo, reloj):
    origen = origen_simple(repo, "evolucion", politica="historico")
    publicar(repo, origen, "v1", columnas=("pais", "poblacion"))
    reloj.avanzar(timedelta(minutes=1))
    avisos = publicar(repo, origen, "v2", columnas=("pais", "superficie"), claves=["fr", "de"])

    assert avisos == [
        "columna desaparecida: 'poblacion' (se conserva con NULL)",
        "columna nueva: 'superficie'",
    ]
    columnas = [
        f["name"]
        for f in repo.conexion.execute(
            "SELECT name FROM pragma_table_info(?)", (tabla_datos(origen.nombre),)
        )
    ]
    assert columnas == ["_clave", "_hash", "_version", "pais", "poblacion", "superficie"]
    vigentes = {
        f["_clave"]: (f["poblacion"], f["superficie"])
        for f in repo.conexion.execute(f'SELECT * FROM "{tabla_datos(origen.nombre)}"')
    }
    assert vigentes == {"fr": (None, "superficie-fr"), "de": (None, "superficie-de")}
    historico = {
        (f["_clave"], f["_version"]): (f["poblacion"], f["superficie"])
        for f in repo.conexion.execute(f'SELECT * FROM "{tabla_historico(origen.nombre)}"')
    }
    # las filas anteriores conservan su valor antiguo y NULL en la columna nueva
    assert historico[("es", "v1")] == ("poblacion-es", None)
    assert historico[("fr", "v1")] == ("poblacion-fr", None)
    assert historico[("fr", "v2")] == (None, "superficie-fr")
    assert len(historico) == 4  # es/v1, fr/v1, fr/v2, de/v2


def test_columna_desaparecida_se_conserva_vacia_en_csv(tmp_path, repo, reloj):
    registro_csv = repo.crear_destino(
        "Carpeta", "csv", configuracion={"carpeta": str(tmp_path / "datos")}
    )
    origen = origen_simple(repo, "evolucion_csv", destino_id=registro_csv.id)
    publicar(repo, origen, "v1", columnas=("pais", "poblacion"))
    reloj.avanzar(timedelta(minutes=1))
    avisos = publicar(repo, origen, "v2", columnas=("pais", "superficie"), claves=["fr", "de"])

    assert avisos == [
        "columna desaparecida: 'poblacion' (se conserva con NULL)",
        "columna nueva: 'superficie'",
    ]
    lineas = (
        (tmp_path / "datos" / "evolucion_csv" / "vigente.csv")
        .read_text(encoding="utf-8")
        .splitlines()
    )
    assert lineas[0] == "pais,poblacion,superficie"
    # la columna desaparecida queda vacía en las filas vigentes; la nueva, con su valor
    assert set(lineas[1:]) == {"pais-fr,,superficie-fr", "pais-de,,superficie-de"}


def test_columnas_que_colisionan_al_normalizar_se_rechazan(repo):
    origen = origen_simple(repo, "colision")
    with pytest.raises(ValueError, match="colisionan"):
        publicar(repo, origen, "v1", columnas=("Año", "año"))


def test_versiones_max_retira_la_mas_antigua_y_salva_la_vigente(tmp_path, repo, reloj):
    en_sqlite = origen_simple(repo, "retencion_sqlite", politica="historico", versiones_max=3)
    registro_csv = repo.crear_destino(
        "Carpeta", "csv", configuracion={"carpeta": str(tmp_path / "datos")}
    )
    en_csv = origen_simple(
        repo, "retencion_csv", destino_id=registro_csv.id, politica="historico", versiones_max=3
    )
    for numero in range(1, 6):  # s1..s5 / c1..c5: la retención admite 3, sobran las 2 más viejas
        publicar(repo, en_sqlite, f"s{numero}", claves=[f"k{numero}"])
        publicar(repo, en_csv, f"c{numero}", claves=[f"k{numero}"])
        reloj.avanzar(timedelta(minutes=1))

    versiones_csv = {f.name for f in (tmp_path / "datos" / "retencion_csv" / "versiones").iterdir()}
    assert versiones_csv == {"c3.csv", "c4.csv", "c5.csv"}
    historico_sqlite = {
        f["_version"]
        for f in repo.conexion.execute(
            f'SELECT DISTINCT _version FROM "{tabla_historico(en_sqlite.nombre)}"'
        )
    }
    assert historico_sqlite == {"s3", "s4", "s5"}
    for origen, prefijo in ((en_sqlite, "s"), (en_csv, "c")):
        vigente = repo.version_vigente(origen.id)
        assert (vigente.hash_archivo, vigente.n_filas) == (f"hash-{prefijo}5", 1)
    # en el plano de control queda el registro de las cinco versiones publicadas
    assert [v.hash_archivo for v in repo.versiones(en_csv.id)] == [
        f"hash-c{numero}" for numero in range(1, 6)
    ]
    filas, _ = exportar_a_texto(repo, en_csv, tmp_path, "vigente_csv")
    assert filas == 1  # la exportación solo refleja lo vigente


def test_el_retiro_masivo_supera_el_limite_de_variables_de_sqlite(repo):
    # 40 000 filas: por encima del máximo histórico (999) y del moderno (32 766) de variables
    total = 40_000
    primeras = [f"k{numero:06d}" for numero in range(total)]
    origen = origen_simple(repo, "volumen")
    publicar(repo, origen, "v1", claves=primeras)

    finales = [f"k{numero:06d}" for numero in range(total // 2, total + total // 2)]
    publicar(repo, origen, "v2", claves=finales)

    tabla = tabla_datos(origen.nombre)
    n_filas, versiones_distintas = repo.conexion.execute(
        f'SELECT COUNT(*), COUNT(DISTINCT _version) FROM "{tabla}"'
    ).fetchone()
    assert (n_filas, versiones_distintas) == (total, 1)
    queda_vieja = repo.conexion.execute(
        f'SELECT 1 FROM "{tabla}" WHERE _clave = ?', ("k000001",)
    ).fetchone()
    entra_nueva = repo.conexion.execute(
        f'SELECT 1 FROM "{tabla}" WHERE _clave = ?', ("k059999",)
    ).fetchone()
    assert queda_vieja is None and entra_nueva is not None
    assert len(repo.estado_fila(origen.id)) == total
    assert repo.version_vigente(origen.id).n_filas == total
