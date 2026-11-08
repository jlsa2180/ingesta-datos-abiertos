# La regla común de B58 (`disparar_avisos`): traduce el resultado YA persistido de una
# ejecución a transiciones del `PuertoAvisos` de B54 y entrega los pendientes, sin que
# ningún fallo del propio puerto altere el resultado cerrado (criterios 1 y 2 de B58).
# Doble del puerto con fallo inyectable por método: aquí no hace falta SQLite real.

import sqlite3
from datetime import UTC, datetime
from types import SimpleNamespace

import pytest

from ingesta.almacenamiento import EjecucionRegistro
from ingesta.nucleo import disparar_avisos

METODOS_DEL_PUERTO = (
    "registrar_fallo",
    "registrar_recuperacion",
    "pendientes_de_entrega",
    "registrar_intento_entrega",
)


class PuertoAvisosDoble:
    """Registra las transiciones y puede fallar en UN método como con SQLite bloqueada."""

    def __init__(self, fallo_en: str | None = None) -> None:
        self.fallo_en = fallo_en
        self.fallos: list[tuple[str, str, str | None, str | None]] = []
        self.recuperaciones: list[tuple[str, str]] = []
        self.intentos: list[tuple[str, bool]] = []
        self.pendientes: list[SimpleNamespace] = []

    def _romper_si_toca(self, metodo: str) -> None:
        if metodo == self.fallo_en:
            raise sqlite3.OperationalError("database is locked")

    def registrar_fallo(self, origen_id, categoria, *, detalle=None, ejecucion_id=None):
        self._romper_si_toca("registrar_fallo")
        self.fallos.append((origen_id, categoria, detalle, ejecucion_id))

    def registrar_recuperacion(self, origen_id, categoria):
        self._romper_si_toca("registrar_recuperacion")
        self.recuperaciones.append((origen_id, categoria))

    def pendientes_de_entrega(self):
        self._romper_si_toca("pendientes_de_entrega")
        return list(self.pendientes)

    def registrar_intento_entrega(self, aviso_id, *, entregado):
        self._romper_si_toca("registrar_intento_entrega")
        self.intentos.append((aviso_id, entregado))


class NotificadorDoble:
    """Canal de prueba: falla las primeras N entregas y registra las que completó."""

    def __init__(self, fallos: int = 0) -> None:
        self.fallos_restantes = fallos
        self.entregados: list[str] = []

    def entregar(self, aviso) -> None:
        if self.fallos_restantes > 0:
            self.fallos_restantes -= 1
            raise RuntimeError("el canal de prueba está caído")
        self.entregados.append(aviso.id)


def resumen(resultado: str, detalle_error: str | None = None) -> SimpleNamespace:
    """Una ejecución ya cerrada: `disparar_avisos` solo lee su resultado persistido."""
    return SimpleNamespace(
        ejecucion=EjecucionRegistro(
            id="ejec-1",
            origen_id="orig-1",
            tipo="manual",
            iniciada=datetime(2026, 1, 1, tzinfo=UTC),
            terminada=datetime(2026, 1, 1, 0, 0, 5, tzinfo=UTC),
            duracion_ms=5000,
            resultado=resultado,
            detalle_error=detalle_error,
            filas_nuevas=None,
            filas_cambiadas=None,
            filas_eliminadas=None,
        )
    )


def test_un_error_registra_fallo_con_la_categoria_del_detalle():
    puerto = PuertoAvisosDoble()

    disparar_avisos(resumen("error", "RuntimeError: boom"), puerto, NotificadorDoble())

    assert puerto.fallos == [("orig-1", "fallo", "RuntimeError: boom", "ejec-1")]
    assert puerto.recuperaciones == []


def test_un_error_estructural_registra_rotura_estructural():
    puerto = PuertoAvisosDoble()

    disparar_avisos(
        resumen("error", "ErrorEstructura: la cabecera cambió"), puerto, NotificadorDoble()
    )

    assert puerto.fallos[0][1] == "rotura_estructural"  # solo el prefijo exacto (B54)


@pytest.mark.parametrize("resultado", ["ok_sin_cambios", "ok_con_cambios"])
def test_una_ejecucion_correcta_cierra_fallo_rotura_y_retraso(resultado):
    puerto = PuertoAvisosDoble()

    disparar_avisos(resumen(resultado), puerto, NotificadorDoble())

    # la recuperación cierra una sola vez cada categoría abierta de fallo (en B54
    # `registrar_recuperacion` sin aviso abierto es no-op); desde B60 la ejecución a
    # tiempo también cierra `retraso`: es la renovación de la evidencia de cadencia
    assert puerto.recuperaciones == [
        ("orig-1", "fallo"),
        ("orig-1", "rotura_estructural"),
        ("orig-1", "retraso"),
    ]
    assert puerto.fallos == []


def test_tras_la_transicion_entrega_los_pendientes_con_el_notificador():
    puerto = PuertoAvisosDoble()
    puerto.pendientes = [SimpleNamespace(id="aviso-1")]
    notificador = NotificadorDoble()

    disparar_avisos(resumen("ok_sin_cambios"), puerto, notificador)

    assert notificador.entregados == ["aviso-1"]
    assert puerto.intentos == [("aviso-1", True)]


def test_el_fallo_del_notificador_no_propaga_y_deja_el_intento_registrado():
    puerto = PuertoAvisosDoble()
    puerto.pendientes = [SimpleNamespace(id="aviso-1")]

    disparar_avisos(resumen("error", "RuntimeError: boom"), puerto, NotificadorDoble(fallos=1))

    assert puerto.intentos == [("aviso-1", False)]  # `entregar_pendientes` lo absorbe (B54)


@pytest.mark.parametrize("metodo", METODOS_DEL_PUERTO)
@pytest.mark.parametrize("resultado", ["ok_con_cambios", "error"])
def test_un_fallo_del_puerto_no_altera_el_resultado_ni_escapa(metodo, resultado):
    """Criterio 2 de B58: SQLite bloqueada en cualquier método del puerto —consulta de
    pendientes o registro del intento incluidos— deja la ejecución como estaba."""
    puerto = PuertoAvisosDoble(fallo_en=metodo)
    puerto.pendientes = [SimpleNamespace(id="aviso-1")]
    cierre = resumen(resultado, "RuntimeError: boom" if resultado == "error" else None)

    disparar_avisos(cierre, puerto, NotificadorDoble())  # no lanza

    assert cierre.ejecucion.resultado == resultado  # el resultado cerrado se conserva


def test_sin_puerto_o_sin_notificador_no_hay_disparo():
    puerto = PuertoAvisosDoble()

    disparar_avisos(resumen("error", "RuntimeError: boom"), None, NotificadorDoble())
    disparar_avisos(resumen("error", "RuntimeError: boom"), puerto, None)

    assert (puerto.fallos, puerto.recuperaciones, puerto.intentos) == ([], [], [])
