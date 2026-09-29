# Reglas puras del bundle (B15): validación completa del esquema 1 y serialización
# determinista, sin base de datos. La integración con el plano de control (exportar,
# vista previa, importar, rollback) vive en tests/integracion/test_bundle.py.

import json
from dataclasses import FrozenInstanceError

import pytest

from ingesta.catalogo import (
    SCHEMA_VERSION,
    AltaPrevista,
    BundleCampo,
    BundleDatos,
    ConflictoBundle,
    ErrorBundle,
    VistaPreviaBundle,
    bundle_a_dict,
    bundle_de_dict,
    bundle_de_texto,
    cortesia_exportable,
    exigir_url_sin_credenciales,
    serializar_bundle,
)

# Módulos del bundle: ninguno puede hablar HTTP ni programar trabajos (criterio 4 de B15).
FICHEROS_BUNDLE = (
    "src/ingesta/catalogo/bundle.py",
    "src/ingesta/catalogo/_bundle_esquema.py",
    "src/ingesta/almacenamiento/puerto_bundle.py",
)
PROHIBIDOS = (
    "httpx",
    "apscheduler",
    "urllib.request",
    "urlopen",
    "socket",
    "ingesta.nucleo",
    "ingesta.fuentes",
    "ingesta.web",
)


def _bundle_valido(**cambios) -> dict:
    """Un bundle mínimo válido del esquema 1: un origen json_api con un campo.

    Los ``cambios`` sustituyen claves de la raíz (p. ej. ``schema_version=2``).
    """
    bundle = {
        "schema_version": SCHEMA_VERSION,
        "destinos": [
            {
                "id": "d-int",
                "nombre": "SQLite interna",
                "tipo": "sqlite_interna",
                "configuracion": {},
            }
        ],
        "carpetas": [],
        "origenes": [
            {
                "id": "o-1",
                "nombre": "worldbank",
                "descripcion": "Indicadores",
                "tipo": "json_api",
                "url": "https://api.worldbank.org/v2",
                "configuracion_extraccion": {"ruta_registros": "[1]"},
                "programacion_activa": True,
                "frecuencia": "3600",
                "politica_versiones": "solo_ultima",
                "cortesia": {"timeout": 30},
                "destino_id": "d-int",
                "carpeta_id": None,
                "clave": ["codigo"],
                "versiones_max": 7,
            }
        ],
        "campos": [
            {
                "id": "c-1",
                "origen_id": "o-1",
                "nombre_tecnico": "codigo",
                "nombre_visible": "Código",
                "descripcion": "Código ISO",
                "tipo_dato": "texto",
                "ruta_extraccion": "codigo",
                "incluido": True,
            }
        ],
    }
    bundle.update(cambios)
    return bundle


def _con_origen(**cambios) -> dict:
    bundle = _bundle_valido()
    bundle["origenes"] = [{**bundle["origenes"][0], **cambios}]
    return bundle


def _con_campo(**cambios) -> dict:
    bundle = _bundle_valido()
    bundle["campos"] = [{**bundle["campos"][0], **cambios}]
    return bundle


def _codigo_de(error):
    return error.value.codigo


# -- serialización determinista


def test_la_salida_es_utf8_determinista_y_trae_version_1():
    bundle = bundle_de_dict(_bundle_valido())
    primera = serializar_bundle(bundle)
    segunda = serializar_bundle(bundle_de_dict(json.loads(primera.decode("utf-8"))))
    assert primera == segunda
    assert primera.endswith(b"\n")
    datos = json.loads(primera.decode("utf-8"))
    assert datos["schema_version"] == 1


def test_el_orden_de_claves_del_json_de_entrada_no_cambia_la_salida():
    derecho = _bundle_valido()
    invertido = {
        "campos": derecho["campos"],
        "origenes": derecho["origenes"],
        "carpetas": derecho["carpetas"],
        "destinos": derecho["destinos"],
        "schema_version": derecho["schema_version"],
    }
    invertido["origenes"][0] = dict(reversed(list(invertido["origenes"][0].items())))
    assert serializar_bundle(bundle_de_dict(invertido)) == serializar_bundle(
        bundle_de_dict(derecho)
    )


def test_el_round_trip_texto_diccionario_conserva_el_bundle():
    original = bundle_de_dict(_bundle_valido())
    texto = serializar_bundle(original).decode("utf-8")
    assert bundle_a_dict(bundle_de_texto(texto)) == bundle_a_dict(original)


