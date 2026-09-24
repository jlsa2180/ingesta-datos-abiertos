# Historial de rutas de extracción: alta y cambio atómicos, inmutabilidad y consulta ordenada (B30).

import sqlite3
from dataclasses import FrozenInstanceError
from datetime import UTC, datetime, timedelta, timezone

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


def test_la_secuencia_es_un_consecutivo_explicito_del_campo(repo):
    origen = origen_simple(repo)
    campo = repo.crear_campo(origen.id, "poblacion", "Población", ruta_extraccion="$.a")
    repo.cambiar_ruta_extraccion(
        campo.id, "$.b", actor="ana", motivacion="primera", origen_cambio="manual"
    )

    filas = repo.conexion.execute(
        "SELECT secuencia FROM campo_ruta_evento WHERE campo_id = ? ORDER BY secuencia",
        (campo.id,),
    ).fetchall()
    assert [fila["secuencia"] for fila in filas] == [1, 2]  # consecutivo propio, no el rowid


def test_un_reloj_con_huso_distinto_de_utc_se_normaliza_y_se_ordenan_bien(repo, reloj):
    origen = origen_simple(repo)
    reloj.momento = datetime(2026, 3, 1, 10, 0, tzinfo=timezone(timedelta(hours=5)))  # 05:00Z
    campo = repo.crear_campo(origen.id, "poblacion", "Población", ruta_extraccion="$.a")
    reloj.momento = datetime(2026, 3, 1, 3, 0, tzinfo=timezone(timedelta(hours=-3)))  # 06:00Z
    repo.cambiar_ruta_extraccion(
        campo.id, "$.b", actor="ana", motivacion="reubicado", origen_cambio="manual"
    )

    eventos = repo.historial_rutas_extraccion(campo.id)
    assert [e.fecha.utcoffset() for e in eventos] == [timedelta(0), timedelta(0)]
    assert [e.fecha for e in eventos] == [  # 10:00+05:00 es ANTES que 03:00-03:00; por texto, no
        datetime(2026, 3, 1, 5, 0, tzinfo=UTC),
        datetime(2026, 3, 1, 6, 0, tzinfo=UTC),
    ]
    assert [(e.ruta_anterior, e.ruta_nueva) for e in eventos] == [(None, "$.a"), ("$.a", "$.b")]


def test_un_reloj_sin_huso_se_rechaza_sin_escribir_nada(repo, reloj):
    origen = origen_simple(repo)
    reloj.momento = datetime(2026, 3, 1, 10, 0)  # sin tzinfo: no se sabe a qué UTC llevarlo

    with pytest.raises(ValueError, match="huso"):
        repo.crear_campo(origen.id, "poblacion", "Población", ruta_extraccion="$.a")
    assert repo.campos_de(origen.id) == []
    assert repo.conexion.execute("SELECT COUNT(*) AS n FROM campo_ruta_evento").fetchone()["n"] == 0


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


def test_insert_or_replace_no_reescribe_un_evento_existente(repo):
    origen = origen_simple(repo)
    campo = repo.crear_campo(origen.id, "poblacion", "Población", ruta_extraccion="$.a")
    evento = repo.conexion.execute(
        "SELECT id, campo_id, secuencia, ruta_nueva, actor FROM campo_ruta_evento"
    ).fetchone()

    with pytest.raises(sqlite3.IntegrityError, match="append-only"):
        repo.conexion.execute(
            """INSERT OR REPLACE INTO campo_ruta_evento
                   (id, campo_id, origen_id, ruta_anterior, ruta_nueva, fecha, actor,
                    motivacion, origen_cambio, secuencia)
               VALUES (?, ?, 'origen', NULL, '$.PIRATA', '2026-01-01T00:00:00+00:00',
                       'x', '', 'sistema', ?)""",
            (evento["id"], evento["campo_id"], evento["secuencia"]),
        )
    tras = repo.historial_rutas_extraccion(campo.id)
    assert len(tras) == 1 and (tras[0].ruta_nueva, tras[0].actor) == ("$.a", "sistema")


