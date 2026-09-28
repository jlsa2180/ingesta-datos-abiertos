# Reglas puras del puerto de orígenes (B23): sin SQL ni HTTP, deterministas.

import pytest

from ingesta.catalogo import (
    ErrorAltaOrigen,
    calcular_estado_origen,
    validar_configuracion_extraccion,
)


def test_configuracion_vacia_o_solo_espacios_es_objeto_vacio():
    assert validar_configuracion_extraccion("") == {}
    assert validar_configuracion_extraccion("   ") == {}
    assert validar_configuracion_extraccion(None) == {}


def test_configuracion_json_valido_se_conserva_intacta():
    assert validar_configuracion_extraccion('{"a": 1, "b": [1, 2]}') == {"a": 1, "b": [1, 2]}


def test_configuracion_json_invalido_falla_antes_de_nada():
    with pytest.raises(ErrorAltaOrigen) as capturada:
        validar_configuracion_extraccion("{no-es-json")
    assert capturada.value.codigo == "alta_error_configuracion_json_invalido"
    assert "detalle" in capturada.value.parametros  # diagnóstico técnico de la librería json


@pytest.mark.parametrize("valor", ["[1, 2, 3]", "42", '"texto"', "null"])
def test_configuracion_que_no_es_un_objeto_falla(valor):
    with pytest.raises(ErrorAltaOrigen) as capturada:
        validar_configuracion_extraccion(valor)
    assert capturada.value.codigo == "alta_error_configuracion_no_objeto"
    assert capturada.value.parametros == {}


def test_los_errores_son_estructurados_sin_texto_visible_ni_de_idioma():
    """Criterio 8 de B23: el error lleva un código estable, no una frase ya compuesta.

    Ni `catalogo` ni `almacenamiento` conocen idiomas: los códigos son claves de los
    catálogos i18n (su existencia allí se comprueba en `tests/unit/test_i18n.py`) y la
    web es quien resuelve el texto en el idioma de la sesión.
    """
    with pytest.raises(ErrorAltaOrigen) as capturada:
        validar_configuracion_extraccion("[1]")
    codigo = capturada.value.codigo
    assert codigo == codigo.lower() and " " not in codigo
    assert all(" " not in clave for clave in capturada.value.parametros)


def test_estado_sin_ejecuciones_es_nunca_ejecutado():
    estado = calcular_estado_origen(
        programacion_activa=False, frecuencia=None, resultado_ultima_ejecucion=None
    )
    assert estado == "nunca_ejecutado"


@pytest.mark.parametrize(
    ("resultado", "esperado"),
    [
        ("ok_sin_cambios", "ok"),
        ("ok_con_cambios", "ok_con_cambios"),
        ("error", "error"),
    ],
)
def test_estado_traduce_el_resultado_de_la_ultima_ejecucion_completada(resultado, esperado):
    estado = calcular_estado_origen(
        programacion_activa=False, frecuencia=None, resultado_ultima_ejecucion=resultado
    )
    assert estado == esperado


def test_un_origen_con_frecuencia_e_inactivo_esta_pausado_pase_lo_que_pase():
    estado = calcular_estado_origen(
        programacion_activa=False, frecuencia="600", resultado_ultima_ejecucion="ok_con_cambios"
    )
    assert estado == "pausado"


def test_un_origen_con_frecuencia_y_activo_no_esta_pausado():
    estado = calcular_estado_origen(
        programacion_activa=True, frecuencia="600", resultado_ultima_ejecucion=None
    )
    assert estado == "nunca_ejecutado"
