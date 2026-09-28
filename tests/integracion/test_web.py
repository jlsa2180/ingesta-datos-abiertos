# Web (B23): TestClient sobre RepositorioOrigenes real (SQLite) con un despachador falso;
# sin red y sin depender de la composición completa (`ingesta.composicion`, que además
# monta el programador real — fuera de alcance de estas pruebas). Cubre altas válidas e
# inválidas, ambos destinos, idioma, catálogo persistente y la regla de imports de `web`.

import ast
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from ingesta.almacenamiento import Repositorio, RepositorioOrigenes
from ingesta.web import crear_app

RUTA_WEB = Path(__file__).parents[2] / "src" / "ingesta" / "web"
MODULOS_PROHIBIDOS = ("almacenamiento", "fuentes", "sqlite3", "httpx")

DATOS_VALIDOS = {
    "nombre": "Indicadores",
    "descripcion": "",
    "tipo": "json_api",
    "url": "https://example.org/api",
    "configuracion_extraccion": "{}",
    "clave": "",
    "politica_versiones": "solo_ultima",
    "destino_tipo": "sqlite_interna",
    "destino_carpeta": "",
}


class DespachadorFalso:
    """Doble de ``PuertoDespacho``: registra despachos, nunca toca red ni hilos reales."""

    def __init__(self) -> None:
        self.despachos: list[tuple[str, str]] = []
        self.cerrado = False

    def despachar(self, origen_id: str, *, tipo: str = "manual") -> bool:
        self.despachos.append((origen_id, tipo))
        return True

    def cerrar(self) -> None:
        self.cerrado = True


@pytest.fixture
def despachador() -> DespachadorFalso:
    return DespachadorFalso()


@pytest.fixture
def ruta_bd(tmp_path, reloj) -> Path:
    ruta = tmp_path / "control.sqlite"
    with Repositorio(ruta, reloj=reloj.ahora):
        pass  # solo para aplicar migraciones y sembrar el destino sqlite_interna por defecto
    return ruta


@pytest.fixture
def cliente(ruta_bd, reloj, despachador):
    origenes = RepositorioOrigenes(lambda: Repositorio(ruta_bd, reloj=reloj.ahora))
    app = crear_app(origenes=origenes, despachador=despachador)
    with TestClient(app) as client:
        yield client, origenes, despachador


def test_listado_vacio_no_es_un_error(cliente):
    client, _, _ = cliente
    r = client.get("/origenes")
    assert r.status_code == 200
    assert "Indicadores" not in r.text


def test_alta_valida_redirige_despacha_y_aparece_en_el_listado(cliente):
    client, origenes, despachador = cliente
    r = client.post("/origenes", data=DATOS_VALIDOS, follow_redirects=False)
    assert r.status_code == 303
    assert r.headers["location"].startswith("/origenes")
    assert len(despachador.despachos) == 1
    origen_id, tipo = despachador.despachos[0]
    assert tipo == "manual"
    listado = origenes.listar()
    assert [o.nombre for o in listado] == ["Indicadores"]
    assert listado[0].id == origen_id
    assert listado[0].estado == "nunca_ejecutado"
    r2 = client.get("/origenes")
    assert "Indicadores" in r2.text


def test_alta_con_tipo_desconocido_no_despacha_ni_crea_origen_y_conserva_valores(cliente):
    client, origenes, despachador = cliente
    datos = DATOS_VALIDOS | {"tipo": "tipo_inexistente", "nombre": "Rota"}
    r = client.post("/origenes", data=datos)
    assert r.status_code == 400
    assert origenes.listar() == []
    assert despachador.despachos == []
    assert 'value="Rota"' in r.text


def test_alta_con_json_invalido_no_crea_origen(cliente):
    client, origenes, _ = cliente
    datos = DATOS_VALIDOS | {"configuracion_extraccion": "{no-es-json"}
    r = client.post("/origenes", data=datos)
    assert r.status_code == 400
    assert origenes.listar() == []


def test_alta_sin_nombre_conserva_url_y_no_crea_origen(cliente):
    client, origenes, _ = cliente
    datos = DATOS_VALIDOS | {"nombre": ""}
    r = client.post("/origenes", data=datos)
    assert r.status_code == 400
    assert origenes.listar() == []
    assert 'value="https://example.org/api"' in r.text


