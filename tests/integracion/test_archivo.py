# B13 / P11 (parte del conector): el conector archivo contra las fixtures versionadas
# de OWID servidas por respx o por un cliente de streaming falso — nunca hay red real.

import tempfile
import zipfile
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
    MOTIVACION_AUTOMATICA,
    CortesiaPorDominio,
    ErrorConfiguracion,
    ErrorDato,
    ErrorHttp,
    ErrorLectura,
    ErrorRed,
    ErrorRespuesta,
    ErrorTamano,
    FuenteArchivo,
    PoliticaReintentos,
)
from ingesta.fuentes._celdas_archivo import valor_xlsx  # NaN no sobrevive a un .xlsx real

URL = "https://owid.test/muestras/owid-co2-data.csv"
LIMITE = 100_000
FIXTURES_CSV = Path(__file__).parent.parent / "fixtures" / "owid_csv"
FIXTURES_XLSX = Path(__file__).parent.parent / "fixtures" / "owid_xlsx"
CSV_BYTES = (FIXTURES_CSV / "muestra.csv").read_bytes()
XLSX_BYTES = (FIXTURES_XLSX / "muestra.xlsx").read_bytes()
XLSX_CONFIG = {"hoja": "Datos", "fila_cabecera": 1}


def origen(**cambios) -> OrigenRegistro:
    valores = dict(
        id="o1",
        nombre="owid_co2",
        descripcion="",
        carpeta_id=None,
        tipo="archivo_csv",
        url=URL,
        configuracion_extraccion={},
        programacion_activa=False,
        frecuencia=None,
        politica_versiones="solo_ultima",
        cortesia={},
        destino_id="d1",
        clave=("country", "year"),
        versiones_max=None,
        credenciales_ref=None,
        creado_en=datetime(2026, 1, 1, tzinfo=UTC),
        actualizado_en=datetime(2026, 1, 1, tzinfo=UTC),
        ultimo_error=None,
    )
    valores.update(cambios)
    return OrigenRegistro(**valores)


def fichero(respx_mock, contenido: bytes, **cabeceras) -> None:
    cabeceras = {"content-length": str(len(contenido)), **cabeceras}
    respx_mock.get(URL).mock(return_value=Response(200, content=contenido, headers=cabeceras))


def bytes_xlsx(hojas: dict[str, list[list]]) -> bytes:
    """Un XLSX en memoria: {nombre_de_hoja: filas}; la primera fila de cada hoja es la cabecera."""
    libro = Workbook()
    for numero, (nombre, filas) in enumerate(hojas.items()):
        hoja = libro.active if numero == 0 else libro.create_sheet(nombre)
        hoja.title = nombre
        for fila in filas:
            hoja.append(fila)
    buffer = BytesIO()
    libro.save(buffer)
    return buffer.getvalue()


class ClienteFalso:
    """Cliente de streaming de prueba: sirve trozos con la cabecera que se le dé.

    ``content_length=None`` simula la cabecera ausente y un valor pequeño, la
    cabecera falsa: es el camino del conteo de bytes acumulados que respx no puede
    reproducir (una Response real siempre declara su longitud).
    """

    def __init__(self, trozos: list[bytes], content_length: int | None = None) -> None:
        self._trozos = trozos
        self._content_length = content_length

    def stream(self, metodo, url, **extra):
        return self

    def __enter__(self):
        cabeceras = (
            {} if self._content_length is None else {"content-length": str(self._content_length)}
        )
        return SimpleNamespace(
            status_code=200, headers=cabeceras, iter_bytes=lambda: iter(self._trozos)
        )

    def __exit__(self, *args):
        return False


class ClienteEspia:
    """Cliente mínimo que apunta el timeout de cada petición de streaming que recibe."""

    def __init__(self, trozos: list[bytes]) -> None:
        self._trozos = trozos
        self.timeouts: list[httpx.Timeout | None] = []

    def stream(self, metodo, url, **extra):
        self.timeouts.append(extra.get("timeout"))
        return self

    def __enter__(self):
        return SimpleNamespace(
            status_code=200,
            headers={"content-length": str(sum(len(t) for t in self._trozos))},
            iter_bytes=lambda: iter(self._trozos),
        )

    def __exit__(self, *args):
        return False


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
        self.altas.append({"nombre_tecnico": nombre_tecnico, **contexto})
        return self._campo(nombre_tecnico, contexto.get("ruta_extraccion"))

    def cambiar_ruta_extraccion(self, campo_id, ruta_nueva, **contexto):
        self.cambios.append({"campo_id": campo_id, "ruta_nueva": ruta_nueva, **contexto})
        return SimpleNamespace(id=campo_id, ruta_extraccion=ruta_nueva)

    def historial_rutas_extraccion(self, campo_id):
        return []


