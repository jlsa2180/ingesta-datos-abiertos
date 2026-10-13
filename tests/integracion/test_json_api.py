# B09 / P11 (parte del conector): el conector json_api declarativo contra la fixture
# versionada de World Bank servida por respx — nunca hay red real.

import json
import threading
from collections.abc import Iterable
from datetime import UTC, datetime
from pathlib import Path
from types import SimpleNamespace

import httpx
import pytest
from httpx import Response

from ingesta.almacenamiento import OrigenRegistro
from ingesta.fuentes import (
    MOTIVACION_AUTOMATICA,
    CortesiaPorDominio,
    ErrorConfiguracion,
    ErrorDato,
    ErrorHttp,
    ErrorLectura,
    ErrorPaginacion,
    ErrorRed,
    ErrorRespuesta,
    FuenteJsonApi,
    PoliticaReintentos,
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


class CatalogoFalso:
    """Puerto de rutas de extracción de prueba: registra altas y cambios con su contexto.

    Empieza con los campos que se le siembran (nombre_técnico, ruta) y se comporta
    como el catálogo real a efectos del conector: lo creado aparece en ``campos_de``
    y un cambio de ruta a la ya vigente no queda registrado (no-op sin evento).
    """

    def __init__(self, campos: dict[str, str] | None = None) -> None:
        self.sembrados = dict(campos or {})
        self.altas: list[dict] = []
        self.cambios: list[dict] = []
        self.consultas = 0

    def _campo(self, tecnico: str, ruta: str | None) -> SimpleNamespace:
        return SimpleNamespace(id=f"c-{tecnico}", nombre_tecnico=tecnico, ruta_extraccion=ruta)

    def campos_de(self, origen_id: str) -> Iterable[object]:
        self.consultas += 1
        vigentes = {**self.sembrados}
        for alta in self.altas:
            vigentes[alta["nombre_tecnico"]] = alta["ruta_extraccion"]
        return [self._campo(tecnico, ruta) for tecnico, ruta in vigentes.items()]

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
        actor: str = "sistema",
        motivacion: str = "",
        origen_cambio: str = "sistema",
    ):
        self.altas.append(
            dict(
                origen_id=origen_id,
                nombre_tecnico=nombre_tecnico,
                nombre_visible=nombre_visible,
                ruta_extraccion=ruta_extraccion,
                actor=actor,
                motivacion=motivacion,
                origen_cambio=origen_cambio,
            )
        )
        return self._campo(nombre_tecnico, ruta_extraccion)

    def cambiar_ruta_extraccion(
        self,
        campo_id: str,
        ruta_nueva: str | None,
        *,
        actor: str,
        motivacion: str,
        origen_cambio: str,
    ):
        self.cambios.append(
            dict(
                campo_id=campo_id,
                ruta_nueva=ruta_nueva,
                actor=actor,
                motivacion=motivacion,
                origen_cambio=origen_cambio,
            )
        )
        return SimpleNamespace(id=campo_id, ruta_extraccion=ruta_nueva)

    def historial_rutas_extraccion(self, campo_id: str) -> list[object]:
        return []


def test_el_doble_de_catalogo_satisface_el_puerto_real():
    from ingesta.catalogo import PuertoRutasExtraccion

    assert isinstance(CatalogoFalso(), PuertoRutasExtraccion)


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
        # la query de la URL se perdería al añadir los parámetros (httpx la sustituye):
        # se rechaza y se manda a declarar esos valores en parametros (hallazgo 1)
        ({"url": f"{URL}?formato=json"}, "parametros"),
        ({"url": f"{URL}?formato=json&per_page=50"}, "parametros"),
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


