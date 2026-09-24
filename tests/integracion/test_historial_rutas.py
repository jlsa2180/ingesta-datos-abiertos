# Historial de rutas de extracción: alta y cambio atómicos, inmutabilidad y consulta ordenada (B30).

import sqlite3
from dataclasses import FrozenInstanceError
from datetime import timedelta

import pytest
from ayudas import origen_simple

from ingesta.almacenamiento import MIGRACIONES, Repositorio
from ingesta.catalogo import EventoRutaExtraccion, PuertoRutasExtraccion


def test_alta_inicial_registra_primer_evento_con_reloj_inyectado(repo, reloj):
    origen = origen_simple(repo)
    campo = repo.crear_campo(origen.id, "poblacion", "Población", ruta_extraccion="$.valor")

    eventos = repo.historial_rutas_extraccion(campo.id)
    assert len(eventos) == 1
    evento = eventos[0]
    assert (evento.ruta_anterior, evento.ruta_nueva) == (None, "$.valor")
    assert (evento.actor, evento.origen_cambio, evento.motivacion) == ("sistema", "sistema", "")
    assert evento.campo_id == campo.id and evento.origen_id == origen.id
    assert evento.fecha == reloj.ahora()


def test_alta_sin_ruta_conserva_las_dos_rutas_nulas(repo):
    origen = origen_simple(repo)
    campo = repo.crear_campo(origen.id, "pais", "País")

    evento = repo.historial_rutas_extraccion(campo.id)[0]
    assert campo.ruta_extraccion is None
    assert (evento.ruta_anterior, evento.ruta_nueva) == (None, None)


def test_dos_cambios_con_reloj_controlado_y_consulta_ordenada(repo, reloj):
    origen = origen_simple(repo)
    campo = repo.crear_campo(origen.id, "poblacion", "Población", ruta_extraccion="$.inicial")
    reloj.avanzar(timedelta(minutes=1))
    repo.cambiar_ruta_extraccion(
        campo.id,
        "$.media",
        actor="ana",
        motivacion="la API movió el campo",
        origen_cambio="manual",
    )
    reloj.avanzar(timedelta(minutes=1))
    repo.cambiar_ruta_extraccion(
        campo.id,
        "$.final",
        actor="importador-hdx",
        motivacion="mapeo v2",
        origen_cambio="importacion",
    )

    eventos = repo.historial_rutas_extraccion(campo.id)
    assert [(e.ruta_anterior, e.ruta_nueva) for e in eventos] == [
        (None, "$.inicial"),
        ("$.inicial", "$.media"),
        ("$.media", "$.final"),
    ]
    assert [e.origen_cambio for e in eventos] == ["sistema", "manual", "importacion"]
    assert [e.fecha for e in eventos] == sorted(e.fecha for e in eventos)
    assert repo.campo(campo.id).ruta_extraccion == "$.final"


def test_el_desempate_a_igual_fecha_es_estable_por_insercion(repo, reloj):
    origen = origen_simple(repo)
    campo = repo.crear_campo(origen.id, "poblacion", "Población", ruta_extraccion="$.a")
    repo.cambiar_ruta_extraccion(
        campo.id, "$.b", actor="ana", motivacion="primera", origen_cambio="manual"
    )
    repo.cambiar_ruta_extraccion(
        campo.id, "$.c", actor="ana", motivacion="segunda", origen_cambio="manual"
    )

    eventos = repo.historial_rutas_extraccion(campo.id)
    assert {e.fecha for e in eventos} == {reloj.ahora()}  # misma marca: decide el orden de anexo
    assert [(e.ruta_anterior, e.ruta_nueva) for e in eventos] == [
        (None, "$.a"),
        ("$.a", "$.b"),
        ("$.b", "$.c"),
    ]


def test_cambiar_la_ruta_no_toca_ninguna_otra_columna(repo):
    origen = origen_simple(repo)
    campo = repo.crear_campo(
        origen.id,
        "poblacion",
        "Población",
        descripcion="habitantes",
        tipo_dato="entero",
        ruta_extraccion="$.a",
    )

    repo.cambiar_ruta_extraccion(
        campo.id, "$.b", actor="ana", motivacion="reubicado", origen_cambio="manual"
    )
    tras_cambio = repo.campo(campo.id)
    assert (tras_cambio.nombre_visible, tras_cambio.nombre_tecnico) == ("Población", "poblacion")
    assert (tras_cambio.descripcion, tras_cambio.tipo_dato) == ("habitantes", "entero")
    assert tras_cambio.incluido is True and tras_cambio.ruta_extraccion == "$.b"


