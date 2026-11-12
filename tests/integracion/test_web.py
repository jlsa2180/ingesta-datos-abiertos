# Web (B23 alta y listado; B24 historial de ejecuciones; B57 presentación de la salud):
# TestClient sobre RepositorioOrigenes/RepositorioEjecuciones reales (SQLite) con un
# despachador falso; sin red y sin depender de la composición completa
# (`ingesta.composicion`, que además monta el programador real — fuera de alcance de
# estas pruebas). Cubre altas válidas e inválidas, ambos destinos, idioma, catálogo
# persistente, la regla de imports de `web` y los 200/400/404 del historial de
# ejecuciones. Desde B53 la salud persistida que `RepositorioOrigenes.salud()` deriva
# de la evidencia ya guardada y desde B57 su presentación en la vista de orígenes, con
# el saneado de `detalle_error` al presentar (criterio 1 de B57).

import ast
from datetime import timedelta
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from ingesta.almacenamiento import (
    Repositorio,
    RepositorioAvisos,
    RepositorioCarpetas,
    RepositorioEjecuciones,
    RepositorioOrigenes,
)
from ingesta.catalogo import PuertoOrigenes, SolicitudAltaOrigen
from ingesta.config import CLAVE_UMBRAL_RETRASO, ErrorConfiguracion
from ingesta.web import crear_app

RUTA_WEB = Path(__file__).parents[2] / "src" / "ingesta" / "web"
MODULOS_PROHIBIDOS = ("almacenamiento", "fuentes", "sqlite3", "httpx")

UMBRAL = "300"  # segundos de gracia sembrados en las BD de esta prueba, como hace la composición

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
    with Repositorio(ruta, reloj=reloj.ahora) as repo:
        # migraciones, destino sqlite_interna por defecto y el umbral de salud que la
        # composición siembra al arrancar (NFR6: sin la clave, `salud()` la nombra)
        repo.poner_configuracion(CLAVE_UMBRAL_RETRASO, UMBRAL)
    return ruta


@pytest.fixture
def avisos(ruta_bd, reloj) -> RepositorioAvisos:
    """El puerto de avisos real sobre la BD de la sección web (B61)."""
    return RepositorioAvisos(lambda: Repositorio(ruta_bd, reloj=reloj.ahora))


@pytest.fixture
def cliente(ruta_bd, reloj, despachador, avisos):
    origenes = RepositorioOrigenes(lambda: Repositorio(ruta_bd, reloj=reloj.ahora))
    ejecuciones = RepositorioEjecuciones(lambda: Repositorio(ruta_bd, reloj=reloj.ahora))
    app = crear_app(
        origenes=origenes,
        ejecuciones=ejecuciones,
        carpetas=RepositorioCarpetas(lambda: Repositorio(ruta_bd, reloj=reloj.ahora)),
        despachador=despachador,
        avisos=avisos,
    )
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


# ------------------------------------------------------------- historial (B24)


def _dar_de_alta(cliente, nombre="Indicadores"):
    client, origenes, _ = cliente
    respuesta = client.post(
        "/origenes", data=DATOS_VALIDOS | {"nombre": nombre}, follow_redirects=False
    )
    assert respuesta.status_code == 303
    (origen,) = [o for o in origenes.listar() if o.nombre == nombre]
    return origen.id


def _sembrar_ejecucion(
    ruta_bd, reloj, origen_id, *, tipo="manual", resultado=None, detalle_error=None, **conteos
):
    """Escribe una ejecución por la misma puerta que usa el ejecutor (B20) y avanza el
    reloj, para que la siguiente siembre empiece más tarde (orden determinista)."""
    from datetime import timedelta

    with Repositorio(ruta_bd, reloj=reloj.ahora) as repo:
        ejecucion = repo.iniciar_ejecucion(origen_id, tipo)
        reloj.avanzar(timedelta(seconds=5))
        if resultado is not None:
            return repo.cerrar_ejecucion(
                ejecucion.id, resultado, detalle_error=detalle_error, **conteos
            )
        return ejecucion


def test_el_listado_de_origenes_enlaza_al_historial(cliente):
    client, _, _ = cliente
    origen_id = _dar_de_alta(cliente)
    r = client.get("/origenes")
    assert r.status_code == 200
    assert f"/origenes/{origen_id}/ejecuciones" in r.text


def test_historial_vacio_se_muestra_como_tal_en_ambos_idiomas(cliente):
    client, _, _ = cliente
    origen_id = _dar_de_alta(cliente)
    r_es = client.get(f"/origenes/{origen_id}/ejecuciones")
    r_en = client.get(f"/origenes/{origen_id}/ejecuciones?idioma=en")
    assert r_es.status_code == r_en.status_code == 200
    assert "Este origen todavía no tiene ejecuciones." in r_es.text
    assert "This source has no executions yet." in r_en.text