@pytest.fixture
def temporales(monkeypatch) -> list[str]:
    """Rutas que el conector pide a mkstemp: para afirmar que no queda ninguna."""
    creadas: list[str] = []
    real = tempfile.mkstemp

    def espia(*args, **kwargs):
        descriptor, ruta = real(*args, **kwargs)
        creadas.append(ruta)
        return descriptor, ruta

    monkeypatch.setattr(tempfile, "mkstemp", espia)
    return creadas


def test_lee_la_fixture_owid_conservando_texto_y_nulos(respx_mock):
    fichero(respx_mock, CSV_BYTES)

    filas = list(FuenteArchivo(tamano_maximo_fuente=LIMITE).leer(origen()))

    assert [fila["country"] for fila in filas] == ["España", "Francia", "Alemania", "Europa"]
    # CSV es texto y así se entrega: "48373361" no se coercionó a número
    assert filas[0]["population"] == "48373361" and isinstance(filas[0]["population"], str)
    assert filas[0]["co2_per_capita"] == "3.95"
    # la celda vacía es un nulo: la de co2_per_capita de Alemania y las de Europa
    assert filas[2]["co2_per_capita"] is None
    assert (filas[3]["iso_code"], filas[3]["co2"], filas[3]["co2_per_capita"]) == (None, None, None)


def test_csv_y_xlsx_equivalentes_producen_los_mismos_registros(respx_mock):
    respx_mock.get(URL).mock(
        side_effect=[Response(200, content=CSV_BYTES), Response(200, content=XLSX_BYTES)]
    )

    en_csv = list(FuenteArchivo(tamano_maximo_fuente=LIMITE).leer(origen()))
    en_xlsx = list(
        FuenteArchivo(tamano_maximo_fuente=LIMITE).leer(
            origen(tipo="archivo_excel", configuracion_extraccion=XLSX_CONFIG)
        )
    )

    assert en_csv == en_xlsx


def test_xlsx_selecciona_hoja_por_nombre_y_por_indice(respx_mock):
    fichero(respx_mock, XLSX_BYTES)

    por_nombre = list(
        FuenteArchivo(tamano_maximo_fuente=LIMITE).leer(
            origen(tipo="archivo_excel", configuracion_extraccion=XLSX_CONFIG)
        )
    )
    por_indice = list(
        FuenteArchivo(tamano_maximo_fuente=LIMITE).leer(
            origen(tipo="archivo_excel", configuracion_extraccion={"hoja": 1, "fila_cabecera": 1})
        )
    )
    # sin hoja declarada se lee la primera («Notas», sin datos)
    sin_hoja = list(FuenteArchivo(tamano_maximo_fuente=LIMITE).leer(origen(tipo="archivo_excel")))

    assert len(por_nombre) == 4
    assert por_indice == por_nombre
    assert sin_hoja == []


@pytest.mark.parametrize("declarada, detalle", [("NoExiste", "no existe"), (5, "fuera de rango")])
def test_una_hoja_que_no_esta_da_error_de_respuesta(respx_mock, declarada, detalle):
    fichero(respx_mock, XLSX_BYTES)

    with pytest.raises(ErrorRespuesta, match=detalle):
        list(
            FuenteArchivo(tamano_maximo_fuente=LIMITE).leer(
                origen(tipo="archivo_excel", configuracion_extraccion={"hoja": declarada})
            )
        )


def test_una_fila_cabecera_mas_alla_del_fichero_da_error(respx_mock):
    fichero(respx_mock, CSV_BYTES)

    with pytest.raises(ErrorRespuesta, match="no hay fila de cabecera"):
        list(
            FuenteArchivo(tamano_maximo_fuente=LIMITE).leer(
                origen(configuracion_extraccion={"fila_cabecera": 9})
            )
        )