def test_paginas_max_cuenta_todas_las_peticiones_incluida_la_pagina_vacia_final(respx_mock):
    # 2 páginas de datos + la vacía final: justo el límite de 3 → recorrido completo
    ruta = respx_mock.get(URL).mock(
        side_effect=[
            Response(200, json=fixture("pagina_1.json")),
            Response(200, json=fixture("pagina_2.json")),
            Response(200, json=fixture("pagina_vacia.json")),
        ]
    )
    declarada = configuracion(
        paginacion={
            "parametro_pagina": "page",
            "parametro_tamano": "per_page",
            "tamano_pagina": 2,
            "paginas_max": 3,
        }
    )

    filas = list(FuenteJsonApi().leer(origen(configuracion_extraccion=declarada)))

    assert [fila["pais"] for fila in filas] == ["España", "Francia", "Alemania"]
    assert len(ruta.calls) == 3  # 2 de datos + la vacía final: el límite las incluye


def test_paginas_max_que_no_deja_hueco_para_la_vacia_final_da_error(respx_mock):
    # 2 páginas de datos con paginas_max=2: la vacía no cabría → error en cuanto se
    # alcanza el límite, sin pedir una tercera página
    ruta = respx_mock.get(URL).mock(
        side_effect=[
            Response(200, json=fixture("pagina_1.json")),
            Response(200, json=fixture("pagina_2.json")),
            Response(200, json=fixture("pagina_1.json")),  # delataría una petición de más
        ]
    )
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

    assert len(ruta.calls) == 2


def test_entrega_el_mapeo_al_catalogo_crea_los_que_faltan_y_no_duplica(respx_mock):
    respx_mock.get(URL).mock(side_effect=Response(200, json=fixture("pagina_1.json")))
    catalogo = CatalogoFalso()
    fuente = FuenteJsonApi(catalogo=catalogo)
    declarada = configuracion(parametros={}, paginacion=None)

    list(fuente.leer(origen(configuracion_extraccion=declarada)))
    list(fuente.leer(origen(configuracion_extraccion=declarada)))

    # creó los cuatro campos del mapeo con su ruta y, en la segunda lectura, no duplicó
    assert [alta["nombre_tecnico"] for alta in catalogo.altas] == [
        "pais",
        "anio",
        "poblacion",
        "decimal",
    ]
    assert [alta["ruta_extraccion"] for alta in catalogo.altas] == [
        "country.value",
        "date",
        "value",
        "decimal",
    ]
    assert catalogo.cambios == []  # nada que actualizar: sin eventos de cambio


def test_actualiza_solo_la_ruta_de_los_existentes_y_preserva_lo_editado(respx_mock):
    respx_mock.get(URL).mock(side_effect=Response(200, json=fixture("pagina_1.json")))
    # pais existe con otra ruta (a actualizar); anio ya tiene la vigente (no-op);
    # poblacion y decimal faltan (altas)
    catalogo = CatalogoFalso(campos={"pais": "country.id", "anio": "date"})
    fuente = FuenteJsonApi(
        catalogo=catalogo,
        actor="importador",
        motivacion="carga inicial del mapeo declarado",
        origen_cambio="importacion",
    )
    declarada = configuracion(parametros={}, paginacion=None)

    list(fuente.leer(origen(configuracion_extraccion=declarada)))

    assert [alta["nombre_tecnico"] for alta in catalogo.altas] == ["poblacion", "decimal"]
    assert [(c["campo_id"], c["ruta_nueva"]) for c in catalogo.cambios] == [
        ("c-pais", "country.value")
    ]
    cambio = catalogo.cambios[0]
    assert (cambio["actor"], cambio["origen_cambio"]) == ("importador", "importacion")
    assert cambio["motivacion"] == "carga inicial del mapeo declarado"
    # las altas llevan el mismo contexto auditado del llamador
    assert all(
        alta["actor"] == "importador" and alta["origen_cambio"] == "importacion"
        for alta in catalogo.altas
    )


def test_cada_campo_se_entrega_en_una_operacion_separada_sin_envoltorio(respx_mock):
    respx_mock.get(URL).mock(side_effect=Response(200, json=fixture("pagina_1.json")))
    catalogo = CatalogoFalso(campos={"pais": "otra"})
    fuente = FuenteJsonApi(catalogo=catalogo)
    declarada = configuracion(parametros={}, paginacion=None)

    list(fuente.leer(origen(configuracion_extraccion=declarada)))

    # 1 alta + 1 cambio invocados uno a uno: el conector no abre transacción alguna
    # (la atomicidad es individual por campo, no de lote)
    assert len(catalogo.altas) + len(catalogo.cambios) == 4


