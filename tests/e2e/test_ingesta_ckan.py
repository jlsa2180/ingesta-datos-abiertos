# B10 / P11 (solo la parte local): ingesta de punta a punta de un portal CKAN (HDX)
# con el conector ckan real y el núcleo de B20 — respx sirve las fixtures versionadas,
# no hay red. No declara P11 completa: falta B12 y la integración de B22.

import json
from datetime import timedelta
from pathlib import Path

from httpx import Response

from ingesta.almacenamiento import tabla_datos
from ingesta.fuentes import FuenteCkan
from ingesta.nucleo import ejecutar_ingesta

PORTAL = "https://hdx.test"
DATASET = "hdx-poblacion-salud"
RECURSO = "recurso-poblacion-csv"
URL_CSV = "https://hdx.test/recursos/poblacion_2023.csv"
URL_CSV_NUEVA = "https://hdx.test/recursos/v2/poblacion_2023.csv"
FIXTURES = Path(__file__).parent.parent / "fixtures" / "hdx"
CSV_BYTES = (FIXTURES / "recurso_poblacion.csv").read_bytes()

DECLARADA = {
    "dataset_id": DATASET,
    "resource_id": RECURSO,
    "archivo": {
        "mapeo": {
            "pais": "Country",
            "codigo_iso": "Code",
            "anio": "Year",
            "poblacion": "Population",
        }
    },
}


def fixture(nombre: str) -> dict:
    return json.loads((FIXTURES / nombre).read_text(encoding="utf-8"))


def conteos(resumen):
    ejecucion = resumen.ejecucion
    return (
        ejecucion.resultado,
        ejecucion.filas_nuevas,
        ejecucion.filas_cambiadas,
        ejecucion.filas_eliminadas,
    )


def test_el_ciclo_ckan_descubre_ingesta_y_detecta_el_cambio_de_url(repo, reloj, respx_mock):
    respx_mock.get(f"{PORTAL}/api/3/action/package_search").mock(
        return_value=Response(200, json=fixture("busqueda.json"))
    )
    respx_mock.get(f"{PORTAL}/api/3/action/package_show").mock(
        side_effect=[
            Response(200, json=fixture("dataset_poblacion.json")),
            Response(200, json=fixture("dataset_poblacion.json")),
            Response(200, json=fixture("dataset_poblacion_url_nueva.json")),
        ]
    )
    cambiado = CSV_BYTES.replace(b"48373361", b"49000000")
    respx_mock.get(URL_CSV).mock(
        return_value=Response(
            200, content=CSV_BYTES, headers={"content-length": str(len(CSV_BYTES))}
        )
    )
    respx_mock.get(URL_CSV_NUEVA).mock(
        return_value=Response(200, content=cambiado, headers={"content-length": str(len(cambiado))})
    )
    fuente = FuenteCkan(tamano_maximo_fuente=1_000_000, catalogo=repo)

    # 1) descubrimiento sobre la fixture HDX: se elige el recurso por su id estable,
    #    nunca por posición ni título
    datasets = fuente.descubrir(url_base=PORTAL, consulta="salud", limite=25)
    elegido = next(
        recurso
        for dataset in datasets
        for recurso in dataset.recursos
        if recurso.compatible and recurso.tipo_archivo == "archivo_csv"
    )
    assert (elegido.dataset_id, elegido.id) == (DATASET, RECURSO)
    assert {
        recurso.id for dataset in datasets for recurso in dataset.recursos if not recurso.compatible
    } == {
        "recurso-zonas-shp",
        "recurso-meta-zip",
    }

    origen = repo.crear_origen(
        "hdx_poblacion",
        "ckan",
        url=PORTAL,
        configuracion_extraccion=DECLARADA,
        clave=("pais", "anio"),
        cortesia={"timeout": 5},
    )
    # el usuario ya editó un campo a mano: la entrega del mapeo debe preservarlo
    repo.crear_campo(
        origen.id,
        "pais",
        "País (editado)",
        ruta_extraccion="country",
        incluido=False,
        actor="po",
        motivacion="edición manual previa a la primera ingesta",
        origen_cambio="manual",
    )

    primera = ejecutar_ingesta(repo, origen, fuente)

    assert conteos(primera) == ("ok_con_cambios", 3, 0, 0)
    campos = {campo.nombre_tecnico: campo for campo in repo.campos_de(origen.id)}
    assert {tecnico: campo.ruta_extraccion for tecnico, campo in campos.items()} == {
        "pais": "Country",
        "codigo_iso": "Code",
        "anio": "Year",
        "poblacion": "Population",
    }
    # la edición del usuario sobrevive a la entrega del mapeo
    assert campos["pais"].nombre_visible == "País (editado)" and campos["pais"].incluido is False
    eventos = [e for campo in campos.values() for e in repo.historial_rutas_extraccion(campo.id)]
    assert any(e.actor == "po" for e in eventos)  # la edición previa, con su propio contexto
    assert all(e.motivacion and e.origen_cambio for e in eventos)  # todo queda auditado
    filas = {
        fila["pais"]: fila
        for fila in repo.conexion.execute(
            f"SELECT pais, codigo_iso, anio, poblacion,"
            f" typeof(anio) AS t_anio, typeof(poblacion) AS t_poblacion"
            f' FROM "{tabla_datos(origen.nombre)}"'
        ).fetchall()
    }
    # CSV es texto y así llega al destino: nada se coercionó
    assert filas["España"]["t_anio"] == "text" and filas["España"]["anio"] == "2023"
    assert filas["Francia"]["poblacion"] == "68170000"

    reloj.avanzar(timedelta(minutes=1))
    sin_cambios = ejecutar_ingesta(repo, origen, fuente)
    assert conteos(sin_cambios) == ("ok_sin_cambios", 0, 0, 0)

    # 2) segundo ciclo con el recurso actualizado en CKAN: el show devuelve otra URL
    #    para el MISMO resource_id y la ingesta la usa sin reconfigurar el origen
    reloj.avanzar(timedelta(minutes=1))
    con_cambio = ejecutar_ingesta(repo, origen, fuente)
    assert conteos(con_cambio) == ("ok_con_cambios", 0, 1, 0)
    filas = {
        fila["pais"]: fila["poblacion"]
        for fila in repo.conexion.execute(
            f'SELECT pais, poblacion FROM "{tabla_datos(origen.nombre)}"'
        ).fetchall()
    }
    assert filas["España"] == "49000000"