def test_historial_en_orden_reciente_primero_e_incluye_en_curso(cliente, ruta_bd, reloj):
    client, _, _ = cliente
    origen_id = _dar_de_alta(cliente)
    con_cambios = _sembrar_ejecucion(ruta_bd, reloj, origen_id, resultado="ok_con_cambios")
    sin_cambios = _sembrar_ejecucion(ruta_bd, reloj, origen_id, resultado="ok_sin_cambios")
    en_curso = _sembrar_ejecucion(ruta_bd, reloj, origen_id, tipo="programada")

    r = client.get(f"/origenes/{origen_id}/ejecuciones")
    assert r.status_code == 200
    orden = [e.id for e in (en_curso, sin_cambios, con_cambios)]
    posiciones = [r.text.index(id_ejecucion) for id_ejecucion in orden]
    assert posiciones == sorted(posiciones), "el más reciente debe salir primero"
    assert "En curso" in r.text
    assert "Programada" in r.text
    r_en = client.get(f"/origenes/{origen_id}/ejecuciones?idioma=en")
    assert "In progress" in r_en.text
    assert "Scheduled" in r_en.text
    assert "OK (no changes)" in r_en.text


def test_filtro_por_resultado_muestra_solo_las_que_casan(cliente, ruta_bd, reloj):
    client, _, _ = cliente
    origen_id = _dar_de_alta(cliente)
    con_cambios = _sembrar_ejecucion(ruta_bd, reloj, origen_id, resultado="ok_con_cambios")
    en_curso = _sembrar_ejecucion(ruta_bd, reloj, origen_id)

    r = client.get(f"/origenes/{origen_id}/ejecuciones?filtro=ok_con_cambios")
    assert r.status_code == 200
    assert con_cambios.id in r.text
    assert en_curso.id not in r.text
    r_curso = client.get(f"/origenes/{origen_id}/ejecuciones?filtro=en_curso")
    assert en_curso.id in r_curso.text
    assert con_cambios.id not in r_curso.text
    r_todas = client.get(f"/origenes/{origen_id}/ejecuciones?filtro=")
    assert con_cambios.id in r_todas.text and en_curso.id in r_todas.text


def test_filtro_desconocido_responde_400_legible_en_el_idioma(cliente):
    client, _, _ = cliente
    origen_id = _dar_de_alta(cliente)
    r_es = client.get(f"/origenes/{origen_id}/ejecuciones", params={"filtro": "resultado IS NULL"})
    r_en = client.get(
        f"/origenes/{origen_id}/ejecuciones", params={"filtro": "todo", "idioma": "en"}
    )
    assert r_es.status_code == r_en.status_code == 400
    assert "Filtro desconocido: «resultado IS NULL»." in r_es.text
    assert "Unknown filter: “todo”." in r_en.text


def test_origen_inexistente_responde_404_legible(cliente):
    client, _, _ = cliente
    r = client.get("/origenes/no-existe/ejecuciones")
    assert r.status_code == 404
    assert "pertenece a otro origen" in r.text


def test_ejecucion_inexistente_y_de_otro_origen_responden_404_sin_revelar_datos(
    cliente, ruta_bd, reloj
):
    client, _, _ = cliente
    origen_a = _dar_de_alta(cliente, "Uno")
    origen_b = _dar_de_alta(cliente, "Dos")
    ajena = _sembrar_ejecucion(
        ruta_bd, reloj, origen_a, resultado="error", detalle_error="RuntimeError: boom"
    )

    r_inexistente = client.get(f"/origenes/{origen_a}/ejecuciones/no-existe")
    assert r_inexistente.status_code == 404
    r_ajena = client.get(f"/origenes/{origen_b}/ejecuciones/{ajena.id}")
    assert r_ajena.status_code == 404
    # la ejecución existe, pero bajo el origen equivocado: ni su error ni su id se revelan
    assert "RuntimeError" not in r_ajena.text
    assert ajena.id not in r_ajena.text


def test_el_detalle_muestra_los_conteos_persistidos_y_el_error_en_el_idioma(
    cliente, ruta_bd, reloj
):
    client, _, _ = cliente
    origen_id = _dar_de_alta(cliente)
    con_cambios = _sembrar_ejecucion(
        ruta_bd,
        reloj,
        origen_id,
        resultado="ok_con_cambios",
        filas_nuevas=2,
        filas_cambiadas=1,
        filas_eliminadas=3,
    )
    en_error = _sembrar_ejecucion(
        ruta_bd, reloj, origen_id, resultado="error", detalle_error="RuntimeError: boom"
    )

    r = client.get(f"/origenes/{origen_id}/ejecuciones/{con_cambios.id}")
    assert r.status_code == 200
    assert "OK (con cambios)" in r.text
    assert "<dd>2</dd>" in r.text  # filas nuevas
    assert "<dd>1</dd>" in r.text  # filas cambiadas
    assert "<dd>3</dd>" in r.text  # filas eliminadas
    assert "<dd>—</dd>" in r.text  # sin detalle de error

    r_en = client.get(f"/origenes/{origen_id}/ejecuciones/{en_error.id}?idioma=en")
    assert r_en.status_code == 200
    assert ">Error<" in r_en.text
    assert "RuntimeError: boom" in r_en.text
    assert r_en.text.count("<dd>—</dd>") == 3  # los conteos que un error no registra