def test_alta_con_destino_csv_reutiliza_el_mismo_destino_para_la_misma_carpeta(cliente, tmp_path):
    client, origenes, _ = cliente
    carpeta = str(tmp_path / "csv-destino")
    datos1 = DATOS_VALIDOS | {"nombre": "Uno", "destino_tipo": "csv", "destino_carpeta": carpeta}
    datos2 = DATOS_VALIDOS | {"nombre": "Dos", "destino_tipo": "csv", "destino_carpeta": carpeta}
    assert client.post("/origenes", data=datos1, follow_redirects=False).status_code == 303
    assert client.post("/origenes", data=datos2, follow_redirects=False).status_code == 303
    listado = {o.nombre: o for o in origenes.listar()}
    assert listado["Uno"].destino_tipo == listado["Dos"].destino_tipo == "csv"


def test_alta_con_destino_csv_sin_carpeta_falla(cliente):
    client, origenes, _ = cliente
    datos = DATOS_VALIDOS | {"destino_tipo": "csv", "destino_carpeta": ""}
    r = client.post("/origenes", data=datos)
    assert r.status_code == 400
    assert origenes.listar() == []


# Un caso por cada camino de validación del alta (criterios 2, 3 y 6 de B23), con el
# texto localizado que debe verse en cada idioma: ningún mensaje llega ya compuesto
# desde catálogo/almacenamiento (hallazgo 1, ronda 1).
CAMINOS_DE_ERROR = [
    pytest.param(
        {"nombre": ""},
        "The name is required.",
        "El nombre es obligatorio.",
        id="nombre-vacio",
    ),
    pytest.param(
        {"tipo": ""},
        "The connector type is required.",
        "El tipo de conector es obligatorio.",
        id="tipo-vacio",
    ),
    pytest.param({"url": ""}, "The URL is required.", "La URL es obligatoria.", id="url-vacia"),
    pytest.param(
        {"tipo": "tipo_inexistente"},
        "Unknown connector type: “tipo_inexistente”.",
        "Tipo de conector desconocido: «tipo_inexistente».",
        id="tipo-desconocido",
    ),
    pytest.param(
        {"configuracion_extraccion": "{no-es-json"},
        "is not valid JSON",
        "no es JSON válido",
        id="json-invalido",
    ),
    pytest.param(
        {"configuracion_extraccion": "[1, 2]"},
        "must be a JSON object",
        "debe ser un objeto JSON",
        id="json-no-objeto",
    ),
    pytest.param(
        {"destino_tipo": "bd_externa"},
        "Unsupported destination type: “bd_externa”.",
        "Tipo de destino no soportado: «bd_externa».",
        id="destino-no-soportado",
    ),
    pytest.param(
        {"destino_tipo": "csv", "destino_carpeta": ""},
        "needs a local folder",
        "necesita una carpeta local",
        id="csv-sin-carpeta",
    ),
]


@pytest.mark.parametrize(("datos_rotos", "texto_en", "texto_es"), CAMINOS_DE_ERROR)
def test_cada_error_de_validacion_se_muestra_en_el_idioma_elegido_y_no_crea_nada(
    cliente, ruta_bd, reloj, datos_rotos, texto_en, texto_es
):
    """Criterio 8 de B23: el mensaje del alta sale en el idioma de la sesión —sin
    mezclas del otro idioma— y la validación fallida no deja origen, destino ni
    ejecución a medias."""
    client, origenes, despachador = cliente
    r_en = client.post("/origenes", data=DATOS_VALIDOS | datos_rotos | {"idioma": "en"})
    assert r_en.status_code == 400
    assert texto_en in r_en.text
    assert texto_es not in r_en.text
    r_es = client.post("/origenes", data=DATOS_VALIDOS | datos_rotos | {"idioma": "es"})
    assert r_es.status_code == 400
    assert texto_es in r_es.text
    assert texto_en not in r_es.text
    assert origenes.listar() == []
    assert despachador.despachos == []
    with Repositorio(ruta_bd, reloj=reloj.ahora) as repo:
        assert [d.tipo for d in repo.destinos()] == ["sqlite_interna"]


