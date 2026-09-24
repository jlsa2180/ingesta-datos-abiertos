# P11 (solo la parte local): ingesta de punta a punta del origen World Bank con el
# conector json_api real y el núcleo de B20 — respx sirve la fixture versionada, no hay
# red. No declara P11 completa: falta integrar B13, B12 y B22.

import json
from datetime import timedelta
from pathlib import Path

from httpx import Response

from ingesta.almacenamiento import tabla_datos
from ingesta.fuentes import MOTIVACION_AUTOMATICA, FuenteJsonApi
from ingesta.nucleo import ejecutar_ingesta

URL = "https://api.worldbank.test/v2/country/all/indicator/SP.POP.TOTL"
FIXTURES = Path(__file__).parent.parent / "fixtures" / "worldbank"

DECLARADA = {
    "ruta_registros": "[1]",
    "parametros": {"formato": "json"},
    "paginacion": {
        "parametro_pagina": "page",
        "parametro_tamano": "per_page",
        "tamano_pagina": 2,
    },
    "mapeo": {"pais": "country.value", "anio": "date", "poblacion": "value"},
}


def fixture(nombre: str) -> dict | list:
    return json.loads((FIXTURES / nombre).read_text(encoding="utf-8"))


def conteos(resumen):
    ejecucion = resumen.ejecucion
    return (
        ejecucion.resultado,
        ejecucion.filas_nuevas,
        ejecucion.filas_cambiadas,
        ejecucion.filas_eliminadas,
    )


def test_la_ingesta_worldbank_publica_la_version_y_entrega_el_mapeo_al_catalogo(
    repo, reloj, respx_mock
):
    pagina_2_cambiada = fixture("pagina_2.json")
    pagina_2_cambiada[1][0]["value"] = 68_200_000  # Francia cambia de población
    respx_mock.get(URL).mock(
        side_effect=[
            Response(200, json=fixture("pagina_1.json")),
            Response(200, json=fixture("pagina_2.json")),
            Response(200, json=fixture("pagina_vacia.json")),
            # segunda ejecución: mismos datos → sin cambios; tercera: una fila cambiada
            Response(200, json=fixture("pagina_1.json")),
            Response(200, json=fixture("pagina_2.json")),
            Response(200, json=fixture("pagina_vacia.json")),
            Response(200, json=fixture("pagina_1.json")),
            Response(200, json=pagina_2_cambiada),
            Response(200, json=fixture("pagina_vacia.json")),
        ]
    )
    origen = repo.crear_origen(
        "worldbank_poblacion",
        "json_api",
        url=URL,
        configuracion_extraccion=DECLARADA,
        clave=("pais", "anio"),
        cortesia={"timeout": 5},
    )
    # el usuario ya editó un campo a mano: la entrega del mapeo debe preservar su
    # edición (nombre_visible, incluido) y solo actualizarle la ruta
    repo.crear_campo(
        origen.id,
        "pais",
        "País (editado)",
        ruta_extraccion="country.id",
        incluido=False,
        actor="po",
        motivacion="edición manual previa a la primera ingesta",
        origen_cambio="manual",
    )
    # el Repositorio implementa INTF-catalogo-rutas-extraccion: por ahí se entrega el
    # mapeo, con contexto de auditoría del llamador y sin que fuentes persista nada
    fuente = FuenteJsonApi(
        catalogo=repo,
        actor="ingesta-e2e",
        motivacion="mapeo declarado en la configuración del origen",
        origen_cambio="manual",
    )

    primera = ejecutar_ingesta(repo, origen, fuente)

    assert conteos(primera) == ("ok_con_cambios", 3, 0, 0)
    campos = {c.nombre_tecnico: c for c in repo.campos_de(origen.id)}
    assert {tecnico: campo.ruta_extraccion for tecnico, campo in campos.items()} == {
        "pais": "country.value",
        "anio": "date",
        "poblacion": "value",
    }
    # lo editado por el usuario sobrevive a la entrega del mapeo
    assert campos["pais"].nombre_visible == "País (editado)" and campos["pais"].incluido is False
    eventos = [e for campo in campos.values() for e in repo.historial_rutas_extraccion(campo.id)]
    del_mapeo = [e for e in eventos if e.actor == "ingesta-e2e"]
    assert len(del_mapeo) == 3  # una alta por campo del mapeo
    assert all(e.origen_cambio == "manual" and e.motivacion for e in del_mapeo)
    assert len(eventos) == 4  # más la edición previa del PO, con su propio contexto
    assert any(e.actor == "po" for e in eventos)
    filas = {
        fila["pais"]: fila
        for fila in repo.conexion.execute(
            f"SELECT pais, anio, poblacion,"
            f" typeof(anio) AS t_anio, typeof(poblacion) AS t_poblacion"
            f' FROM "{tabla_datos(origen.nombre)}"'
        ).fetchall()
    }
    # el destino distingue el número del texto y conserva el nulo de Alemania
    assert filas["España"]["t_anio"] == "text" and filas["España"]["anio"] == "2023"
    assert filas["España"]["t_poblacion"] == "integer" and filas["España"]["poblacion"] == 48373361
    assert filas["Alemania"]["poblacion"] is None

    reloj.avanzar(timedelta(minutes=1))
    sin_cambios = ejecutar_ingesta(repo, origen, fuente)
    assert conteos(sin_cambios) == ("ok_sin_cambios", 0, 0, 0)
    assert len(repo.campos_de(origen.id)) == 3  # la relectura no duplica el mapeo
    eventos = [
        e for campo in repo.campos_de(origen.id) for e in repo.historial_rutas_extraccion(campo.id)
    ]
    assert len(eventos) == 4  # rutas iguales: la reentrega es un no-op, sin eventos nuevos

    reloj.avanzar(timedelta(minutes=1))
    con_cambio = ejecutar_ingesta(repo, origen, fuente)
    assert conteos(con_cambio) == ("ok_con_cambios", 0, 1, 0)


