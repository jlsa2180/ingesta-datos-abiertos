# PuertoEjecuciones (B24) sobre Repositorio real: consulta del historial de ejecuciones
# con SQLite en disco y reloj inyectado, sin red. Cubre la conservación exacta de lo que
# B20 escribió, el orden determinista con su desempate, los filtros cerrados, el
# aislamiento entre orígenes (KeyError uniforme, sin revelar ajenas) y la inmutabilidad
# de los DTO públicos.

import dataclasses
from datetime import timedelta

import pytest

from ingesta.almacenamiento import Repositorio, RepositorioEjecuciones
from ingesta.catalogo import (
    FILTROS_EJECUCION,
    EjecucionConsulta,
    ErrorFiltroEjecucion,
    PuertoEjecuciones,
    validar_filtro_ejecucion,
)


@pytest.fixture
def fabrica(tmp_path, reloj):
    ruta = tmp_path / "control.sqlite"
    with Repositorio(ruta, reloj=reloj.ahora) as arranque:
        arranque.poner_configuracion("versiones_max", "5")  # retención global (NFR6)
    return lambda: Repositorio(ruta, reloj=reloj.ahora)


@pytest.fixture
def puerto(fabrica):
    return RepositorioEjecuciones(fabrica)


@pytest.fixture
def origen(fabrica):
    with fabrica() as repo:
        return repo.crear_origen(
            "Población", "json_api", url="https://ejemplo.test/api", clave=("pais",)
        )


def _sembrar(
    fabrica, reloj, origen_id, *, tipo="manual", resultado=None, detalle_error=None, **conteos
):
    """Escribe una ejecución por la misma puerta que usa el ejecutor (B20) y avanza el
    reloj, para que la siguiente siembre empiece más tarde."""
    with fabrica() as repo:
        ejecucion = repo.iniciar_ejecucion(origen_id, tipo)
        reloj.avanzar(timedelta(seconds=5))
        if resultado is not None:
            return repo.cerrar_ejecucion(
                ejecucion.id, resultado, detalle_error=detalle_error, **conteos
            )
        return ejecucion


def test_el_puerto_real_satisface_el_protocolo_de_catalogo(puerto):
    assert isinstance(puerto, PuertoEjecuciones)


def test_la_consulta_conserva_exactamente_lo_que_b20_escribio(fabrica, reloj, puerto, origen):
    escrita = _sembrar(
        fabrica,
        reloj,
        origen.id,
        resultado="ok_con_cambios",
        detalle_error=None,
        filas_nuevas=2,
        filas_cambiadas=1,
        filas_eliminadas=3,
    )
    (consultada,) = puerto.listar(origen.id)

    assert isinstance(consultada, EjecucionConsulta)
    assert not isinstance(consultada, type(escrita))  # nunca un tipo de almacenamiento
    assert consultada.id == escrita.id
    assert consultada.tipo == escrita.tipo == "manual"
    assert consultada.iniciada == escrita.iniciada
    assert consultada.terminada == escrita.terminada
    assert consultada.duracion_ms == escrita.duracion_ms == 5000
    assert consultada.resultado == escrita.resultado == "ok_con_cambios"
    assert consultada.detalle_error == escrita.detalle_error
    assert (consultada.filas_nuevas, consultada.filas_cambiadas, consultada.filas_eliminadas) == (
        2,
        1,
        3,
    )

    detalle = puerto.detalle(origen.id, escrita.id)
    assert detalle == consultada


def test_el_listado_ordena_de_reciente_a_antigua_con_desempate_por_insercion(
    fabrica, puerto, origen
):
    with fabrica() as repo:
        primera = repo.iniciar_ejecucion(origen.id)
        segunda = repo.iniciar_ejecucion(origen.id)  # mismo instante: empate determinista

    ids = [e.id for e in puerto.listar(origen.id)]
    assert ids == [segunda.id, primera.id]  # la insertada después sale primero


def test_el_orden_es_reciente_primero_incluidas_las_en_curso(fabrica, reloj, puerto, origen):
    con_cambios = _sembrar(fabrica, reloj, origen.id, resultado="ok_con_cambios")
    en_curso = _sembrar(fabrica, reloj, origen.id, tipo="programada")

    ids = [e.id for e in puerto.listar(origen.id)]
    assert ids == [en_curso.id, con_cambios.id]
    assert en_curso.resultado is None and con_cambios.resultado == "ok_con_cambios"