def test_el_detalle_de_una_ejecucion_en_curso_no_inventa_fin_ni_conteos(cliente, ruta_bd, reloj):
    client, _, _ = cliente
    origen_id = _dar_de_alta(cliente)
    en_curso = _sembrar_ejecucion(ruta_bd, reloj, origen_id, tipo="programada")

    r = client.get(f"/origenes/{origen_id}/ejecuciones/{en_curso.id}")
    assert r.status_code == 200
    assert "En curso" in r.text
    assert "Programada" in r.text
    # fin, duración, tres conteos y detalle de error: nada inventado para una abierta
    assert r.text.count("<dd>—</dd>") == 6


# ------------------------------------------------------- salud de orígenes (B53/B57)


@pytest.fixture
def ruta_salud(tmp_path, reloj) -> Path:
    """BD propia de la sección: migraciones y `umbral_retraso_segundos` sembrado.

    La siembra es la misma que hace la composición al arrancar (NFR6: nada en duro);
    sin ella, `salud()` falla nombrando la clave en vez de inventarse un umbral.
    """
    ruta = tmp_path / "salud.sqlite"
    with Repositorio(ruta, reloj=reloj.ahora) as repo:
        repo.poner_configuracion(CLAVE_UMBRAL_RETRASO, UMBRAL)
    return ruta


def _puerto_salud(ruta_bd, reloj) -> RepositorioOrigenes:
    return RepositorioOrigenes(lambda: Repositorio(ruta_bd, reloj=reloj.ahora))


def _alta_salud(ruta_bd, reloj, nombre):
    """Alta por el puerto, sin el formulario: B53 no presenta nada (eso es B57)."""
    return _puerto_salud(ruta_bd, reloj).dar_de_alta(
        SolicitudAltaOrigen(nombre=nombre, tipo="json_api", url="https://example.org/api")
    )


def _programar_salud(ruta_bd, reloj, origen_id, frecuencia, *, activa=True):
    with Repositorio(ruta_bd, reloj=reloj.ahora) as repo:
        repo.cambiar_programacion(origen_id, programacion_activa=activa, frecuencia=frecuencia)


def _salud_de_nombre(ruta_bd, reloj, nombre):
    origen_id = _id_de(ruta_bd, reloj, nombre)
    (salud,) = [s for s in _puerto_salud(ruta_bd, reloj).salud() if s.origen_id == origen_id]
    return salud


def _id_de(ruta_bd, reloj, nombre):
    (resumen,) = [o for o in _puerto_salud(ruta_bd, reloj).listar() if o.nombre == nombre]
    return resumen.id


def _fila_del_listado(html, nombre):
    """La fila del listado del origen llamado `nombre`, para aserciones acotadas a ella
    (hallazgo 7, ronda 1 de B57: lo que vale para un origen no se deduce de todo el HTML)."""
    (fila,) = [trozo for trozo in html.split("<tr>") if f"<td>{nombre}</td>" in trozo]
    return fila.split("</tr>")[0]


def test_salud_de_un_origen_recien_alta_es_nunca_ejecutado_con_la_evidencia_del_alta(
    ruta_salud, reloj
):
    origen = _alta_salud(ruta_salud, reloj, "Recien")
    salud = _salud_de_nombre(ruta_salud, reloj, "Recien")
    assert salud.origen_id == origen.id
    assert salud.estado == "nunca_ejecutado"  # la ausencia de ejecuciones nunca es éxito
    assert salud.referencia == reloj.momento  # el alta es la base mientras no haya ejecuciones
    assert salud.iniciada is salud.terminada is salud.resultado is None
    assert salud.error_estructural is False


def test_salud_se_apoya_en_la_ultima_completada_y_ignora_una_abierta(ruta_salud, reloj):
    _alta_salud(ruta_salud, reloj, "EnMarcha")
    completada = _sembrar_ejecucion(
        ruta_salud, reloj, _id_de(ruta_salud, reloj, "EnMarcha"), resultado="ok_con_cambios"
    )
    _sembrar_ejecucion(  # sigue abierta: no sustituye ni completa la última evidencia
        ruta_salud, reloj, _id_de(ruta_salud, reloj, "EnMarcha"), tipo="programada"
    )
    salud = _salud_de_nombre(ruta_salud, reloj, "EnMarcha")
    assert salud.estado == "ok_con_cambios"
    assert (salud.iniciada, salud.terminada, salud.resultado) == (
        completada.iniciada,
        completada.terminada,
        "ok_con_cambios",
    )


