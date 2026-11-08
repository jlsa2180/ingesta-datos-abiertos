# Núcleo persistente de avisos de fallo y recuperación (B54, INTF-catalogo-avisos): DTOs
# inmutables, categorías cerradas, deduplicación por transición y entrega reintentable,
# sin SQL ni HTTP. `almacenamiento` lo implementa sobre el plano de control; desde B58 el
# disparo vive en `nucleo` (`disparar_avisos`); desde B60 la vigilancia de cadencia
# (`vigilar_retrasos`) traduce la salud YA calculada a transiciones de `retraso`; la
# presentación web es B61.

import logging
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import datetime
from typing import Protocol, runtime_checkable

from .origenes import SaludOrigen, es_error_estructural

REGISTRO = logging.getLogger(__name__)

# Categorías cerradas de aviso (criterio 1 de B54): la recuperación NO es una cuarta
# categoría — cierra el aviso abierto y queda registrada en él.
CATEGORIAS_AVISO = ("fallo", "rotura_estructural", "retraso")

# Estado de entrega del aviso (criterios 2-3 de B54): "fallida" es el pendiente de
# reintento (hay intentos sin éxito); vive en la misma persistencia del aviso, sin cola
# ni migración separadas.
ESTADOS_ENTREGA = ("pendiente", "entregado", "fallida")


class ErrorAviso(ValueError):
    """Un aviso no admite el valor recibido; ``codigo`` explica cuál fue el motivo.

    No transporta texto de usuario: ``codigo`` es una clave estable de los catálogos i18n
    (como `ErrorAltaOrigen`), así ni `catalogo` ni `almacenamiento` conocen idioma alguno.
    Se lanza siempre antes de escribir nada.
    """

    def __init__(self, codigo: str, /, **parametros: str) -> None:
        super().__init__(codigo)
        self.codigo = codigo
        self.parametros: dict[str, str] = {clave: str(valor) for clave, valor in parametros.items()}


@dataclass(frozen=True)
class AvisoConsulta:
    """Un aviso persistido, listo para consultar: nada de filas SQL ni tipos de `almacenamiento`.

    ``ocurrencias`` cuenta las repeticiones absorbidas por el aviso abierto (deduplicación
    por transición: una por episodio de (origen, categoría), no una por fallo);
    ``primera_ocurrencia``/``ultima_ocurrencia`` delimitan el episodio. ``cerrado_en`` es
    el registro de la recuperación (``None`` mientras el aviso sigue abierto): la
    recuperación cierra una sola vez, no es una categoría aparte. ``ejecucion_id`` enlaza
    la evidencia de la OCURRENCIA más reciente (la ejecución que falló o detectó el
    retraso) y ``detalle`` es su evidencia mínima YA saneada por `detalle_error_seguro`
    al persistir (sin credenciales, URLs con secretos ni filas de datos). La entrega es
    reintentable: ``estado_entrega`` es uno de `ESTADOS_ENTREGA` — "fallida" significa
    pendiente de reintento — con su contador de intentos y su último instante.
    """

    id: str
    origen_id: str
    categoria: str
    detalle: str | None
    ejecucion_id: str | None
    primera_ocurrencia: datetime
    ultima_ocurrencia: datetime
    ocurrencias: int
    cerrado_en: datetime | None
    estado_entrega: str
    intentos_entrega: int
    ultimo_intento_entrega: datetime | None


@runtime_checkable
class PuertoAvisos(Protocol):
    """El núcleo persistente de avisos (INTF-catalogo-avisos) que nucleo dispara desde B58.

    `almacenamiento` lo implementa sobre el plano de control con su migración propia:
    ``registrar_fallo`` abre un aviso por (origen, categoría) o absorbe la repetición en
    el abierto (actualiza última ocurrencia y contador; sin reaviso mientras continúe
    abierto); ``registrar_recuperacion`` cierra UNA vez el aviso abierto —sin aviso
    abierto no hay recuperación que registrar— y el cierre queda registrado. La evidencia
    que entra por ``detalle`` se sanea con `detalle_error_seguro` ANTES de persistirla.
    """

    def registrar_fallo(
        self,
        origen_id: str,
        categoria: str,
        *,
        detalle: str | None = None,
        ejecucion_id: str | None = None,
    ) -> AvisoConsulta: ...

    def registrar_recuperacion(self, origen_id: str, categoria: str) -> AvisoConsulta | None: ...

    def avisos(self, origen_id: str | None = None) -> list[AvisoConsulta]: ...

    def pendientes_de_entrega(self) -> list[AvisoConsulta]: ...

    def registrar_intento_entrega(self, aviso_id: str, *, entregado: bool) -> AvisoConsulta: ...