def test_insert_or_replace_con_otra_clave_pero_misma_secuencia_tambien_se_rechaza(repo):
    origen = origen_simple(repo)
    campo = repo.crear_campo(origen.id, "poblacion", "Población", ruta_extraccion="$.a")
    evento = repo.conexion.execute("SELECT campo_id, secuencia FROM campo_ruta_evento").fetchone()

    # id nuevo, pero REPLACE colisiona por UNIQUE(campo_id, secuencia) y borraría el
    # evento previo si el trigger no lo cortara: otra vía de reescritura
    with pytest.raises(sqlite3.IntegrityError, match="append-only"):
        repo.conexion.execute(
            """INSERT OR REPLACE INTO campo_ruta_evento
                   (id, campo_id, origen_id, ruta_anterior, ruta_nueva, fecha, actor,
                    motivacion, origen_cambio, secuencia)
               VALUES ('id-pirata', ?, 'origen', NULL, '$.PIRATA',
                       '2026-01-01T00:00:00+00:00', 'x', '', 'sistema', ?)""",
            (evento["campo_id"], evento["secuencia"]),
        )
    assert len(repo.historial_rutas_extraccion(campo.id)) == 1


def test_cambiar_a_la_misma_ruta_es_un_no_op_sin_evento(repo, reloj):
    origen = origen_simple(repo)
    campo = repo.crear_campo(origen.id, "poblacion", "Población", ruta_extraccion="$.a")
    sin_ruta = repo.crear_campo(origen.id, "pais", "País")
    antes = repo.historial_rutas_extraccion(campo.id)
    antes_sin_ruta = repo.historial_rutas_extraccion(sin_ruta.id)
    reloj.avanzar(timedelta(hours=1))

    repeticion = repo.cambiar_ruta_extraccion(
        campo.id, "$.a", actor="ana", motivacion="sin cambio real", origen_cambio="manual"
    )
    nula = repo.cambiar_ruta_extraccion(
        sin_ruta.id, None, actor="ana", motivacion="sigue sin ruta", origen_cambio="manual"
    )

    assert repeticion.ruta_extraccion == "$.a"
    assert nula.ruta_extraccion is None
    assert repo.historial_rutas_extraccion(campo.id) == antes  # ni un evento más
    assert repo.historial_rutas_extraccion(sin_ruta.id) == antes_sin_ruta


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


def test_un_fallo_despues_de_anexar_el_evento_tambien_hace_rollback(repo, monkeypatch):
    origen = origen_simple(repo)
    campo = repo.crear_campo(origen.id, "poblacion", "Población", ruta_extraccion="$.a")
    estado = (repo.campo(campo.id).ruta_extraccion, repo.historial_rutas_extraccion(campo.id))

    anexo_real = Repositorio._anexar_evento_ruta

    def anexa_y_explota(self, **kwargs):
        anexo_real(self, **kwargs)  # el evento ya está dentro de la transacción…
        raise RuntimeError("fallo inyectado tras el INSERT del evento")

    monkeypatch.setattr(Repositorio, "_anexar_evento_ruta", anexa_y_explota)
    with pytest.raises(RuntimeError, match="inyectado"):
        repo.cambiar_ruta_extraccion(
            campo.id, "$.b", actor="ana", motivacion="m", origen_cambio="manual"
        )
    monkeypatch.undo()

    # …y aun así ni el evento ni el UPDATE del campo quedan confirmados
    assert (repo.campo(campo.id).ruta_extraccion, repo.historial_rutas_extraccion(campo.id)) == (
        estado
    )


def test_un_check_real_de_la_base_hace_rollback(repo, monkeypatch):
    origen = origen_simple(repo)
    campo = repo.crear_campo(origen.id, "poblacion", "Población", ruta_extraccion="$.a")
    estado = (repo.campo(campo.id).ruta_extraccion, repo.historial_rutas_extraccion(campo.id))

    # se salta la validación previa para que la última barrera sea el CHECK de la tabla
    monkeypatch.setattr(
        "ingesta.almacenamiento._catalogo.validar_contexto_cambio", lambda *a, **k: None
    )
    with pytest.raises(sqlite3.IntegrityError, match="CHECK"):
        repo.cambiar_ruta_extraccion(
            campo.id, "$.pirata", actor="ana", motivacion="m", origen_cambio="pirata"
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
        assert versiones == [m[0] for m in MIGRACIONES]  # aplica las pendientes, en orden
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
    assert versiones == [m[0] for m in MIGRACIONES]  # reabrir no añade ni reescribe
