# P11 (parte del conector tabla_html): ingesta de punta a punta de la página sintética
# de wikipedia_tabla con el conector real de B12 y el núcleo de B20 — respx sirve la
# fixture versionada, no hay red. No declara P11 completa: su guion manual sigue pendiente.
# P16 (B52): estructura alterada → error con categoría estable, sin tocar versión ni
# mapeo; estructura restaurada → recuperación, y los cambios normales siguen su curso.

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
# P16: una cabecera necesaria renombrada en la fixture — el mapeo declarado ya no
# se resuelve, es un cambio de estructura, no un cambio de valores
ESTRUCTURA_ROTA = HTML.replace("<th>País</th>".encode(), "<th>País de nacimiento</th>".encode())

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


def test_p16_la_estructura_alterada_falla_con_categoria_estable_y_recupera_al_restaurarla(
    repo, reloj, respx_mock
):
    """P16 (B52): un HTML con la estructura alterada termina en `error` con la
    categoría estable `ErrorEstructura` y detalle que identifica origen y causa
    sin copiar contenido; la versión vigente y el mapeo quedan intactos; al
    restaurar la estructura la ingesta recupera, y una tabla válida con cambios
    normales de filas sigue dando `ok_con_cambios`."""
    respx_mock.get(URL_ROBOTS).mock(return_value=Response(404))
    respx_mock.get(URL).mock(
        return_value=Response(200, content=HTML, headers={"content-length": str(len(HTML))})
    )
    origen = repo.crear_origen(
        "wikipedia_pib_p16",
        "tabla_html",
        url=URL,
        configuracion_extraccion=DECLARADA,
        clave=("pais",),
    )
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
    vigente = repo.version_vigente(origen.id)
    rutas_antes = {c.nombre_tecnico: c.ruta_extraccion for c in repo.campos_de(origen.id)}
    eventos_antes = sum(
        len(repo.historial_rutas_extraccion(c.id)) for c in repo.campos_de(origen.id)
    )

    # la página alterada no es un cambio de valores: es un fallo de estructura
    reloj.avanzar(timedelta(minutes=1))
    respx_mock.get(URL).mock(
        return_value=Response(
            200,
            content=ESTRUCTURA_ROTA,
            headers={"content-length": str(len(ESTRUCTURA_ROTA))},
        )
    )
    rota = ejecutar_ingesta(repo, origen, fuente)

    assert rota.ejecucion.resultado == "error"
    # categoría estable en el detalle: el tipo del error lo encabeza (B52) y
    # identifica origen (URL) y causa (mapeo contra la cabecera nueva)
    assert rota.ejecucion.detalle_error.startswith("ErrorEstructura:")
    assert URL in rota.ejecucion.detalle_error
    assert "cabeceras que no están en la tabla" in rota.ejecucion.detalle_error
    # sin contenido sensible: ninguna celda en el detalle
    assert "España" not in rota.ejecucion.detalle_error
    assert "1 581 060" not in rota.ejecucion.detalle_error
    assert rota.ejecucion.filas_nuevas is None  # sin conteos parciales
    # la versión vigente y su hash siguen intactos, sin versión parcial nueva
    assert repo.version_vigente(origen.id).id == vigente.id
    assert len(repo.versiones(origen.id)) == 1
    assert repo.version_vigente(origen.id).hash_archivo == vigente.hash_archivo
    # el mapeo tampoco cambia: ni rutas nuevas ni eventos de auditoría
    assert {c.nombre_tecnico: c.ruta_extraccion for c in repo.campos_de(origen.id)} == rutas_antes
    assert (
        sum(len(repo.historial_rutas_extraccion(c.id)) for c in repo.campos_de(origen.id))
        == eventos_antes
    )
    assert len(repo.estado_fila(origen.id)) == 3

    # estructura restaurada: la siguiente ingesta recupera sin publicar nada
    reloj.avanzar(timedelta(minutes=1))
    respx_mock.get(URL).mock(
        return_value=Response(200, content=HTML, headers={"content-length": str(len(HTML))})
    )
    restaurada = ejecutar_ingesta(repo, origen, fuente)
    assert conteos(restaurada) == ("ok_sin_cambios", 0, 0, 0)
    assert repo.version_vigente(origen.id).id == vigente.id

    # y una tabla válida con cambios normales de filas sigue siendo ok_con_cambios
    reloj.avanzar(timedelta(minutes=1))
    respx_mock.get(URL).mock(
        return_value=Response(
            200, content=CELDA_CAMBIADA, headers={"content-length": str(len(CELDA_CAMBIADA))}
        )
    )
    con_cambio = ejecutar_ingesta(repo, origen, fuente)
    assert conteos(con_cambio) == ("ok_con_cambios", 0, 1, 0)
    assert repo.version_vigente(origen.id).id != vigente.id