def test_la_pagina_de_error_conserva_los_valores_tecleados_y_el_idioma(cliente):
    client, _, _ = cliente
    datos = DATOS_VALIDOS | {
        "nombre": "Rota",
        "descripcion": "con descripción",
        "configuracion_extraccion": "{no-es-json",
        "idioma": "en",
    }
    r = client.post("/origenes", data=datos)
    assert r.status_code == 400
    assert 'value="Rota"' in r.text
    assert 'value="con descripción"' in r.text
    assert 'name="idioma" value="en"' in r.text
    assert "Sources" in r.text  # la página de error sigue en el idioma elegido


def test_nombre_duplicado_se_rechaza_en_el_idioma_elegido_sin_crear_nada_mas(cliente):
    client, origenes, despachador = cliente
    alta = client.post("/origenes", data=DATOS_VALIDOS, follow_redirects=False)
    assert alta.status_code == 303
    r_en = client.post("/origenes", data=DATOS_VALIDOS | {"idioma": "en"})
    assert r_en.status_code == 400
    assert "collides with the already registered source" in r_en.text
    r_es = client.post("/origenes", data=DATOS_VALIDOS | {"idioma": "es"})
    assert r_es.status_code == 400
    assert "colisiona con el origen ya registrado" in r_es.text
    assert len(despachador.despachos) == 1  # solo el alta válida despachó
    assert [o.nombre for o in origenes.listar()] == ["Indicadores"]


@pytest.mark.parametrize("idioma", ["es", "en"], ids=str)
def test_nombre_sin_identificador_derivable_se_rechaza_en_el_idioma_elegido(cliente, idioma):
    client, origenes, despachador = cliente
    r = client.post("/origenes", data=DATOS_VALIDOS | {"nombre": "***", "idioma": idioma})
    assert r.status_code == 400
    if idioma == "es":
        assert "no sirve para derivar su tabla de datos" in r.text
    else:
        assert "cannot be used to derive its data table" in r.text
    assert origenes.listar() == []
    assert despachador.despachos == []


def test_bd_externa_no_es_una_opcion_del_formulario(cliente):
    client, _, _ = cliente
    r = client.get("/origenes/nuevo")
    assert r.status_code == 200
    assert "bd_externa" not in r.text


def test_idioma_por_defecto_es_espanol_y_se_puede_pedir_ingles(cliente):
    client, _, _ = cliente
    r_es = client.get("/origenes")
    r_en = client.get("/origenes?idioma=en")
    assert "Orígenes" in r_es.text
    assert "Sources" in r_en.text


def test_idioma_desconocido_cae_al_por_defecto(cliente):
    client, _, _ = cliente
    r = client.get("/origenes?idioma=fr")
    assert "Orígenes" in r.text


def test_el_listado_lee_siempre_el_catalogo_persistido_no_un_estado_en_memoria(
    cliente, ruta_bd, reloj
):
    client, _, _ = cliente
    respuesta = client.post("/origenes", data=DATOS_VALIDOS, follow_redirects=False)
    assert respuesta.status_code == 303
    # un puerto nuevo, sin nada compartido en memoria con el que atendió la petición
    otro_puerto = RepositorioOrigenes(lambda: Repositorio(ruta_bd, reloj=reloj.ahora))
    assert [o.nombre for o in otro_puerto.listar()] == ["Indicadores"]


def _modulos_importados(ruta: Path) -> set[str]:
    arbol = ast.parse(ruta.read_text(encoding="utf-8"))
    modulos: set[str] = set()
    for nodo in ast.walk(arbol):
        if isinstance(nodo, ast.Import):
            modulos.update(alias.name.split(".")[0] for alias in nodo.names)
        elif isinstance(nodo, ast.ImportFrom) and nodo.module:
            partes = nodo.module.split(".")
            modulos.add(partes[0])
            if partes[0] == "ingesta" and len(partes) > 1:
                modulos.add(partes[1])
    return modulos


def test_ningun_modulo_de_web_importa_almacenamiento_fuentes_sqlite3_ni_httpx():
    ficheros = list(RUTA_WEB.rglob("*.py"))
    assert ficheros, "no se encontraron módulos bajo src/ingesta/web"
    for ruta in ficheros:
        prohibidos = _modulos_importados(ruta) & set(MODULOS_PROHIBIDOS)
        assert not prohibidos, f"{ruta.name} importa módulos prohibidos: {prohibidos}"