@pytest.mark.parametrize(
    "cambios, detalle",
    [
        ({"url": "owid.test/fichero.csv"}, "URL no válida"),
        ({"url": "ftp://owid.test/fichero.csv"}, "URL no válida"),
        ({"url": ""}, "URL no válida"),
        ({"tipo": "json_api"}, "no gestiona el tipo"),
        ({"tipo": "archivo"}, "no gestiona el tipo"),
        # opciones exclusivas del otro formato
        ({"configuracion_extraccion": {"hoja": "Datos"}}, "exclusiva"),
        (
            {"tipo": "archivo_excel", "configuracion_extraccion": {"separador": ";"}},
            "exclusiva",
        ),
        (
            {"tipo": "archivo_excel", "configuracion_extraccion": {"codificacion": "latin-1"}},
            "exclusiva",
        ),
        # CSV: separador de un carácter y codificación conocida
        ({"configuracion_extraccion": {"separador": ",,"}}, "un carácter"),
        ({"configuracion_extraccion": {"separador": ""}}, "un carácter"),
        ({"configuracion_extraccion": {"separador": 5}}, "un carácter"),
        ({"configuracion_extraccion": {"codificacion": "chistica"}}, "desconocida"),
        ({"configuracion_extraccion": {"codificacion": ""}}, "codec"),
        # índice de fila de cabecera no negativo
        ({"configuracion_extraccion": {"fila_cabecera": -1}}, "entero ≥ 0"),
        ({"configuracion_extraccion": {"fila_cabecera": "1"}}, "entero ≥ 0"),
        ({"configuracion_extraccion": {"fila_cabecera": True}}, "entero ≥ 0"),
        # XLSX: hoja por nombre no vacío o índice entero ≥ 0
        (
            {"tipo": "archivo_excel", "configuracion_extraccion": {"hoja": ""}},
            "vacío",
        ),
        ({"tipo": "archivo_excel", "configuracion_extraccion": {"hoja": -1}}, "índice entero ≥ 0"),
        (
            {"tipo": "archivo_excel", "configuracion_extraccion": {"hoja": True}},
            "índice entero ≥ 0",
        ),
        ({"tipo": "archivo_excel", "configuracion_extraccion": {"hoja": 1.5}}, "índice entero ≥ 0"),
        # mapeo
        ({"configuracion_extraccion": {"mapeo": {}}}, "vacío"),
        ({"configuracion_extraccion": {"mapeo": {"pais": 3}}}, "nombre de la cabecera"),
        ({"configuracion_extraccion": {"mapeo": {"pais": ""}}}, "nombre de la cabecera"),
        ({"configuracion_extraccion": {"mapeo": {"país": "country"}}}, "nombre técnico"),
        ({"configuracion_extraccion": {"mapeo": {"pais": "a", "Pais": "b"}}}, "misma columna"),
        ({"configuracion_extraccion": {"desconocida": True}}, "no reconocidas"),
        ({"cortesia": {"timeout": -1}}, "cortesia.timeout"),
    ],
)
def test_una_configuracion_invalida_falla_antes_de_hacer_http(respx_mock, cambios, detalle):
    with pytest.raises(ErrorConfiguracion, match=detalle):
        FuenteArchivo(tamano_maximo_fuente=LIMITE).leer(origen(**cambios))
    assert len(respx_mock.calls) == 0  # nada salió por red


@pytest.mark.parametrize("tamano", [0, -5, True, 10.5, "1000"])
def test_el_limite_se_inyecta_obligatorio_y_positivo(tamano):
    with pytest.raises(ErrorConfiguracion, match="entero positivo"):
        FuenteArchivo(tamano_maximo_fuente=tamano)


def test_sin_limite_no_se_construye_el_conector():
    with pytest.raises(TypeError):
        FuenteArchivo()  # type: ignore[call-arg]


@pytest.mark.parametrize("estado", [404, 500])
def test_un_estado_http_no_exitoso_da_error_http(respx_mock, estado, temporales):
    respx_mock.get(URL).mock(return_value=Response(estado, text="fuera de servicio"))

    with pytest.raises(ErrorHttp, match=str(estado)):
        list(FuenteArchivo(tamano_maximo_fuente=LIMITE).leer(origen()))

    assert temporales and all(not Path(ruta).exists() for ruta in temporales)


def test_un_timeout_se_traduce_a_error_de_red(respx_mock):
    respx_mock.get(URL).mock(side_effect=httpx.ReadTimeout("se agotó la espera"))

    with pytest.raises(ErrorRed, match="timeout"):
        list(FuenteArchivo(tamano_maximo_fuente=LIMITE).leer(origen()))


def test_los_errores_de_lectura_son_de_la_familia_error_lectura(respx_mock):
    respx_mock.get(URL).mock(return_value=Response(503, text=""))

    with pytest.raises(ErrorLectura):
        list(FuenteArchivo(tamano_maximo_fuente=LIMITE).leer(origen()))


