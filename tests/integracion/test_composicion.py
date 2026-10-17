# Composición real (B36, criterios 1-3): `construir_app` ensambla Repositorio,
# Despachador, scheduler con job store SQLite y Programador reales sobre una BD temporal;
# el alta dispara la primera ingesta contra un servidor HTTP local real (loopback: sin
# Internet ni fuentes reales) y el apagado sigue el orden único documentado sin dejar
# hilos, conexiones ni avisos del job store cerrado. Sin `sleep`: la barrera es el
# cierre, que espera a lo aceptado.

import http.server
import importlib.util
import json
import logging
import threading
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from ingesta import composicion
from ingesta.almacenamiento import Repositorio, RepositorioAvisos
from ingesta.config import (
    CLAVE_RATE_LIMIT_POR_DOMINIO,
    CLAVE_REINTENTO_BASE,
    CLAVE_REINTENTO_PRESUPUESTO,
    CLAVE_REINTENTO_TOPE,
    CLAVE_REINTENTOS_DEFECTO,
    CLAVE_UMBRAL_RETRASO,
)
from ingesta.fuentes import (
    CortesiaPorDominio,
    FuenteArchivo,
    FuenteCkan,
    FuenteJsonApi,
    FuenteTablaHtml,
    PoliticaReintentos,
)
from ingesta.nucleo import dependencias_registradas

REGISTROS = {"datos": [{"pais": "ES", "valor": "1"}, {"pais": "PT", "valor": "2"}]}


class _ServidorJson(http.server.BaseHTTPRequestHandler):
    """La «fuente» de la prueba: un puerto local real que sirve un documento fijo."""

    def do_GET(self):
        cuerpo = json.dumps(REGISTROS).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(cuerpo)))
        self.end_headers()
        self.wfile.write(cuerpo)

    def log_message(self, formato, *args):  # silencio: nada de ruido en la salida
        pass


@pytest.fixture
def servidor_json():
    servidor = http.server.ThreadingHTTPServer(("127.0.0.1", 0), _ServidorJson)
    hilo = threading.Thread(target=servidor.serve_forever, daemon=True)
    hilo.start()
    yield f"http://127.0.0.1:{servidor.server_address[1]}"
    servidor.shutdown()
    servidor.server_close()


@pytest.fixture
def servidor_inestable():
    """Un puerto local real que falla con 503 las primeras peticiones y cuenta todas.

    La clase del manejador es nueva en cada prueba: los contadores no viajan entre
    pruebas. La prueba ajusta `fallos` antes del alta y lee `recibidas` tras el apagado.
    """

    class _Inestable(http.server.BaseHTTPRequestHandler):
        fallos = 0
        recibidas = 0
        url = ""

        def do_GET(self):
            type(self).recibidas += 1
            if type(self).recibidas <= type(self).fallos:
                self.send_response(503)
                self.send_header("Content-Length", "0")
                self.end_headers()
                return
            cuerpo = json.dumps(REGISTROS).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(cuerpo)))
            self.end_headers()
            self.wfile.write(cuerpo)

        def log_message(self, formato, *args):  # silencio: nada de ruido en la salida
            pass

    servidor = http.server.ThreadingHTTPServer(("127.0.0.1", 0), _Inestable)
    _Inestable.url = f"http://127.0.0.1:{servidor.server_address[1]}"
    hilo = threading.Thread(target=servidor.serve_forever, daemon=True)
    hilo.start()
    yield _Inestable
    servidor.shutdown()
    servidor.server_close()


def datos_alta(url):
    return {
        "nombre": "Población",
        "descripcion": "",
        "tipo": "json_api",
        "url": url,
        "configuracion_extraccion": json.dumps({"ruta_registros": "datos"}),
        "clave": "",
        "politica_versiones": "solo_ultima",
        "destino_tipo": "sqlite_interna",
        "destino_carpeta": "",
    }


def sin_hilos_de_fondo() -> bool:
    """True si no queda vivo ningún hilo del scheduler ni de los ejecutores."""
    nombres = {hilo.name for hilo in threading.enumerate()}
    return not any(
        nombre == "APScheduler" or nombre.startswith("ThreadPoolExecutor") for nombre in nombres
    )


def sin_avisos_de_cierre(mensajes: list[str]) -> bool:
    """True si el log no muestra la carrera heredada de B22 ni accesos a la BD cerrada."""
    return not any(
        "Cannot operate on a closed database" in mensaje or "Error getting due jobs" in mensaje
        for mensaje in mensajes
    )


