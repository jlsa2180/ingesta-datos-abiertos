# B09 / P11 (parte del conector): el conector json_api declarativo contra la fixture
# versionada de World Bank servida por respx — nunca hay red real.

import json
from collections.abc import Iterable
from datetime import UTC, datetime
from pathlib import Path
from types import SimpleNamespace

import httpx
import pytest
from httpx import Response

from ingesta.almacenamiento import OrigenRegistro
from ingesta.fuentes import (
    ErrorConfiguracion,
    ErrorDato,
    ErrorHttp,
    ErrorLectura,
    ErrorPaginacion,
    ErrorRed,
    ErrorRespuesta,
    FuenteJsonApi,
    validar_configuracion,
)

URL = "https://api.worldbank.test/v2/country/all/indicator/SP.POP.TOTL"
FIXTURES = Path(__file__).parent.parent / "fixtures" / "worldbank"


def fixture(nombre: str) -> dict | list:
    return json.loads((FIXTURES / nombre).read_text(encoding="utf-8"))


def origen(**cambios) -> OrigenRegistro:
    valores = dict(
        id="o1",
        nombre="worldbank",
        descripcion="",
        carpeta_id=None,
        tipo="json_api",
        url=URL,
        configuracion_extraccion={},
        programacion_activa=False,
        frecuencia=None,
        politica_versiones="solo_ultima",
        cortesia={},
        destino_id="d1",
        clave=("pais", "anio"),
        versiones_max=None,
        credenciales_ref=None,
        creado_en=datetime(2026, 1, 1, tzinfo=UTC),
        actualizado_en=datetime(2026, 1, 1, tzinfo=UTC),
        ultimo_error=None,
    )
    valores.update(cambios)
    return OrigenRegistro(**valores)


def configuracion(**cambios) -> dict:
    declarada = {
        "ruta_registros": "[1]",
        "parametros": {"formato": "json"},
        "paginacion": {
            "parametro_pagina": "page",
            "parametro_tamano": "per_page",
            "tamano_pagina": 2,
        },
        "mapeo": {
            "pais": "country.value",
            "anio": "date",
            "poblacion": "value",
            "decimal": "decimal",
        },
    }
    for clave, valor in cambios.items():
        if valor is None:  # None = quitar la clave (p. ej. sin paginación)
            declarada.pop(clave, None)
        else:
            declarada[clave] = valor
    return declarada


class ReceptorFalso:
    """Receptor de campos que registra las altas, como haría el catálogo."""

    def __init__(self) -> None:
        self.creados: list[tuple[str, str | None]] = []

    def campos_de(self, origen_id: str) -> Iterable[object]:
        return [SimpleNamespace(nombre_tecnico=tecnico) for tecnico, _ruta in self.creados]

    def crear_campo(
        self,
        origen_id: str,
        nombre_tecnico: str,
        nombre_visible: str,
        *,
        descripcion: str = "",
        tipo_dato: str | None = None,
        ruta_extraccion: str | None = None,
        incluido: bool = True,
    ):
        self.creados.append((nombre_tecnico, ruta_extraccion))
        return SimpleNamespace(nombre_tecnico=nombre_tecnico, ruta_extraccion=ruta_extraccion)