def test_un_content_length_excesivo_aborta_sin_descargar(respx_mock, temporales):
    fichero(respx_mock, b"celdas que nunca llegaran", **{"content-length": "999999"})

    with pytest.raises(ErrorTamano, match="Content-Length"):
        list(FuenteArchivo(tamano_maximo_fuente=LIMITE).leer(origen()))

    assert temporales and all(not Path(ruta).exists() for ruta in temporales)


def test_chunks_sin_content_length_que_superan_el_limite_abortan(temporales):
    cliente = ClienteFalso([b"a" * 60, b"b" * 60], content_length=None)  # 120 bytes > 100

    with pytest.raises(ErrorTamano, match="acumulados"):
        list(FuenteArchivo(tamano_maximo_fuente=100, cliente=cliente).leer(origen()))

    assert temporales and all(not Path(ruta).exists() for ruta in temporales)


def test_una_cabecera_content_length_falsa_lo_compensa_el_conteo_de_bytes():
    cliente = ClienteFalso([b"a" * 40, b"b" * 40], content_length=10)  # declara 10, manda 80

    with pytest.raises(ErrorTamano, match="acumulados"):
        list(FuenteArchivo(tamano_maximo_fuente=50, cliente=cliente).leer(origen()))


def test_una_descarga_justo_en_el_limite_se_acepta():
    cliente = ClienteFalso([CSV_BYTES], content_length=len(CSV_BYTES))

    filas = list(FuenteArchivo(tamano_maximo_fuente=len(CSV_BYTES), cliente=cliente).leer(origen()))

    assert len(filas) == 4


def test_los_temporales_se_limpian_en_exito_y_en_error(respx_mock, temporales):
    # éxito…
    fichero(respx_mock, CSV_BYTES)
    list(FuenteArchivo(tamano_maximo_fuente=LIMITE).leer(origen()))
    assert temporales and all(not Path(ruta).exists() for ruta in temporales)

    # …y error de parser con el temporal ya escrito
    fichero(respx_mock, b"a,a\n1,2\n")
    with pytest.raises(ErrorRespuesta, match="duplicadas"):
        list(FuenteArchivo(tamano_maximo_fuente=LIMITE).leer(origen()))
    assert all(not Path(ruta).exists() for ruta in temporales)


def test_un_contenido_que_no_cuadra_con_la_codificacion_declarada_da_error(respx_mock):
    fichero(respx_mock, b"country,a\xf1o\nEspa\xf1a,2023\n")  # latin-1 real, declara utf-8

    with pytest.raises(ErrorRespuesta, match="codificación"):
        list(FuenteArchivo(tamano_maximo_fuente=LIMITE).leer(origen()))


def test_un_contenido_csv_corrupto_da_error_de_respuesta(respx_mock):
    # comilla abierta sin cerrar: el parser estricto la rechaza, no la acepta callando
    fichero(respx_mock, b'country,year\n"Espa\xc3\xb1a,2023\n')  # utf-8 válido, quoting roto

    with pytest.raises(ErrorRespuesta, match="no se pudo leer"):
        list(FuenteArchivo(tamano_maximo_fuente=LIMITE).leer(origen()))


def test_un_contenido_xlsx_corrupto_da_error_de_respuesta(respx_mock):
    fichero(respx_mock, b"esto no es un zip, aunque haga de XLSX")

    with pytest.raises(ErrorRespuesta, match="corrupto"):
        list(
            FuenteArchivo(tamano_maximo_fuente=LIMITE).leer(
                origen(tipo="archivo_excel", configuracion_extraccion={"hoja": "Datos"})
            )
        )


def test_un_zip_valido_que_no_es_xlsx_da_error_de_respuesta(respx_mock):
    # ZIP legible (pasa el control del contenido descomprimido) pero sin libro:
    # openpyxl no lo abre y es el mismo ErrorRespuesta de contenido corrupto
    buffer = BytesIO()
    with zipfile.ZipFile(buffer, "w") as comprimido:
        comprimido.writestr("leeme.txt", "esto no es un libro")
    fichero(respx_mock, buffer.getvalue())

    with pytest.raises(ErrorRespuesta, match="corrupto"):
        list(
            FuenteArchivo(tamano_maximo_fuente=LIMITE).leer(
                origen(tipo="archivo_excel", configuracion_extraccion={"hoja": "Datos"})
            )
        )


