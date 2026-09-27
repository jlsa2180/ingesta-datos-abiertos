# Despachador (B23, criterio 5): como máximo una ejecución simultánea por origen, cierre
# ordenado y aislamiento de fallos. Sin SQLite real: un `Repositorio` falso basta porque lo
# único que le pide el despachador es `origen(id)` y `close()`.

import threading
import time
from dataclasses import dataclass, field
from types import SimpleNamespace

import pytest

from ingesta.nucleo import Despachador


@dataclass(frozen=True)
class OrigenFalso:
    id: str
    clave: tuple[str, ...] = field(default_factory=tuple)


class RepositorioFalso:
    """Lo mínimo que ``ejecutar_ingesta`` necesita para cerrar en ``error`` sin red ni SQL.

    Las pruebas del despachador no verifican la ingesta en sí (ya la cubre
    ``tests/unit`` y ``tests/e2e`` del núcleo): les basta con una ``Fuente`` que no
    devuelva filas, así ``ejecutar_ingesta`` cierra por la política de "entrada vacía"
    sin tocar destino ni publicar nada.
    """

    def __init__(self, origen: OrigenFalso) -> None:
        self._origen = origen
        self.cerrado = False
        self._contador = 0

    def origen(self, origen_id: str) -> OrigenFalso:
        assert origen_id == self._origen.id
        return self._origen

    def estado_fila(self, origen_id: str) -> dict:
        return {}

    def iniciar_ejecucion(self, origen_id: str, tipo: str = "manual"):
        self._contador += 1
        return SimpleNamespace(id=f"ejecucion-{self._contador}")

    def cerrar_ejecucion(self, ejecucion_id, resultado, **kwargs):
        return SimpleNamespace(id=ejecucion_id, resultado=resultado)

    def close(self) -> None:
        self.cerrado = True


class FuenteBloqueante:
    def __init__(self, evento: threading.Event) -> None:
        self.evento = evento
        self.veces_leida = 0

    def leer(self, origen):
        self.veces_leida += 1
        assert self.evento.wait(timeout=5)
        return []  # entrada vacía: ejecutar_ingesta cierra en error sin publicar nada


@pytest.fixture
def origen() -> OrigenFalso:
    return OrigenFalso(id="o1")


def test_despachar_devuelve_true_y_no_bloquea_al_llamador(origen):
    evento = threading.Event()
    fuente = FuenteBloqueante(evento)
    despachador = Despachador(
        repositorio_fabrica=lambda: RepositorioFalso(origen),
        factoria_fuentes=lambda o, repo: fuente,
    )
    inicio = time.monotonic()
    aceptado = despachador.despachar(origen.id)
    transcurrido = time.monotonic() - inicio
    assert aceptado is True
    assert transcurrido < 1.0, "despachar() no debe esperar a que la extracción termine"
    evento.set()
    despachador.cerrar()


def test_una_segunda_ejecucion_del_mismo_origen_se_rechaza_mientras_la_primera_sigue(origen):
    evento = threading.Event()
    fuente = FuenteBloqueante(evento)
    despachador = Despachador(
        repositorio_fabrica=lambda: RepositorioFalso(origen),
        factoria_fuentes=lambda o, repo: fuente,
    )
    assert despachador.despachar(origen.id) is True
    assert despachador.en_curso(origen.id) is True
    assert despachador.despachar(origen.id) is False  # ya hay una en curso: no se encola otra
    assert fuente.veces_leida == 1
    evento.set()
    despachador.cerrar()
    assert despachador.en_curso(origen.id) is False


def test_tras_terminar_una_ejecucion_se_puede_despachar_otra_del_mismo_origen(origen):
    evento = threading.Event()
    evento.set()  # esta vez no bloquea: la primera ejecución termina enseguida
    fuente = FuenteBloqueante(evento)
    despachador = Despachador(
        repositorio_fabrica=lambda: RepositorioFalso(origen),
        factoria_fuentes=lambda o, repo: fuente,
    )
    assert despachador.despachar(origen.id) is True
    despachador.cerrar()  # espera a que termine antes de devolver
    assert despachador.en_curso(origen.id) is False
    assert fuente.veces_leida == 1


def test_cerrar_espera_a_que_la_ejecucion_en_curso_termine(origen):
    evento = threading.Event()
    fuente = FuenteBloqueante(evento)
    despachador = Despachador(
        repositorio_fabrica=lambda: RepositorioFalso(origen),
        factoria_fuentes=lambda o, repo: fuente,
    )
    despachador.despachar(origen.id)

    def liberar_pronto():
        time.sleep(0.05)
        evento.set()

    threading.Thread(target=liberar_pronto).start()
    despachador.cerrar()  # no debe volver antes de que `evento` se libere
    assert evento.is_set()


def test_un_fallo_al_abrir_el_repositorio_no_deja_el_origen_marcado_como_en_curso(origen):
    def fabrica_rota():
        raise RuntimeError("plano de control no disponible")

    despachador = Despachador(repositorio_fabrica=fabrica_rota, factoria_fuentes=lambda o, r: None)
    despachador.despachar(origen.id)
    despachador.cerrar()
    assert despachador.en_curso(origen.id) is False
