# E2E de B23 (criterios 5 y 7): alta manual real por HTTP con el `Despachador` real de
# nucleo, una `Fuente` que lee un fixture local pero se queda bloqueada hasta que la
# prueba la libera. Comprueba que la petición HTTP no espera a esa extracción, que el
# despachador libera la ejecución al terminar y que el listado ve el estado persistido.

import json
import threading
from pathlib import Path

from fastapi.testclient import TestClient

from ingesta.almacenamiento import (
    Repositorio,
    RepositorioAvisos,
    RepositorioCarpetas,
    RepositorioEjecuciones,
    RepositorioOrigenes,
)
from ingesta.nucleo import Despachador
from ingesta.web import crear_app

FIXTURE = Path(__file__).parent.parent / "fixtures" / "web_origenes" / "filas.json"

DATOS_ALTA = {
    "nombre": "Población",
    "descripcion": "",
    "tipo": "json_api",
    "url": "https://example.org/api",
    "configuracion_extraccion": "{}",
    "clave": "pais,indicador",
    "politica_versiones": "solo_ultima",
    "destino_tipo": "sqlite_interna",
    "destino_carpeta": "",
}


class FuenteFixtureBloqueada:
    """Lee un fixture local, pero no vuelve hasta que la prueba libera ``evento``.

    Simula una extracción lenta (red real, en producción) sin tocar la red: el
    despachador debe seguir sin bloquear la respuesta HTTP mientras esto está esperando.
    """

    def __init__(self, evento: threading.Event) -> None:
        self._evento = evento

    def leer(self, origen):
        liberada = self._evento.wait(timeout=5)
        assert liberada, "la prueba no liberó la fuente a tiempo: el despachador se colgó"
        return json.loads(FIXTURE.read_text(encoding="utf-8"))


def test_alta_no_bloquea_la_respuesta_y_el_listado_ve_el_estado_tras_liberar(tmp_path):
    ruta_bd = tmp_path / "control.sqlite"
    with Repositorio(ruta_bd) as arranque:
        # aplica migraciones, siembra el destino sqlite_interna por defecto y fija la
        # retención (NFR6): sin ella `publicar_version` no sabría cuántas versiones guardar
        arranque.poner_configuracion("versiones_max", "5")

    evento = threading.Event()
    despachador = Despachador(
        repositorio_fabrica=lambda: Repositorio(ruta_bd),
        factoria_fuentes=lambda origen, repo: FuenteFixtureBloqueada(evento),
    )
    origenes = RepositorioOrigenes(lambda: Repositorio(ruta_bd))
    app = crear_app(
        origenes=origenes,
        ejecuciones=RepositorioEjecuciones(lambda: Repositorio(ruta_bd)),
        carpetas=RepositorioCarpetas(lambda: Repositorio(ruta_bd)),
        despachador=despachador,
        avisos=RepositorioAvisos(lambda: Repositorio(ruta_bd)),
    )

    try:
        with TestClient(app) as client:
            respuesta = client.post("/origenes", data=DATOS_ALTA, follow_redirects=False)
            assert respuesta.status_code == 303, "el alta válida debe redirigir, no fallar"

            # la petición ya volvió: la extracción sigue bloqueada en `evento.wait()`, así
            # que el listado todavía no puede ver una ejecución terminada.
            (pendiente,) = origenes.listar()
            assert pendiente.estado == "nunca_ejecutado"

            evento.set()
            despachador.cerrar()  # cierre ordenado: espera a que la ejecución en curso termine

            (terminado,) = origenes.listar()
            assert terminado.id == pendiente.id
            assert terminado.estado == "ok_con_cambios"
    finally:
        if not evento.is_set():
            evento.set()  # red de seguridad: no dejar un hilo esperando si algo falló antes
