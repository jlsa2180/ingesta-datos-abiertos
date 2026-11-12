# Web de carpetas (B16): TestClient sobre `RepositorioCarpetas` y `RepositorioOrigenes`
# reales (SQLite) con despachador falso. Cubre el árbol navegable, las cinco operaciones
# (crear, renombrar, mover, eliminar, mover origen), la confirmación de eliminación, la
# reubicación visible al recargar, los 400/404 legibles y el español/inglés.

import pytest
from fastapi.testclient import TestClient

from ingesta.almacenamiento import (
    Repositorio,
    RepositorioAvisos,
    RepositorioCarpetas,
    RepositorioEjecuciones,
    RepositorioOrigenes,
)
from ingesta.config import CLAVE_UMBRAL_RETRASO
from ingesta.web import crear_app


class DespachadorFalso:
    def despachar(self, origen_id: str, *, tipo: str = "manual") -> bool:
        return True

    def cerrar(self) -> None:
        pass


@pytest.fixture
def cliente(tmp_path, reloj):
    ruta_bd = tmp_path / "control.sqlite"
    fabrica = lambda: Repositorio(ruta_bd, reloj=reloj.ahora)  # noqa: E731
    with Repositorio(ruta_bd, reloj=reloj.ahora) as arranque:
        # la vista de orígenes lee la salud (B57): siembra la clave como hace la composición
        arranque.poner_configuracion(CLAVE_UMBRAL_RETRASO, "300")
    carpetas = RepositorioCarpetas(fabrica)
    app = crear_app(
        origenes=RepositorioOrigenes(fabrica),
        ejecuciones=RepositorioEjecuciones(fabrica),
        carpetas=carpetas,
        despachador=DespachadorFalso(),
        avisos=RepositorioAvisos(fabrica),
    )
    with TestClient(app) as client:
        yield client, carpetas, ruta_bd, reloj


def _origen_de(ruta_bd, reloj, nombre: str, carpeta_id: str | None) -> str:
    with Repositorio(ruta_bd, reloj=reloj.ahora) as repo:
        return repo.crear_origen(nombre, "json_api", url="https://x", carpeta_id=carpeta_id).id


def _origenes_de(ruta_bd, reloj):
    return RepositorioOrigenes(lambda: Repositorio(ruta_bd, reloj=reloj.ahora)).listar()


def test_la_vista_raiz_muestra_el_arbol_y_los_origenes_de_raiz(cliente):
    client, carpetas, ruta_bd, reloj = cliente
    datos = carpetas.crear("Datos")
    carpetas.crear("Públicos", datos.id)
    _origen_de(ruta_bd, reloj, "Suelto", None)
    _origen_de(ruta_bd, reloj, "Dentro", datos.id)
    r = client.get("/origenes")
    assert r.status_code == 200
    assert "Datos" in r.text and "Públicos" in r.text  # árbol navegable completo
    assert "Suelto" in r.text  # la raíz lista sus orígenes directos
    assert "Dentro" not in r.text  # los de la carpeta se ven al entrar en ella


def test_la_vista_de_una_carpeta_muestra_su_camino_y_solo_su_contenido(cliente):
    client, carpetas, ruta_bd, reloj = cliente
    datos = carpetas.crear("Datos")
    publicos = carpetas.crear("Públicos", datos.id)
    otros = carpetas.crear("Otros")
    _origen_de(ruta_bd, reloj, "Dentro", publicos.id)
    _origen_de(ruta_bd, reloj, "Fuera", otros.id)
    r = client.get("/origenes", params={"carpeta": publicos.id})
    assert r.status_code == 200
    assert "Públicos" in r.text
    assert "Dentro" in r.text
    assert "Fuera" not in r.text and "Suelto" not in r.text


