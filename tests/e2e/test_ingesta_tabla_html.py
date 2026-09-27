# P11 (parte del conector tabla_html): ingesta de punta a punta de la página sintética
# de wikipedia_tabla con el conector real de B12 y el núcleo de B20 — respx sirve la
# fixture versionada, no hay red. No declara P11 completa: su guion manual sigue pendiente.

from datetime import timedelta
from pathlib import Path

from httpx import Response

from ingesta.almacenamiento import tabla_datos
from ingesta.fuentes import FuenteTablaHtml
from ingesta.nucleo import ejecutar_ingesta

URL = "https://wikipedia.test/wiki/Lista_de_pa%C3%ADses_por_PIB"
URL_ROBOTS = "https://wikipedia.test/robots.txt"
FIXTURES = Path(__file__).parent.parent / "fixtures" / "wikipedia_tabla"
HTML = (FIXTURES / "tabla.html").read_bytes()
CELDA_CAMBIADA = HTML.replace(b"1 581 060", b"1 600 000")  # España «emite» una cifra nueva

ROBOTS = b"User-agent: *\nDisallow: /no_publico/\n"
DECLARADA = {
    "selector": "#tabla_pib",
    "mapeo": {"pais": "País", "pib_millones": "PIB (millones USD)", "anio": "Año"},
}


def conteos(resumen):
    ejecucion = resumen.ejecucion
    return (
        ejecucion.resultado,
        ejecucion.filas_nuevas,
        ejecucion.filas_cambiadas,
        ejecucion.filas_eliminadas,
    )


def test_la_ingesta_de_tabla_html_publica_entrega_el_mapeo_y_detecta_el_cambio(
    repo, reloj, respx_mock
):
    respx_mock.get(URL_ROBOTS).mock(return_value=Response(200, content=ROBOTS))
    respx_mock.get(URL).mock(
        side_effect=[
            Response(200, content=HTML, headers={"content-length": str(len(HTML))}),
            # segunda ejecución: mismos datos → sin cambios; tercera: una celda cambiada
            Response(200, content=HTML, headers={"content-length": str(len(HTML))}),
            Response(
                200,
                content=CELDA_CAMBIADA,
                headers={"content-length": str(len(CELDA_CAMBIADA))},
            ),
        ]
    )
    origen = repo.crear_origen(
        "wikipedia_pib",
        "tabla_html",
        url=URL,
        configuracion_extraccion=DECLARADA,
        clave=("pais",),
        cortesia={"timeout": 5, "rate_limit": 10},
    )
    # el usuario ya editó un campo a mano: la entrega del mapeo debe preservar su
    # edición (nombre_visible, incluido) y solo actualizarle la ruta
    repo.crear_campo(
        origen.id,
        "anio",
        "Año (editado)",
        ruta_extraccion="curso",
        incluido=False,
        actor="po",
        motivacion="edición manual previa a la primera ingesta",
        origen_cambio="manual",
    )
    # el Repositorio implementa INTF-catalogo-rutas-extraccion: por ahí se entrega el
    # mapeo; el límite global llega inyectado al construir (B22 lo cableará)
    fuente = FuenteTablaHtml(
        tamano_maximo_fuente=1_000_000,
        user_agent="ingesta-datos-abiertos-e2e/0.1",
        catalogo=repo,
        actor="ingesta-e2e",
        motivacion="mapeo declarado en la configuración del origen",
        origen_cambio="manual",
    )

    primera = ejecutar_ingesta(repo, origen, fuente)

    assert conteos(primera) == ("ok_con_cambios", 3, 0, 0)
    campos = {campo.nombre_tecnico: campo for campo in repo.campos_de(origen.id)}
    assert {tecnico: campo.ruta_extraccion for tecnico, campo in campos.items()} == {
        "pais": "País",
        "pib_millones": "PIB (millones USD)",
        "anio": "Año",
    }
    # lo editado por el usuario sobrevive a la entrega del mapeo
    assert campos["anio"].nombre_visible == "Año (editado)" and campos["anio"].incluido is False
    eventos = [e for campo in campos.values() for e in repo.historial_rutas_extraccion(campo.id)]
    del_mapeo = [e for e in eventos if e.actor == "ingesta-e2e"]
    assert len(del_mapeo) == 3  # dos altas + un cambio de ruta, cada uno con su contexto
    assert all(e.origen_cambio == "manual" and e.motivacion for e in del_mapeo)
    assert len(eventos) == 4  # más la edición previa del PO, con su propio contexto
    assert any(e.actor == "po" for e in eventos)
    filas = {
        fila["pais"]: fila
        for fila in repo.conexion.execute(
            f"SELECT pais, pib_millones, anio, typeof(pib_millones) AS t_pib,"
            f" typeof(anio) AS t_anio"
            f' FROM "{tabla_datos(origen.nombre)}"'
        ).fetchall()
    }
    # el texto de la celda no se coercion: «2023» llega como texto; la celda vacía
    # de Alemania es un nulo; el texto anidado/entidades de España se aplanó
    assert filas["España"]["pib_millones"] == "1 581 060"
    assert filas["Alemania"]["pib_millones"] is None
    assert filas["Alemania"]["t_pib"] == "null"
    assert filas["España"]["t_anio"] == "text" and filas["España"]["anio"] == "2023"

    reloj.avanzar(timedelta(minutes=1))
    sin_cambios = ejecutar_ingesta(repo, origen, fuente)
    assert conteos(sin_cambios) == ("ok_sin_cambios", 0, 0, 0)
    assert len(repo.campos_de(origen.id)) == 3  # la relectura no duplica el mapeo
    eventos = [
        e for campo in repo.campos_de(origen.id) for e in repo.historial_rutas_extraccion(campo.id)
    ]
    assert len(eventos) == 4  # rutas iguales: la reentrega es un no-op, sin eventos nuevos

    reloj.avanzar(timedelta(minutes=1))
    respx_mock.get(URL).mock(
        return_value=Response(
            200, content=CELDA_CAMBIADA, headers={"content-length": str(len(CELDA_CAMBIADA))}
        )
    )
    con_cambio = ejecutar_ingesta(repo, origen, fuente)
    assert conteos(con_cambio) == ("ok_con_cambios", 0, 1, 0)
    filas = {
        fila["pais"]: fila
        for fila in repo.conexion.execute(
            f'SELECT pais, pib_millones FROM "{tabla_datos(origen.nombre)}"'
        ).fetchall()
    }
    assert filas["España"]["pib_millones"] == "1 600 000"