def test_los_dtos_del_bundle_son_congelados():
    bundle = bundle_de_dict(_bundle_valido())
    with pytest.raises(FrozenInstanceError):
        bundle.origenes[0].nombre = "otro"  # type: ignore[misc]
    with pytest.raises(FrozenInstanceError):
        AltaPrevista("origen", "x").entidad = "campo"  # type: ignore[misc]
    with pytest.raises(FrozenInstanceError):
        ConflictoBundle("origen", "a", "b").existente = "c"  # type: ignore[misc]


def test_la_vista_previa_reporta_conflictos():
    con_conflicto = VistaPreviaBundle((), (), (ConflictoBundle("origen", "a", "b"),))
    sin_conflicto = VistaPreviaBundle((AltaPrevista("origen", "a"),), (), ())
    assert not con_conflicto.sin_conflictos
    assert sin_conflicto.sin_conflictos


# -- errores estables: JSON, versión y estructura


def test_el_json_malformado_da_error_estable():
    with pytest.raises(ErrorBundle) as capturado:
        bundle_de_texto("{no es json")
    assert _codigo_de(capturado) == "bundle_error_json_invalido"


def test_los_bytes_que_no_son_utf8_se_rechazan():
    with pytest.raises(ErrorBundle) as capturado:
        bundle_de_texto(b"\xff\xfe{\x00}")
    assert _codigo_de(capturado) == "bundle_error_json_invalido"


def test_la_raiz_debe_ser_un_objeto():
    with pytest.raises(ErrorBundle) as capturado:
        bundle_de_dict([_bundle_valido()])
    assert _codigo_de(capturado) == "bundle_error_estructura"


def test_sin_version_de_esquema_da_error_de_version():
    datos = _bundle_valido()
    del datos["schema_version"]
    with pytest.raises(ErrorBundle) as capturado:
        bundle_de_dict(datos)
    assert _codigo_de(capturado) == "bundle_error_version"


def test_la_version_no_entera_se_rechaza():
    for mala in ("1", True, 1.0, None):
        with pytest.raises(ErrorBundle) as capturado:
            bundle_de_dict(_bundle_valido(schema_version=mala))
        assert _codigo_de(capturado) == "bundle_error_version"


def test_una_version_futura_no_esta_soportada():
    with pytest.raises(ErrorBundle) as capturado:
        bundle_de_dict(_bundle_valido(schema_version=2))
    assert _codigo_de(capturado) == "bundle_error_version_no_soportada"


def test_las_claves_de_la_raiz_son_cerradas():
    sin_origenes = _bundle_valido()
    del sin_origenes["origenes"]
    with pytest.raises(ErrorBundle) as capturado:
        bundle_de_dict(sin_origenes)
    assert _codigo_de(capturado) == "bundle_error_estructura"
    with pytest.raises(ErrorBundle) as capturado:
        bundle_de_dict({**_bundle_valido(), "anexo": []})
    assert _codigo_de(capturado) == "bundle_error_estructura"


# -- valores cerrados: tipos disponibles, política, cortesía, booleanos


def test_solo_se_admiten_los_tipos_de_destino_disponibles():
    con_bd_externa = _bundle_valido()
    con_bd_externa["destinos"][0]["tipo"] = "bd_externa"
    with pytest.raises(ErrorBundle) as capturado:
        bundle_de_dict(con_bd_externa)
    assert _codigo_de(capturado) == "bundle_error_valor_no_valido"


def test_solo_se_admiten_los_tipos_de_origen_disponibles():
    with pytest.raises(ErrorBundle) as capturado:
        bundle_de_dict(_con_origen(tipo="socrata"))
    assert _codigo_de(capturado) == "bundle_error_valor_no_valido"


def test_el_destino_interno_viaja_sin_configuracion_local():
    con_ruta = _bundle_valido()
    con_ruta["destinos"][0]["configuracion"] = {"fichero": "/datos/control.sqlite"}
    with pytest.raises(ErrorBundle) as capturado:
        bundle_de_dict(con_ruta)
    assert _codigo_de(capturado) == "bundle_error_valor_no_valido"


def test_el_destino_csv_exige_su_carpeta():
    sin_carpeta = _bundle_valido()
    sin_carpeta["destinos"][0] = {
        "id": "d-csv",
        "nombre": "csv",
        "tipo": "csv",
        "configuracion": {},
    }
    with pytest.raises(ErrorBundle) as capturado:
        bundle_de_dict(sin_carpeta)
    assert _codigo_de(capturado) == "bundle_error_valor_no_valido"


