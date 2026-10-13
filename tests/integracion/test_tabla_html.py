# B12: el conector tabla_html contra la fixture sintética de wikipedia_tabla servida
# por respx (o por clientes de streaming falsos) — nunca hay red real.

import inspect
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
    ErrorEstructura,
    ErrorHttp,
    ErrorRed,
    ErrorRespuesta,
    ErrorRobots,
    ErrorTamano,
    FuenteTablaHtml,
    PoliticaReintentos,
)
from ingesta.fuentes._robots import permite, reglas_de, url_robots

URL = "https://wikipedia.test/wiki/Lista_de_pa%C3%ADses_por_PIB"
URL_ROBOTS = "https://wikipedia.test/robots.txt"
AGENTE = "ingesta-bot/1.0 (pruebas de B12)"
LIMITE = 100_000
FIXTURES = Path(__file__).parent.parent / "fixtures" / "wikipedia_tabla"
HTML = (FIXTURES / "tabla.html").read_bytes()

DECLARADA = {
    "selector": "#tabla_pib",
    "mapeo": {"pais": "País", "pib_millones": "PIB (millones USD)", "anio": "Año"},
}

ESPERADAS = [
    {"pais": "España", "pib_millones": "1 581 060", "anio": "2023"},
    {"pais": "Francia (FR)", "pib_millones": "3 030 900", "anio": "2023"},
    {"pais": "Alemania", "pib_millones": None, "anio": "2023"},
]


def origen(**cambios) -> OrigenRegistro:
    valores = dict(
        id="o1",
        nombre="wikipedia_pib",
        descripcion="",
        carpeta_id=None,
        tipo="tabla_html",
        url=URL,
        configuracion_extraccion=DECLARADA,
        programacion_activa=False,
        frecuencia=None,
        politica_versiones="solo_ultima",
        cortesia={},
        destino_id="d1",
        clave=("pais",),
        versiones_max=None,
        credenciales_ref=None,
        creado_en=datetime(2026, 1, 1, tzinfo=UTC),
        actualizado_en=datetime(2026, 1, 1, tzinfo=UTC),
        ultimo_error=None,
    )
    valores.update(cambios)
    return OrigenRegistro(**valores)


def fuente(**cambios) -> FuenteTablaHtml:
    valores = dict(tamano_maximo_fuente=LIMITE, user_agent=AGENTE)
    valores.update(cambios)
    return FuenteTablaHtml(**valores)


def robots_ausente(respx_mock):
    return respx_mock.get(URL_ROBOTS).mock(return_value=Response(404))


def robots_con(respx_mock, texto: bytes, estado: int | None = None):
    if estado is not None:
        return respx_mock.get(URL_ROBOTS).mock(return_value=Response(estado))
    return respx_mock.get(URL_ROBOTS).mock(
        return_value=Response(200, content=texto, headers={"content-length": str(len(texto))})
    )


def pagina(respx_mock, contenido: bytes = HTML, estado: int = 200, **cabeceras):
    cabeceras = {"content-length": str(len(contenido)), **cabeceras}
    return respx_mock.get(URL).mock(
        return_value=Response(estado, content=contenido, headers=cabeceras)
    )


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


class ClienteEspia:
    """Cliente mínimo: encola respuestas y apunta URL y timeout de cada petición."""

    def __init__(self, respuestas: list[SimpleNamespace]) -> None:
        self._respuestas = list(respuestas)
        self.urls: list[str] = []
        self.timeouts: list[httpx.Timeout | None] = []

    def stream(self, metodo, url, headers=None, **extra):
        self.urls.append(url)
        self.timeouts.append(extra.get("timeout"))
        return self

    def __enter__(self) -> SimpleNamespace:
        return self._respuestas.pop(0)

    def __exit__(self, *args) -> bool:
        return False


