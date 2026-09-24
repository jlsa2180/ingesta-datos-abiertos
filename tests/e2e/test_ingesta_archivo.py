# P11 (solo la parte local): ingesta de punta a punta del origen OWID (CSV publicado)
# con el conector archivo real y el núcleo de B20 — respx sirve la fixture versionada,
# no hay red. No declara P11 completa: falta integrar B09+B12+B13 (esta tarjeta) y B22.

from datetime import timedelta
from pathlib import Path

from httpx import Response

from ingesta.almacenamiento import tabla_datos
from ingesta.fuentes import MOTIVACION_AUTOMATICA, FuenteArchivo
from ingesta.nucleo import ejecutar_ingesta

URL = "https://owid.test/muestras/owid-co2-data.csv"
FIXTURES = Path(__file__).parent.parent / "fixtures" / "owid_csv"
MUESTRA = (FIXTURES / "muestra.csv").read_bytes()

DECLARADA = {
    "mapeo": {
        "pais": "country",
        "codigo_iso": "iso_code",
        "anio": "year",
        "poblacion": "population",
        "co2": "co2",
        "co2_per_capita": "co2_per_capita",
    }
}


def conteos(resumen):
    ejecucion = resumen.ejecucion
    return (
        ejecucion.resultado,
        ejecucion.filas_nuevas,
        ejecucion.filas_cambiadas,
        ejecucion.filas_eliminadas,
    )


def test_la_ingesta_owid_publica_la_version_entrega_el_mapeo_y_detecta_el_cambio(
    repo, reloj, respx_mock
):
    cambiada = MUESTRA.replace(b"282541076", b"290000000")  # Francia emite más
    respx_mock.get(URL).mock(
        side_effect=[
            Response(200, content=MUESTRA),
            # segunda ejecución: mismos datos → sin cambios; tercera: una fila cambiada
            Response(200, content=MUESTRA),
            Response(200, content=cambiada),
        ]
    )
    origen = repo.crear_origen(
        "owid_co2",
        "archivo_csv",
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
        ruta_extraccion="nombre_del_pais",
        incluido=False,
        actor="po",
        motivacion="edición manual previa a la primera ingesta",
        origen_cambio="manual",
    )
    # el Repositorio implementa INTF-catalogo-rutas-extraccion: por ahí se entrega el
    # mapeo; el límite global llega inyectado al construir (B22 lo cableará)
    fuente = FuenteArchivo(
        tamano_maximo_fuente=1_000_000,
        catalogo=repo,
        actor="ingesta-e2e",
        motivacion="mapeo declarado en la configuración del origen",
        origen_cambio="manual",
    )

    primera = ejecutar_ingesta(repo, origen, fuente)

    assert conteos(primera) == ("ok_con_cambios", 4, 0, 0)
    campos = {c.nombre_tecnico: c for c in repo.campos_de(origen.id)}
    assert {tecnico: campo.ruta_extraccion for tecnico, campo in campos.items()} == {
        "pais": "country",
        "codigo_iso": "iso_code",
        "anio": "year",
        "poblacion": "population",
        "co2": "co2",
        "co2_per_capita": "co2_per_capita",
    }
    # lo editado por el usuario sobrevive a la entrega del mapeo
    assert campos["pais"].nombre_visible == "País (editado)" and campos["pais"].incluido is False
    eventos = [e for campo in campos.values() for e in repo.historial_rutas_extraccion(campo.id)]
    del_mapeo = [e for e in eventos if e.actor == "ingesta-e2e"]
    assert len(del_mapeo) == 6  # una alta por campo del mapeo
    assert all(e.origen_cambio == "manual" and e.motivacion for e in del_mapeo)
    assert len(eventos) == 7  # más la edición previa del PO, con su propio contexto
    assert any(e.actor == "po" for e in eventos)
    filas = {
        fila["pais"]: fila
        for fila in repo.conexion.execute(
            f"SELECT pais, codigo_iso, anio, poblacion, co2_per_capita,"
            f" typeof(anio) AS t_anio, typeof(poblacion) AS t_poblacion,"
            f" typeof(co2_per_capita) AS t_co2_per_capita"
            f' FROM "{tabla_datos(origen.nombre)}"'
        ).fetchall()
    }
    # un CSV es texto y así llega al destino: "2023" no se coercionó a número
    assert filas["España"]["t_anio"] == "text" and filas["España"]["anio"] == "2023"
    assert filas["España"]["t_poblacion"] == "text" and filas["España"]["poblacion"] == "48373361"
    # la celda vacía es un nulo: co2_per_capita de Alemania, iso_code y co2 de Europa
    assert filas["Alemania"]["co2_per_capita"] is None
    assert filas["Alemania"]["t_co2_per_capita"] == "null"
    assert (filas["Europa"]["codigo_iso"], filas["Europa"]["co2_per_capita"]) == (None, None)

    reloj.avanzar(timedelta(minutes=1))
    sin_cambios = ejecutar_ingesta(repo, origen, fuente)
    assert conteos(sin_cambios) == ("ok_sin_cambios", 0, 0, 0)
    assert len(repo.campos_de(origen.id)) == 6  # la relectura no duplica el mapeo
    eventos = [
        e for campo in repo.campos_de(origen.id) for e in repo.historial_rutas_extraccion(campo.id)
    ]
    assert len(eventos) == 7  # rutas iguales: la reentrega es un no-op, sin eventos nuevos

    reloj.avanzar(timedelta(minutes=1))
    con_cambio = ejecutar_ingesta(repo, origen, fuente)
    assert conteos(con_cambio) == ("ok_con_cambios", 0, 1, 0)


def test_el_contexto_automatico_actualiza_un_campo_preexistente(repo, respx_mock):
    respx_mock.get(URL).mock(return_value=Response(200, content=MUESTRA))
    origen = repo.crear_origen(
        "owid_co2_automatico",
        "archivo_csv",
        url=URL,
        configuracion_extraccion=DECLARADA,
        clave=("pais", "anio"),
    )
    # «pais» ya está en el catálogo de un alta automática previa sin ruta: la entrega
    # con el contexto por defecto (sistema, motivación sin declarar) debe actualizarle
    # la ruta y completar el resto del mapeo, no estrellarse dejando altas a medias
    repo.crear_campo(origen.id, "pais", "pais")
    fuente = FuenteArchivo(tamano_maximo_fuente=1_000_000, catalogo=repo)

    resumen = ejecutar_ingesta(repo, origen, fuente)

    assert conteos(resumen) == ("ok_con_cambios", 4, 0, 0)
    campos = repo.campos_de(origen.id)
    eventos = {c.nombre_tecnico: repo.historial_rutas_extraccion(c.id) for c in campos}
    cambio = eventos["pais"][1]
    assert (cambio.ruta_anterior, cambio.ruta_nueva) == (None, "country")
    assert cambio.motivacion == MOTIVACION_AUTOMATICA and cambio.origen_cambio == "sistema"
    assert all(
        e.motivacion == MOTIVACION_AUTOMATICA and e.origen_cambio == "sistema"
        for tecnico in ("codigo_iso", "anio", "poblacion", "co2", "co2_per_capita")
        for e in eventos[tecnico]
    )