def test_recorre_todas_las_paginas_de_la_fixture_conservando_tipos_y_nulos(respx_mock):
    ruta = respx_mock.get(URL).mock(
        side_effect=[
            Response(200, json=fixture("pagina_1.json")),
            Response(200, json=fixture("pagina_2.json")),
            Response(200, json=fixture("pagina_vacia.json")),
        ]
    )
    fuente = FuenteJsonApi()

    filas = list(fuente.leer(origen(configuracion_extraccion=configuracion())))

    assert [fila["pais"] for fila in filas] == ["España", "Francia", "Alemania"]
    # tipos sin coaccionar: la población es número y el año, texto ("2023" ≠ 2023)
    assert filas[0]["poblacion"] == 48373361 and isinstance(filas[0]["poblacion"], int)
    assert filas[0]["anio"] == "2023" and isinstance(filas[0]["anio"], str)
    # número 1 en la primera página y texto "1" en la última: no se igualan
    assert filas[0]["decimal"] == 1 and isinstance(filas[0]["decimal"], int)
    assert filas[2]["decimal"] == "1" and isinstance(filas[2]["decimal"], str)
    # el nulo de Alemania (value: null) llega como None, no como vacío ni 0
    assert filas[2]["poblacion"] is None
    # paginación declarativa: page 1→3 con per_page fijo y el parámetro base en todas
    assert [llamada.request.url.params["page"] for llamada in ruta.calls] == ["1", "2", "3"]
    assert {llamada.request.url.params["per_page"] for llamada in ruta.calls} == {"2"}
    assert {llamada.request.url.params["formato"] for llamada in ruta.calls} == {"json"}


def test_la_pagina_vacia_final_termina_el_recorrido_sin_pedir_otra_pagina(respx_mock):
    ruta = respx_mock.get(URL).mock(
        side_effect=[
            Response(200, json=fixture("pagina_1.json")),
            Response(200, json=fixture("pagina_vacia.json")),
        ]
    )

    filas = list(FuenteJsonApi().leer(origen(configuracion_extraccion=configuracion())))

    assert [fila["pais"] for fila in filas] == ["España", "Francia"]
    assert len(ruta.calls) == 2


def test_un_json_malformado_da_error_de_respuesta_y_no_filas(respx_mock):
    respx_mock.get(URL).mock(
        side_effect=Response(
            200,
            content=(FIXTURES / "malformado.json").read_bytes(),
            headers={"content-type": "application/json"},
        )
    )

    with pytest.raises(ErrorRespuesta, match="no es JSON válido"):
        list(FuenteJsonApi().leer(origen(configuracion_extraccion=configuracion())))


@pytest.mark.parametrize("estado", [404, 500])
def test_un_estado_http_no_exitoso_da_error_http(respx_mock, estado):
    respx_mock.get(URL).mock(side_effect=Response(estado, json={"message": "fuera de servicio"}))

    with pytest.raises(ErrorHttp, match=str(estado)):
        list(FuenteJsonApi().leer(origen(configuracion_extraccion=configuracion())))


def test_un_timeout_se_traduce_a_error_de_red(respx_mock):
    respx_mock.get(URL).mock(side_effect=httpx.ReadTimeout("se agotó la espera"))

    with pytest.raises(ErrorRed, match="timeout"):
        list(FuenteJsonApi().leer(origen(configuracion_extraccion=configuracion())))


@pytest.mark.parametrize("no_estandar", [b"NaN", b"Infinity", b"-Infinity"])
def test_nan_e_infinito_se_rechazan_sin_producir_json_no_estandar(respx_mock, no_estandar):
    cuerpo = (
        b'[{"page": 1, "pages": 1}, [{"country": {"value": "X"}, "value": ' + no_estandar + b"}]]"
    )
    respx_mock.get(URL).mock(
        side_effect=Response(200, content=cuerpo, headers={"content-type": "application/json"})
    )

    # json.loads sí acepta NaN/Infinity: la normalización es quien los rechaza explícitamente
    declarada = configuracion(mapeo={"valor": "value"})
    with pytest.raises(ErrorDato, match="JSON no permite NaN ni Infinity"):
        list(FuenteJsonApi().leer(origen(configuracion_extraccion=declarada)))