class ClienteFalso:
    """Cliente de streaming de prueba: sirve trozos con la cabecera que se le dé.

    ``content_length=None`` simula la cabecera ausente y un valor pequeño, la
    cabecera falsa: es el camino del conteo de bytes acumulados que respx no
    puede reproducir (una Response real siempre declara su longitud).
    """

    def __init__(self, trozos: list[bytes], content_length: int | None = None) -> None:
        self._trozos = trozos
        self._content_length = content_length

    def stream(self, metodo, url, **extra):
        return self

    def __enter__(self) -> SimpleNamespace:
        cabeceras = (
            {} if self._content_length is None else {"content-length": str(self._content_length)}
        )
        return SimpleNamespace(
            status_code=200, headers=cabeceras, iter_bytes=lambda: iter(self._trozos)
        )

    def __exit__(self, *args) -> bool:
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


def test_satisface_el_protocolo_fuente_de_nucleo():
    # INTF-nucleo-fuente (protocolo estructural): leer(origen) -> Iterable; el
    # consumo real lo prueba el e2e con ejecutar_ingesta
    firma = inspect.signature(FuenteTablaHtml.leer)
    assert list(firma.parameters) == ["self", "origen"]


def test_lee_la_fixture_selecciona_la_tabla_y_mapea_las_columnas(respx_mock):
    robots_ausente(respx_mock)
    pagina(respx_mock)

    filas = list(fuente().leer(origen()))

    assert filas == ESPERADAS
    # el texto de las celdas no se coercion: «2023» sigue siendo texto y la
    # celda vacía de Alemania es un nulo
    assert isinstance(filas[0]["anio"], str)
    assert filas[2]["pib_millones"] is None
    # el selector descarta la segunda tabla de la página: solo 2 peticiones
    assert len(respx_mock.calls) == 2


def test_el_texto_anidado_y_las_entidades_se_normalizan(respx_mock):
    html = (
        "<html><body><table id='t'>"
        "<tr><th>  Nombre  </th><th>Valor&nbsp;</th></tr>"
        "<tr><td><b>José</b> <i>de</i> San&#237;n</td><td>  múltiple   espacio </td></tr>"
        "</table></body></html>"
    ).encode()
    robots_ausente(respx_mock)
    pagina(respx_mock, html)

    filas = list(
        fuente().leer(
            origen(
                configuracion_extraccion={
                    "selector": "#t",
                    "mapeo": {"nombre": "Nombre", "valor": "Valor"},
                }
            )
        )
    )

    assert filas == [{"nombre": "José de Sanín", "valor": "múltiple espacio"}]


@pytest.mark.parametrize(
    "cambios, detalle",
    [
        ({"tipo": "json_api"}, "no gestiona el tipo"),
        ({"tipo": "archivo_csv"}, "no gestiona el tipo"),
        ({"url": "wikipedia.test/pagina"}, "URL no válida"),
        ({"url": "ftp://wikipedia.test/pagina"}, "URL no válida"),
        ({"url": ""}, "URL no válida"),
        ({"url": "https://usuario:clave@wikipedia.test/pagina"}, "credenciales"),
        ({"url": "https://usuario@wikipedia.test/pagina"}, "credenciales"),
        ({"configuracion_extraccion": {}}, "falta selector"),
        ({"configuracion_extraccion": {"selector": "   "}}, "no vacío"),
        ({"configuracion_extraccion": {"selector": "#t"}}, "falta mapeo"),
        ({"configuracion_extraccion": {"selector": "#t", "mapeo": {}}}, "mapeo vacío"),
        (
            {"configuracion_extraccion": {"selector": "#t", "mapeo": {"año del dato": "Año"}}},
            "nombre técnico",
        ),
        (
            {"configuracion_extraccion": {"selector": "#t", "mapeo": {"anio": "  "}}},
            "cabecera",
        ),
        (
            {
                "configuracion_extraccion": {
                    "selector": "#t",
                    "mapeo": {"Anio": "Año", "anio": "País"},
                }
            },
            "normalizan a la misma columna",
        ),
        (
            {
                "configuracion_extraccion": {
                    "selector": "#t",
                    "mapeo": {"anio": "Año"},
                    "autodetectar": True,
                }
            },
            "claves no reconocidas",
        ),
        ({"cortesia": {"timeout": -1}}, "timeout no válido"),
        ({"cortesia": {"timeout": "lento"}}, "timeout no válido"),
        ({"cortesia": {"rate_limit": 0}}, "rate_limit"),
        ({"cortesia": {"rate_limit": -2.5}}, "rate_limit"),
        ({"cortesia": {"rate_limit": True}}, "rate_limit"),
        ({"cortesia": {"rate_limit": "mucho"}}, "rate_limit"),
    ],
)
def test_la_configuracion_invalida_falla_antes_del_primer_http(respx_mock, cambios, detalle):
    robots_ausente(respx_mock)
    pagina(respx_mock)

    with pytest.raises(ErrorConfiguracion, match=detalle):
        list(fuente().leer(origen(**cambios)))

    assert not respx_mock.calls  # ni robots ni página: nada llegó a la red