def test_el_mapeo_se_entrega_solo_tras_recibir_y_validar_la_primera_pagina(respx_mock):
    huella: list[str] = []

    def _servir(request):
        huella.append("http")
        return Response(200, json=fixture("pagina_1.json"))

    respx_mock.get(URL).mock(side_effect=_servir)
    catalogo = CatalogoFalso()
    consulta_llana = catalogo.campos_de
    catalogo.campos_de = lambda origen_id: (huella.append("entrega"), consulta_llana(origen_id))[1]
    declarada = configuracion(parametros=None, paginacion=None)

    list(FuenteJsonApi(catalogo=catalogo).leer(origen(configuracion_extraccion=declarada)))

    # la primera petición va antes que la entrega del mapeo
    assert huella == ["http", "entrega"]


@pytest.mark.parametrize("fallo", ["http", "json"])
def test_una_primera_pagina_invalida_no_toca_el_catalogo(respx_mock, fallo):
    if fallo == "http":
        respx_mock.get(URL).mock(side_effect=Response(500, json={}))
    else:
        respx_mock.get(URL).mock(
            side_effect=Response(
                200,
                content=(FIXTURES / "malformado.json").read_bytes(),
                headers={"content-type": "application/json"},
            )
        )
    catalogo = CatalogoFalso()

    with pytest.raises(ErrorLectura):
        list(
            FuenteJsonApi(catalogo=catalogo).leer(origen(configuracion_extraccion=configuracion()))
        )

    assert catalogo.consultas == 0  # ni siquiera preguntó por los campos existentes


def test_sin_puerto_de_catalogo_no_se_toca_el_catalogo_y_la_lectura_funciona(respx_mock):
    respx_mock.get(URL).mock(side_effect=Response(200, json=fixture("pagina_1.json")))
    declarada = configuracion(parametros={}, paginacion=None)

    filas = list(FuenteJsonApi().leer(origen(configuracion_extraccion=declarada)))

    assert [fila["pais"] for fila in filas] == ["España", "Francia"]


def test_sin_mapeo_el_puerto_inyectado_no_se_consulta_ni_se_escribe(respx_mock):
    respx_mock.get(URL).mock(side_effect=Response(200, json=fixture("pagina_1.json")))
    catalogo = CatalogoFalso()

    filas = list(
        FuenteJsonApi(catalogo=catalogo).leer(
            origen(configuracion_extraccion={"ruta_registros": "[1]"})
        )
    )

    assert filas
    assert catalogo.consultas == 0 and catalogo.altas == [] and catalogo.cambios == []


@pytest.mark.parametrize("existente,declarado", [("Pais", "pais"), ("pais", "Pais")])
def test_una_colision_normalizada_con_el_catalogo_se_rechaza_antes_de_escribir(
    respx_mock, existente, declarado
):
    respx_mock.get(URL).mock(side_effect=Response(200, json=fixture("pagina_1.json")))
    catalogo = CatalogoFalso(campos={existente: "country.id"})
    # anio sería nuevo: no debe darse de alta tampoco, el rechazo va antes de escribir nada
    declarada = configuracion(
        parametros={}, paginacion=None, mapeo={declarado: "country.value", "anio": "date"}
    )

    with pytest.raises(ErrorConfiguracion, match="colisiona normalizado"):
        list(FuenteJsonApi(catalogo=catalogo).leer(origen(configuracion_extraccion=declarada)))

    assert catalogo.altas == [] and catalogo.cambios == []


@pytest.mark.parametrize(
    "contexto, detalle",
    [
        ({"origen_cambio": "importacion"}, "motivación"),
        ({"actor": "", "motivacion": "m", "origen_cambio": "manual"}, "actor"),
        ({"actor": "a", "motivacion": " ", "origen_cambio": "manual"}, "motivación"),
        ({"actor": "a", "motivacion": "m", "origen_cambio": "otro"}, "Origen del cambio"),
    ],
)
def test_un_contexto_de_cambio_invalido_se_rechaza_antes_de_nada(contexto, detalle):
    with pytest.raises(ValueError, match=detalle):
        FuenteJsonApi(catalogo=CatalogoFalso(), **contexto)