def test_un_xlsx_muy_compresible_que_expande_del_limite_aborta_antes_de_parsear(temporales):
    # una celda de 2 MiB con el mismo carácter comprime a pocas centenas de bytes:
    # la descarga cabe de sobra en el límite y el que para es el XLSX descomprimido
    libro = Workbook()
    libro.active.append(["country", "0" * 2_000_000])
    buffer = BytesIO()
    libro.save(buffer)
    comprimido = buffer.getvalue()
    assert len(comprimido) < 10_000

    cliente = ClienteFalso([comprimido], content_length=len(comprimido))

    with pytest.raises(ErrorTamano, match="expande"):
        list(
            FuenteArchivo(tamano_maximo_fuente=10_000, cliente=cliente).leer(
                origen(tipo="archivo_excel")
            )
        )

    assert temporales and all(not Path(ruta).exists() for ruta in temporales)


@pytest.mark.parametrize(
    "cabecera, detalle",
    [
        (["country", "", "co2"], "vacía o no es texto"),
        (["country", "country", "co2"], "duplicadas"),
    ],
)
def test_una_cabecera_invalida_se_rechaza(respx_mock, cabecera, detalle):
    fichero(respx_mock, (",".join(cabecera) + "\n1,2,3\n").encode())

    with pytest.raises(ErrorRespuesta, match=detalle):
        list(FuenteArchivo(tamano_maximo_fuente=LIMITE).leer(origen()))


def test_una_cabecera_xlsx_que_no_es_texto_se_rechaza(respx_mock):
    contenido = bytes_xlsx({"Datos": [[1, 2], ["a", "b"]]})
    fichero(respx_mock, contenido)

    with pytest.raises(ErrorRespuesta, match="no es texto"):
        list(
            FuenteArchivo(tamano_maximo_fuente=LIMITE).leer(
                origen(tipo="archivo_excel", configuracion_extraccion={"hoja": "Datos"})
            )
        )


def test_una_fila_con_mas_celdas_que_la_cabecera_se_rechaza(respx_mock):
    fichero(respx_mock, b"country,year\nEspana,2023,de-mas\n")

    with pytest.raises(ErrorRespuesta, match=r"3 celdas.*2 columnas"):
        list(FuenteArchivo(tamano_maximo_fuente=LIMITE).leer(origen()))


def test_una_fila_corta_se_completa_con_none(respx_mock):
    fichero(respx_mock, b"country,year,co2\nEspana\n")

    filas = list(FuenteArchivo(tamano_maximo_fuente=LIMITE).leer(origen()))

    assert filas == [{"country": "Espana", "year": None, "co2": None}]


def test_separador_y_codificacion_declarados_se_respetan(respx_mock):
    fichero(respx_mock, "país;año\nEspaña;2023\n".encode("latin-1"))
    declarada = {"separador": ";", "codificacion": "latin-1"}
    fuente = FuenteArchivo(tamano_maximo_fuente=LIMITE)

    filas = list(fuente.leer(origen(configuracion_extraccion=declarada)))

    assert filas == [{"país": "España", "año": "2023"}]


def test_un_csv_con_bom_se_lee_declarando_utf_8_sig(respx_mock):
    # no hay autodetección: el BOM exige su codec (con utf-8 a secas quedaría
    # dentro de la primera clave, \ufeffa)
    fichero(respx_mock, b"\xef\xbb\xbfa,b\n1,2\n")

    filas = list(
        FuenteArchivo(tamano_maximo_fuente=LIMITE).leer(
            origen(configuracion_extraccion={"codificacion": "utf-8-sig"})
        )
    )

    assert filas == [{"a": "1", "b": "2"}]


def test_los_valores_xlsx_conservan_tipos(respx_mock):
    contenido = bytes_xlsx(
        {"Datos": [["texto", "numero", "flotante", "bandera"], ["a", 1, 2.5, True]]}
    )
    fichero(respx_mock, contenido)

    fila = next(
        iter(
            FuenteArchivo(tamano_maximo_fuente=LIMITE).leer(
                origen(tipo="archivo_excel", configuracion_extraccion={"hoja": "Datos"})
            )
        )
    )

    assert fila == {"texto": "a", "numero": 1, "flotante": 2.5, "bandera": True}


def test_los_valores_no_finitos_o_no_serializables_se_rechazan():
    with pytest.raises(ErrorDato, match="NaN ni Infinity"):
        valor_xlsx(float("nan"), 2, 1)
    with pytest.raises(ErrorDato, match="NaN ni Infinity"):
        valor_xlsx(float("inf"), 2, 1)
    with pytest.raises(ErrorDato, match="no es serializable"):
        valor_xlsx(datetime(2026, 1, 1, tzinfo=UTC), 2, 1)