def test_retirar_el_campo_del_mapeo_no_elimina_ni_altera_sus_eventos(repo):
    origen = origen_simple(repo)
    campo = repo.crear_campo(origen.id, "poblacion", "Población", ruta_extraccion="$.a")
    antes = repo.historial_rutas_extraccion(campo.id)

    repo.conexion.execute("UPDATE campo SET incluido = 0 WHERE id = ?", (campo.id,))

    assert repo.campo(campo.id).incluido is False
    assert repo.historial_rutas_extraccion(campo.id) == antes


def test_los_eventos_rechazan_update_y_delete_en_el_plano(repo):
    origen = origen_simple(repo)
    campo = repo.crear_campo(origen.id, "poblacion", "Población", ruta_extraccion="$.a")

    with pytest.raises(sqlite3.IntegrityError, match="inmutable"):
        repo.conexion.execute(
            "UPDATE campo_ruta_evento SET ruta_nueva = 'pirata' WHERE campo_id = ?", (campo.id,)
        )
    with pytest.raises(sqlite3.IntegrityError, match="append-only"):
        repo.conexion.execute("DELETE FROM campo_ruta_evento WHERE campo_id = ?", (campo.id,))
    assert len(repo.historial_rutas_extraccion(campo.id)) == 1  # nada cayó


def test_los_tres_origenes_de_cambio_estan_permitidos(repo):
    origen = origen_simple(repo)
    campo = repo.crear_campo(origen.id, "poblacion", "Población", ruta_extraccion="$.a")
    for i, origen_cambio in enumerate(("manual", "importacion", "sistema")):
        repo.cambiar_ruta_extraccion(
            campo.id,
            f"$.paso{i}",
            actor=f"agente-{origen_cambio}",
            motivacion=f"paso {i}",
            origen_cambio=origen_cambio,
        )

    assert [e.origen_cambio for e in repo.historial_rutas_extraccion(campo.id)][1:] == [
        "manual",
        "importacion",
        "sistema",
    ]


def test_cambio_con_actor_motivacion_u_origen_incompletos_se_rechaza_sin_escribir(repo):
    origen = origen_simple(repo)
    campo = repo.crear_campo(origen.id, "poblacion", "Población", ruta_extraccion="$.a")

    with pytest.raises(ValueError, match="actor"):
        repo.cambiar_ruta_extraccion(
            campo.id, "$.b", actor="  ", motivacion="m", origen_cambio="manual"
        )
    with pytest.raises(ValueError, match="motivación"):
        repo.cambiar_ruta_extraccion(
            campo.id, "$.b", actor="ana", motivacion="", origen_cambio="manual"
        )
    with pytest.raises(ValueError, match="Origen del cambio no válido"):
        repo.cambiar_ruta_extraccion(
            campo.id, "$.b", actor="ana", motivacion="m", origen_cambio="auto"
        )

    assert repo.campo(campo.id).ruta_extraccion == "$.a"  # ningún rechazo escribió a medias
    assert len(repo.historial_rutas_extraccion(campo.id)) == 1


def test_alta_con_importacion_exige_motivacion_y_la_sistema_la_permite_vacia(repo):
    origen = origen_simple(repo)
    with pytest.raises(ValueError, match="motivación"):
        repo.crear_campo(
            origen.id,
            "poblacion",
            "Población",
            ruta_extraccion="$.a",
            actor="importador",
            origen_cambio="importacion",
        )
    importado = repo.crear_campo(
        origen.id,
        "poblacion",
        "Población",
        ruta_extraccion="$.a",
        actor="importador-hdx",
        motivacion="mapeo v2",
        origen_cambio="importacion",
    )
    automatico = repo.crear_campo(origen.id, "pais", "País")

    assert repo.historial_rutas_extraccion(importado.id)[0].origen_cambio == "importacion"
    assert repo.historial_rutas_extraccion(automatico.id)[0].motivacion == ""


def test_un_fallo_entre_actualizar_el_campo_y_anexar_el_evento_hace_rollback(repo, monkeypatch):
    origen = origen_simple(repo)
    campo = repo.crear_campo(origen.id, "poblacion", "Población", ruta_extraccion="$.a")
    estado = (repo.campo(campo.id).ruta_extraccion, repo.historial_rutas_extraccion(campo.id))

    def explota(self, **_):
        raise RuntimeError("fallo inyectado tras el UPDATE del campo")

    monkeypatch.setattr(Repositorio, "_anexar_evento_ruta", explota)
    with pytest.raises(RuntimeError, match="inyectado"):
        repo.cambiar_ruta_extraccion(
            campo.id, "$.b", actor="ana", motivacion="m", origen_cambio="manual"
        )
    monkeypatch.undo()

    assert (repo.campo(campo.id).ruta_extraccion, repo.historial_rutas_extraccion(campo.id)) == (
        estado
    )