def test_el_contexto_de_importacion_exige_actor_y_motivacion_y_llegan_al_catalogo(respx_mock):
    respx_mock.get(URL).mock(side_effect=Response(200, json=fixture("pagina_1.json")))
    catalogo = CatalogoFalso()
    declarada = configuracion(parametros={}, paginacion=None, mapeo={"pais": "country.value"})

    list(
        FuenteJsonApi(
            catalogo=catalogo,
            actor="cargador-de-configuracion",
            motivacion="importación del mapeo_worldbank.yaml",
            origen_cambio="importacion",
        ).leer(origen(configuracion_extraccion=declarada))
    )

    assert catalogo.altas[0]["actor"] == "cargador-de-configuracion"
    assert catalogo.altas[0]["motivacion"] == "importación del mapeo_worldbank.yaml"
    assert catalogo.altas[0]["origen_cambio"] == "importacion"


def test_el_contexto_por_defecto_actualiza_un_campo_existente_con_motivacion_automatica(
    respx_mock,
):
    respx_mock.get(URL).mock(side_effect=Response(200, json=fixture("pagina_1.json")))
    # «pais» ya está en el catálogo de un alta automática previa sin ruta: la entrega
    # con el contexto por defecto (sistema, motivación sin declarar) debe actualizarle
    # la ruta y completar el resto del mapeo, no estrellarse dejando altas a medias
    catalogo = CatalogoFalso(campos={"pais": None})
    declarada = configuracion(parametros={}, paginacion=None)

    list(FuenteJsonApi(catalogo=catalogo).leer(origen(configuracion_extraccion=declarada)))

    cambio = catalogo.cambios[0]
    assert (cambio["campo_id"], cambio["ruta_nueva"]) == ("c-pais", "country.value")
    assert cambio["motivacion"] == MOTIVACION_AUTOMATICA
    assert cambio["origen_cambio"] == "sistema"
    assert all(alta["motivacion"] == MOTIVACION_AUTOMATICA for alta in catalogo.altas)


def test_un_contexto_invalido_al_entregar_se_rechaza_sin_dejar_altas_parciales(respx_mock):
    respx_mock.get(URL).mock(side_effect=Response(200, json=fixture("pagina_1.json")))
    catalogo = CatalogoFalso(campos={"pais": "country.id"})
    fuente = FuenteJsonApi(
        catalogo=catalogo, actor="ana", motivacion="importación", origen_cambio="importacion"
    )
    # el constructor no admite un contexto inválido: se corrompe después, para exigir
    # que la entrega lo detecte con sus reglas y no escriba nada (ni altas)
    fuente._motivacion = ""
    declarada = configuracion(parametros={}, paginacion=None)

    with pytest.raises(ErrorConfiguracion, match="motivación"):
        list(fuente.leer(origen(configuracion_extraccion=declarada)))

    assert catalogo.altas == [] and catalogo.cambios == []


class ClienteEspia:
    """Cliente HTTP mínimo que apunta el timeout de cada petición que recibe."""

    def __init__(self, respuesta: httpx.Response) -> None:
        self._respuesta = respuesta
        self.timeouts: list[httpx.Timeout | None] = []

    def get(self, url, params=None, **extra):
        self.timeouts.append(extra.get("timeout"))
        return self._respuesta


def test_el_timeout_de_cortesia_llega_al_cliente_inyectado():
    respuesta = httpx.Response(
        200, json=fixture("pagina_1.json"), request=httpx.Request("GET", URL)
    )
    cliente = ClienteEspia(respuesta)
    declarada = configuracion(parametros=None, paginacion=None)

    list(
        FuenteJsonApi(cliente=cliente).leer(
            origen(configuracion_extraccion=declarada, cortesia={"timeout": 7})
        )
    )

    assert cliente.timeouts == [httpx.Timeout(7)]