def test_la_composicion_real_alta_lista_y_cierra_en_orden(tmp_path, servidor_json, caplog):
    ruta_bd = tmp_path / "control" / "app.sqlite"  # subdirectio inexistente: mkdir parents
    app = composicion.construir_app(ruta_bd)

    with caplog.at_level(logging.WARNING), TestClient(app) as cliente:
        # montaje real: el lifespan arrancó el Programador real (iniciar, sin
        # ProgrammingError de hilo) sobre el job store SQLite real
        alta = cliente.post("/origenes", data=datos_alta(servidor_json), follow_redirects=False)
        assert alta.status_code == 303  # aceptada sin esperar a la extracción
        assert alta.headers["location"].startswith("/origenes")

        listado = cliente.get("/origenes")
        assert listado.status_code == 200
        assert "Población" in listado.text  # el listado lee el catálogo persistido

        # al salir del context manager ya ocurrió el apagado completo (lifespan):
        # despachador → scheduler → job store → repositorio, en el orden único

    mensajes = [registro.getMessage() for registro in caplog.records]
    assert sin_avisos_de_cierre(mensajes)
    assert sin_hilos_de_fondo()

    # el trabajo aceptado se resolvió según contrato: la primera ingesta terminó contra
    # el puerto local y publicó; el apagado la esperó antes de cerrar las conexiones
    with Repositorio(ruta_bd) as repo:
        (origen,) = repo.origenes()
        ejecucion = repo.ultima_ejecucion_completada(origen.id)
        assert ejecucion is not None
        assert ejecucion.tipo == "manual"
        assert ejecucion.resultado == "ok_con_cambios"
        # sin programación activa, la reconciliación del arranque no sembró trabajos
        assert repo.conexion.execute("SELECT COUNT(*) FROM job_programado").fetchone()[0] == 0


def test_reiniciar_la_composicion_reconcilia_un_solo_trabajo(tmp_path, servidor_json):
    """CONTRACT-programacion-persistente a través de la composición real: el reinicio
    sobre la misma SQLite siembra exactamente un trabajo por origen activo."""
    ruta_bd = tmp_path / "app.sqlite"

    with TestClient(composicion.construir_app(ruta_bd)) as cliente:
        alta = cliente.post("/origenes", data=datos_alta(servidor_json), follow_redirects=False)
        assert alta.status_code == 303

    with Repositorio(ruta_bd) as repo:
        (origen,) = repo.origenes()
        repo.cambiar_programacion(origen.id, programacion_activa=True, frecuencia="3600")

    with TestClient(composicion.construir_app(ruta_bd)) as cliente:
        assert cliente.get("/origenes").status_code == 200

    with Repositorio(ruta_bd) as repo:
        filas = repo.conexion.execute("SELECT id, proxima_ejecucion FROM job_programado").fetchall()
        assert [fila["id"] for fila in filas] == [f"ingesta:{origen.id}"]  # uno, sin duplicar
        assert filas[0]["proxima_ejecucion"] is not None  # próxima ejecución persistida


def test_construir_fuente_mapea_cada_tipo_al_conector_real(tmp_path, reloj):
    """El mapeo tipo → conector de la composición, sin HTTP: solo ensamblado."""
    with Repositorio(tmp_path / "control.sqlite", reloj=reloj.ahora) as repo:
        casos = {
            "json_api": FuenteJsonApi,
            "ckan": FuenteCkan,
            "archivo_csv": FuenteArchivo,
            "archivo_excel": FuenteArchivo,
            "tabla_html": FuenteTablaHtml,
        }
        for tipo, conector in casos.items():
            origen = repo.crear_origen(f"origen-{tipo}", tipo, url="https://example.org")
            assert isinstance(
                composicion.construir_fuente(origen, repo, tamano_maximo=1024), conector
            )

        origen_sin_conector = repo.crear_origen("futuro", "socrata")
        with pytest.raises(NotImplementedError):
            composicion.construir_fuente(origen_sin_conector, repo, tamano_maximo=1024)


def test_la_cortesia_compartida_y_su_global_llegan_a_todos_los_conectores(tmp_path, reloj):
    """B50: una sola `CortesiaPorDominio` para todo el proceso, con el global heredado."""
    with Repositorio(tmp_path / "control.sqlite", reloj=reloj.ahora) as repo:
        compartida = CortesiaPorDominio(rate_limit_por_defecto=2)
        conectores = [
            composicion.construir_fuente(
                repo.crear_origen(f"o-{tipo}", tipo, url="https://example.org"),
                repo,
                tamano_maximo=1024,
                cortesia=compartida,
            )
            for tipo in ("json_api", "ckan", "archivo_csv", "tabla_html")
        ]

        # la MISMA instancia viaja a todos (los turnos por dominio son comunes) y el
        # global heredado es el que la composición leyó de Configuracion
        for conector in conectores:
            assert conector._cortesia is compartida
            assert compartida._por_defecto == 2.0
        # ckan la pasa también a su FuenteArchivo interna (resolución y descarga)
        assert conectores[1]._archivo._cortesia is compartida