def test_el_conector_exige_limite_y_agente_identificable_al_construirse():
    with pytest.raises(ErrorConfiguracion, match="tamano_maximo_fuente"):
        FuenteTablaHtml(tamano_maximo_fuente=0, user_agent=AGENTE)
    with pytest.raises(ErrorConfiguracion, match="tamano_maximo_fuente"):
        FuenteTablaHtml(tamano_maximo_fuente=True, user_agent=AGENTE)
    with pytest.raises(ErrorConfiguracion, match="user_agent"):
        FuenteTablaHtml(tamano_maximo_fuente=LIMITE, user_agent="   ")


def test_la_cortesia_inyectada_excluye_el_par_reloj_espera_propio():
    compartida = CortesiaPorDominio()
    with pytest.raises(ErrorConfiguracion, match="excluyentes"):
        fuente(cortesia=compartida, reloj=lambda: 0.0)
    with pytest.raises(ErrorConfiguracion, match="excluyentes"):
        fuente(cortesia=compartida, espera=lambda segundos: None)


def test_un_robots_que_deniega_impide_pedir_la_pagina(respx_mock):
    robots_con(respx_mock, b"User-agent: ingesta-bot\nDisallow: /wiki/\n")
    ruta = pagina(respx_mock)

    with pytest.raises(ErrorRobots, match="deniega"):
        list(fuente().leer(origen()))

    assert ruta.call_count == 0  # la denegación aborta antes del HTML


def test_el_grupo_especifico_del_agente_manda_sobre_el_comodin(respx_mock):
    robots_con(respx_mock, b"User-agent: *\nDisallow: /\nUser-agent: ingesta-bot\nAllow: /wiki/\n")
    pagina(respx_mock)

    filas = list(fuente().leer(origen()))

    assert filas == ESPERADAS


def test_un_disallow_vacio_permite_todo(respx_mock):
    robots_con(respx_mock, b"User-agent: *\nDisallow:\n")
    pagina(respx_mock)

    assert list(fuente().leer(origen())) == ESPERADAS


def test_un_robots_ausente_404_permite_continuar(respx_mock):
    robots_ausente(respx_mock)
    ruta = pagina(respx_mock)

    assert list(fuente().leer(origen())) == ESPERADAS
    assert ruta.call_count == 1


def test_otros_estados_y_fallos_de_robots_se_traducen_a_la_jerarquia(respx_mock):
    robots_con(respx_mock, b"", estado=500)
    with pytest.raises(ErrorHttp, match="robots.txt respondió 500"):
        list(fuente().leer(origen()))

    robots_ausente(respx_mock)
    respx_mock.get(URL_ROBOTS).mock(side_effect=httpx.ReadTimeout("lento"))
    with pytest.raises(ErrorRed, match="timeout consultando"):
        list(fuente().leer(origen()))

    robots_ausente(respx_mock)
    respx_mock.get(URL_ROBOTS).mock(side_effect=httpx.ConnectError("sin ruta"))
    with pytest.raises(ErrorRed, match="fallo de red consultando"):
        list(fuente().leer(origen()))