def test_crear_subcarpeta_redirige_y_persiste_visible_al_recargar(cliente):
    client, carpetas, _, _ = cliente
    datos = carpetas.crear("Datos")
    r = client.post(
        "/carpetas",
        data={"nombre": "Públicos", "carpeta_padre_id": datos.id, "idioma": "es"},
        follow_redirects=False,
    )
    assert r.status_code == 303
    hijas = [n.carpeta.nombre for n in carpetas.arbol()[0].subcarpetas]
    assert hijas == ["Públicos"]  # persistido, no un estado en memoria de la petición
    r_vista = client.get("/origenes", params={"carpeta": datos.id})
    assert "Públicos" in r_vista.text


def test_renombrar_y_mover_carpeta_redirigen_y_persisten(cliente):
    client, carpetas, _, _ = cliente
    datos = carpetas.crear("Datos")
    publicos = carpetas.crear("Públicos", datos.id)
    otros = carpetas.crear("Otros")
    r = client.post(
        f"/carpetas/{publicos.id}/renombrar",
        data={"nombre": "Abiertos", "idioma": "es"},
        follow_redirects=False,
    )
    assert r.status_code == 303
    assert carpetas.carpeta(publicos.id).nombre == "Abiertos"
    r_mover = client.post(
        f"/carpetas/{publicos.id}/mover",
        data={"nuevo_padre_id": otros.id, "idioma": "es"},
        follow_redirects=False,
    )
    assert r_mover.status_code == 303
    assert carpetas.carpeta(publicos.id).carpeta_padre_id == otros.id


def test_mover_origen_entre_carpeta_y_raiz_redirige_y_persiste(cliente):
    client, carpetas, ruta_bd, reloj = cliente
    datos = carpetas.crear("Datos")
    origen = _origen_de(ruta_bd, reloj, "Movil", None)
    r = client.post(
        f"/origenes/{origen}/mover",
        data={"carpeta_id": datos.id, "idioma": "es"},
        follow_redirects=False,
    )
    assert r.status_code == 303
    assert _origenes_de(ruta_bd, reloj)[0].carpeta_id == datos.id
    r_raiz = client.post(
        f"/origenes/{origen}/mover",
        data={"carpeta_id": "", "idioma": "es"},
        follow_redirects=False,
    )
    assert r_raiz.status_code == 303
    assert _origenes_de(ruta_bd, reloj)[0].carpeta_id is None


def test_la_confirmacion_de_eliminar_informa_de_los_afectados_directos(cliente):
    client, carpetas, ruta_bd, reloj = cliente
    victima = carpetas.crear("Víctima")
    carpetas.crear("Hija", victima.id)
    _origen_de(ruta_bd, reloj, "Directo", victima.id)
    r = client.get(f"/carpetas/{victima.id}/eliminar")
    assert r.status_code == 200
    assert "Víctima" in r.text
    assert "Orígenes directos afectados: 1" in r.text
    assert "Subcarpetas afectadas: 1" in r.text


def test_eliminar_sin_confirmacion_es_400_y_no_elimina_nada(cliente):
    client, carpetas, ruta_bd, reloj = cliente
    victima = carpetas.crear("Víctima")
    carpetas.crear("Hija", victima.id)
    _origen_de(ruta_bd, reloj, "Directo", victima.id)
    r = client.post(
        f"/carpetas/{victima.id}/eliminar",
        data={"confirmar": "", "idioma": "es"},
        follow_redirects=False,
    )
    assert r.status_code == 400
    assert "confirmación explícita" in r.text
    assert carpetas.carpeta(victima.id).nombre == "Víctima"  # nada cambió
    assert len(carpetas.arbol()[0].subcarpetas) == 1


