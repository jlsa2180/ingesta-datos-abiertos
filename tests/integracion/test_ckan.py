# B10 / P11 (parte del conector): el conector ckan contra las fixtures versionadas
# de HDX servidas por respx — descubrimiento, resolución por ids estables y
# delegación completa de la descarga y el parseo en FuenteArchivo. Nunca hay red.

import dataclasses
import json
from datetime import UTC, datetime
from io import BytesIO
from pathlib import Path
from types import SimpleNamespace

import httpx
import pytest
from httpx import Response
from openpyxl import Workbook

from ingesta.almacenamiento import OrigenRegistro
from ingesta.fuentes import (
    CortesiaPorDominio,
    ErrorConfiguracion,
    ErrorHttp,
    ErrorRecurso,
    ErrorRed,
    ErrorRespuesta,
    ErrorTamano,
    FuenteArchivo,
    FuenteCkan,
    PoliticaReintentos,
)
from ingesta.fuentes.ckan import validar_configuracion as validar_ckan

PORTAL = "https://hdx.test"
DATASET = "hdx-poblacion-salud"
RECURSO = "recurso-poblacion-csv"
URL_CSV = "https://hdx.test/recursos/poblacion_2023.csv"
LIMITE = 100_000
FIXTURES = Path(__file__).parent.parent / "fixtures" / "hdx"
CSV_BYTES = (FIXTURES / "recurso_poblacion.csv").read_bytes()


def fixture(nombre: str) -> dict | list:
    return json.loads((FIXTURES / nombre).read_text(encoding="utf-8"))