def test_salud_marca_retrasada_al_avanzar_el_reloj_y_se_reproduce_tras_reabrir(ruta_salud, reloj):
    """Criterio 2 de B53: el retraso se deriva con reloj inyectable y sin migración, y
    el estado se reproduce tras cerrar y reabrir la aplicación — sin memoria ni logs."""
    _alta_salud(ruta_salud, reloj, "Programado")
    _programar_salud(ruta_salud, reloj, _id_de(ruta_salud, reloj, "Programado"), "600")
    _sembrar_ejecucion(
        ruta_salud, reloj, _id_de(ruta_salud, reloj, "Programado"), resultado="ok_sin_cambios"
    )
    antes = _salud_de_nombre(ruta_salud, reloj, "Programado")
    assert antes.estado == "ok"  # dentro de la cadencia (600 + 300) aún no es retraso

    reloj.avanzar(timedelta(seconds=901))  # cadencia 600 + umbral 300, y un segundo más

    salud = _salud_de_nombre(ruta_salud, reloj, "Programado")
    assert salud.estado == "retrasado"
    assert salud.retraso_segundos == 906
    assert salud.resultado == "ok_sin_cambios"  # el último resultado queda en el DTO

    with Repositorio(ruta_salud, reloj=reloj.ahora):
        pass  # cerrar y reabrir la aplicación: solo persiste la SQLite
    (tras_reabrir,) = _puerto_salud(ruta_salud, reloj).salud()
    assert tras_reabrir == salud


def test_salud_retrasada_desde_el_alta_cuando_nunca_se_ejecuto(ruta_salud, reloj):
    """D1: sin ejecuciones, la base del retraso es `creado_en` (criterio 2 de B53)."""
    _alta_salud(ruta_salud, reloj, "Nunca")
    _programar_salud(ruta_salud, reloj, _id_de(ruta_salud, reloj, "Nunca"), "600")
    creado_en = reloj.momento
    reloj.avanzar(timedelta(seconds=901))
    salud = _salud_de_nombre(ruta_salud, reloj, "Nunca")
    assert salud.estado == "retrasado"
    assert salud.resultado is salud.iniciada is None
    assert salud.referencia == creado_en  # cae en el alta, nunca en un éxito inventado
    assert salud.retraso_segundos == 901


def test_salud_distingue_el_error_estructural_por_prefijo_exacto(ruta_salud, reloj):
    """Criterio 3 de B53: `ErrorEstructura:` al inicio; la entrada vacía y las
    subcadenas interiores no reciben la categoría."""
    casos = (
        ("Estructural", "ErrorEstructura: el selector no resolvió ninguna <table>"),
        ("Vacia", "entrada vacía: la fuente no devolvió filas"),
        ("Subcadena", "fallo previo; luego llegó ErrorEstructura: como subcadena"),
    )
    for nombre, detalle in casos:
        origen = _alta_salud(ruta_salud, reloj, nombre)
        _sembrar_ejecucion(ruta_salud, reloj, origen.id, resultado="error", detalle_error=detalle)
    por_nombre = {nombre: _salud_de_nombre(ruta_salud, reloj, nombre) for nombre, _ in casos}
    assert [s.estado for s in por_nombre.values()] == ["error", "error", "error"]
    assert [s.error_estructural for s in por_nombre.values()] == [True, False, False]


def test_salud_de_un_origen_pausado_gana_al_retraso_y_no_deriva_retraso(ruta_salud, reloj):
    _alta_salud(ruta_salud, reloj, "Pausado")
    origen_id = _id_de(ruta_salud, reloj, "Pausado")
    _programar_salud(ruta_salud, reloj, origen_id, "600")
    _sembrar_ejecucion(ruta_salud, reloj, origen_id, resultado="ok_sin_cambios")
    _programar_salud(ruta_salud, reloj, origen_id, "600", activa=False)
    reloj.avanzar(timedelta(seconds=100000))
    salud = _salud_de_nombre(ruta_salud, reloj, "Pausado")
    assert salud.estado == "pausado"
    assert salud.retraso_segundos is None


def test_salud_sin_la_clave_umbral_falla_nominandola(tmp_path, reloj):
    """NFR6: sin valor en duro; la BD sin sembrar es un error que nombra la clave."""
    ruta = tmp_path / "sin-umbral.sqlite"
    with Repositorio(ruta, reloj=reloj.ahora):
        pass  # migraciones y destino por defecto, sin la clave de salud
    _alta_salud(ruta, reloj, "SinUmbral")
    with pytest.raises(ErrorConfiguracion, match=CLAVE_UMBRAL_RETRASO):
        _puerto_salud(ruta, reloj).salud()


# ---------------------------------------------- presentación de la salud (B57, criterio 1)


@pytest.fixture
def cliente_salud(ruta_salud, reloj, despachador):
    """El TestClient sobre la BD de la sección de salud, con su umbral ya sembrado."""
    app = crear_app(
        origenes=RepositorioOrigenes(lambda: Repositorio(ruta_salud, reloj=reloj.ahora)),
        ejecuciones=RepositorioEjecuciones(lambda: Repositorio(ruta_salud, reloj=reloj.ahora)),
        carpetas=RepositorioCarpetas(lambda: Repositorio(ruta_salud, reloj=reloj.ahora)),
        despachador=despachador,
        avisos=RepositorioAvisos(lambda: Repositorio(ruta_salud, reloj=reloj.ahora)),
    )
    with TestClient(app) as client:
        yield client, RepositorioOrigenes(lambda: Repositorio(ruta_salud, reloj=reloj.ahora))


def test_el_puerto_de_origenes_satisface_el_protocolo_de_catalogo(cliente_salud):
    """Criterio 4 de B57: `salud()` es parte del `PuertoOrigenes` declarado en catálogo."""
    _, origenes = cliente_salud
    assert isinstance(origenes, PuertoOrigenes)


