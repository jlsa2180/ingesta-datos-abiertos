# E2E de B16 (criterio 7): el recorrido completo de reorganización por HTTP con SQLite
# real — crear subcarpeta → mover un origen a ella → renombrar la carpeta → eliminarla
# con confirmación → comprobar que ni el origen ni el subárbol se perdieron. También
# profundidad mayor que dos y ambas interfaces (español e inglés). Sin red, sin sleep y
# sin escribir fuera de los temporales.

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
    """Doble de ``PuertoDespacho``: el alta no arranca extracciones aquí."""

    def despachar(self, origen_id: str, *, tipo: str = "manual") -> bool:
        return True

    def cerrar(self) -> None:
        pass


@pytest.fixture
def cliente(tmp_path, reloj):
    ruta_bd = tmp_path / "control.sqlite"
    with Repositorio(ruta_bd, reloj=reloj.ahora) as arranque:
        arranque.poner_configuracion("versiones_max", "5")
        # la vista de orígenes lee la salud (B57): siembra la clave como hace la composición
        arranque.poner_configuracion(CLAVE_UMBRAL_RETRASO, "300")
    fabrica = lambda: Repositorio(ruta_bd, reloj=reloj.ahora)  # noqa: E731
    app = crear_app(
        origenes=RepositorioOrigenes(fabrica),
        ejecuciones=RepositorioEjecuciones(fabrica),
        carpetas=RepositorioCarpetas(fabrica),
        despachador=DespachadorFalso(),
        avisos=RepositorioAvisos(fabrica),
    )
    with TestClient(app) as client:
        yield client, ruta_bd, reloj


def _origenes(ruta_bd, reloj):
    return RepositorioOrigenes(lambda: Repositorio(ruta_bd, reloj=reloj.ahora)).listar()


def _nodo_de(carpetas, nombre):
    coincidencias = [
        nodo
        for raiz in carpetas.arbol()
        for nodo in _aplanar(raiz)
        if nodo.carpeta.nombre == nombre
    ]
    assert len(coincidencias) == 1, f"la carpeta {nombre!r} debería aparecer una vez"
    return coincidencias[0]


def _aplanar(nodo):
    yield nodo
    for hija in nodo.subcarpetas:
        yield from _aplanar(hija)