def test_sin_cortesia_el_cliente_inyectado_conserva_su_timeout_propio():
    respuesta = httpx.Response(
        200, json=fixture("pagina_1.json"), request=httpx.Request("GET", URL)
    )
    cliente = ClienteEspia(respuesta)
    declarada = configuracion(parametros=None, paginacion=None)

    list(FuenteJsonApi(cliente=cliente).leer(origen(configuracion_extraccion=declarada)))

    assert cliente.timeouts == [None]


def test_los_errores_de_lectura_son_de_la_familia_error_lectura(respx_mock):
    respx_mock.get(URL).mock(side_effect=Response(503, json={}))

    with pytest.raises(ErrorLectura):
        list(FuenteJsonApi().leer(origen(configuracion_extraccion=configuracion())))


# -- cortesía HTTP por dominio compartida (B50, P14) ------------------------------


OTRA_URL = "https://api.worldbank.test/v2/otro/indicador"
URL_AJENA = "https://otros.test/datos"


class RelojCortesia:
    """Monótono falso y seguro para hilos: dormir avanza el tiempo, sin demoras reales."""

    def __init__(self) -> None:
        self._cerrojo = threading.Lock()
        self.momento = 0.0
        self.esperas: list[float] = []

    def ahora(self) -> float:
        with self._cerrojo:
            return self.momento

    def dormir(self, segundos: float) -> None:
        with self._cerrojo:
            self.esperas.append(segundos)
            self.momento += segundos


def una_pagina(respx_mock, url: str) -> None:
    respx_mock.get(url).mock(
        side_effect=[
            Response(200, json=fixture("pagina_1.json")),
            Response(200, json=fixture("pagina_2.json")),
            Response(200, json=fixture("pagina_vacia.json")),
        ]
    )


def test_el_rate_limit_del_origen_espacia_cada_pagina_con_reloj_falso(respx_mock):
    una_pagina(respx_mock, URL)
    reloj = RelojCortesia()

    filas = list(
        FuenteJsonApi(cortesia=CortesiaPorDominio(reloj=reloj.ahora, espera=reloj.dormir)).leer(
            origen(configuracion_extraccion=configuracion(), cortesia={"rate_limit": 2})
        )
    )

    assert [fila["pais"] for fila in filas] == ["España", "Francia", "Alemania"]
    # 3 peticiones al mismo dominio a 2 peticiones/segundo: la 2ª y la 3ª esperan 0,5 s
    assert reloj.esperas == [0.5, 0.5]
    assert reloj.momento == 1.0


def test_ninguna_peticion_de_json_api_consulta_robots(respx_mock):
    una_pagina(respx_mock, URL)

    list(
        FuenteJsonApi(cortesia=CortesiaPorDominio(rate_limit_por_defecto=2)).leer(
            origen(configuracion_extraccion=configuracion())
        )
    )

    # su tipo de acceso no requiere robots.txt: ni una solicitud al dominio ajeno
    assert respx_mock.calls
    assert all("robots.txt" not in str(llamada.request.url) for llamada in respx_mock.calls)


def test_dos_fuentes_del_mismo_dominio_comparten_el_turno_de_cortesia(respx_mock):
    una_pagina(respx_mock, URL)
    respx_mock.get(OTRA_URL).mock(return_value=Response(200, json=fixture("pagina_1.json")))
    respx_mock.get(URL_AJENA).mock(return_value=Response(200, json=fixture("pagina_1.json")))
    reloj = RelojCortesia()
    compartida = CortesiaPorDominio(reloj=reloj.ahora, espera=reloj.dormir)

    # dos orígenes del MISMO dominio, cada uno con su conector y su rate limit
    list(
        FuenteJsonApi(cortesia=compartida).leer(
            origen(
                id="o1",
                url=URL,
                configuracion_extraccion=configuracion(parametros=None, paginacion=None),
                cortesia={"rate_limit": 2},
            )
        )
    )
    list(
        FuenteJsonApi(cortesia=compartida).leer(
            origen(
                id="o2",
                url=OTRA_URL,
                configuracion_extraccion=configuracion(parametros=None, paginacion=None),
                cortesia={"rate_limit": 2},
            )
        )
    )
    # un tercer origen en OTRO dominio no hereda la espera del primero
    list(
        FuenteJsonApi(cortesia=compartida).leer(
            origen(
                id="o3",
                url=URL_AJENA,
                configuracion_extraccion=configuracion(parametros=None, paginacion=None),
                cortesia={"rate_limit": 2},
            )
        )
    )

    assert reloj.esperas == [0.5]  # solo el segundo origen del dominio compartido espera