def test_el_listado_presenta_la_salud_con_sus_seis_estados(cliente_salud, ruta_salud, reloj):
    """Criterio 1 de B57: la vista consume el DTO de B53 y muestra `nunca_ejecutado`,
    `ok`, `ok_con_cambios`, `error`, `pausado` y `retrasado`, con inicio y resultado de
    la última completada, frecuencia y cadencia; una abierta no sustituye la evidencia."""
    client, _ = cliente_salud
    sin_cambios = _alta_salud(ruta_salud, reloj, "SinCambios")
    _sembrar_ejecucion(ruta_salud, reloj, sin_cambios.id, resultado="ok_sin_cambios")
    con_cambios = _alta_salud(ruta_salud, reloj, "ConCambios")
    _sembrar_ejecucion(ruta_salud, reloj, con_cambios.id, resultado="ok_con_cambios")
    _sembrar_ejecucion(ruta_salud, reloj, con_cambios.id)  # abierta: no sustituye la evidencia
    en_error = _alta_salud(ruta_salud, reloj, "EnError")
    _sembrar_ejecucion(ruta_salud, reloj, en_error.id, resultado="error")
    _alta_salud(ruta_salud, reloj, "Nunca")
    vencido = _alta_salud(ruta_salud, reloj, "Vencido")
    _programar_salud(ruta_salud, reloj, vencido.id, "600")
    en_pausa = _alta_salud(ruta_salud, reloj, "EnPausa")
    _programar_salud(ruta_salud, reloj, en_pausa.id, "600")
    _programar_salud(ruta_salud, reloj, en_pausa.id, "600", activa=False)

    reloj.avanzar(timedelta(seconds=901))  # cadencia 600 + umbral 300, y un segundo más

    r_es = client.get("/origenes")
    assert r_es.status_code == 200
    assert "Nunca ejecutado" in r_es.text
    assert "<td>OK</td>" in r_es.text
    assert "OK (sin cambios)" in r_es.text
    assert "OK (con cambios)" in r_es.text
    assert ">Error<" in r_es.text
    assert "Pausado" in r_es.text
    assert "Retrasado" in r_es.text
    # frecuencia y cadencia esperada en segundos, del propio DTO de salud (Vencido y EnPausa)
    assert r_es.text.count("<td>600 s</td>") == 4
    r_en = client.get("/origenes?idioma=en")
    assert r_en.status_code == 200
    assert "Never run" in r_en.text
    assert "Overdue" in r_en.text
    assert "Paused" in r_en.text
    assert "OK (no changes)" in r_en.text
    # en ningún idioma la ausencia de ejecuciones se presenta como éxito: la FILA de
    # «Nunca» no muestra inicio, resultado, error, frecuencia ni cadencia, ni éxito
    # alguno (hallazgo 7, ronda 1 de B57: atado a su fila y no a todo el HTML)
    fila_nunca_es = _fila_del_listado(r_es.text, "Nunca")
    assert "Nunca ejecutado" in fila_nunca_es
    assert fila_nunca_es.count("<td>—</td>") == 5
    assert "OK" not in fila_nunca_es
    fila_nunca_en = _fila_del_listado(r_en.text, "Nunca")
    assert "Never run" in fila_nunca_en
    assert fila_nunca_en.count("<td>—</td>") == 5
    assert "OK" not in fila_nunca_en
    assert "Never" not in r_es.text and "Overdue" not in r_es.text


def test_el_listado_sanea_el_ultimo_error_y_consulta_el_historial_real(
    cliente_salud, ruta_salud, reloj
):
    """Criterio 1 de B57: el mensaje realista de `json_api` —la URL de la petición con
    sus parámetros, tal como la persiste el ejecutor— pierde credenciales, query y
    fragmento AL PRESENTAR; ni `token` ni `secreto` aparecen en el HTML de ningún
    idioma, la causa sigue legible y el enlace al historial real de B24 permanece."""
    client, origenes = cliente_salud
    origen = _alta_salud(ruta_salud, reloj, "ConToken")
    detalle = (
        "ErrorHttp: la API respondió 500 para "
        "https://uscriptor:palabra_secreta@datos.ejemplo.es/api/indicadores"
        "?token=secreto&pagina=2"
    )
    _sembrar_ejecucion(ruta_salud, reloj, origen.id, resultado="error", detalle_error=detalle)

    for idioma in ("es", "en"):
        r = client.get(f"/origenes?idioma={idioma}")
        assert r.status_code == 200
        assert "token" not in r.text  # ni el nombre del parámetro
        assert "secreto" not in r.text  # ni su valor
        assert "uscriptor" not in r.text and "palabra_secreta" not in r.text  # sin credenciales
        assert "https://datos.ejemplo.es/api/indicadores" in r.text  # la causa sigue legible
        assert "la API respondió 500" in r.text
        assert f"/origenes/{origen.id}/ejecuciones" in r.text  # enlace al historial real
    # el saneado es solo de presentación: la evidencia persistida queda intacta
    (salud,) = [s for s in origenes.salud() if s.origen_id == origen.id]
    assert salud.detalle_error == detalle
    assert salud.error_estructural is False  # no lleva el prefijo del contrato