def test_los_estados_de_la_pagina_se_traducen_a_la_jerarquia(respx_mock):
    robots_ausente(respx_mock)
    pagina(respx_mock, estado=404)
    with pytest.raises(ErrorHttp, match="respondió 404"):
        list(fuente().leer(origen()))

    robots_ausente(respx_mock)
    respx_mock.get(URL).mock(side_effect=httpx.ReadTimeout("lento"))
    with pytest.raises(ErrorRed, match="timeout descargando"):
        list(fuente().leer(origen()))


def test_envia_el_user_agent_inyectado_en_ambas_peticiones(respx_mock):
    robots_ausente(respx_mock)
    pagina(respx_mock)

    list(fuente().leer(origen()))

    agentes = [llamada.request.headers["user-agent"] for llamada in respx_mock.calls]
    assert agentes == [AGENTE, AGENTE]  # primero robots, después la página


def test_el_timeout_de_cortesia_manda_en_robots_y_pagina_con_cliente_inyectado():
    cliente = ClienteEspia(
        [
            SimpleNamespace(status_code=404, headers={}, iter_bytes=lambda: iter([])),
            SimpleNamespace(
                status_code=200,
                headers={"content-length": str(len(HTML))},
                iter_bytes=lambda: iter([HTML]),
            ),
        ]
    )

    list(fuente(cliente=cliente).leer(origen(cortesia={"timeout": 7})))

    assert cliente.urls == [URL_ROBOTS, URL]
    assert cliente.timeouts == [httpx.Timeout(7), httpx.Timeout(7)]


def test_sin_cortesia_el_cliente_inyectado_no_se_muta():
    cliente = ClienteEspia(
        [
            SimpleNamespace(status_code=404, headers={}, iter_bytes=lambda: iter([])),
            SimpleNamespace(
                status_code=200,
                headers={"content-length": str(len(HTML))},
                iter_bytes=lambda: iter([HTML]),
            ),
        ]
    )

    list(fuente(cliente=cliente).leer(origen()))

    assert cliente.timeouts == [None, None]


def test_el_rate_limit_espacia_robots_y_pagina_con_reloj_falso(respx_mock):
    robots_ausente(respx_mock)
    pagina(respx_mock)
    reloj = RelojCortesia()

    filas = list(
        fuente(reloj=reloj.ahora, espera=reloj.dormir).leer(
            origen(cortesia={"rate_limit": 2})  # 2 peticiones/segundo → 0,5 s entre ellas
        )
    )

    assert filas == ESPERADAS
    assert reloj.esperas == [0.5]  # la página espera detrás de la consulta de robots
    assert reloj.momento == 0.5


def test_sin_rate_limit_no_hay_espera_artificial(respx_mock):
    robots_ausente(respx_mock)
    pagina(respx_mock)
    reloj = RelojCortesia()

    list(fuente(reloj=reloj.ahora, espera=reloj.dormir).leer(origen()))

    assert reloj.esperas == []


def test_el_rate_limit_cuenta_por_dominio():
    otra = "https://datos.test/pagina"
    cliente = ClienteEspia(
        [
            SimpleNamespace(status_code=404, headers={}, iter_bytes=lambda: iter([])),
            SimpleNamespace(
                status_code=200,
                headers={"content-length": str(len(HTML))},
                iter_bytes=lambda: iter([HTML]),
            ),
            # segundo origen, otro dominio: su robots no hereda la espera del primero
            SimpleNamespace(status_code=404, headers={}, iter_bytes=lambda: iter([])),
            SimpleNamespace(
                status_code=200,
                headers={"content-length": str(len(HTML))},
                iter_bytes=lambda: iter([HTML]),
            ),
        ]
    )
    reloj = RelojCortesia()
    conector = fuente(cliente=cliente, reloj=reloj.ahora, espera=reloj.dormir)

    list(conector.leer(origen(cortesia={"rate_limit": 2})))
    list(conector.leer(origen(url=otra, cortesia={"rate_limit": 2})))

    assert cliente.urls == [URL_ROBOTS, URL, "https://datos.test/robots.txt", otra]
    # cada dominio espacia sus dos peticiones: la página espera detrás de su robots
    assert reloj.esperas == [0.5, 0.5]


