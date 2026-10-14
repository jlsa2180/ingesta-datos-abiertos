# Reglas puras del núcleo de avisos (B54): categorías cerradas, derivación de la
# categoría estructural, DTO inmutable y entrega reintentable con un notificador falso
# (sin SQL, sin proceso ni salida externa). La persistencia real se prueba en
# tests/integracion/test_puerto_avisos.py.

import dataclasses
from dataclasses import dataclass, field, replace
from datetime import UTC, datetime

import pytest

from ingesta.catalogo import (
    CATEGORIAS_AVISO,
    ESTADOS_ENTREGA,
    AvisoConsulta,
    ErrorAviso,
    Notificador,
    categoria_de_fallo,
    entregar_pendientes,
    validar_categoria,
)

MOMENTO = datetime(2026, 1, 1, tzinfo=UTC)


def un_aviso(**cambios) -> AvisoConsulta:
    """Un AvisoConsulta de prueba con defaults razonables y los cambios que se pidan."""
    base = dict(
        id="aviso-1",
        origen_id="origen-1",
        categoria="fallo",
        detalle=None,
        ejecucion_id=None,
        primera_ocurrencia=MOMENTO,
        ultima_ocurrencia=MOMENTO,
        ocurrencias=1,
        cerrado_en=None,
        estado_entrega="pendiente",
        intentos_entrega=0,
        ultimo_intento_entrega=None,
    )
    base.update(cambios)
    return AvisoConsulta(**base)


class NotificadorFalso:
    """Canal de prueba: falla las primeras N entregas y registra las que completó."""

    def __init__(self, fallos: int = 0) -> None:
        self.fallos_restantes = fallos
        self.entregados: list[str] = []

    def entregar(self, aviso: AvisoConsulta) -> None:
        if self.fallos_restantes > 0:
            self.fallos_restantes -= 1
            raise RuntimeError("el canal de prueba está caído")
        self.entregados.append(aviso.id)


@dataclass
class PuertoEnMemoria:
    """Doble mínimo del PuertoAvisos: solo lo que `entregar_pendientes` consume."""

    pendientes: list[AvisoConsulta] = field(default_factory=list)

    def pendientes_de_entrega(self) -> list[AvisoConsulta]:
        return list(self.pendientes)

    def registrar_intento_entrega(self, aviso_id: str, *, entregado: bool) -> AvisoConsulta:
        aviso = next(a for a in self.pendientes if a.id == aviso_id)
        actualizado = replace(
            aviso,
            estado_entrega="entregado" if entregado else "fallida",
            intentos_entrega=aviso.intentos_entrega + 1,
        )
        self.pendientes[self.pendientes.index(aviso)] = actualizado
        return actualizado


def test_las_categorias_son_cerradas_y_la_recuperacion_no_es_una_de_ellas():
    assert CATEGORIAS_AVISO == ("fallo", "rotura_estructural", "retraso")
    assert ESTADOS_ENTREGA == ("pendiente", "entregado", "fallida")


@pytest.mark.parametrize("categoria", ["recuperacion", "error", "aviso", "", "FALLO"])
def test_una_categoria_fuera_del_conjunto_se_rechaza_con_codigo_estable(categoria):
    with pytest.raises(ErrorAviso) as error:
        validar_categoria(categoria)
    assert error.value.codigo == "avisos_error_categoria"
    assert error.value.parametros == {"categoria": categoria}
    assert isinstance(error.value, ValueError)


@pytest.mark.parametrize(
    ("detalle", "esperada"),
    [
        ("ErrorEstructura: la cabecera cambió", "rotura_estructural"),
        ("ErrorEstructura:", "rotura_estructural"),
        ("", "fallo"),  # la entrada vacía es un fallo genérico (criterio 1 de B54)
        (None, "fallo"),
        ("entrada vacía: la tabla no trajo filas", "fallo"),
        ("xErrorEstructura: impostor", "fallo"),  # nunca por subcadena…
        ("algo previo ErrorEstructura: interior", "fallo"),  # …ni fuera del inicio
    ],
)
def test_la_rotura_estructural_solo_la_marca_el_prefijo_exacto(detalle, esperada):
    assert categoria_de_fallo(detalle) == esperada


def test_el_dto_de_consulta_es_inmutable():
    with pytest.raises(dataclasses.FrozenInstanceError):
        un_aviso().categoria = "retraso"


def test_el_notificador_falso_cumple_el_protocolo():
    assert isinstance(NotificadorFalso(), Notificador)


def test_entregar_pendientes_registra_la_entrega_y_el_doble_cumple_el_puerto():
    puerto = PuertoEnMemoria(pendientes=[un_aviso()])
    (actualizado,) = entregar_pendientes(puerto, NotificadorFalso())
    assert actualizado.estado_entrega == "entregado"
    assert actualizado.intentos_entrega == 1
    assert puerto.pendientes[0].estado_entrega == "entregado"


def test_el_fallo_del_notificador_no_se_propaga_y_deja_el_aviso_para_reintento():
    puerto = PuertoEnMemoria(pendientes=[un_aviso(id="a"), un_aviso(id="b")])
    notificador = NotificadorFalso(fallos=1)  # falla solo el primero: el orden no rompe al segundo

    (primero, segundo) = entregar_pendientes(puerto, notificador)

    assert primero.estado_entrega == "fallida"  # pendiente de reintento, no perdido
    assert primero.intentos_entrega == 1
    assert segundo.estado_entrega == "entregado"
    assert notificador.entregados == ["b"]


def test_el_reintento_completa_la_entrega_que_habia_fallado():
    puerto = PuertoEnMemoria(pendientes=[un_aviso()])
    entregar_pendientes(puerto, NotificadorFalso(fallos=1))

    (reintentado,) = entregar_pendientes(puerto, NotificadorFalso())

    assert reintentado.estado_entrega == "entregado"
    assert reintentado.intentos_entrega == 2  # cuenta los intentos, no los éxitos


def test_entregar_pendientes_sin_pendientes_no_hace_nada():
    assert entregar_pendientes(PuertoEnMemoria(), NotificadorFalso()) == ()