def test_el_mapeo_selecciona_y_renombra_columnas(respx_mock):
    fichero(respx_mock, CSV_BYTES)
    declarada = {"mapeo": {"pais": "country", "emisiones": "co2"}}
    fuente = FuenteArchivo(tamano_maximo_fuente=LIMITE)

    filas = list(fuente.leer(origen(configuracion_extraccion=declarada)))

    assert filas[0] == {"pais": "España", "emisiones": "191243671"}
    assert filas[3] == {"pais": "Europa", "emisiones": None}


def test_sin_mapeo_pasan_todas_las_columnas_con_su_nombre(respx_mock):
    fichero(respx_mock, CSV_BYTES)

    filas = list(FuenteArchivo(tamano_maximo_fuente=LIMITE).leer(origen()))

    assert set(filas[0]) == {"country", "iso_code", "year", "population", "co2", "co2_per_capita"}


def test_un_mapeo_hacia_una_columna_fuera_de_la_cabecera_da_error(respx_mock):
    fichero(respx_mock, CSV_BYTES)
    catalogo = CatalogoFalso()
    # "country" sí existe: el fallo de "no_esta" no debe dejar su alta a medias
    declarada = {"mapeo": {"pais": "country", "x": "no_esta"}}

    with pytest.raises(ErrorRespuesta, match="no están en la cabecera"):
        list(
            FuenteArchivo(tamano_maximo_fuente=LIMITE, catalogo=catalogo).leer(
                origen(configuracion_extraccion=declarada)
            )
        )

    assert catalogo.consultas == 0 and catalogo.altas == [] and catalogo.cambios == []


def test_entrega_el_mapeo_al_catalogo_con_la_columna_como_ruta_y_no_duplica(respx_mock):
    fichero(respx_mock, CSV_BYTES)
    catalogo = CatalogoFalso()
    fuente = FuenteArchivo(tamano_maximo_fuente=LIMITE, catalogo=catalogo)
    declarada = {"mapeo": {"pais": "country", "emisiones": "co2"}}

    list(fuente.leer(origen(configuracion_extraccion=declarada)))
    list(fuente.leer(origen(configuracion_extraccion=declarada)))

    assert [alta["nombre_tecnico"] for alta in catalogo.altas] == ["pais", "emisiones"]
    assert [alta["ruta_extraccion"] for alta in catalogo.altas] == ["country", "co2"]
    assert catalogo.cambios == []  # la relectura no duplica ni genera eventos


def test_actualiza_solo_la_ruta_de_los_existentes_y_con_el_contexto_del_llamador(respx_mock):
    fichero(respx_mock, CSV_BYTES)
    catalogo = CatalogoFalso(campos={"pais": "country_vieja"})
    fuente = FuenteArchivo(
        tamano_maximo_fuente=LIMITE,
        catalogo=catalogo,
        actor="importador",
        motivacion="carga inicial del mapeo",
        origen_cambio="importacion",
    )

    list(fuente.leer(origen(configuracion_extraccion={"mapeo": {"pais": "country"}})))

    assert [(c["campo_id"], c["ruta_nueva"]) for c in catalogo.cambios] == [("c-pais", "country")]
    assert catalogo.cambios[0]["motivacion"] == "carga inicial del mapeo"
    assert catalogo.cambios[0]["origen_cambio"] == "importacion"


def test_el_contexto_por_defecto_entrega_con_la_motivacion_automatica(respx_mock):
    fichero(respx_mock, CSV_BYTES)
    catalogo = CatalogoFalso()

    list(
        FuenteArchivo(tamano_maximo_fuente=LIMITE, catalogo=catalogo).leer(
            origen(configuracion_extraccion={"mapeo": {"pais": "country"}})
        )
    )

    assert catalogo.altas[0]["motivacion"] == MOTIVACION_AUTOMATICA
    assert catalogo.altas[0]["origen_cambio"] == "sistema"