def test_el_rate_limit_global_se_hereda_para_robots_y_pagina(respx_mock):
    robots_ausente(respx_mock)
    pagina(respx_mock)
    reloj = RelojCortesia()

    filas = list(
        fuente(
            cortesia=CortesiaPorDominio(
                rate_limit_por_defecto=2, reloj=reloj.ahora, espera=reloj.dormir
            )
        ).leer(origen(cortesia={}))
    )

    assert filas == ESPERADAS
    # el origen sin rate limit propio hereda el global: la página espera a su robots
    assert reloj.esperas == [0.5]


def test_dos_tablas_del_mismo_dominio_comparten_la_cortesia_inyectada():
    otra = "https://wikipedia.test/wiki/Otra_lista"
    cliente = ClienteEspia(
        [
            SimpleNamespace(status_code=404, headers={}, iter_bytes=lambda: iter([])),
            SimpleNamespace(
                status_code=200,
                headers={"content-length": str(len(HTML))},
                iter_bytes=lambda: iter([HTML]),
            ),
            # segundo origen, MISMO dominio: su robots espera detrás de la primera página
            SimpleNamespace(status_code=404, headers={}, iter_bytes=lambda: iter([])),
            SimpleNamespace(
                status_code=200,
                headers={"content-length": str(len(HTML))},
                iter_bytes=lambda: iter([HTML]),
            ),
        ]
    )
    reloj = RelojCortesia()
    compartida = CortesiaPorDominio(reloj=reloj.ahora, espera=reloj.dormir)

    list(
        fuente(cliente=cliente, cortesia=compartida).leer(
            origen(id="o1", cortesia={"rate_limit": 2})
        )
    )
    list(
        fuente(cliente=cliente, cortesia=compartida).leer(
            origen(id="o2", url=otra, cortesia={"rate_limit": 2})
        )
    )

    assert cliente.urls == [URL_ROBOTS, URL, URL_ROBOTS, otra]
    # tres turnos concedidos detrás del primero: el estado vive en la cortesía común
    assert reloj.esperas == [0.5, 0.5, 0.5]


def test_el_limite_por_content_length_y_por_chunks_cubre_robots_y_pagina(respx_mock):
    robots_con(respx_mock, b"User-agent: *\nDisallow:\n" * 100)  # > LIMITE
    with pytest.raises(ErrorTamano, match="supera tamano_maximo_fuente"):
        list(fuente(tamano_maximo_fuente=100).leer(origen()))

    robots_ausente(respx_mock)
    pagina(respx_mock, HTML, **{"content-length": str(LIMITE + 1)})
    with pytest.raises(ErrorTamano, match="declara Content-Length"):
        list(fuente().leer(origen()))

    troceado = ClienteFalso([HTML[i : i + 10] for i in range(0, len(HTML), 10)])
    with pytest.raises(ErrorTamano, match="sin Content-Length fiable"):
        list(fuente(tamano_maximo_fuente=50, cliente=troceado).leer(origen()))

    # el límite justo se acepta (cabecera mentirosa pero dentro del límite)
    robots_ausente(respx_mock)
    pagina(respx_mock, HTML, **{"content-length": str(LIMITE)})
    assert list(fuente().leer(origen())) == ESPERADAS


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


def _con_reintentos(reloj: RelojCortesia) -> FuenteTablaHtml:
    return fuente(reintentos=_politica(reloj))