def test_un_fallo_en_el_alta_no_deja_campo_ni_evento_a_medias(repo, monkeypatch):
    origen = origen_simple(repo)

    def explota(self, **_):
        raise RuntimeError("fallo inyectado tras el INSERT del campo")

    monkeypatch.setattr(Repositorio, "_anexar_evento_ruta", explota)
    with pytest.raises(RuntimeError, match="inyectado"):
        repo.crear_campo(origen.id, "poblacion", "Población", ruta_extraccion="$.a")
    monkeypatch.undo()

    assert repo.campos_de(origen.id) == []
    assert repo.conexion.execute("SELECT COUNT(*) AS n FROM campo_ruta_evento").fetchone()["n"] == 0


def test_consulta_de_campo_sin_eventos_y_de_campo_inexistente(repo):
    origen = origen_simple(repo)
    legado = repo.conexion.execute(
        """INSERT INTO campo (id, origen_id, nombre_tecnico, nombre_visible)
           VALUES ('campo-legado', ?, 'viejo', 'Viejo')""",
        (origen.id,),
    )
    assert legado.rowcount == 1

    assert repo.historial_rutas_extraccion("campo-legado") == []
    with pytest.raises(KeyError):
        repo.historial_rutas_extraccion("campo-fantasma")
    with pytest.raises(KeyError):
        repo.cambiar_ruta_extraccion(
            "campo-fantasma", "$.x", actor="ana", motivacion="m", origen_cambio="manual"
        )


def test_los_eventos_consultados_son_registros_inmutables(repo):
    origen = origen_simple(repo)
    campo = repo.crear_campo(origen.id, "poblacion", "Población", ruta_extraccion="$.a")

    eventos = repo.historial_rutas_extraccion(campo.id)
    assert eventos and isinstance(eventos[0], EventoRutaExtraccion)
    with pytest.raises(FrozenInstanceError):
        eventos[0].ruta_nueva = "pirata"


def test_el_repositorio_implementa_el_puerto_de_catalogo(repo):
    assert isinstance(repo, PuertoRutasExtraccion)


def test_reabrir_una_base_con_la_migracion_anterior_aplica_solo_la_nueva(tmp_path, reloj):
    ruta = tmp_path / "control.sqlite"
    anterior = sqlite3.connect(str(ruta), isolation_level=None)
    anterior.execute(
        "CREATE TABLE _migracion (version INTEGER PRIMARY KEY, aplicada TEXT NOT NULL)"
    )
    anterior.execute("INSERT INTO _migracion VALUES (1, ?)", (reloj.ahora().isoformat(),))
    for sentencia in MIGRACIONES[0][1]:
        anterior.execute(sentencia)
    anterior.execute(
        """INSERT INTO origen (id, nombre, tipo, destino_id, creado_en, actualizado_en)
           VALUES ('origen-v1', 'worldbank', 'json_api', 'sqlite-interna',
                   '2026-01-01', '2026-01-01')"""
    )
    anterior.execute(
        """INSERT INTO campo (id, origen_id, nombre_tecnico, nombre_visible, ruta_extraccion)
           VALUES ('campo-v1', 'origen-v1', 'poblacion', 'Población', '$.vieja')"""
    )
    anterior.close()

    with Repositorio(ruta, reloj=reloj.ahora) as repo:
        versiones = [f["version"] for f in repo.conexion.execute("SELECT version FROM _migracion")]
        assert versiones == [1, 2]
        assert repo.historial_rutas_extraccion("campo-v1") == []  # el legado no inventa eventos
        repo.cambiar_ruta_extraccion(
            "campo-v1", "$.nueva", actor="ana", motivacion="corrección", origen_cambio="manual"
        )
        assert [
            (e.ruta_anterior, e.ruta_nueva) for e in repo.historial_rutas_extraccion("campo-v1")
        ] == [("$.vieja", "$.nueva")]

    with Repositorio(ruta, reloj=reloj.ahora) as de_nuevo:  # reabrir es idempotente
        versiones = [
            f["version"] for f in de_nuevo.conexion.execute("SELECT version FROM _migracion")
        ]
    assert versiones == [1, 2]