@pytest.mark.parametrize(
    "cambios, detalle",
    [
        ({"url": "api.worldbank.test/v2/datos"}, "URL no válida"),
        ({"url": "ftp://api.worldbank.test/v2/datos"}, "URL no válida"),
        ({"url": ""}, "URL no válida"),
        ({"tipo": "ckan"}, "no gestiona el tipo"),
        ({"configuracion_extraccion": {"metodo": "POST", "ruta_registros": "[1]"}}, "metodo"),
        ({"configuracion_extraccion": {}}, "ruta_registros"),
        ({"configuracion_extraccion": {"ruta_registros": 1}}, "debe ser texto"),
        ({"configuracion_extraccion": {"ruta_registros": "a..b"}}, "no válida"),
        ({"configuracion_extraccion": {"ruta_registros": "[x]"}}, "no válida"),
        (
            {"configuracion_extraccion": {"ruta_registros": "[1]", "parametros": {"a": [1]}}},
            "escalar",
        ),
        (
            {"configuracion_extraccion": {"ruta_registros": "[1]", "desconocida": True}},
            "no reconocidas",
        ),
        (
            {
                "configuracion_extraccion": {
                    "ruta_registros": "[1]",
                    "paginacion": {"tamano_pagina": 2},
                }
            },
            "parametro_pagina",
        ),
        (
            {
                "configuracion_extraccion": {
                    "ruta_registros": "[1]",
                    "paginacion": {"parametro_pagina": "p", "parametro_tamano": "pp"},
                }
            },
            "juntos",
        ),
        (
            {
                "configuracion_extraccion": {
                    "ruta_registros": "[1]",
                    "paginacion": {
                        "parametro_pagina": "p",
                        "parametro_tamano": "pp",
                        "tamano_pagina": 0,
                    },
                }
            },
            "entero",
        ),
        (
            {
                "configuracion_extraccion": {
                    "ruta_registros": "[1]",
                    "paginacion": {"parametro_pagina": "p", "primera_pagina": -1},
                }
            },
            "entero",
        ),
        (
            {
                "configuracion_extraccion": {
                    "ruta_registros": "[1]",
                    "paginacion": {"parametro_pagina": "p", "paginas_max": 0},
                }
            },
            "entero",
        ),
        (
            {
                "configuracion_extraccion": {
                    "ruta_registros": "[1]",
                    "paginacion": {"parametro_pagina": "p", "otra": 1},
                }
            },
            "no reconocidas",
        ),
        (
            {"configuracion_extraccion": {"ruta_registros": "[1]", "mapeo": {}}},
            "vacío",
        ),
        (
            {
                "configuracion_extraccion": {
                    "ruta_registros": "[1]",
                    "mapeo": {"pais con espacio": "a"},
                }
            },
            "nombre técnico",
        ),
        (
            {
                "configuracion_extraccion": {
                    "ruta_registros": "[1]",
                    "mapeo": {"pais": "a", "Pais": "b"},
                }
            },
            "misma columna",
        ),
        (
            {"configuracion_extraccion": {"ruta_registros": "[1]", "mapeo": {"pais": "a..b"}}},
            "no válida",
        ),
        (
            {"cortesia": {"timeout": -1}, "configuracion_extraccion": {"ruta_registros": "[1]"}},
            "cortesia.timeout",
        ),
        (
            {"cortesia": {"timeout": "5"}, "configuracion_extraccion": {"ruta_registros": "[1]"}},
            "cortesia.timeout",
        ),
    ],
)
def test_una_configuracion_invalida_falla_antes_de_hacer_http(respx_mock, cambios, detalle):
    with pytest.raises(ErrorConfiguracion, match=detalle):
        FuenteJsonApi().leer(origen(**cambios))
    assert len(respx_mock.calls) == 0  # nada salió por red


def test_validar_configuracion_resuelve_las_rutas_declaradas():
    config = validar_configuracion(origen(configuracion_extraccion=configuracion()))

    assert config.url == URL
    assert config.ruta_registros == (1,)
    assert config.parametros == {"formato": "json"}
    assert (config.paginacion.parametro_pagina, config.paginacion.tamano_pagina) == ("page", 2)
    assert config.mapeo["pais"] == ("country", "value")