def test_la_politica_de_versiones_es_cerrada():
    with pytest.raises(ErrorBundle) as capturado:
        bundle_de_dict(_con_origen(politica_versiones="todas"))
    assert _codigo_de(capturado) == "bundle_error_valor_no_valido"


def test_la_cortesia_rechaza_claves_que_no_son_suyas():
    with pytest.raises(ErrorBundle) as capturado:
        bundle_de_dict(_con_origen(cortesia={"timeout": 30, "api_key": "senuelo"}))
    assert _codigo_de(capturado) == "bundle_error_valor_no_valido"


def test_la_cortesia_rechaza_valores_que_no_son_numeros_positivos():
    for mala in ({"timeout": "largo"}, {"rate_limit": 0}, {"reintentos": -1}, {"timeout": True}):
        with pytest.raises(ErrorBundle) as capturado:
            bundle_de_dict(_con_origen(cortesia=mala))
        assert _codigo_de(capturado) == "bundle_error_valor_no_valido"


def test_los_booleanos_son_estrictos():
    with pytest.raises(ErrorBundle) as capturado:
        bundle_de_dict(_con_origen(programacion_activa=1))
    assert _codigo_de(capturado) == "bundle_error_tipo_campo"
    with pytest.raises(ErrorBundle) as capturado:
        bundle_de_dict(_con_campo(incluido="sí"))
    assert _codigo_de(capturado) == "bundle_error_tipo_campo"


def test_versiones_max_es_entero_positivo_o_nulo():
    for malo in (0, -3, "5", True, 2.5):
        with pytest.raises(ErrorBundle) as capturado:
            bundle_de_dict(_con_origen(versiones_max=malo))
        assert _codigo_de(capturado) == "bundle_error_tipo_campo"


def test_la_clave_es_lista_de_textos_no_vacios():
    with pytest.raises(ErrorBundle) as capturado:
        bundle_de_dict(_con_origen(clave=["codigo", ""]))
    assert _codigo_de(capturado) == "bundle_error_tipo_campo"
    with pytest.raises(ErrorBundle) as capturado:
        bundle_de_dict(_con_origen(clave=[3]))
    assert _codigo_de(capturado) == "bundle_error_tipo_campo"


def test_la_frecuencia_son_segundos_decimales_positivos():
    for mala in ("cada hora", "0", "-5", "1e", ""):
        with pytest.raises(ErrorBundle) as capturado:
            bundle_de_dict(_con_origen(frecuencia=mala))
        assert _codigo_de(capturado) == "bundle_error_valor_no_valido"
    bundle_de_dict(_con_origen(frecuencia=None))
    bundle_de_dict(_con_origen(frecuencia="0.5"))


def test_la_url_con_credenciales_se_rechaza():
    with pytest.raises(ErrorBundle) as capturado:
        bundle_de_dict(_con_origen(url="https://usuario:secreto@ejemplo.test/datos"))
    assert _codigo_de(capturado) == "bundle_error_url_con_credenciales"
    assert exigir_url_sin_credenciales("https://ejemplo.test/datos") == (
        "https://ejemplo.test/datos"
    )


# -- referencias, duplicados y árbol de carpetas


def test_las_referencias_colgantes_se_rechazan():
    campo_huerfano = _con_campo(origen_id="o-inexistente")
    with pytest.raises(ErrorBundle) as capturado:
        bundle_de_dict(campo_huerfano)
    assert _codigo_de(capturado) == "bundle_error_referencia"
    destino_ausente = _con_origen(destino_id="d-inexistente")
    with pytest.raises(ErrorBundle) as capturado:
        bundle_de_dict(destino_ausente)
    assert _codigo_de(capturado) == "bundle_error_referencia"
    carpeta_ausente = _con_origen(carpeta_id="c-inexistente")
    with pytest.raises(ErrorBundle) as capturado:
        bundle_de_dict(carpeta_ausente)
    assert _codigo_de(capturado) == "bundle_error_referencia"
    con_padre_fantasma = _bundle_valido()
    con_padre_fantasma["carpetas"] = [
        {"id": "c-1", "nombre": "Datos", "carpeta_padre_id": "c-fantasma"}
    ]
    con_padre_fantasma["origenes"][0]["carpeta_id"] = "c-1"
    with pytest.raises(ErrorBundle) as capturado:
        bundle_de_dict(con_padre_fantasma)
    assert _codigo_de(capturado) == "bundle_error_referencia"