def test_el_filtro_cerrado_devuelve_exactamente_las_que_casan(fabrica, reloj, puerto, origen):
    con_cambios = _sembrar(fabrica, reloj, origen.id, resultado="ok_con_cambios")
    sin_cambios = _sembrar(fabrica, reloj, origen.id, resultado="ok_sin_cambios")
    en_error = _sembrar(fabrica, reloj, origen.id, resultado="error")
    en_curso = _sembrar(fabrica, reloj, origen.id)

    assert [e.id for e in puerto.listar(origen.id, "ok_con_cambios")] == [con_cambios.id]
    assert [e.id for e in puerto.listar(origen.id, "ok_sin_cambios")] == [sin_cambios.id]
    assert [e.id for e in puerto.listar(origen.id, "error")] == [en_error.id]
    assert [e.id for e in puerto.listar(origen.id, "en_curso")] == [en_curso.id]
    assert [
        e.id for e in puerto.listar(origen.id, "ok")
    ] == []  # cerrado aunque B20 no lo escriba hoy
    assert {e.id for e in puerto.listar(origen.id)} == {
        con_cambios.id,
        sin_cambios.id,
        en_error.id,
        en_curso.id,
    }
    assert {e.id for e in puerto.listar(origen.id, "")} == {  # vacío equivale a sin filtro
        con_cambios.id,
        sin_cambios.id,
        en_error.id,
        en_curso.id,
    }
    assert set(FILTROS_EJECUCION) == {"ok", "ok_sin_cambios", "ok_con_cambios", "error", "en_curso"}


@pytest.mark.parametrize(
    "filtro_hostil",
    ["resultado IS NULL", "ok'; DROP TABLE ejecucion;--", "todo", "OK"],  # ni SQL ni casi-iguales
    ids=str,
)
def test_un_filtro_fuera_del_conjunto_cerrado_no_llega_a_sql(
    fabrica, reloj, puerto, origen, filtro_hostil
):
    _sembrar(fabrica, reloj, origen.id, resultado="ok_con_cambios")

    with pytest.raises(ErrorFiltroEjecucion):
        puerto.listar(origen.id, filtro_hostil)

    # la tabla sigue intacta: el filtro nunca se convirtió en SQL libre
    assert [e.resultado for e in puerto.listar(origen.id)] == ["ok_con_cambios"]


def test_validar_filtro_normaliza_vacio_y_error_con_codigo_estable():
    assert validar_filtro_ejecucion(None) is None
    assert validar_filtro_ejecucion("   ") is None
    assert validar_filtro_ejecucion(" ok_con_cambios ") == "ok_con_cambios"
    with pytest.raises(ErrorFiltroEjecucion) as capturada:
        validar_filtro_ejecucion("todo")
    assert capturada.value.codigo == "ejecuciones_error_filtro"
    assert capturada.value.parametros == {"filtro": "todo"}


def test_origen_inexistente_y_ejecucion_ajena_salen_como_keyerror(fabrica, reloj, puerto, origen):
    with fabrica() as repo:
        otro = repo.crear_origen(
            "Clima", "json_api", url="https://ejemplo.test/otra", clave=("pais",)
        )

    with pytest.raises(KeyError):
        puerto.listar("no-existe")
    with pytest.raises(KeyError):
        puerto.detalle("no-existe", "tampoco")

    ajena = _sembrar(
        fabrica, reloj, origen.id, resultado="error", detalle_error="RuntimeError: boom"
    )
    with pytest.raises(KeyError):
        puerto.detalle(otro.id, ajena.id)  # existe, pero de otro origen: mismo KeyError
    assert "boom" not in str(puerto.listar(otro.id))  # y su historial sigue vacío
    assert [e.id for e in puerto.listar(otro.id)] == []
    assert puerto.detalle(origen.id, ajena.id).resultado == "error"


def test_los_dto_son_inmutables_y_el_historial_no_se_modifica_por_el_puerto(
    fabrica, reloj, puerto, origen
):
    escrita = _sembrar(fabrica, reloj, origen.id, resultado="ok_sin_cambios")
    (consultada,) = puerto.listar(origen.id)

    with pytest.raises(dataclasses.FrozenInstanceError):
        consultada.resultado = "ok"  # no se puede maquillar el resultado persistido

    assert puerto.detalle(origen.id, escrita.id).resultado == "ok_sin_cambios"