def test_eliminar_con_confirmacion_reubica_y_nunca_borra_origenes(cliente):
    client, carpetas, ruta_bd, reloj = cliente
    raiz = carpetas.crear("Raíz")
    victima = carpetas.crear("Víctima", raiz.id)
    hija = carpetas.crear("Hija", victima.id)
    origen_directo = _origen_de(ruta_bd, reloj, "Directo", victima.id)
    origen_anidado = _origen_de(ruta_bd, reloj, "Anidado", hija.id)
    r = client.post(
        f"/carpetas/{victima.id}/eliminar",
        data={"confirmar": "si", "idioma": "es"},
        follow_redirects=False,
    )
    assert r.status_code == 303
    assert victima not in [n.carpeta.id for n in carpetas.arbol()]
    # la hija (con su id y su subárbol) y el origen directo cuelgan ahora de la raíz
    assert [n.carpeta.id for n in carpetas.arbol()[0].subcarpetas] == [hija.id]
    listado = {o.nombre: o for o in _origenes_de(ruta_bd, reloj)}
    assert set(listado) == {"Directo", "Anidado"}  # ninguno se eliminó
    assert listado["Directo"].carpeta_id == raiz.id
    assert listado["Anidado"].carpeta_id == hija.id
    ids = {o.id for o in _origenes_de(ruta_bd, reloj)}
    assert {origen_directo, origen_anidado} <= ids  # identificadores intactos


# Un caso por cada operación inválida (criterio 5): el rechazo sale 400 en el idioma de
# la sesión —sin mezclar el otro— y el estado persistido no cambia.
CASOS_INVALIDOS = [
    pytest.param(
        "nombre-vacio",
        "El nombre de la carpeta es obligatorio.",
        "The folder name is required.",
        id="nombre-vacio",
    ),
    pytest.param(
        "colision-normalizada",
        "coincide si se ignoran mayúsculas y espacios",
        "matches when case and spaces are ignored",
        id="colision-normalizada",
    ),
    pytest.param(
        "ciclo",
        "dentro de sí misma",
        "inside itself",
        id="ciclo",
    ),
]


def _preparar_caso_invalido(carpetas, caso: str) -> tuple[str, dict]:
    """El estado del caso y la petición que lo rompe; nada de lo escrito persiste mal."""
    if caso == "nombre-vacio":
        return "/carpetas", {"nombre": "   ", "carpeta_padre_id": ""}
    if caso == "colision-normalizada":
        carpetas.crear("Datos")
        return "/carpetas", {"nombre": "  DATOS ", "carpeta_padre_id": ""}
    raiz = carpetas.crear("A")
    hijo = carpetas.crear("B", raiz.id)
    return f"/carpetas/{raiz.id}/mover", {"nuevo_padre_id": hijo.id}


@pytest.mark.parametrize(("caso", "texto_es", "texto_en"), CASOS_INVALIDOS)
def test_cada_operacion_invalida_responde_400_en_el_idioma_y_no_deja_cambios(
    cliente, caso, texto_es, texto_en
):
    client, carpetas, _, _ = cliente
    url, datos_base = _preparar_caso_invalido(carpetas, caso)
    arbol_antes = carpetas.arbol()

    r_en = client.post(url, data=datos_base | {"idioma": "en"})
    assert r_en.status_code == 400
    assert texto_en in r_en.text
    assert texto_es not in r_en.text

    r_es = client.post(url, data=datos_base | {"idioma": "es"})
    assert r_es.status_code == 400
    assert texto_es in r_es.text
    assert texto_en not in r_es.text

    assert carpetas.arbol() == arbol_antes, "el rechazo no debió cambiar nada"


# Recursos ausentes: la misma página 404 legible en ambos idiomas (criterio 5).
CASOS_INEXISTENTES = [
    pytest.param(
        lambda carpetas: ("/origenes", {"carpeta": "no-existe"}, "get"),
        id="vista-de-carpeta-fantasma",
    ),
    pytest.param(
        lambda carpetas: (
            "/carpetas",
            {"nombre": "Nueva", "carpeta_padre_id": "no-existe"},
            "post",
        ),
        id="crear-con-padre-fantasma",
    ),
    pytest.param(
        lambda carpetas: ("/carpetas/no-existe/renombrar", {"nombre": "Lo que sea"}, "post"),
        id="renombrar-fantasma",
    ),
    pytest.param(
        lambda carpetas: ("/carpetas/no-existe/mover", {"nuevo_padre_id": ""}, "post"),
        id="mover-fantasma",
    ),
    pytest.param(
        lambda carpetas: ("/carpetas/no-existe/eliminar", {"confirmar": "si"}, "post"),
        id="eliminar-fantasma",
    ),
    pytest.param(
        lambda carpetas: ("/carpetas/no-existe/eliminar", {}, "get"),
        id="confirmar-eliminacion-fantasma",
    ),
    pytest.param(
        lambda carpetas: ("/origenes/no-existe/mover", {"carpeta_id": ""}, "post"),
        id="mover-origen-fantasma",
    ),
]