@pytest.mark.parametrize(
    ("pagina_respuestas", "error", "peticiones", "esperas"),
    [
        # recuperación: un 503 transitorio y la página sana a la siguiente
        ([Response(503), Response(200, content=HTML)], None, 2, [0.5]),
        # recuperación: también un timeout de red es transitorio
        ([httpx.ReadTimeout("se agotó la espera"), Response(200, content=HTML)], None, 2, [0.5]),
        # agotamiento: el 503 persiste los reintentos adicionales y eleva el último error
        ([Response(503)] * 3, ErrorHttp, 3, [0.5, 1.0]),
        # no reintento: un 404 es definitivo, falla en el primer intento
        ([Response(404)], ErrorHttp, 1, []),
    ],
)
def test_la_politica_cubre_recuperacion_agotamiento_y_no_reintento(
    respx_mock, pagina_respuestas, error, peticiones, esperas
):
    robots_ausente(respx_mock)
    ruta = respx_mock.get(URL).mock(side_effect=pagina_respuestas)
    reloj = RelojCortesia()
    conector = _con_reintentos(reloj)

    if error is None:
        filas = list(conector.leer(origen()))
        assert [fila["pais"] for fila in filas] == [esperada["pais"] for esperada in ESPERADAS]
    else:
        with pytest.raises(error) as info:
            list(conector.leer(origen()))
        # el ErrorHttp lleva el estado y el Retry-After ausente de la última respuesta
        assert info.value.estado == pagina_respuestas[-1].status_code
        assert info.value.retry_after is None

    assert ruta.call_count == peticiones
    assert reloj.esperas == esperas


def test_el_robots_transitorio_tambien_se_reintenta(respx_mock):
    """El robots.txt es una petición más del conector: un 503 pasajero se reintenta
    y la ingesta sigue; la denegación (200 con reglas) sigue siendo definitiva."""
    robots = respx_mock.get(URL_ROBOTS).mock(
        side_effect=[Response(503), Response(200, content=b"User-agent: *\nDisallow: /\n")]
    )
    pagina_ok = respx_mock.get(URL).mock(return_value=Response(200, content=HTML))
    reloj = RelojCortesia()
    conector = _con_reintentos(reloj)

    # el robots recuperado deniega: aborta sin pedir la página
    with pytest.raises(ErrorRobots, match="deniega"):
        list(conector.leer(origen()))

    assert robots.call_count == 2  # el 503 se reintentó y el segundo trajo reglas
    assert pagina_ok.call_count == 0
    assert reloj.esperas == [0.5]


def test_un_retry_after_valido_del_429_en_la_pagina_se_respeta(respx_mock):
    robots_ausente(respx_mock)
    ruta = respx_mock.get(URL).mock(
        side_effect=[Response(429, headers={"retry-after": "3"}), Response(200, content=HTML)]
    )
    reloj = RelojCortesia()
    conector = _con_reintentos(reloj)

    filas = list(conector.leer(origen(cortesia={})))

    assert [fila["pais"] for fila in filas] == [esperada["pais"] for esperada in ESPERADAS]
    assert ruta.call_count == 2
    # la cabecera viajó en el ErrorHttp y la política negoció 3 s (no la base 0,5)
    assert reloj.esperas == [3.0]


@pytest.mark.parametrize(
    "selector, detalle",
    [
        ("#no_esta", "no resolvió ninguna"),
        ("table", "resolvió 2 nodos"),
        ("h1", "no una <table>"),
    ],
)
def test_un_selector_sin_tabla_unica_da_error_de_estructura(respx_mock, selector, detalle):
    robots_ausente(respx_mock)
    pagina(respx_mock)

    with pytest.raises(ErrorEstructura, match=detalle) as info:
        list(
            fuente().leer(
                origen(configuracion_extraccion={"selector": selector, "mapeo": DECLARADA["mapeo"]})
            )
        )

    # el detalle identifica origen y causa en TODAS las causas de estructura (B52)
    assert URL in str(info.value)