def test_el_contexto_automatico_actualiza_campos_preexistentes_sin_altas_parciales(
    repo, respx_mock
):
    respx_mock.get(URL).mock(
        side_effect=[
            Response(200, json=fixture("pagina_1.json")),
            Response(200, json=fixture("pagina_2.json")),
            Response(200, json=fixture("pagina_vacia.json")),
        ]
    )
    origen = repo.crear_origen(
        "worldbank_automatico",
        "json_api",
        url=URL,
        configuracion_extraccion={
            **DECLARADA,
            # un campo nuevo va antes del preexistente: si la entrega no planificara
            # todo antes de escribir, el fallo al actualizar «pais» lo dejaría a medias
            # (sonda del Validador, ronda 2)
            "mapeo": {"anio": "date", "pais": "country.value", "poblacion": "value"},
        },
        clave=("pais", "anio"),
    )
    # «pais» ya está en el catálogo de un alta automática previa sin ruta
    repo.crear_campo(origen.id, "pais", "pais")
    # contexto por defecto del conector (actor sistema, motivación sin declarar): la
    # ruta que B22 cableará para la ingesta automática
    fuente = FuenteJsonApi(catalogo=repo)

    resumen = ejecutar_ingesta(repo, origen, fuente)

    assert conteos(resumen) == ("ok_con_cambios", 3, 0, 0)
    campos = {c.nombre_tecnico: c for c in repo.campos_de(origen.id)}
    assert {tecnico: campo.ruta_extraccion for tecnico, campo in campos.items()} == {
        "pais": "country.value",
        "anio": "date",
        "poblacion": "value",
    }
    eventos = {c.nombre_tecnico: repo.historial_rutas_extraccion(c.id) for c in campos.values()}
    # el cambio de ruta de «pais» quedó auditado con la motivación automática explícita
    assert (eventos["pais"][0].ruta_anterior, eventos["pais"][0].ruta_nueva) == (None, None)
    cambio = eventos["pais"][1]
    assert (cambio.ruta_anterior, cambio.ruta_nueva) == (None, "country.value")
    assert cambio.motivacion == MOTIVACION_AUTOMATICA and cambio.origen_cambio == "sistema"
    # y las altas del resto del mapeo llevaron el mismo contexto automático
    assert all(
        e.motivacion == MOTIVACION_AUTOMATICA and e.origen_cambio == "sistema"
        for tecnico in ("anio", "poblacion")
        for e in eventos[tecnico]
    )