def test_origenes_concurrentes_del_mismo_dominio_respetan_el_turno_compartido():
    reloj = RelojCortesia()
    compartida = CortesiaPorDominio(reloj=reloj.ahora, espera=reloj.dormir)
    respuesta = httpx.Response(
        200, json=fixture("pagina_1.json"), request=httpx.Request("GET", URL)
    )
    declarada = configuracion(parametros=None, paginacion=None)
    resultados: list[list] = []

    def ingesta(id_origen: str) -> None:
        cliente = ClienteEspia(respuesta)
        filas = list(
            FuenteJsonApi(cliente=cliente, cortesia=compartida).leer(
                origen(id=id_origen, configuracion_extraccion=declarada, cortesia={"rate_limit": 1})
            )
        )
        resultados.append(filas)

    hilos = [threading.Thread(target=ingesta, args=(f"o{n}",)) for n in range(2)]
    for hilo in hilos:
        hilo.start()
    for hilo in hilos:
        hilo.join()

    # ambas ingestas completan y el dominio concede turnos separados 1 segundo:
    # solo uno de los dos orígenes espera, quien llegó al segundo turno
    assert len(resultados) == 2 and all(filas for filas in resultados)
    assert reloj.esperas == [1.0]
    assert reloj.momento == 1.0


def test_el_rate_limit_global_se_hereda_cuando_el_origen_no_lo_declara(respx_mock):
    una_pagina(respx_mock, URL)
    reloj = RelojCortesia()

    list(
        FuenteJsonApi(
            cortesia=CortesiaPorDominio(
                rate_limit_por_defecto=2, reloj=reloj.ahora, espera=reloj.dormir
            )
        ).leer(origen(configuracion_extraccion=configuracion(), cortesia={}))
    )

    assert reloj.esperas == [0.5, 0.5]  # hereda el global sin declararlo el origen


def test_el_rate_limit_del_origen_manda_sobre_el_global(respx_mock):
    respx_mock.get(URL).mock(return_value=Response(200, json=fixture("pagina_1.json")))
    reloj = RelojCortesia()
    conector = FuenteJsonApi(
        cortesia=CortesiaPorDominio(
            rate_limit_por_defecto=0.25, reloj=reloj.ahora, espera=reloj.dormir
        )
    )
    declarada = configuracion(parametros=None, paginacion=None)

    list(conector.leer(origen(configuracion_extraccion=declarada, cortesia={"rate_limit": 2})))
    list(conector.leer(origen(configuracion_extraccion=declarada, cortesia={"rate_limit": 2})))

    assert reloj.esperas == [0.5]  # 0,5 s del origen, no los 4 s que impondría el global


@pytest.mark.parametrize("mal", [0, -1, True, "1", "1h", float("nan"), float("inf")])
def test_un_rate_limit_global_no_valido_se_rechaza_al_construir(mal):
    with pytest.raises(ErrorConfiguracion, match="rate_limit_default_por_dominio"):
        CortesiaPorDominio(rate_limit_por_defecto=mal)


# -- política de reintentos integrada (B56, P15) -----------------------------------


def _politica(reloj: RelojCortesia, **valores) -> PoliticaReintentos:
    """Una política de pruebas sobre la cortesía del reloj falso, sin cortesía
    global: las esperas registradas son solo las de reintento (backoff/Retry-After)."""
    valores.setdefault("base_segundos", 0.5)
    valores.setdefault("tope_segundos", 10.0)
    valores.setdefault("presupuesto_segundos", 60.0)
    valores.setdefault("reintentos_defecto", 2)
    return PoliticaReintentos(
        cortesia=CortesiaPorDominio(reloj=reloj.ahora, espera=reloj.dormir),
        espera=reloj.dormir,
        **valores,
    )