def test_el_error_estructural_se_presenta_por_el_prefijo_exacto(cliente_salud, ruta_salud, reloj):
    """Criterio 2 de B57 en la vista: la categoría estructural sale solo del prefijo
    `ErrorEstructura:` al inicio del detalle persistido; la entrada vacía genérica no la
    recibe, y en la presentación ambas se ven como `error` con su detalle saneado."""
    client, origenes = cliente_salud
    estructural = _alta_salud(ruta_salud, reloj, "Estructural")
    _sembrar_ejecucion(
        ruta_salud,
        reloj,
        estructural.id,
        resultado="error",
        detalle_error="ErrorEstructura: el selector no resolvió ninguna <table>",
    )
    vacia = _alta_salud(ruta_salud, reloj, "Vacia")
    _sembrar_ejecucion(
        ruta_salud,
        reloj,
        vacia.id,
        resultado="error",
        detalle_error="entrada vacía: la fuente no devolvió filas; por política no se publica nada",
    )
    r = client.get("/origenes")
    assert r.text.count(">Error<") >= 2  # ambas filas se presentan como error
    assert "el selector no resolvió ninguna" in r.text
    assert "entrada vacía" in r.text
    estados = {s.origen_id: s for s in origenes.salud()}
    assert estados[estructural.id].error_estructural is True
    assert estados[vacia.id].error_estructural is False


def test_el_detalle_error_con_html_llega_escapado_al_listado(cliente_salud, ruta_salud, reloj):
    """Hallazgo 7 (ronda 1 de B57): un `detalle_error` con `<table>` se presenta
    escapado (`&lt;table&gt;`): el mensaje persistido no abre ningún elemento HTML."""
    client, _ = cliente_salud
    origen = _alta_salud(ruta_salud, reloj, "ConTabla")
    _sembrar_ejecucion(
        ruta_salud,
        reloj,
        origen.id,
        resultado="error",
        detalle_error="ErrorEstructura: el selector no resolvió ninguna <table>",
    )

    r = client.get("/origenes")
    assert r.status_code == 200
    assert "ninguna &lt;table&gt;" in r.text
    assert "ninguna <table>" not in r.text


def test_un_origen_sin_fila_de_salud_se_presenta_sin_evidencia_y_sin_500(
    ruta_salud, reloj, despachador
):
    """Hallazgo 6 (ronda 1 de B57): un alta confirmada entre `listar()` y `salud()`
    deja al origen sin fila de salud; el listado responde 200 presentándolo con el
    estado del resumen y sin evidencia, en vez de lanzar `KeyError`."""

    class SaludTardia:
        """El puerto que ve la web: `salud()` aún no trae al recién dado de alta."""

        def __init__(self, puerto, id_ausente):
            self._puerto = puerto
            self._id_ausente = id_ausente

        def listar(self):
            return self._puerto.listar()

        def dar_de_alta(self, solicitud):
            return self._puerto.dar_de_alta(solicitud)

        def salud(self):
            return [s for s in self._puerto.salud() if s.origen_id != self._id_ausente]

    origen = _alta_salud(ruta_salud, reloj, "Tardio")
    app = crear_app(
        origenes=SaludTardia(_puerto_salud(ruta_salud, reloj), origen.id),
        ejecuciones=RepositorioEjecuciones(lambda: Repositorio(ruta_salud, reloj=reloj.ahora)),
        carpetas=RepositorioCarpetas(lambda: Repositorio(ruta_salud, reloj=reloj.ahora)),
        despachador=despachador,
        avisos=RepositorioAvisos(lambda: Repositorio(ruta_salud, reloj=reloj.ahora)),
    )
    with TestClient(app) as client:
        r = client.get("/origenes")

    assert r.status_code == 200
    fila = _fila_del_listado(r.text, "Tardio")
    assert "Nunca ejecutado" in fila  # el estado del resumen: sin evidencia inventada
    assert fila.count("<td>—</td>") == 5  # inicio, resultado, error, frecuencia y cadencia
    assert "OK" not in fila  # y la ausencia de evidencia nunca se presenta como éxito