def test_la_configuracion_inicial_siembra_el_rate_limit_por_dominio(tmp_path):
    ruta_bd = tmp_path / "control" / "app.sqlite"
    with TestClient(composicion.construir_app(ruta_bd)):
        pass  # el lifespan siembra y arranca: la clave nueva debe existir ya

    with Repositorio(ruta_bd) as repo:
        sembrada = repo.configuracion(CLAVE_RATE_LIMIT_POR_DOMINIO)
        assert sembrada is not None and float(sembrada) > 0


def test_la_configuracion_inicial_siembra_las_cuatro_claves_de_reintentos(tmp_path):
    """Criterio 3 de B56: al arrancar no falta ninguna clave de la política."""
    ruta_bd = tmp_path / "control" / "app.sqlite"
    with TestClient(composicion.construir_app(ruta_bd)):
        pass

    with Repositorio(ruta_bd) as repo:
        for clave in (
            CLAVE_REINTENTOS_DEFECTO,
            CLAVE_REINTENTO_BASE,
            CLAVE_REINTENTO_TOPE,
            CLAVE_REINTENTO_PRESUPUESTO,
        ):
            sembrada = repo.configuracion(clave)
            assert sembrada is not None and float(sembrada) > 0, clave


def test_la_configuracion_inicial_siembra_el_umbral_de_retraso(tmp_path):
    """Criterio 2 de B53: sin la clave sembrada, la salud de orígenes fallaría al
    arrancar en una instalación limpia (NFR6: nada en duro)."""
    ruta_bd = tmp_path / "control" / "app.sqlite"
    with TestClient(composicion.construir_app(ruta_bd)):
        pass

    with Repositorio(ruta_bd) as repo:
        sembrada = repo.configuracion(CLAVE_UMBRAL_RETRASO)
        assert sembrada is not None and int(sembrada) > 0


def test_la_politica_de_reintentos_compartida_llega_a_todos_los_conectores(tmp_path, reloj):
    """Criterio 3 de B56: una sola `PoliticaReintentos` para todo el proceso, también
    a la `FuenteArchivo` delegada de ckan (la cadena CKAN → archivo reintenta igual)."""
    with Repositorio(tmp_path / "control.sqlite", reloj=reloj.ahora) as repo:
        compartida = PoliticaReintentos(
            cortesia=CortesiaPorDominio(),
            base_segundos=0.5,
            tope_segundos=10.0,
            presupuesto_segundos=60.0,
            reintentos_defecto=2,
        )
        conectores = [
            composicion.construir_fuente(
                repo.crear_origen(f"o-{tipo}", tipo, url="https://example.org"),
                repo,
                tamano_maximo=1024,
                reintentos=compartida,
            )
            for tipo in ("json_api", "ckan", "archivo_csv", "tabla_html")
        ]

        # la MISMA instancia viaja a todos y la cortesía que lleva dentro es una
        for conector in conectores:
            assert conector._reintentos is compartida
            assert compartida._cortesia is conector._cortesia
        # ckan la pasa también a su FuenteArchivo interna (resolución y descarga)
        assert conectores[1]._archivo._reintentos is compartida


def test_construir_app_arma_la_politica_con_los_valores_guardados(tmp_path, servidor_inestable):
    """Criterio 3 de B56: la política que `construir_app` arma nace de la `Configuracion`
    guardada (NFR6: nada en duro), no de los valores de fábrica. Se observa en el
    conector que construye el despachador para la primera ingesta: con
    `reintentos_default` subido a 3 en la BD, tres 503 seguidos se recuperan en el
    cuarto intento; con el valor sembrado (2) la ingesta quedaría en `error` ahí."""
    ruta_bd = tmp_path / "control" / "app.sqlite"
    with TestClient(composicion.construir_app(ruta_bd)):
        pass  # el lifespan siembra las claves con sus valores de fábrica

    with Repositorio(ruta_bd) as repo:
        repo.poner_configuracion(CLAVE_REINTENTOS_DEFECTO, "3")  # el sembrado fue 2
        repo.poner_configuracion(CLAVE_REINTENTO_BASE, "0.01")  # backoff breve en reloj real
        repo.poner_configuracion(CLAVE_RATE_LIMIT_POR_DOMINIO, "1000")  # cortesía sin espera
    servidor_inestable.fallos = 3

    with TestClient(composicion.construir_app(ruta_bd)) as cliente:
        alta = cliente.post(
            "/origenes", data=datos_alta(servidor_inestable.url), follow_redirects=False
        )
        assert alta.status_code == 303  # aceptada sin esperar a la extracción
    # al salir del context manager el apagado ya esperó a la ingesta aceptada

    assert servidor_inestable.recibidas == 4  # el intento y los 3 reintentos que manda la BD
    with Repositorio(ruta_bd) as repo:
        (origen,) = repo.origenes()
        ejecucion = repo.ultima_ejecucion_completada(origen.id)
        assert ejecucion is not None
        assert ejecucion.tipo == "manual"
        assert ejecucion.resultado == "ok_con_cambios"  # el cuarto intento publicó


