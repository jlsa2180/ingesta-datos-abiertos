# Puerto del historial de rutas: tipos inmutables, validación del contexto y protocolo de cambio.

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime
from typing import TYPE_CHECKING, Protocol, runtime_checkable

if TYPE_CHECKING:
    from ingesta.almacenamiento.modelos import CampoRegistro

ORIGENES_CAMBIO = ("manual", "importacion", "sistema")


@dataclass(frozen=True)
class EventoRutaExtraccion:
    """Un evento inmutable del historial de ``Campo.ruta_extraccion``.

    Registro público del puerto: se entrega como consulta y nunca como fila SQL.
    ``ruta_anterior`` y ``ruta_nueva`` son anulables (alta sin ruta declarada y retirada
    de la ruta); el resto de campos no los escribe nadie tras el anexo
    (CONTRACT-historial-rutas-atomico).
    """

    id: str
    campo_id: str
    origen_id: str
    ruta_anterior: str | None
    ruta_nueva: str | None
    fecha: datetime
    actor: str
    motivacion: str
    origen_cambio: str

    @classmethod
    def desde_fila(cls, fila: Mapping[str, object]) -> "EventoRutaExtraccion":
        return cls(
            id=str(fila["id"]),
            campo_id=str(fila["campo_id"]),
            origen_id=str(fila["origen_id"]),
            ruta_anterior=_texto_o_nulo(fila["ruta_anterior"]),
            ruta_nueva=_texto_o_nulo(fila["ruta_nueva"]),
            fecha=datetime.fromisoformat(str(fila["fecha"])),
            actor=str(fila["actor"]),
            motivacion=str(fila["motivacion"]),
            origen_cambio=str(fila["origen_cambio"]),
        )


def validar_contexto_cambio(
    actor: str,
    motivacion: str,
    origen_cambio: str,
    *,
    motivacion_opcional: bool = False,
) -> None:
    """Valida el contexto de un cambio de ruta antes de escribir nada.

    El actor nunca puede estar vacío y el origen del cambio es un catálogo cerrado
    (``ORIGENES_CAMBIO``). La motivación es obligatoria salvo que ``motivacion_opcional``
    la releve, lo que solo ocurre en el alta automática (``origen_cambio="sistema"``):
    un importador o una edición humana siempre dicen por qué.
    """
    if not isinstance(actor, str) or not actor.strip():
        raise ValueError("El cambio de ruta necesita un actor no vacío")
    if origen_cambio not in ORIGENES_CAMBIO:
        raise ValueError(
            f"Origen del cambio no válido: {origen_cambio!r}; "
            f"los permitidos son {', '.join(ORIGENES_CAMBIO)}"
        )
    if not isinstance(motivacion, str) or (not motivacion.strip() and not motivacion_opcional):
        raise ValueError("El cambio de ruta necesita una motivación no vacía")


@runtime_checkable
class PuertoRutasExtraccion(Protocol):
    """Lo que un llamador consume para altas y cambios de rutas sin conocer SQL
    (INTF-catalogo-rutas-extraccion).

    ``almacenamiento`` lo implementa sobre el plano de control: cada alta o cambio
    confirma la ruta vigente y su evento en una sola transacción
    (CONTRACT-historial-rutas-atomico) y la consulta devuelve registros inmutables.
    ``campos_de`` completa lo que un conector necesita para cuadrar su mapeo con lo
    ya declarado: sin ella no sabría qué campos faltan ni qué ruta tiene cada uno.
    """

    def campos_de(self, origen_id: str) -> list["CampoRegistro"]: ...

    def crear_campo(
        self,
        origen_id: str,
        nombre_tecnico: str,
        nombre_visible: str,
        *,
        descripcion: str = "",
        tipo_dato: str | None = None,
        ruta_extraccion: str | None = None,
        incluido: bool = True,
        actor: str = "sistema",
        motivacion: str = "",
        origen_cambio: str = "sistema",
    ) -> "CampoRegistro": ...

    def cambiar_ruta_extraccion(
        self,
        campo_id: str,
        ruta_nueva: str | None,
        *,
        actor: str,
        motivacion: str,
        origen_cambio: str,
    ) -> "CampoRegistro": ...

    def historial_rutas_extraccion(self, campo_id: str) -> list[EventoRutaExtraccion]: ...


def _texto_o_nulo(valor: object) -> str | None:
    return None if valor is None else str(valor)