@pytest.mark.parametrize("peticion", CASOS_INEXISTENTES)
def test_cada_recurso_ausente_responde_404_legible(cliente, peticion):
    client, carpetas, _, _ = cliente
    url, datos, metodo = peticion(carpetas)
    if metodo == "get":
        r = client.get(url, params=datos)
    else:
        r = client.post(url, data=datos | {"idioma": "es"})
    assert r.status_code == 404
    assert "no existe" in r.text  # la página de error legible, no un volcado técnico


def test_un_valueerror_no_previsto_sale_como_error_interno_traducido(tmp_path, reloj):
    """Un ValueError que el puerto no estructura (corrupción imprevista) no filtra su
    texto técnico: la web lo presenta como mensaje genérico traducido y 400."""

    class PuertoRoto:
        def arbol(self):
            return ()

        def carpeta(self, carpeta_id):
            raise KeyError(carpeta_id)

        def crear(self, nombre, carpeta_padre_id=None):
            raise ValueError("tabla corrupta: detalle interno de la base")

        def __getattr__(self, nombre):
            raise AssertionError(f"esta prueba no debería llamar a {nombre}")

    ruta_bd = tmp_path / "control.sqlite"
    fabrica = lambda: Repositorio(ruta_bd, reloj=reloj.ahora)  # noqa: E731
    with Repositorio(ruta_bd, reloj=reloj.ahora):
        pass
    app = crear_app(
        origenes=RepositorioOrigenes(fabrica),
        ejecuciones=RepositorioEjecuciones(fabrica),
        carpetas=PuertoRoto(),
        despachador=DespachadorFalso(),
        avisos=RepositorioAvisos(fabrica),
    )
    with TestClient(app) as client:
        r_es = client.post("/carpetas", data={"nombre": "X", "idioma": "es"})
        r_en = client.post("/carpetas", data={"nombre": "X", "idioma": "en"})
    assert r_es.status_code == r_en.status_code == 400
    assert "error inesperado al operar con las carpetas" in r_es.text
    assert "unexpected error occurred while operating on folders" in r_en.text
    assert "tabla corrupta" not in r_es.text  # el detalle técnico no se filtra


def test_las_paginas_de_carpetas_existen_en_espanol_y_ingles(cliente):
    client, carpetas, _, _ = cliente
    datos = carpetas.crear("Datos")
    r_es = client.get("/origenes", params={"carpeta": datos.id})
    r_en = client.get("/origenes", params={"carpeta": datos.id, "idioma": "en"})
    assert r_es.status_code == r_en.status_code == 200
    assert "Subcarpetas" in r_es.text and "Subfolders" in r_en.text
    assert "Crear carpeta" in r_es.text and "Create folder" in r_en.text
    c_es = client.get(f"/carpetas/{datos.id}/eliminar")
    c_en = client.get(f"/carpetas/{datos.id}/eliminar", params={"idioma": "en"})
    assert "Eliminar la carpeta" in c_es.text
    assert "Delete folder" in c_en.text
    assert "Cancelar" in c_es.text and "Cancel" in c_en.text


def test_el_origen_expone_su_carpeta_en_el_resumen(cliente):
    _, carpetas, ruta_bd, reloj = cliente
    datos = carpetas.crear("Datos")
    _origen_de(ruta_bd, reloj, "Dentro", datos.id)
    listado = _origenes_de(ruta_bd, reloj)
    assert listado[0].carpeta_id == datos.id