@pytest.mark.parametrize("existente, declarado", [("Pais", "pais"), ("pais", "Pais")])
def test_una_colision_normalizada_con_el_catalogo_se_rechaza_antes_de_escribir(
    respx_mock, existente, declarado
):
    fichero(respx_mock, CSV_BYTES)
    catalogo = CatalogoFalso(campos={existente: "country"})
    declarada = {"mapeo": {declarado: "country", "anio": "year"}}

    with pytest.raises(ErrorConfiguracion, match="colisiona normalizado"):
        list(
            FuenteArchivo(tamano_maximo_fuente=LIMITE, catalogo=catalogo).leer(
                origen(configuracion_extraccion=declarada)
            )
        )

    assert catalogo.altas == [] and catalogo.cambios == []


def test_la_entrega_ocurre_despues_de_descargar_y_validar_la_estructura(respx_mock):
    huella: list[str] = []

    def _servir(request):
        huella.append("http")
        return Response(200, content=CSV_BYTES)

    respx_mock.get(URL).mock(side_effect=_servir)
    catalogo = CatalogoFalso()
    consulta_llana = catalogo.campos_de
    catalogo.campos_de = lambda origen_id: (huella.append("entrega"), consulta_llana(origen_id))[1]

    list(
        FuenteArchivo(tamano_maximo_fuente=LIMITE, catalogo=catalogo).leer(
            origen(configuracion_extraccion={"mapeo": {"pais": "country"}})
        )
    )

    assert huella == ["http", "entrega"]


def test_un_fallo_antes_de_la_estructura_no_toca_el_catalogo(respx_mock):
    respx_mock.get(URL).mock(return_value=Response(500, text=""))
    catalogo = CatalogoFalso()

    with pytest.raises(ErrorLectura):
        list(
            FuenteArchivo(tamano_maximo_fuente=LIMITE, catalogo=catalogo).leer(
                origen(configuracion_extraccion={"mapeo": {"pais": "country"}})
            )
        )

    assert catalogo.consultas == 0


def test_sin_puerto_o_sin_mapeo_no_se_toca_el_catalogo(respx_mock):
    fichero(respx_mock, CSV_BYTES)
    catalogo = CatalogoFalso()

    filas = list(FuenteArchivo(tamano_maximo_fuente=LIMITE, catalogo=catalogo).leer(origen()))

    assert filas
    assert catalogo.consultas == 0 and catalogo.altas == [] and catalogo.cambios == []


def test_el_timeout_de_cortesia_llega_al_cliente_inyectado():
    cliente = ClienteEspia([CSV_BYTES])

    list(
        FuenteArchivo(tamano_maximo_fuente=LIMITE, cliente=cliente).leer(
            origen(cortesia={"timeout": 7})
        )
    )

    assert cliente.timeouts == [httpx.Timeout(7)]


def test_sin_cortesia_el_cliente_inyectado_conserva_su_timeout_propio():
    cliente = ClienteEspia([CSV_BYTES])

    list(FuenteArchivo(tamano_maximo_fuente=LIMITE, cliente=cliente).leer(origen()))

    assert cliente.timeouts == [None]


# -- cortesía HTTP por dominio compartida (B50, P14) ------------------------------


OTRA_URL = "https://owid.test/muestras/otra.csv"
URL_AJENA = "https://otros.test/datos.csv"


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


def test_el_rate_limit_del_origen_espacia_cada_descarga_con_reloj_falso(respx_mock):
    fichero(respx_mock, CSV_BYTES)
    reloj = RelojCortesia()
    conector = FuenteArchivo(
        tamano_maximo_fuente=LIMITE,
        cortesia=CortesiaPorDominio(reloj=reloj.ahora, espera=reloj.dormir),
    )

    assert list(conector.leer(origen(cortesia={"rate_limit": 2})))
    assert list(conector.leer(origen(cortesia={"rate_limit": 2})))

    assert reloj.esperas == [0.5]  # la segunda descarga del dominio espera su turno


def test_dos_fuentes_de_archivo_del_mismo_dominio_comparten_el_turno(respx_mock):
    respx_mock.get(URL).mock(return_value=Response(200, content=CSV_BYTES))
    respx_mock.get(OTRA_URL).mock(return_value=Response(200, content=CSV_BYTES))
    respx_mock.get(URL_AJENA).mock(return_value=Response(200, content=CSV_BYTES))
    reloj = RelojCortesia()
    # el global por defecto (2 p/s) manda: los tres orígenes van sin rate limit propio
    compartida = CortesiaPorDominio(
        rate_limit_por_defecto=2, reloj=reloj.ahora, espera=reloj.dormir
    )

    list(FuenteArchivo(tamano_maximo_fuente=LIMITE, cortesia=compartida).leer(origen(id="o1")))
    list(
        FuenteArchivo(tamano_maximo_fuente=LIMITE, cortesia=compartida).leer(
            origen(id="o2", url=OTRA_URL)
        )
    )
    # otro dominio: no hereda la espera del primero
    list(
        FuenteArchivo(tamano_maximo_fuente=LIMITE, cortesia=compartida).leer(
            origen(id="o3", url=URL_AJENA, cortesia={})
        )
    )

    assert reloj.esperas == [0.5]