def test_los_ids_duplicados_y_la_pareja_unica_de_campos_se_rechazan():
    repetido = _bundle_valido()
    repetido["origenes"] = [repetido["origenes"][0], dict(repetido["origenes"][0])]
    with pytest.raises(ErrorBundle) as capturado:
        bundle_de_dict(repetido)
    assert _codigo_de(capturado) == "bundle_error_duplicado"
    gemelos = _bundle_valido()
    gemelos["campos"] = [gemelos["campos"][0], {**gemelos["campos"][0], "id": "c-otro"}]
    with pytest.raises(ErrorBundle) as capturado:
        bundle_de_dict(gemelos)
    assert _codigo_de(capturado) == "bundle_error_duplicado"


def test_el_ciclo_de_carpetas_se_rechaza():
    con_ciclo = _bundle_valido()
    con_ciclo["carpetas"] = [
        {"id": "c-1", "nombre": "A", "carpeta_padre_id": "c-2"},
        {"id": "c-2", "nombre": "B", "carpeta_padre_id": "c-1"},
    ]
    con_ciclo["origenes"][0]["carpeta_id"] = "c-1"
    with pytest.raises(ErrorBundle) as capturado:
        bundle_de_dict(con_ciclo)
    assert _codigo_de(capturado) == "bundle_error_ciclo_carpetas"


def test_las_hermanas_ambiguas_del_propio_bundle_se_rechazan():
    ambiguas = _bundle_valido()
    ambiguas["carpetas"] = [
        {"id": "c-1", "nombre": "Datos", "carpeta_padre_id": None},
        {"id": "c-2", "nombre": "  datos ", "carpeta_padre_id": None},
    ]
    ambiguas["origenes"][0]["carpeta_id"] = "c-1"
    with pytest.raises(ErrorBundle) as capturado:
        bundle_de_dict(ambiguas)
    assert _codigo_de(capturado) == "bundle_error_carpetas_ambiguas"


# -- orden canónico


def test_el_orden_del_json_de_entrada_no_cambia_el_orden_canonico():
    desordenado = _bundle_valido()
    desordenado["carpetas"] = [
        {"id": "c-hija", "nombre": "Públicos", "carpeta_padre_id": "c-padre"},
        {"id": "c-padre", "nombre": "Datos", "carpeta_padre_id": None},
    ]
    desordenado["origenes"][0]["carpeta_id"] = "c-hija"
    bundle = bundle_de_dict(desordenado)
    assert [c.id for c in bundle.carpetas] == ["c-padre", "c-hija"]


def test_cortesia_exportable_solo_conserva_las_claves_de_cortesia():
    exportable = cortesia_exportable(
        {"timeout": 30, "rate_limit": 0.5, "reintentos": 2, "api_key": "senuelo", "otro": 1}
    )
    assert exportable == {"timeout": 30, "rate_limit": 0.5, "reintentos": 2}


# -- higiene: nada de red ni scheduler en los módulos del bundle


def test_los_modulos_del_bundle_no_hablan_http_ni_programan_trabajos():
    for ruta in FICHEROS_BUNDLE:
        with open(ruta, encoding="utf-8") as fichero:
            fuente = fichero.read()
        for prohibido in PROHIBIDOS:
            assert prohibido not in fuente, f"{ruta} menciona {prohibido!r}"


# -- el esquema que el bundle produce es el que consume


def test_un_bundle_vacio_es_valido():
    vacio = {
        "schema_version": SCHEMA_VERSION,
        "destinos": [],
        "carpetas": [],
        "origenes": [],
        "campos": [],
    }
    bundle = bundle_de_dict(vacio)
    assert isinstance(bundle, BundleDatos)
    assert bundle.origenes == () and bundle.campos == ()
    assert json.loads(serializar_bundle(bundle).decode("utf-8"))["origenes"] == []


def test_los_campos_quedan_ordenados_por_origen_y_nombre_tecnico():
    bundle_dict = _bundle_valido()
    bundle_dict["campos"] = [
        bundle_dict["campos"][0],
        {
            "id": "c-0",
            "origen_id": "o-1",
            "nombre_tecnico": "anio",
            "nombre_visible": "Año",
            "descripcion": "",
            "tipo_dato": None,
            "ruta_extraccion": "anio",
            "incluido": True,
        },
    ]
    bundle = bundle_de_dict(bundle_dict)
    assert [c.nombre_tecnico for c in bundle.campos] == ["anio", "codigo"]
    assert isinstance(bundle.campos[0], BundleCampo)