def test_el_detalle_de_ejecucion_tambien_presenta_el_error_saneado(
    cliente_salud, ruta_salud, reloj
):
    """Hallazgo 3 (ronda 1 de B57, decisión del PO): la página de detalle de B24 pasa
    el `detalle_error` por el MISMO saneador del catálogo que el listado: ni `token`
    ni `secreto` aparecen en el HTML, la causa sigue legible y la evidencia persistida
    queda intacta (a un clic ya no está el secreto que la vista oculta)."""
    client, origenes = cliente_salud
    ejecuciones = RepositorioEjecuciones(lambda: Repositorio(ruta_salud, reloj=reloj.ahora))
    origen = _alta_salud(ruta_salud, reloj, "ConTokenEnDetalle")
    detalle = (
        "ErrorHttp: la API respondió 500 para "
        "https://uscriptor:palabra_secreta@datos.ejemplo.es/api/indicadores"
        "?token=secreto&pagina=2"
    )
    ejecucion = _sembrar_ejecucion(
        ruta_salud, reloj, origen.id, resultado="error", detalle_error=detalle
    )

    r = client.get(f"/origenes/{origen.id}/ejecuciones/{ejecucion.id}")
    assert r.status_code == 200
    assert "token" not in r.text  # ni el nombre del parámetro
    assert "secreto" not in r.text  # ni su valor
    assert "uscriptor" not in r.text and "palabra_secreta" not in r.text  # sin credenciales
    assert "https://datos.ejemplo.es/api/indicadores" in r.text  # la causa sigue legible
    assert "la API respondió 500" in r.text
    # el saneado es solo de presentación: lo persistido no se toca
    assert ejecuciones.detalle(origen.id, ejecucion.id).detalle_error == detalle
    (salud,) = [s for s in origenes.salud() if s.origen_id == origen.id]
    assert salud.detalle_error == detalle


# --------------------------------------------------------------- avisos (B61)


def _filas_del_aviso(html, origen_nombre):
    """Las filas de avisos del origen llamado `origen_nombre` (puede tener abiertos E
    historial), para aserciones acotadas a ellas (mismo criterio que `_fila_del_listado`
    de B57)."""
    return [
        trozo.split("</tr>")[0]
        for trozo in html.split("<tr>")
        if f"<td>{origen_nombre}</td>" in trozo
    ]


def test_la_seccion_de_avisos_vacia_no_es_un_error_en_ambos_idiomas(cliente):
    client, _, _ = cliente
    r_es = client.get("/avisos")
    r_en = client.get("/avisos?idioma=en")
    assert r_es.status_code == r_en.status_code == 200
    assert "No hay avisos abiertos." in r_es.text
    assert "Todavía no hay avisos registrados." in r_es.text
    assert "There are no open alerts." in r_en.text
    assert "No alerts have been recorded yet." in r_en.text
    assert "Avisos abiertos" not in r_en.text and "Open alerts" not in r_es.text


def test_el_layout_enlaza_la_seccion_de_avisos(cliente):
    client, _, _ = cliente
    for ruta in ("/origenes", "/avisos"):
        r = client.get(ruta)
        assert r.status_code == 200
        assert 'href="/avisos?idioma=es"' in r.text


def test_avisos_abiertos_e_historial_se_presentan_por_separado(cliente, ruta_bd, reloj, avisos):
    """Criterio 1 de B61: abiertos e historial por separado, con la categoría traducida
    y el origen identificado por su nombre; el estado de entrega no se presenta: no es
    señal de lectura del usuario (`NotificadorSilencioso` deja `entregado` sin salida)."""
    client, _, _ = cliente
    origen_id = _dar_de_alta(cliente, "ConAvisos")
    avisos.registrar_fallo(origen_id, "fallo", detalle="RuntimeError: boom")
    reloj.avanzar(timedelta(minutes=10))
    avisos.registrar_recuperacion(origen_id, "fallo")
    reloj.avanzar(timedelta(minutes=10))
    avisos.registrar_fallo(origen_id, "retraso")

    r_es = client.get("/avisos")
    assert r_es.status_code == 200
    # un episodio abierto (`retraso`) y uno cerrado (`fallo`): cada fila en su tabla,
    # el abierto antes del encabezado del historial y el cerrado después
    assert r_es.text.index("Retraso") < r_es.text.index("Historial de avisos")
    assert r_es.text.index("Fallo") > r_es.text.index("Historial de avisos")
    assert r_es.text.count("<td>Fallo</td>") == 1
    assert r_es.text.count("<td>Retraso</td>") == 1
    r_en = client.get("/avisos?idioma=en")
    assert "Failure" in r_en.text and "Delay" in r_en.text
    # el estado de entrega jamás se presenta como «visto» o pendiente del usuario
    for r in (r_es, r_en):
        assert "entregado" not in r.text.lower()
        assert "pendiente" not in r.text.lower()
        assert "delivered" not in r.text.lower()
        assert "pending" not in r.text.lower()
        assert "visto" not in r.text.lower()


def test_el_aviso_con_ejecucion_enlaza_al_detalle_y_el_404_cruzado_no_revela(
    cliente, ruta_bd, reloj, avisos
):
    """Criterio 2 de B61: el enlace al detalle existe solo con `ejecucion_id` y funciona;
    la misma evidencia bajo el origen equivocado es el mismo 404 de B24, sin revelarla."""
    client, _, _ = cliente
    origen_a = _dar_de_alta(cliente, "Uno")
    origen_b = _dar_de_alta(cliente, "Dos")
    ajena = _sembrar_ejecucion(
        ruta_bd, reloj, origen_a, resultado="error", detalle_error="RuntimeError: boom"
    )
    avisos.registrar_fallo(origen_a, "fallo", detalle="RuntimeError: boom", ejecucion_id=ajena.id)
    avisos.registrar_fallo(origen_b, "retraso")

    r = client.get("/avisos")
    assert r.status_code == 200
    enlace = f"/origenes/{origen_a}/ejecuciones/{ajena.id}"
    assert f'{enlace}?idioma=es"' in r.text  # el aviso de fallo enlaza su evidencia
    assert client.get(enlace).status_code == 200  # y el detalle responde

    # la ejecución ajena bajo el origen B: mismo 404, sin revelar el error de A
    r_cruzado = client.get(f"/origenes/{origen_b}/ejecuciones/{ajena.id}")
    assert r_cruzado.status_code == 404
    assert "RuntimeError" not in r_cruzado.text
    assert ajena.id not in r_cruzado.text

    # el retraso, sin ejecución que enlazar, no inventa enlace: «—» en su fila
    (fila_retraso,) = _filas_del_aviso(r.text, "Dos")
    assert "/ejecuciones/" not in fila_retraso
    assert "<td>—</td>" in fila_retraso