def test_reorganizar_por_la_web_crea_mueve_renombra_elimina_y_nada_se_pierde(cliente):
    client, ruta_bd, reloj = cliente

    # -- punto de partida: un origen en la raíz y una carpeta ya existente
    with Repositorio(ruta_bd, reloj=reloj.ahora) as repo:
        worldbank = repo.crear_origen(
            "Worldbank", "json_api", url="https://example.org/worldbank"
        ).id
    carpetas = RepositorioCarpetas(lambda: Repositorio(ruta_bd, reloj=reloj.ahora))
    raiz = carpetas.crear("Bancos")

    # 1. crear una subcarpeta desde la web, dentro de «Bancos»
    r = client.post(
        "/carpetas",
        data={"nombre": "Públicos", "carpeta_padre_id": raiz.id, "idioma": "es"},
        follow_redirects=False,
    )
    assert r.status_code == 303
    publicos = _nodo_de(carpetas, "Públicos").carpeta
    assert publicos.carpeta_padre_id == raiz.id
    assert "Públicos" in client.get("/origenes", params={"carpeta": raiz.id}).text

    # 2. mover el origen a la subcarpeta desde la web
    r = client.post(
        f"/origenes/{worldbank}/mover",
        data={"carpeta_id": publicos.id, "idioma": "es"},
        follow_redirects=False,
    )
    assert r.status_code == 303
    assert _origenes(ruta_bd, reloj)[0].carpeta_id == publicos.id
    vista = client.get("/origenes", params={"carpeta": publicos.id})
    assert "Worldbank" in vista.text  # el estado persistido es visible al recargar

    # 3. dar profundidad al árbol (nieto) y renombrar la subcarpeta desde la web
    r = client.post(
        "/carpetas",
        data={"nombre": "Economía", "carpeta_padre_id": publicos.id, "idioma": "es"},
        follow_redirects=False,
    )
    assert r.status_code == 303
    r = client.post(
        f"/carpetas/{publicos.id}/renombrar",
        data={"nombre": "Datos Abiertos", "idioma": "es"},
        follow_redirects=False,
    )
    assert r.status_code == 303
    renombrada = carpetas.carpeta(publicos.id)
    assert renombrada.nombre == "Datos Abiertos"
    assert renombrada.id == publicos.id  # renombrar no cambia el identificador
    nodo_economia = _nodo_de(carpetas, "Economía")
    assert nodo_economia.carpeta.carpeta_padre_id == publicos.id  # profundidad 3 intacta
    economia_id = nodo_economia.carpeta.id

    # 4. eliminar la carpeta renombrada CON confirmación: la página informa antes
    confirmacion = client.get(f"/carpetas/{publicos.id}/eliminar")
    assert confirmacion.status_code == 200
    assert "Orígenes directos afectados: 1" in confirmacion.text
    assert "Subcarpetas afectadas: 1" in confirmacion.text
    sin_confirmar = client.post(
        f"/carpetas/{publicos.id}/eliminar",
        data={"confirmar": "", "idioma": "es"},
        follow_redirects=False,
    )
    assert sin_confirmar.status_code == 400  # sin casilla marcada, nada ocurre
    assert carpetas.carpeta(publicos.id).nombre == "Datos Abiertos"
    r = client.post(
        f"/carpetas/{publicos.id}/eliminar",
        data={"confirmar": "si", "idioma": "es"},
        follow_redirects=False,
    )
    assert r.status_code == 303

    # 5. la reubicación: nada se perdió — ni orígenes, ni subárbol, ni identificadores
    assert carpetas.arbol()[0].carpeta.id == raiz.id
    hijas = carpetas.arbol()[0].subcarpetas
    assert [n.carpeta.id for n in hijas] == [economia_id]  # subárbol e id conservados
    assert [n.carpeta.nombre for n in hijas] == ["Economía"]
    listado = _origenes(ruta_bd, reloj)
    assert [o.nombre for o in listado] == ["Worldbank"]  # el origen sigue vivo
    assert listado[0].carpeta_id == raiz.id  # reubicado en el padre de la eliminada

    # y el recorrido completo también funciona con la interfaz en inglés
    r_en = client.get("/origenes", params={"carpeta": raiz.id, "idioma": "en"})
    assert r_en.status_code == 200
    assert "Subfolders" in r_en.text and "Create folder" in r_en.text
    assert "Economía" in r_en.text  # el árbol reubicado, navegable, en la vista inglesa


def test_operaciones_invalidas_en_el_recorrido_salen_400_y_404_en_ambos_idiomas(cliente):
    client, ruta_bd, reloj = cliente
    carpetas = RepositorioCarpetas(lambda: Repositorio(ruta_bd, reloj=reloj.ahora))
    raiz = carpetas.crear("Raíz")
    hija = carpetas.crear("Hija", raiz.id)

    # colisión normalizada entre hermanas: 400 con el texto del idioma pedido
    r_es = client.post(
        "/carpetas",
        data={"nombre": "hija", "carpeta_padre_id": raiz.id, "idioma": "es"},
    )
    r_en = client.post(
        "/carpetas",
        data={"nombre": "hija", "carpeta_padre_id": raiz.id, "idioma": "en"},
    )
    assert r_es.status_code == r_en.status_code == 400
    assert "coincide si se ignoran mayúsculas y espacios" in r_es.text
    assert "matches when case and spaces are ignored" in r_en.text

    # ciclo: mover la raíz bajo su hija, 400 sin cambios
    r_ciclo = client.post(
        f"/carpetas/{raiz.id}/mover",
        data={"nuevo_padre_id": hija.id, "idioma": "es"},
    )
    assert r_ciclo.status_code == 400
    assert "dentro de sí misma" in r_ciclo.text

    # recurso ausente: 404 legible
    r_404 = client.get("/origenes", params={"carpeta": "fantasma"})
    assert r_404.status_code == 404
    assert "no existe" in r_404.text