@runtime_checkable
class Notificador(Protocol):
    """El canal que recibe un aviso al entregarse; la composición inyecta el real (B58).

    Solo modela la entrega para que su fallo se pueda registrar y reintentar (criterio 2
    de B54): esta tarjeta no añade proceso, red ni salida externa alguna.
    """

    def entregar(self, aviso: AvisoConsulta) -> None: ...


def validar_categoria(categoria: str) -> str:
    """Rechaza cualquier categoría fuera del conjunto cerrado (código i18n estable)."""
    if categoria not in CATEGORIAS_AVISO:
        raise ErrorAviso("avisos_error_categoria", categoria=str(categoria))
    return categoria


def categoria_de_fallo(detalle_error: str | None) -> str:
    """La categoría cerrada de un fallo de ejecución según su detalle (criterio 1 de B54).

    `rotura_estructural` SOLO con el prefijo exacto ``ErrorEstructura:`` al inicio
    (CONTRACT-error-estructura, vía `es_error_estructural`); la entrada vacía y cualquier
    otro error son `fallo` genérico. `retraso` no sale de aquí: lo dispara la vigilancia
    de cadencia (B60) con su categoría explícita.
    """
    return "rotura_estructural" if es_error_estructural(detalle_error) else "fallo"


def entregar_pendientes(
    puerto: PuertoAvisos, notificador: Notificador
) -> tuple[AvisoConsulta, ...]:
    """Entrega los avisos pendientes, incluidos los ``fallida`` (reintento), y los registra.

    Un fallo del notificador NO se propaga: el intento queda registrado en la misma
    persistencia del aviso y este pasa a ``fallida`` (pendiente de reintento), de modo que
    fallar la entrega nunca convierte una ejecución correcta en ``error`` ni pierde el
    aviso (criterio 3 de B54). Devuelve los avisos tras su último intento, en el orden en
    que se intentaron. La llama el disparo de `nucleo` (B58) tras cada transición; los
    ``fallida`` se reintentan en invocaciones sucesivas, sin tope global (F02).
    """
    actualizados: list[AvisoConsulta] = []
    for aviso in puerto.pendientes_de_entrega():
        try:
            notificador.entregar(aviso)
        except Exception:
            entregado = False
        else:
            entregado = True
        actualizados.append(puerto.registrar_intento_entrega(aviso.id, entregado=entregado))
    return tuple(actualizados)


def vigilar_retrasos(
    saludes: Iterable[SaludOrigen],
    puerto_avisos: PuertoAvisos | None,
    notificador: Notificador | None,
) -> None:
    """La regla de vigilancia de cadencia (B60, criterio 4): traduce la salud YA calculada
    a transiciones del `PuertoAvisos` de B54, con el mismo aislamiento que la regla de
    disparo de B58 (`disparar_avisos`): JAMÁS lanza ni altera la salud que el llamador
    calculó, así que un fallo del puerto —SQLite bloqueada incluida— queda en el log y no
    impide devolverla.

    Por cada origen: ``retrasado`` registra ``retraso`` (``registrar_fallo`` abre un único
    aviso por episodio y absorbe las repeticiones mientras persista: deduplicación de
    B54, sin reaviso) y cualquier otro estado cierra una sola vez el episodio abierto
    (``registrar_recuperacion`` sin aviso abierto es no-op): cubre la ejecución a tiempo,
    la reprogramación y la pausa, que dejan de ser ``retrasado`` al momento. Sin
    ejecución que enlazar, la evidencia del aviso es mínima (``detalle``/``ejecucion_id``
    ausentes): el retraso se consulta donde ya vive la salud. Después entrega los
    pendientes con ``entregar_pendientes``. Sin puerto o sin notificador inyectados no
    hay vigilancia (composiciones mínimas y pruebas).
    """
    if puerto_avisos is None or notificador is None:
        return
    try:
        for salud in saludes:
            if salud.estado == "retrasado":
                puerto_avisos.registrar_fallo(salud.origen_id, "retraso")
            else:
                puerto_avisos.registrar_recuperacion(salud.origen_id, "retraso")
        entregar_pendientes(puerto_avisos, notificador)
    except Exception:
        REGISTRO.exception(
            "La vigilancia de retrasos falló tras calcular la salud; la salud calculada "
            "se devuelve igual",
        )