def test_los_avisos_conservan_tras_cerrar_y_reabrir_la_sqlite(cliente, ruta_bd, reloj, avisos):
    """Criterio 1 de B61: la sección se construye siempre desde el catálogo persistido;
    cerrar y reabrir la SQLite conserva abiertos e historial."""
    client, _, _ = cliente
    origen_id = _dar_de_alta(cliente, "Persistente")
    avisos.registrar_fallo(origen_id, "rotura_estructural", detalle="ErrorEstructura: boom")
    reloj.avanzar(timedelta(minutes=10))
    avisos.registrar_recuperacion(origen_id, "rotura_estructural")
    reloj.avanzar(timedelta(minutes=10))
    avisos.registrar_fallo(origen_id, "fallo", detalle="RuntimeError: boom")
    antes = client.get("/avisos").text

    with Repositorio(ruta_bd, reloj=reloj.ahora):
        pass  # cerrar y reabrir el plano de control: solo persiste la SQLite
    despues = crear_app(
        origenes=RepositorioOrigenes(lambda: Repositorio(ruta_bd, reloj=reloj.ahora)),
        ejecuciones=RepositorioEjecuciones(lambda: Repositorio(ruta_bd, reloj=reloj.ahora)),
        carpetas=RepositorioCarpetas(lambda: Repositorio(ruta_bd, reloj=reloj.ahora)),
        despachador=DespachadorFalso(),
        avisos=RepositorioAvisos(lambda: Repositorio(ruta_bd, reloj=reloj.ahora)),
    )
    with TestClient(despues) as cliente_reabierto:
        r = cliente_reabierto.get("/avisos")
    assert r.status_code == 200
    assert "Rotura estructural" in r.text and "Fallo" in r.text
    # el episodio cerrado sigue en el historial y el abierto sigue abierto
    filas = _filas_del_aviso(r.text, "Persistente")
    (fila_cerrada,) = [fila for fila in filas if "Rotura estructural" in fila]
    assert "Rotura estructural" in fila_cerrada
    assert r.text.count("<td>Fallo</td>") == antes.count("<td>Fallo</td>")


def test_el_detalle_del_aviso_se_sanea_al_construir_la_vista(ruta_bd, reloj, despachador):
    """Criterio 3 de B61: el `detalle` vuelve a pasar por `detalle_error_seguro` AL
    CONSTRUIR LA VISTA, aunque el puerto ya lo entregue saneado — aquí el doble lo
    entrega sucio a propósito: ni credenciales ni query aparecen en el HTML."""
    from ingesta.catalogo import AvisoConsulta

    momento = reloj.momento

    class PuertoAvisosSucio:
        """Entrega un aviso cuyo `detalle` NO pasó por el saneado del puerto."""

        def avisos(self, origen_id=None):
            return [
                AvisoConsulta(
                    id="aviso-1",
                    origen_id="o-1",
                    categoria="fallo",
                    detalle=(
                        "ErrorHttp: la API respondió 500 para "
                        "https://uscriptor:palabra_secreta@datos.ejemplo.es/api"
                        "?token=secreto&pagina=2"
                    ),
                    ejecucion_id=None,
                    primera_ocurrencia=momento,
                    ultima_ocurrencia=momento,
                    ocurrencias=1,
                    cerrado_en=None,
                    estado_entrega="entregado",
                    intentos_entrega=1,
                    ultimo_intento_entrega=momento,
                )
            ]

    app = crear_app(
        origenes=RepositorioOrigenes(lambda: Repositorio(ruta_bd, reloj=reloj.ahora)),
        ejecuciones=RepositorioEjecuciones(lambda: Repositorio(ruta_bd, reloj=reloj.ahora)),
        carpetas=RepositorioCarpetas(lambda: Repositorio(ruta_bd, reloj=reloj.ahora)),
        despachador=despachador,
        avisos=PuertoAvisosSucio(),
    )
    with TestClient(app) as client:
        for idioma in ("es", "en"):
            r = client.get(f"/avisos?idioma={idioma}")
            assert r.status_code == 200
            assert "token" not in r.text
            assert "secreto" not in r.text
            assert "uscriptor" not in r.text and "palabra_secreta" not in r.text
            assert "https://datos.ejemplo.es/api" in r.text  # la causa sigue legible