@pytest.mark.parametrize(
    "html, detalle",
    [
        ("<tr><td>1</td><td>2</td></tr>", "mezcla <td>"),
        ("<tr></tr>", "no es una cabecera"),
        ("<tr><th>A</th><th></th></tr><tr><td>1</td><td>2</td></tr>", "está vacía"),
        ("<tr><th>A</th><th>  </th></tr><tr><td>1</td><td>2</td></tr>", "está vacía"),
        ("<tr><th>A</th><th>A</th></tr><tr><td>1</td><td>2</td></tr>", "duplicadas"),
        ("<tr><th>A</th><th>B</th></tr><tr><td>1</td></tr>", "1 celdas y la cabecera 2"),
        ("<tr><th>A</th><th>B</th></tr><tr><td>1</td><td>2</td><td>3</td></tr>", "3 celdas"),
        ("<tr><th>A</th><th>B</th></tr><tr><th>1</th><td>2</td></tr>", "mezcla <th>"),
        ("<tr><th rowspan='2'>A</th><th>B</th></tr>", "rowspan"),
        ("<tr><th colspan='2'>A</th><th>B</th></tr>", "colspan"),
        ("<tr><th>A</th></tr><tr><td><table><tr><td>x</td></tr></table></td></tr>", "anidadas"),
    ],
)
def test_estructuras_html_fuera_del_alcance_dan_error_de_estructura(respx_mock, html, detalle):
    contenido = f"<html><body><table id='t'>{html}</table></body></html>".encode()
    robots_ausente(respx_mock)
    pagina(respx_mock, contenido)

    with pytest.raises(ErrorEstructura, match=detalle) as info:
        list(
            fuente().leer(
                origen(
                    configuracion_extraccion={
                        "selector": "#t",
                        "mapeo": {"a": "A"},
                    }
                )
            )
        )

    # el detalle identifica origen y causa en TODAS las causas de estructura (B52)
    assert URL in str(info.value)


def test_una_tabla_invalida_no_toca_el_catalogo(respx_mock):
    robots_ausente(respx_mock)
    ruta = pagina(
        respx_mock,
        b"<html><table id='t'><tr><th>A</th><th>B</th></tr><tr><td>1</td></tr></table></html>",
    )
    catalogo = CatalogoFalso()

    with pytest.raises(ErrorEstructura, match="1 celdas y la cabecera 2"):
        list(
            fuente(catalogo=catalogo).leer(
                origen(configuracion_extraccion={"selector": "#t", "mapeo": {"a": "A", "b": "B"}})
            )
        )

    assert catalogo.consultas == 0 and not catalogo.altas and not catalogo.cambios
    # la estructura rota NO es transitoria: la página no se vuelve a pedir (B52, ronda 1)
    assert ruta.call_count == 1


def test_un_mapeo_hacia_una_cabecera_ausente_no_toca_el_catalogo(respx_mock):
    robots_ausente(respx_mock)
    pagina(respx_mock)
    catalogo = CatalogoFalso()

    with pytest.raises(ErrorEstructura, match="cabeceras que no están en la tabla"):
        list(
            fuente(catalogo=catalogo).leer(
                origen(
                    configuracion_extraccion={
                        "selector": "#tabla_pib",
                        "mapeo": {"pais": "País", "pib": "PIB nominal"},
                    }
                )
            )
        )

    assert catalogo.consultas == 0 and not catalogo.altas and not catalogo.cambios


def test_un_html_que_ya_no_es_utf8_es_error_de_respuesta_sin_categoria_de_estructura(respx_mock):
    """Frontera de la categoría estable de B52: cambió la codificación de la
    respuesta, no la estructura de la tabla; no es transitorio igualmente."""
    robots_ausente(respx_mock)
    pagina(respx_mock, b"<html><body><table id='t'>\xff\xfe</table></body></html>")

    declarada = {"selector": "#t", "mapeo": {"a": "A"}}
    with pytest.raises(ErrorRespuesta, match="no es UTF-8 legible") as info:
        list(fuente().leer(origen(configuracion_extraccion=declarada)))

    assert not isinstance(info.value, ErrorEstructura)


def test_entrega_el_mapeo_al_catalogo_tras_validar_la_tabla(respx_mock):
    robots_ausente(respx_mock)
    pagina(respx_mock)
    catalogo = CatalogoFalso()

    filas = list(fuente(catalogo=catalogo).leer(origen()))

    assert filas == ESPERADAS  # las filas llegan después de la entrega
    assert [(alta["nombre_tecnico"], alta["ruta_extraccion"]) for alta in catalogo.altas] == [
        ("pais", "País"),
        ("pib_millones", "PIB (millones USD)"),
        ("anio", "Año"),
    ]
    # contexto del flujo automático: la motivación sin declarar es la automática
    assert all(
        alta["actor"] == "sistema"
        and alta["motivacion"] == MOTIVACION_AUTOMATICA
        and alta["origen_cambio"] == "sistema"
        for alta in catalogo.altas
    )