def test_la_ruta_por_defecto_viene_del_entorno(monkeypatch, tmp_path):
    monkeypatch.setenv("INGESTA_BD", str(tmp_path / "otra" / "control.sqlite"))
    assert composicion.ruta_bd_por_defecto() == tmp_path / "otra" / "control.sqlite"

    monkeypatch.delenv("INGESTA_BD")
    assert composicion.ruta_bd_por_defecto() == Path("data/control.sqlite")


def test_importar_composicion_es_inerte_y_app_se_construye_al_pedirla(tmp_path, monkeypatch):
    """`import ingesta.composicion` no abre nada; `ingesta.composicion:app` (uvicorn) sí."""
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("INGESTA_BD", raising=False)

    especificacion = importlib.util.spec_from_file_location(
        "composicion_sonda", Path(composicion.__file__)
    )
    sonda = importlib.util.module_from_spec(especificacion)
    especificacion.loader.exec_module(sonda)  # lo que hace un `import` desde cero
    assert not (tmp_path / "data").exists()  # importar: sin ficheros, sin base

    with pytest.raises(AttributeError):
        _ = sonda.atributo_inexistente  # solo `app` se construye perezosamente

    # lo que uvicorn resuelve con `ingesta.composicion:app`: construir al pedir el atributo
    with TestClient(sonda.app) as cliente:
        assert cliente.get("/origenes").status_code == 200
    assert (tmp_path / "data" / "control.sqlite").exists()  # construir_app abrió el plano
    assert sin_hilos_de_fondo()  # y el apagado del ciclo de vida no deja hilos vivos


def test_el_alta_fallida_dispara_el_aviso_por_el_canal_de_f02(tmp_path, servidor_inestable):
    """B58 por la composición real: el disparo manual queda ensamblado con el
    `RepositorioAvisos` y el `NotificadorSilencioso` de F02 — una ingesta fallida abre el
    aviso ``fallo``, enlaza la ejecución como evidencia y la entrega queda registrada,
    sin convertir el alta (303) ni el apagado en fallo."""
    ruta_bd = tmp_path / "app.sqlite"
    with TestClient(composicion.construir_app(ruta_bd)):
        pass  # el lifespan siembra las claves de fábrica

    with Repositorio(ruta_bd) as repo:  # reloj real de la prueba: sin esperas largas
        repo.poner_configuracion(CLAVE_REINTENTO_BASE, "0.01")
        repo.poner_configuracion(CLAVE_RATE_LIMIT_POR_DOMINIO, "1000")
    servidor_inestable.fallos = 99  # todas fallan: la ingesta agota sus reintentos

    with TestClient(composicion.construir_app(ruta_bd)) as cliente:
        alta = cliente.post(
            "/origenes", data=datos_alta(servidor_inestable.url), follow_redirects=False
        )
        assert alta.status_code == 303  # el fallo de la ingesta no rompe el alta
    # al salir del context manager el apagado esperó la ingesta: el disparo ya corrió

    with Repositorio(ruta_bd) as repo:
        (origen,) = repo.origenes()
        ejecucion = repo.ultima_ejecucion_completada(origen.id)
        assert ejecucion is not None
        assert ejecucion.resultado == "error"  # conservado: el disparo no lo toca
        fila = repo.conexion.execute(
            "SELECT categoria, ejecucion_id, cerrado_en, estado_entrega FROM aviso"
        ).fetchone()
        assert fila is not None
        assert fila["categoria"] == "fallo"
        assert fila["ejecucion_id"] == ejecucion.id  # la evidencia enlazada
        assert fila["cerrado_en"] is None  # abierto: un aviso basta hasta recuperarse
        assert fila["estado_entrega"] == "entregado"  # canal de F02: la entidad persistida


def test_el_programador_real_comparte_el_puerto_de_avisos_del_disparo(tmp_path):
    """El disparo programado usa el MISMO adaptador y notificador que el manual: la regla
    común de B58 es una sola, y las dependencias que el lifespan registra los llevan."""
    with TestClient(composicion.construir_app(tmp_path / "app.sqlite")):
        dependencias = dependencias_registradas(composicion.CLAVE_DEPENDENCIAS)
        assert isinstance(dependencias.avisos, RepositorioAvisos)
        assert isinstance(dependencias.notificador, composicion.NotificadorSilencioso)
    assert sin_hilos_de_fondo()