def test_sin_paginacion_hay_una_sola_peticion_aunque_la_pagina_traiga_registros(respx_mock):
    ruta = respx_mock.get(URL).mock(side_effect=Response(200, json=fixture("pagina_1.json")))

    filas = list(
        FuenteJsonApi().leer(
            origen(
                configuracion_extraccion={
                    "ruta_registros": "[1]",
                    "mapeo": {"pais": "country.value"},
                }
            )
        )
    )

    assert [fila["pais"] for fila in filas] == ["España", "Francia"]
    assert len(ruta.calls) == 1


def test_sin_mapeo_los_registros_pasan_tal_cual_con_tipos_y_nulos(respx_mock):
    respx_mock.get(URL).mock(side_effect=Response(200, json=fixture("pagina_2.json")))

    filas = list(FuenteJsonApi().leer(origen(configuracion_extraccion={"ruta_registros": "[1]"})))

    registro = filas[0]
    assert registro["country"] == {"id": "DE", "value": "Alemania"}  # el objeto anidado se conserva
    assert registro["value"] is None
    assert registro["date"] == "2022"


def test_un_mapeo_hacia_una_clave_que_falta_en_el_registro_da_error_de_respuesta(respx_mock):
    respx_mock.get(URL).mock(
        side_effect=Response(200, json=[{"page": 1, "pages": 1}, [{"country": {}}]])
    )
    declarada = configuracion(parametros=None, paginacion=None, mapeo={"pais": "country.value"})

    with pytest.raises(ErrorRespuesta, match=r"mapeo\[pais\] no existe"):
        list(FuenteJsonApi().leer(origen(configuracion_extraccion=declarada)))


def test_un_registro_que_no_es_objeto_da_error_de_respuesta(respx_mock):
    respx_mock.get(URL).mock(
        side_effect=Response(200, json=[{"page": 1, "pages": 1}, ["no-soy-objeto"]])
    )

    with pytest.raises(ErrorRespuesta, match="no es un objeto"):
        list(FuenteJsonApi().leer(origen(configuracion_extraccion={"ruta_registros": "[1]"})))


def test_una_ruta_registros_fuera_de_la_respuesta_da_error_de_respuesta(respx_mock):
    respx_mock.get(URL).mock(side_effect=Response(200, json=[{"page": 1, "pages": 1}, []]))

    with pytest.raises(ErrorRespuesta, match="índice 5"):
        list(FuenteJsonApi().leer(origen(configuracion_extraccion={"ruta_registros": "[5]"})))


def test_paginas_max_corta_un_recorrido_que_no_termina(respx_mock):
    respx_mock.get(URL).mock(side_effect=Response(200, json=fixture("pagina_1.json")))

    declarada = configuracion(
        paginacion={
            "parametro_pagina": "page",
            "parametro_tamano": "per_page",
            "tamano_pagina": 2,
            "paginas_max": 2,
        }
    )
    with pytest.raises(ErrorPaginacion, match="paginas_max"):
        list(FuenteJsonApi().leer(origen(configuracion_extraccion=declarada)))


def test_entrega_el_mapeo_de_campos_al_receptor_y_no_duplica_existentes(respx_mock):
    respx_mock.get(URL).mock(side_effect=Response(200, json=fixture("pagina_1.json")))
    receptor = ReceptorFalso()
    fuente = FuenteJsonApi(receptor_campos=receptor)
    declarada = configuracion(parametros={}, paginacion=None)

    list(fuente.leer(origen(configuracion_extraccion=declarada)))
    list(fuente.leer(origen(configuracion_extraccion=declarada)))

    # creó los cuatro campos del mapeo con su ruta y, en la segunda lectura, no duplicó
    assert receptor.creados == [
        ("pais", "country.value"),
        ("anio", "date"),
        ("poblacion", "value"),
        ("decimal", "decimal"),
    ]


def test_los_errores_de_lectura_son_de_la_familia_error_lectura(respx_mock):
    respx_mock.get(URL).mock(side_effect=Response(503, json={}))

    with pytest.raises(ErrorLectura):
        list(FuenteJsonApi().leer(origen(configuracion_extraccion=configuracion())))