def test_entrega_con_contexto_manual_y_actualiza_la_ruta_de_un_campo_preexistente(respx_mock):
    robots_ausente(respx_mock)
    pagina(respx_mock)
    catalogo = CatalogoFalso({"anio": "otra_ruta", "pais": "País"})

    conector = fuente(
        catalogo=catalogo, actor="po", motivacion="ajuste del mapeo", origen_cambio="manual"
    )

    list(conector.leer(origen()))

    assert [(alta["nombre_tecnico"], alta["ruta_extraccion"]) for alta in catalogo.altas] == [
        ("pib_millones", "PIB (millones USD)")
    ]
    assert len(catalogo.cambios) == 1
    assert catalogo.cambios[0]["campo_id"] == "c-anio"
    assert catalogo.cambios[0]["ruta_nueva"] == "Año"
    assert catalogo.cambios[0]["motivacion"] == "ajuste del mapeo"
    # «pais» ya estaba con la ruta vigente: no-op sin cambios


def test_un_campo_que_colisiona_normalizado_no_deja_altas(respx_mock):
    robots_ausente(respx_mock)
    pagina(respx_mock)
    catalogo = CatalogoFalso({"Pais": "País"})

    with pytest.raises(ErrorConfiguracion, match="colisiona normalizado"):
        list(fuente(catalogo=catalogo).leer(origen()))

    assert not catalogo.altas and not catalogo.cambios


def test_un_contexto_invalido_no_deja_altas_parciales(respx_mock):
    robots_ausente(respx_mock)
    pagina(respx_mock)
    catalogo = CatalogoFalso({"anio": "otra_ruta"})
    conector = fuente(catalogo=catalogo, actor="po", motivacion="ajuste", origen_cambio="manual")
    # el constructor no admite un contexto inválido: se corrompe después, para
    # exigir que la entrega lo detecte con sus reglas y no escriba nada (ni altas)
    conector._motivacion = ""

    # el cambio de ruta exige motivación: nada se escribe, tampoco las altas del resto
    with pytest.raises(ErrorConfiguracion, match="contexto de auditoría"):
        list(conector.leer(origen()))

    assert not catalogo.altas and not catalogo.cambios


def test_robots_patron_mas_largo_y_anclas():
    reglas = reglas_de("User-agent: *\nDisallow: /wiki/\nAllow: /wiki/publico$\n# comentario\n")

    assert permite(reglas, "https://x.test/wiki/publico", "ingesta-bot/1.0")
    assert not permite(reglas, "https://x.test/wiki/publico/editar", "ingesta-bot/1.0")
    assert not permite(reglas, "https://x.test/wiki/otro", "ingesta-bot/1.0")
    assert permite(reglas, "https://x.test/otra", "ingesta-bot/1.0")


def test_robots_comodines_en_patrones_y_agente_por_producto():
    reglas = reglas_de("User-agent: ingesta-bot\nDisallow: /*.pdf$\n")

    assert not permite(reglas, "https://x.test/doc.pdf", "ingesta-bot/1.0")
    assert permite(reglas, "https://x.test/doc.pdf.txt", "ingesta-bot/1.0")
    # el agente casa por su producto (lo que va antes de «/»)
    assert not permite(reglas, "https://x.test/doc.pdf", "ingesta-bot/2.0 (otro)")
    assert permite(reglas, "https://x.test/doc.pdf", "otro-bot/1.0")  # sin grupo: libre


def test_robots_url_del_mismo_origen():
    assert url_robots("https://x.test/wiki/a?b=1") == "https://x.test/robots.txt"
    assert url_robots("http://x.test:8080/wiki/") == "http://x.test:8080/robots.txt"