def test_el_rate_limit_global_se_hereda_y_el_declarado_manda(respx_mock):
    fichero(respx_mock, CSV_BYTES)
    respx_mock.get(OTRA_URL).mock(return_value=Response(200, content=CSV_BYTES))
    reloj = RelojCortesia()
    # una cortesía compartida con global 2 p/s: quien no declara, hereda
    compartida = CortesiaPorDominio(
        rate_limit_por_defecto=2, reloj=reloj.ahora, espera=reloj.dormir
    )
    heredada = FuenteArchivo(tamano_maximo_fuente=LIMITE, cortesia=compartida)
    declarada = FuenteArchivo(tamano_maximo_fuente=LIMITE, cortesia=compartida)

    list(heredada.leer(origen(id="o1")))
    list(heredada.leer(origen(id="o2", url=OTRA_URL)))
    # este origen SÍ declara 0.25 p/s: manda el suyo (intervalo 4 s) sobre el global
    list(declarada.leer(origen(id="o3", url=OTRA_URL, cortesia={"rate_limit": 0.25})))

    assert reloj.esperas == [0.5, 4.0]  # 0,5 s heredados + 4 s del turno declarado


def test_una_descarga_de_archivo_no_consulta_robots(respx_mock):
    fichero(respx_mock, CSV_BYTES)

    list(FuenteArchivo(tamano_maximo_fuente=LIMITE).leer(origen(cortesia={"rate_limit": 2})))

    # su tipo de acceso no requiere robots.txt: ni una solicitud al dominio ajeno
    assert respx_mock.calls
    assert all("robots.txt" not in str(llamada.request.url) for llamada in respx_mock.calls)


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


def _con_reintentos(reloj: RelojCortesia) -> FuenteArchivo:
    return FuenteArchivo(tamano_maximo_fuente=LIMITE, reintentos=_politica(reloj))


@pytest.mark.parametrize(
    ("respuestas", "error", "peticiones", "esperas"),
    [
        # recuperación: un 503 transitorio y el fichero sano a la siguiente
        ([Response(503), Response(200, content=CSV_BYTES)], None, 2, [0.5]),
        # recuperación: también un timeout de red es transitorio
        (
            [httpx.ReadTimeout("se agotó la espera"), Response(200, content=CSV_BYTES)],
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
    conector = _con_reintentos(reloj)

    if error is None:
        filas = list(conector.leer(origen()))
        assert [fila["country"] for fila in filas] == ["España", "Francia", "Alemania", "Europa"]
    else:
        with pytest.raises(error) as info:
            list(conector.leer(origen()))
        # el ErrorHttp lleva el estado y el Retry-After ausente de la última respuesta
        assert info.value.estado == respuestas[-1].status_code
        assert info.value.retry_after is None

    assert ruta.call_count == peticiones
    assert reloj.esperas == esperas


def test_un_retry_after_valido_del_429_se_respeta_por_encima_del_backoff(respx_mock):
    ruta = respx_mock.get(URL).mock(
        side_effect=[Response(429, headers={"retry-after": "3"}), Response(200, content=CSV_BYTES)]
    )
    reloj = RelojCortesia()
    conector = _con_reintentos(reloj)

    filas = list(conector.leer(origen(cortesia={})))

    assert [fila["country"] for fila in filas] == ["España", "Francia", "Alemania", "Europa"]
    assert ruta.call_count == 2
    # la cabecera viajó en el ErrorHttp y la política negoció 3 s (no la base 0,5)
    assert reloj.esperas == [3.0]


def test_un_error_de_tamano_no_se_reintenta_aun_con_politica(respx_mock):
    """El límite no es transitorio: reintentarlo reproduciría el mismo rechazo."""
    excesivo = CSV_BYTES + b"," * LIMITE
    respx_mock.get(URL).mock(return_value=Response(200, content=excesivo))
    reloj = RelojCortesia()
    conector = _con_reintentos(reloj)

    with pytest.raises(ErrorTamano):
        list(conector.leer(origen()))

    assert len(respx_mock.calls) == 1  # sin reintento
    assert reloj.esperas == []