def _pagina_unica() -> dict:
    return configuracion(parametros=None, paginacion=None)


@pytest.mark.parametrize(
    ("respuestas", "error", "peticiones", "esperas"),
    [
        # recuperación: un 503 transitorio y la página sana a la siguiente
        ([Response(503), Response(200, json=fixture("pagina_1.json"))], None, 2, [0.5]),
        # recuperación: también un timeout de red es transitorio
        (
            [httpx.ReadTimeout("se agotó la espera"), Response(200, json=fixture("pagina_1.json"))],
            None,
            2,
            [0.5],
        ),
        # agotamiento: el 503 persiste los reintentos adicionales y eleva el último error
        ([Response(503)] * 3, ErrorHttp, 3, [0.5, 1.0]),
        # no reintento: un 404 es definitivo, falla en el primer intento
        ([Response(404)], ErrorHttp, 1, []),
    ],
)
def test_la_politica_cubre_recuperacion_agotamiento_y_no_reintento(
    respx_mock, respuestas, error, peticiones, esperas
):
    ruta = respx_mock.get(URL).mock(side_effect=respuestas)
    reloj = RelojCortesia()
    conector = FuenteJsonApi(reintentos=_politica(reloj))

    if error is None:
        filas = list(conector.leer(origen(configuracion_extraccion=_pagina_unica())))
        assert [fila["pais"] for fila in filas] == ["España", "Francia"]
    else:
        with pytest.raises(error) as info:
            list(conector.leer(origen(configuracion_extraccion=_pagina_unica())))
        # el ErrorHttp lleva el estado y el Retry-After ausente de la última respuesta
        assert info.value.estado == respuestas[-1].status_code
        assert info.value.retry_after is None

    assert ruta.call_count == peticiones
    assert reloj.esperas == esperas


def test_un_retry_after_valido_del_429_se_respeta_por_encima_del_backoff(respx_mock):
    ruta = respx_mock.get(URL).mock(
        side_effect=[
            Response(429, headers={"retry-after": "3"}),
            Response(200, json=fixture("pagina_1.json")),
        ]
    )
    reloj = RelojCortesia()
    conector = FuenteJsonApi(reintentos=_politica(reloj))

    filas = list(conector.leer(origen(configuracion_extraccion=_pagina_unica(), cortesia={})))

    assert [fila["pais"] for fila in filas] == ["España", "Francia"]
    assert ruta.call_count == 2
    # la cabecera viajó en el ErrorHttp y la política negoció 3 s (no la base 0,5)
    assert reloj.esperas == [3.0]


def test_los_reintentos_del_origen_mandan_sobre_el_global_de_la_politica(respx_mock):
    ruta = respx_mock.get(URL).mock(
        side_effect=[Response(503)] * 3 + [Response(200, json=fixture("pagina_1.json"))]
    )
    reloj = RelojCortesia()
    conector = FuenteJsonApi(reintentos=_politica(reloj))  # el global sería 2

    filas = list(
        conector.leer(origen(configuracion_extraccion=_pagina_unica(), cortesia={"reintentos": 3}))
    )

    assert [fila["pais"] for fila in filas] == ["España", "Francia"]
    assert ruta.call_count == 4  # el declarado en el origen: tres adicionales
    assert reloj.esperas == [0.5, 1.0, 2.0]


def test_un_reintentos_del_origen_invalido_falla_antes_del_primer_http(respx_mock):
    respx_mock.get(URL).mock(return_value=Response(200, json=fixture("pagina_1.json")))
    reloj = RelojCortesia()
    conector = FuenteJsonApi(reintentos=_politica(reloj))

    with pytest.raises(ErrorConfiguracion, match="cortesia.reintentos"):
        list(
            conector.leer(
                origen(configuracion_extraccion=_pagina_unica(), cortesia={"reintentos": "2"})
            )
        )

    assert respx_mock.calls == []
    assert reloj.esperas == []