def origen(**cambios) -> OrigenRegistro:
    valores = dict(
        id="o1",
        nombre="hdx_poblacion",
        descripcion="",
        carpeta_id=None,
        tipo="ckan",
        url=PORTAL,
        configuracion_extraccion={
            "dataset_id": DATASET,
            "resource_id": RECURSO,
            "archivo": {"mapeo": {"pais": "Country", "anio": "Year", "poblacion": "Population"}},
        },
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


def sirven_ckan(respx_mock, *, busqueda=None, shows=None, descargas=None) -> dict:
    """Registra las rutas del portal y las devuelve para afirmar sobre sus llamadas.

    Devuelve ``{"busqueda": ruta, "shows": ruta, "descargas": {url: ruta}}``; las
    rutas que no se pidan no están en el resultado.
    """
    rutas: dict = {}
    if busqueda is not None:
        rutas["busqueda"] = respx_mock.get(f"{PORTAL}/api/3/action/package_search").mock(
            return_value=Response(200, json=busqueda)
        )
    if shows is not None:
        rutas["shows"] = respx_mock.get(f"{PORTAL}/api/3/action/package_show").mock(
            side_effect=[Response(200, json=show) for show in shows]
        )
    if descargas is not None:
        rutas["descargas"] = {
            url: respx_mock.get(url).mock(
                return_value=Response(
                    200, content=contenido, headers={"content-length": str(len(contenido))}
                )
            )
            for url, contenido in descargas.items()
        }
    return rutas


class CatalogoFalso:
    """Puerto de rutas de extracción de prueba: registra altas y cambios con su contexto."""

    def __init__(self, campos: dict[str, str] | None = None) -> None:
        self.sembrados = dict(campos or {})
        self.altas: list[dict] = []
        self.cambios: list[dict] = []
        self.consultas = 0

    def _campo(self, tecnico: str, ruta: str | None) -> SimpleNamespace:
        return SimpleNamespace(id=f"c-{tecnico}", nombre_tecnico=tecnico, ruta_extraccion=ruta)

    def campos_de(self, origen_id: str):
        self.consultas += 1
        vigentes = {**self.sembrados}
        for alta in self.altas:
            vigentes[alta["nombre_tecnico"]] = alta["ruta_extraccion"]
        return [self._campo(tecnico, ruta) for tecnico, ruta in vigentes.items()]

    def crear_campo(self, origen_id, nombre_tecnico, nombre_visible, **contexto):
        self.altas.append({"origen_id": origen_id, "nombre_tecnico": nombre_tecnico, **contexto})
        return self._campo(nombre_tecnico, contexto.get("ruta_extraccion"))

    def cambiar_ruta_extraccion(self, campo_id, ruta_nueva, **contexto):
        self.cambios.append({"campo_id": campo_id, "ruta_nueva": ruta_nueva, **contexto})
        return SimpleNamespace(id=campo_id, ruta_extraccion=ruta_nueva)

    def historial_rutas_extraccion(self, campo_id):
        return []


class ClienteEspia:
    """Cliente HTTP mínimo que apunta url, parámetros y timeout de cada petición.

    ``get`` sirve la respuesta fija del portal (búsqueda o show) y ``stream`` el
    contenido de la descarga: así el espía cubre la resolución y la delegación.
    """

    def __init__(self, respuesta: httpx.Response, contenido: bytes = b"") -> None:
        self._respuesta = respuesta
        self._contenido = contenido
        self.timeouts: list[httpx.Timeout | None] = []
        self.peticiones: list[tuple[str, dict]] = []

    def get(self, url, params=None, **extra):
        self.timeouts.append(extra.get("timeout"))
        self.peticiones.append((str(url), dict(params or {})))
        return self._respuesta

    def stream(self, metodo, url, **extra):
        self.timeouts.append(extra.get("timeout"))
        return self

    def __enter__(self):
        return SimpleNamespace(
            status_code=200,
            headers={"content-length": str(len(self._contenido))},
            iter_bytes=lambda: iter([self._contenido]),
        )

    def __exit__(self, *args):
        return False


# --- Criterio 1: la API de descubrimiento ---------------------------------------


def test_la_busqueda_construye_package_search_con_q_y_rows(respx_mock):
    rutas = sirven_ckan(respx_mock, busqueda=fixture("busqueda.json"))

    FuenteCkan(tamano_maximo_fuente=LIMITE).descubrir(url_base=PORTAL, consulta="salud", limite=25)

    assert rutas["busqueda"].called
    peticion = rutas["busqueda"].calls[0].request
    assert dict(peticion.url.params) == {"q": "salud", "rows": "25"}


def test_la_url_base_con_barra_final_tambien_funciona(respx_mock):
    sirven_ckan(respx_mock, busqueda=fixture("busqueda.json"))

    datasets = FuenteCkan(tamano_maximo_fuente=LIMITE).descubrir(
        url_base=f"{PORTAL}/", consulta="salud", limite=5
    )

    assert len(datasets) == 2


@pytest.mark.parametrize(
    "url_base,consulta,limite",
    [
        (f"{PORTAL}/api/3/action", "salud", 5),  # la base no trae el endpoint
        (f"{PORTAL}/api/3/action/package_search", "salud", 5),
        (f"{PORTAL}/?q=trampa", "salud", 5),  # query en la base: httpx la pisaría
        ("ftp://hdx.test", "salud", 5),
        ("hdx.test", "salud", 5),
        ("", "salud", 5),
        (PORTAL, "", 5),
        (PORTAL, "   ", 5),
        (PORTAL, None, 5),
        (PORTAL, "salud", 0),
        (PORTAL, "salud", -3),
        (PORTAL, "salud", True),
        (PORTAL, "salud", "25"),
        (PORTAL, "salud", None),
    ],
)
def test_el_descubrimiento_invalido_falla_antes_del_primer_http(
    respx_mock, url_base, consulta, limite
):
    with pytest.raises(ErrorConfiguracion):
        FuenteCkan(tamano_maximo_fuente=LIMITE).descubrir(
            url_base=url_base, consulta=consulta, limite=limite
        )
    assert not respx_mock.calls  # nada salió por red con la configuración a medias


def test_el_timeout_de_cortesia_del_descubrimiento_llega_al_cliente_inyectado():
    respuesta = httpx.Response(
        200, json=fixture("busqueda.json"), request=httpx.Request("GET", PORTAL)
    )
    cliente = ClienteEspia(respuesta)

    FuenteCkan(tamano_maximo_fuente=LIMITE, cliente=cliente, timeout=httpx.Timeout(9)).descubrir(
        url_base=PORTAL, consulta="salud", limite=5
    )

    assert cliente.timeouts == [httpx.Timeout(9)]
    assert cliente.peticiones == [
        (f"{PORTAL}/api/3/action/package_search", {"q": "salud", "rows": 5})
    ]


# --- Criterio 2: el sobre CKAN y los registros descubiertos ----------------------


def test_la_busqueda_devuelve_datasets_y_recursos_etiquetados(respx_mock):
    sirven_ckan(respx_mock, busqueda=fixture("busqueda.json"))

    datasets = FuenteCkan(tamano_maximo_fuente=LIMITE).descubrir(
        url_base=PORTAL, consulta="salud", limite=25
    )

    assert [dataset.id for dataset in datasets] == ["hdx-poblacion-salud", "hdx-centros-salud"]
    assert all(dataset.total == 2 for dataset in datasets)
    poblacion = datasets[0]
    assert (poblacion.nombre, poblacion.titulo) == (
        "poblacion-y-salud-pais",
        "Población y salud por país",
    )
    recursos = {recurso.id: recurso for recurso in poblacion.recursos}
    # los no compatibles se conservan para mostrarlos, pero no son seleccionables
    assert recursos["recurso-poblacion-csv"].compatible
    assert recursos["recurso-poblacion-csv"].tipo_archivo == "archivo_csv"
    assert (recursos["recurso-poblacion-csv"].url, recursos["recurso-poblacion-csv"].formato) == (
        URL_CSV,
        "CSV",
    )
    assert not recursos["recurso-zonas-shp"].compatible
    assert recursos["recurso-zonas-shp"].tipo_archivo is None
    # XLSX por nombre y por MIME: los dos caminos declaran compatibilidad
    centros = {recurso.id: recurso for recurso in datasets[1].recursos}
    assert centros["recurso-centros-xlsx"].tipo_archivo == "archivo_excel"
    assert not centros["recurso-meta-zip"].compatible


def test_los_registros_descubiertos_son_inmutables(respx_mock):
    sirven_ckan(respx_mock, busqueda=fixture("busqueda.json"))

    dataset = FuenteCkan(tamano_maximo_fuente=LIMITE).descubrir(
        url_base=PORTAL, consulta="salud", limite=5
    )[0]

    with pytest.raises(dataclasses.FrozenInstanceError):
        dataset.id = "otro"
    with pytest.raises(dataclasses.FrozenInstanceError):
        dataset.recursos[0].url = "https://otra.test/x.csv"


@pytest.mark.parametrize(
    "sobre",
    [
        {"success": False, "error": {"message": "consulta inválida"}},
        {"success": False},
        {"success": True, "result": {}},  # sin count ni results
        {"success": True, "result": {"count": "2", "results": []}},  # count texto
        {"success": True, "result": {"count": None, "results": []}},
        {"success": True, "result": {"count": True, "results": []}},  # bool no es entero
        {"success": True, "result": {"count": 2, "results": {"a": 1}}},  # results no lista
        {"success": True, "result": {"count": 2, "results": [None]}},  # dataset no objeto
        {
            "success": True,
            "result": {"count": 2, "results": [{"id": "d", "name": "d", "resources": [3]}]},
        },  # recurso no objeto
        {
            "success": True,
            "result": {"count": 2, "results": [{"id": "d", "resources": {"x": 1}}]},
        },  # recursos no lista
        {"success": True, "result": {"count": 2, "results": [{"resources": []}]}},  # sin id
        {"success": True, "result": {"count": 2, "results": [{"id": 5, "resources": []}]}},
        {"success": True, "result": []},  # result no objeto
        [1, 2, 3],  # ni siquiera es un objeto JSON
    ],
)
def test_un_sobre_ckan_incompleto_o_mentiroso_da_error_respuesta(respx_mock, sobre):
    sirven_ckan(respx_mock, busqueda=sobre)

    with pytest.raises(ErrorRespuesta):
        FuenteCkan(tamano_maximo_fuente=LIMITE).descubrir(
            url_base=PORTAL, consulta="salud", limite=5
        )


@pytest.mark.parametrize(
    "resources",
    [
        {"x": 1},  # no es lista
        [3],  # recurso no objeto
        [{"id": RECURSO}],  # sin url
    ],
)
def test_un_show_con_recursos_mal_formados_da_error_respuesta(respx_mock, resources):
    sirven_ckan(
        respx_mock,
        shows=[{"success": True, "result": {"id": DATASET, "name": "d", "resources": resources}}],
    )

    with pytest.raises((ErrorRespuesta, ErrorRecurso)):
        list(FuenteCkan(tamano_maximo_fuente=LIMITE).leer(origen()))


def test_un_formato_conocido_por_mime_sin_formato_es_compatible(respx_mock):
    sobre = {
        "success": True,
        "result": {
            "count": 1,
            "results": [
                {
                    "id": "d1",
                    "name": "sin-formato",
                    "resources": [
                        {"id": "r1", "mimetype": "text/csv", "url": URL_CSV},
                        {
                            "id": "r2",
                            "mimetype": "application/vnd.openxmlformats-officedocument"
                            ".spreadsheetml.sheet",
                            "url": "https://hdx.test/r2.xlsx",
                        },
                    ],
                }
            ],
        },
    }
    sirven_ckan(respx_mock, busqueda=sobre)

    recursos = (
        FuenteCkan(tamano_maximo_fuente=LIMITE)
        .descubrir(url_base=PORTAL, consulta="salud", limite=5)[0]
        .recursos
    )

    assert [recurso.tipo_archivo for recurso in recursos] == ["archivo_csv", "archivo_excel"]


# --- Criterio 3: la configuración persistible del origen -------------------------


@pytest.mark.parametrize(
    "configuracion",
    [
        {},  # sin ids
        {"dataset_id": DATASET},  # sin resource_id
        {"resource_id": RECURSO},  # sin dataset_id
        {"dataset_id": "", "resource_id": RECURSO},
        {"dataset_id": "  ", "resource_id": RECURSO},
        {"dataset_id": 12, "resource_id": RECURSO},
        {"dataset_id": DATASET, "resource_id": None},
        {"dataset_id": DATASET, "resource_id": RECURSO, "extra": 1},  # clave desconocida
        {"dataset_id": DATASET, "resource_id": RECURSO, "archivo": "csv"},  # no es objeto
        {"dataset_id": DATASET, "resource_id": RECURSO, "archivo": {"hoja_x": 1}},  # desconocida
        {
            "dataset_id": DATASET,
            "resource_id": RECURSO,
            "archivo": {"mapeo": {"Pais": "Country", "pais": "Year"}},  # colisión normalizada
        },
        {
            "dataset_id": DATASET,
            "resource_id": RECURSO,
            "archivo": {"fila_cabecera": -1},
        },
        {
            "dataset_id": DATASET,
            "resource_id": RECURSO,
            "archivo": {"separador": ";;"},  # debe ser un carácter
        },
        {
            "dataset_id": DATASET,
            "resource_id": RECURSO,
            "archivo": {"codificacion": "latin-9-inventado"},
        },
    ],
)
def test_la_configuracion_invalida_del_origen_falla_antes_de_consultar_ckan(
    respx_mock, configuracion
):
    with pytest.raises(ErrorConfiguracion):
        list(
            FuenteCkan(tamano_maximo_fuente=LIMITE).leer(
                origen(configuracion_extraccion=configuracion)
            )
        )
    assert not respx_mock.calls  # CKAN no recibió nada con la configuración a medias


def test_el_tipo_del_origen_debe_ser_ckan(respx_mock):
    with pytest.raises(ErrorConfiguracion, match="ckan"):
        list(FuenteCkan(tamano_maximo_fuente=LIMITE).leer(origen(tipo="json_api")))
    assert not respx_mock.calls


@pytest.mark.parametrize(
    "url_base",
    [
        f"{PORTAL}/api/3/action",
        f"{PORTAL}/api/3/action/package_show",
        f"{PORTAL}/?id=trampa",
        "javascript:alert(1)",
    ],
)
def test_la_url_base_invalida_del_origen_se_rechaza_sin_http(respx_mock, url_base):
    with pytest.raises(ErrorConfiguracion):
        validar_ckan(origen(url=url_base))
    assert not respx_mock.calls


def test_la_seccion_archivo_va_a_la_configuracion_y_viaja_a_la_delegacion(respx_mock):
    sirven_ckan(
        respx_mock, shows=[fixture("dataset_poblacion.json")], descargas={URL_CSV: CSV_BYTES}
    )

    config = validar_ckan(origen())

    assert (config.dataset_id, config.resource_id) == (DATASET, RECURSO)
    assert config.archivo == {
        "mapeo": {"pais": "Country", "anio": "Year", "poblacion": "Population"}
    }
    # delegación de una pasada: la misma configuración produce las filas de B13
    filas = list(FuenteCkan(tamano_maximo_fuente=LIMITE).leer(origen()))
    assert filas[0] == {"pais": "España", "anio": "2023", "poblacion": "48373361"}


# --- Criterio 4: la resolución por package_show ----------------------------------


def test_leer_resuelve_la_url_vigente_con_package_show(respx_mock):
    rutas = sirven_ckan(
        respx_mock, shows=[fixture("dataset_poblacion.json")], descargas={URL_CSV: CSV_BYTES}
    )

    filas = list(FuenteCkan(tamano_maximo_fuente=LIMITE).leer(origen()))

    assert rutas["shows"].called
    assert dict(rutas["shows"].calls[0].request.url.params) == {"id": DATASET}
    assert [fila["pais"] for fila in filas] == ["España", "Francia", "Alemania"]


def test_la_seleccion_del_recurso_es_estable_aunque_cambie_el_orden(respx_mock):
    show = fixture("dataset_poblacion.json")
    # busqueda.json declara el CSV primero; el show lo trae segundo: el id manda
    sirven_ckan(respx_mock, shows=[show], descargas={URL_CSV: CSV_BYTES})

    filas = list(FuenteCkan(tamano_maximo_fuente=LIMITE).leer(origen()))

    assert len(filas) == 3


def test_un_recurso_ausente_o_duplicado_da_error_recurso(respx_mock):
    ausente = fixture("dataset_poblacion.json")
    ausente["result"]["resources"] = [ausente["result"]["resources"][0]]  # solo el SHP
    duplicado = fixture("dataset_poblacion.json")
    duplicado["result"]["resources"] = duplicado["result"]["resources"] + [
        dict(duplicado["result"]["resources"][1], url="https://hdx.test/duplicado.csv")
    ]
    sirven_ckan(respx_mock, shows=[ausente, duplicado], descargas={URL_CSV: CSV_BYTES})
    fuente = FuenteCkan(tamano_maximo_fuente=LIMITE)

    with pytest.raises(ErrorRecurso, match="no tiene ningún recurso"):
        list(fuente.leer(origen()))
    with pytest.raises(ErrorRecurso, match="debe ser única"):
        list(fuente.leer(origen()))
    assert len(respx_mock.calls) == 2  # dos shows, ninguna descarga


def test_un_recurso_sin_url_absoluta_da_error_recurso(respx_mock):
    show = fixture("dataset_poblacion.json")
    for recurso in show["result"]["resources"]:
        if recurso["id"] == RECURSO:
            recurso["url"] = "recursos/poblacion_2023.csv"  # relativa: no sirve
    sirven_ckan(respx_mock, shows=[show], descargas={URL_CSV: CSV_BYTES})

    with pytest.raises(ErrorRecurso, match="URL absoluta"):
        list(FuenteCkan(tamano_maximo_fuente=LIMITE).leer(origen()))
    assert len(respx_mock.calls) == 1  # solo el show: nada descargado


def test_un_formato_no_soportado_se_rechaza_antes_de_descargar(respx_mock):
    show = fixture("dataset_centros.json")
    sirven_ckan(respx_mock, shows=[show], descargas={URL_CSV: CSV_BYTES})
    origen_zip = origen(
        configuracion_extraccion={
            "dataset_id": "hdx-centros-salud",
            "resource_id": "recurso-meta-zip",
        }
    )

    with pytest.raises(ErrorRecurso, match="solo CSV y XLSX"):
        list(FuenteCkan(tamano_maximo_fuente=LIMITE).leer(origen_zip))
    # nada descargado: el rechazo ocurre antes de mover un byte
    assert len(respx_mock.calls) == 1  # solo el show


def test_una_url_cambiada_para_el_mismo_id_se_usa_sin_reconfigurar(respx_mock):
    url_nueva = "https://hdx.test/recursos/v2/poblacion_2023.csv"
    cambiado = CSV_BYTES.replace(b"48373361", b"49000000")
    rutas = sirven_ckan(
        respx_mock,
        shows=[fixture("dataset_poblacion.json"), fixture("dataset_poblacion_url_nueva.json")],
        descargas={URL_CSV: CSV_BYTES, url_nueva: cambiado},
    )
    fuente = FuenteCkan(tamano_maximo_fuente=LIMITE)

    primeras = list(fuente.leer(origen()))
    segundas = list(fuente.leer(origen()))

    assert primeras[0]["poblacion"] == "48373361"  # la URL de la primera ejecución
    assert segundas[0]["poblacion"] == "49000000"  # la URL nueva, mismo resource_id
    assert rutas["descargas"][url_nueva].called


# --- Criterio 5 y 6: delegación en B13 y protocolo Fuente ------------------------


def test_la_descarga_y_el_parseo_se_delegan_en_fuentearchivo(respx_mock):
    sirven_ckan(
        respx_mock, shows=[fixture("dataset_poblacion.json")], descargas={URL_CSV: CSV_BYTES}
    )
    # lo que entrega FuenteCkan es exactamente lo que entregaría FuenteArchivo con
    # el recurso ya resuelto: mismos registros canónicos, sin parseo propio
    en_archivo = list(
        FuenteArchivo(tamano_maximo_fuente=LIMITE).leer(
            origen(
                tipo="archivo_csv",
                url=URL_CSV,
                configuracion_extraccion={
                    "mapeo": {"pais": "Country", "anio": "Year", "poblacion": "Population"}
                },
            )
        )
    )

    en_ckan = list(FuenteCkan(tamano_maximo_fuente=LIMITE).leer(origen()))

    assert en_ckan == en_archivo
    assert en_ckan[1]["pais"] == "Francia" and en_ckan[1]["anio"] == "2023"


def test_el_mapeo_llega_al_catalogo_por_el_puerto_con_el_contexto_del_conector(respx_mock):
    sirven_ckan(
        respx_mock, shows=[fixture("dataset_poblacion.json")], descargas={URL_CSV: CSV_BYTES}
    )
    # «pais» ya existía con otra ruta: la entrega debe actualizarle la ruta y dar de
    # alta solo los que faltan; nombre_visible e incluido nunca se reescriben
    catalogo = CatalogoFalso(campos={"pais": "country_vieja"})

    list(
        FuenteCkan(
            tamano_maximo_fuente=LIMITE,
            catalogo=catalogo,
            actor="ana",
            motivacion="primera ingesta ckan",
            origen_cambio="importacion",
        ).leer(origen())
    )

    assert {alta["nombre_tecnico"] for alta in catalogo.altas} == {"anio", "poblacion"}
    assert all(alta["origen_id"] == origen().id for alta in catalogo.altas)
    assert all(
        alta["actor"] == "ana" and alta["origen_cambio"] == "importacion" for alta in catalogo.altas
    )
    # el campo preexistente solo cambió de ruta (y no se reescribió su edición)
    assert [cambio["campo_id"] for cambio in catalogo.cambios] == ["c-pais"]


def test_el_limite_de_tamano_viaja_por_delegacion(respx_mock):
    sirven_ckan(respx_mock, shows=[fixture("dataset_poblacion.json")])
    respx_mock.get(URL_CSV).mock(
        return_value=Response(200, content=CSV_BYTES, headers={"content-length": str(LIMITE + 1)})
    )

    with pytest.raises(ErrorTamano):
        list(FuenteCkan(tamano_maximo_fuente=LIMITE).leer(origen()))


def test_el_recurso_xlsx_se_delega_como_archivo_excel(respx_mock):
    libro = Workbook()
    hoja = libro.active
    hoja.title = "Datos"
    hoja.append(["Country", "Year", "Population"])
    hoja.append(["España", "2023", "48373361"])
    buffer = BytesIO()
    libro.save(buffer)
    xlsx = buffer.getvalue()
    sirven_ckan(respx_mock, shows=[fixture("dataset_centros.json")])
    respx_mock.get("https://hdx.test/recursos/centros_salud.xlsx").mock(
        return_value=Response(200, content=xlsx, headers={"content-length": str(len(xlsx))})
    )
    origen_xlsx = origen(
        configuracion_extraccion={
            "dataset_id": "hdx-centros-salud",
            "resource_id": "recurso-centros-xlsx",
            "archivo": {"hoja": "Datos"},
        }
    )

    filas = list(FuenteCkan(tamano_maximo_fuente=LIMITE).leer(origen_xlsx))

    assert filas == [{"Country": "España", "Year": "2023", "Population": "48373361"}]


def test_el_timeout_de_cortesia_del_origen_llega_a_la_resolucion_y_a_la_descarga():
    cliente = ClienteEspia(
        httpx.Response(
            200,
            json=fixture("dataset_poblacion.json"),
            request=httpx.Request("GET", f"{PORTAL}/api/3/action/package_show"),
        ),
        contenido=CSV_BYTES,
    )

    filas = list(
        FuenteCkan(tamano_maximo_fuente=LIMITE, cliente=cliente).leer(
            origen(cortesia={"timeout": 7})
        )
    )

    assert len(filas) == 3
    # una por la petición de package_show y otra por la descarga delegada en B13
    assert cliente.timeouts == [httpx.Timeout(7), httpx.Timeout(7)]


# --- Criterio 7: la jerarquía de errores -----------------------------------------


@pytest.mark.parametrize("estado", [404, 500])
def test_un_estado_http_no_exitoso_en_ckan_da_error_http(respx_mock, estado):
    respx_mock.get(f"{PORTAL}/api/3/action/package_show").mock(side_effect=Response(estado))

    with pytest.raises(ErrorHttp, match=str(estado)):
        list(FuenteCkan(tamano_maximo_fuente=LIMITE).leer(origen()))


def test_un_timeout_o_un_fallo_de_red_da_error_red(respx_mock):
    respx_mock.get(f"{PORTAL}/api/3/action/package_show").mock(
        side_effect=httpx.ReadTimeout("se agotó la espera")
    )
    respx_mock.get(f"{PORTAL}/api/3/action/package_search").mock(
        side_effect=httpx.ConnectError("sin ruta al portal")
    )

    with pytest.raises(ErrorRed, match="timeout"):
        list(FuenteCkan(tamano_maximo_fuente=LIMITE).leer(origen()))
    with pytest.raises(ErrorRed, match="fallo de red"):
        FuenteCkan(tamano_maximo_fuente=LIMITE).descubrir(
            url_base=PORTAL, consulta="salud", limite=5
        )


def test_un_json_malformado_da_error_respuesta(respx_mock):
    respx_mock.get(f"{PORTAL}/api/3/action/package_show").mock(
        return_value=Response(200, text=(FIXTURES / "malformado.json").read_text(encoding="utf-8"))
    )

    with pytest.raises(ErrorRespuesta, match="no es JSON válido"):
        list(FuenteCkan(tamano_maximo_fuente=LIMITE).leer(origen()))


def test_el_success_false_conserva_el_mensaje_del_portal_sin_el_cuerpo(respx_mock):
    respx_mock.get(f"{PORTAL}/api/3/action/package_show").mock(
        return_value=Response(200, json=fixture("fallo.json"))
    )

    with pytest.raises(ErrorRespuesta, match="No se encontró el dataset hdx-inexistente"):
        list(
            FuenteCkan(tamano_maximo_fuente=LIMITE).leer(
                origen(
                    configuracion_extraccion={
                        "dataset_id": "hdx-inexistente",
                        "resource_id": RECURSO,
                    }
                )
            )
        )


def test_el_dataset_devuelto_no_puede_ser_otro(respx_mock):
    show = fixture("dataset_poblacion.json")
    show["result"]["id"] = "hdx-otro-dataset"
    sirven_ckan(respx_mock, shows=[show], descargas={URL_CSV: CSV_BYTES})

    with pytest.raises(ErrorRespuesta, match="se pidió"):
        list(FuenteCkan(tamano_maximo_fuente=LIMITE).leer(origen()))


# -- cortesía HTTP por dominio compartida (B50, P14) ------------------------------


class RelojCortesia:
    """Monótono falso para la cortesía: dormir avanza el tiempo, sin demoras reales."""

    def __init__(self) -> None:
        self.momento = 0.0
        self.esperas: list[float] = []

    def ahora(self) -> float:
        return self.momento

    def dormir(self, segundos: float) -> None:
        self.esperas.append(segundos)
        self.momento += segundos


def test_la_cortesia_espacia_la_resolucion_y_su_descarga_con_reloj_falso(respx_mock):
    sirven_ckan(
        respx_mock, shows=[fixture("dataset_poblacion.json")], descargas={URL_CSV: CSV_BYTES}
    )
    reloj = RelojCortesia()
    conector = FuenteCkan(
        tamano_maximo_fuente=LIMITE,
        cortesia=CortesiaPorDominio(reloj=reloj.ahora, espera=reloj.dormir),
    )

    filas = list(conector.leer(origen(cortesia={"rate_limit": 2})))

    assert [fila["pais"] for fila in filas] == ["España", "Francia", "Alemania"]
    # portal y recurso comparten dominio: la descarga espera detrás del package_show
    assert reloj.esperas == [0.5]


def test_la_descarga_en_otro_dominio_tiene_turno_propio(respx_mock):
    show = fixture("dataset_poblacion.json")
    alojamiento = "https://almacen.test/recurso.csv"
    show["result"]["resources"][1]["url"] = alojamiento
    sirven_ckan(respx_mock, shows=[show], descargas={alojamiento: CSV_BYTES})
    reloj = RelojCortesia()
    conector = FuenteCkan(
        tamano_maximo_fuente=LIMITE,
        cortesia=CortesiaPorDominio(reloj=reloj.ahora, espera=reloj.dormir),
    )

    filas = list(conector.leer(origen(cortesia={"rate_limit": 2})))

    assert len(filas) == 3
    # la resolución (hdx.test) y la descarga (almacen.test) son dominios distintos:
    # cada uno empieza en su turno 0 y no se esperan entre sí
    assert reloj.esperas == []


def test_el_rate_limit_global_se_hereda_en_la_resolucion_y_la_descarga(respx_mock):
    sirven_ckan(
        respx_mock, shows=[fixture("dataset_poblacion.json")], descargas={URL_CSV: CSV_BYTES}
    )
    reloj = RelojCortesia()
    conector = FuenteCkan(
        tamano_maximo_fuente=LIMITE,
        cortesia=CortesiaPorDominio(
            rate_limit_por_defecto=2, reloj=reloj.ahora, espera=reloj.dormir
        ),
    )

    list(conector.leer(origen(cortesia={})))

    # el origen sin rate limit propio hereda el global: la descarga espera al show
    assert reloj.esperas == [0.5]


def test_el_descubrimiento_hereda_el_rate_limit_global(respx_mock):
    sirven_ckan(respx_mock, busqueda=fixture("busqueda.json"))
    reloj = RelojCortesia()
    conector = FuenteCkan(
        tamano_maximo_fuente=LIMITE,
        cortesia=CortesiaPorDominio(
            rate_limit_por_defecto=2, reloj=reloj.ahora, espera=reloj.dormir
        ),
    )

    conector.descubrir(url_base=PORTAL, consulta="salud", limite=5)
    conector.descubrir(url_base=PORTAL, consulta="salud", limite=5)

    assert reloj.esperas == [0.5]  # la segunda búsqueda del portal espera su turno


# -- política de reintentos integrada y cadena CKAN → archivo (B56, P15) ------------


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


def _con_reintentos(reloj: RelojCortesia) -> FuenteCkan:
    return FuenteCkan(tamano_maximo_fuente=LIMITE, reintentos=_politica(reloj))


@pytest.mark.parametrize(
    ("shows", "error", "shows_hechos", "descargas_hechas", "esperas"),
    [
        # recuperación en la resolución: el package_show transitorio vuelve a la siguiente
        ([Response(503), Response(200)], None, 2, 1, [0.5]),
        # agotamiento en la resolución: nunca se llega a descargar
        ([Response(503)] * 3, ErrorHttp, 3, 0, [0.5, 1.0]),
        # no reintento en la resolución: un 404 es definitivo
        ([Response(404)], ErrorHttp, 1, 0, []),
    ],
)
def test_la_politica_cubre_la_resolucion_del_recurso(
    respx_mock, shows, error, shows_hechos, descargas_hechas, esperas
):
    resueltos = list(shows)
    if resueltos and resueltos[-1].status_code == 200:
        resueltos[-1] = Response(200, json=fixture("dataset_poblacion.json"))
    rutas_shows = respx_mock.get(f"{PORTAL}/api/3/action/package_show").mock(side_effect=resueltos)
    ruta_descarga = respx_mock.get(URL_CSV).mock(return_value=Response(200, content=CSV_BYTES))
    reloj = RelojCortesia()
    conector = _con_reintentos(reloj)

    if error is None:
        filas = list(conector.leer(origen()))
        assert [fila["pais"] for fila in filas] == ["España", "Francia", "Alemania"]
    else:
        with pytest.raises(error) as info:
            list(conector.leer(origen()))
        assert info.value.estado == resueltos[-1].status_code
        assert info.value.retry_after is None

    assert rutas_shows.call_count == shows_hechos
    assert ruta_descarga.call_count == descargas_hechas
    assert reloj.esperas == esperas


def test_la_cadena_ckan_archivo_reintenta_la_descarga_delegada(respx_mock):
    """La descarga delegada en FuenteArchivo usa la MISMA política: un 503
    transitorio del recurso se reintenta y la ingesta completa recupera."""
    rutas_shows = respx_mock.get(f"{PORTAL}/api/3/action/package_show").mock(
        return_value=Response(200, json=fixture("dataset_poblacion.json"))
    )
    rutas_descargas = respx_mock.get(URL_CSV).mock(
        side_effect=[Response(503), Response(200, content=CSV_BYTES)]
    )
    reloj = RelojCortesia()
    conector = _con_reintentos(reloj)

    filas = list(conector.leer(origen()))

    assert [fila["pais"] for fila in filas] == ["España", "Francia", "Alemania"]
    assert rutas_shows.call_count == 1  # la resolución fue sana a la primera
    assert rutas_descargas.call_count == 2  # la descarga delegada reintentó y recuperó
    assert reloj.esperas == [0.5]


def test_la_cadena_ckan_archivo_agota_sus_reintentos_en_la_descarga(respx_mock):
    respx_mock.get(f"{PORTAL}/api/3/action/package_show").mock(
        return_value=Response(200, json=fixture("dataset_poblacion.json"))
    )
    rutas_descargas = respx_mock.get(URL_CSV).mock(return_value=Response(503))
    reloj = RelojCortesia()
    conector = _con_reintentos(reloj)

    with pytest.raises(ErrorHttp) as info:
        list(conector.leer(origen()))

    # el último error es el de la DESCARGA (estado 503, sin Retry-After), con los
    # reintentos agotados y sus backoff completos
    assert info.value.estado == 503
    assert info.value.retry_after is None
    assert rutas_descargas.call_count == 3
    assert reloj.esperas == [0.5, 1.0]


def test_un_retry_after_valido_del_429_en_la_resolucion_se_respeta(respx_mock):
    respx_mock.get(f"{PORTAL}/api/3/action/package_show").mock(
        side_effect=[
            Response(429, headers={"retry-after": "3"}),
            Response(200, json=fixture("dataset_poblacion.json")),
        ]
    )
    respx_mock.get(URL_CSV).mock(return_value=Response(200, content=CSV_BYTES))
    reloj = RelojCortesia()
    conector = _con_reintentos(reloj)

    filas = list(conector.leer(origen()))

    assert [fila["pais"] for fila in filas] == ["España", "Francia", "Alemania"]
    # la cabecera viajó en el ErrorHttp y la política negoció 3 s (no la base 0,5)
    assert reloj.esperas == [3.0]
