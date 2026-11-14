# Despachador (B23, criterio 5): como máximo una ejecución simultánea por origen, cierre
# ordenado y aislamiento de fallos. Desde B58 también el disparo manual de avisos tras la
# ingesta. Sin SQLite real: un `Repositorio` falso basta porque lo único que le pide el
# despachador es `origen(id)` y `close()`.

import sqlite3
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
    sin tocar destino ni publicar nada. Registra los cierres para que B58 pueda probar
    que el disparo de avisos no altera el resultado ni provoca un segundo cierre.
    """

    def __init__(self, origen: OrigenFalso) -> None:
        self._origen = origen
        self.cerrado = False
        self._contador = 0
        self.cierres: list[tuple[str, str, str | None]] = []

    def origen(self, origen_id: str) -> OrigenFalso:
        assert origen_id == self._origen.id
        return self._origen

    def estado_fila(self, origen_id: str) -> dict:
        return {}

    def iniciar_ejecucion(self, origen_id: str, tipo: str = "manual"):
        self._contador += 1
        return SimpleNamespace(id=f"ejecucion-{self._contador}")

    def cerrar_ejecucion(self, ejecucion_id, resultado, **kwargs):
        self.cierres.append((ejecucion_id, resultado, kwargs.get("detalle_error")))
        return SimpleNamespace(
            id=ejecucion_id,
            origen_id=self._origen.id,
            resultado=resultado,
            detalle_error=kwargs.get("detalle_error"),
        )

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


# -- disparo manual de avisos (B58) --------------------------------------------------------


class PuertoAvisosDoble:
    """Doble de ``PuertoAvisos`` que registra las transiciones; puede fallar en un método
    como con SQLite bloqueada (criterio 2 de B58). ``invocaciones`` cuenta cada llamada
    ANTES de romper (espía de B61) y ``pendientes`` lleva uno, para que la entrega haga
    alcanzable `registrar_intento_entrega`."""

    def __init__(self, fallo_en: str | None = None) -> None:
        self.fallo_en = fallo_en
        self.invocaciones: dict[str, int] = dict.fromkeys(
            (
                "registrar_fallo",
                "registrar_recuperacion",
                "pendientes_de_entrega",
                "registrar_intento_entrega",
            ),
            0,
        )
        self.fallos: list[tuple[str, str, str | None, str]] = []
        self.pendientes = [SimpleNamespace(id="aviso-pendiente")]

    def _romper_si_toca(self, metodo: str) -> None:
        if metodo == self.fallo_en:
            raise sqlite3.OperationalError("database is locked")

    def registrar_fallo(self, origen_id, categoria, *, detalle=None, ejecucion_id=None):
        self.invocaciones["registrar_fallo"] += 1
        self._romper_si_toca("registrar_fallo")
        self.fallos.append((origen_id, categoria, detalle, ejecucion_id))

    def registrar_recuperacion(self, origen_id, categoria):
        self.invocaciones["registrar_recuperacion"] += 1
        self._romper_si_toca("registrar_recuperacion")

    def pendientes_de_entrega(self):
        self.invocaciones["pendientes_de_entrega"] += 1
        self._romper_si_toca("pendientes_de_entrega")
        return list(self.pendientes)

    def registrar_intento_entrega(self, aviso_id, *, entregado):
        self.invocaciones["registrar_intento_entrega"] += 1
        self._romper_si_toca("registrar_intento_entrega")


class NotificadorNulo:
    def entregar(self, aviso) -> None:
        return None


def test_el_disparo_manual_registra_el_aviso_del_fallo_de_la_ingesta(origen):
    evento = threading.Event()
    evento.set()  # la fuente devuelve enseguida una entrada vacía: la ingesta va a error
    repositorio = RepositorioFalso(origen)
    puerto = PuertoAvisosDoble()
    despachador = Despachador(
        repositorio_fabrica=lambda: repositorio,
        factoria_fuentes=lambda o, repo: FuenteBloqueante(evento),
        avisos=puerto,
        notificador=NotificadorNulo(),
    )

    despachador.despachar(origen.id)
    despachador.cerrar()  # espera la tarea: el disparo ya corrió

    (fallo,) = puerto.fallos
    assert fallo[0] == origen.id
    assert fallo[1] == "fallo"  # la entrada vacía no es un error estructural
    assert fallo[2] is not None and fallo[2].startswith("entrada vacía")
    assert fallo[3] == "ejecucion-1"  # la evidencia enlaza la ejecución que falló


# Solo métodos ALCANZABLES en el disparo manual (refuerzo de B61 sobre los hallazgos 1-2
# de la ronda 1 de B58): la ingesta de estas pruebas siempre cierra en ``error`` y la
# regla jamás llama a `registrar_recuperacion` por ese camino. Con un pendiente en el
# doble, `pendientes_de_entrega` y `registrar_intento_entrega` sí son alcanzables.
METODOS_ALCANZABLES = [
    "registrar_fallo",
    "pendientes_de_entrega",
    "registrar_intento_entrega",
]


@pytest.mark.parametrize("metodo", METODOS_ALCANZABLES)
def test_un_fallo_del_puerto_al_disparar_conserva_el_error_y_no_cierra_dos_veces(origen, metodo):
    """Criterio 2 de B58 en el disparo manual: SQLite bloqueada en el puerto no cambia el
    ``error`` ya persistido, no provoca un segundo cierre ni escapa como fallo."""
    evento = threading.Event()
    evento.set()
    repositorio = RepositorioFalso(origen)
    puerto = PuertoAvisosDoble(fallo_en=metodo)
    despachador = Despachador(
        repositorio_fabrica=lambda: repositorio,
        factoria_fuentes=lambda o, repo: FuenteBloqueante(evento),
        avisos=puerto,
        notificador=NotificadorNulo(),
    )

    despachador.despachar(origen.id)
    despachador.cerrar()  # la barrera del cierre: si el disparo lanzara, ya habría fallado

    assert len(repositorio.cierres) == 1  # un único cierre: el disparo no reabre la ejecución
    (identidad, resultado, detalle) = repositorio.cierres[0]
    assert (identidad, resultado) == ("ejecucion-1", "error")  # el error original se conserva
    assert detalle is not None and detalle.startswith("entrada vacía")
    assert puerto.invocaciones[metodo] >= 1  # el método roto fue invocado: nada pasa en vacío
