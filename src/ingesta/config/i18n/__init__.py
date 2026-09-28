# Catálogos i18n (NFR2): español e inglés con exactamente las mismas claves. Este paquete
# no toca SQL ni HTTP; `web` lo consume para resolver cada texto visible por su clave.

from collections.abc import Mapping

from .en import TEXTOS as _EN
from .es import TEXTOS as _ES

IDIOMA_POR_DEFECTO = "es"
IDIOMAS_DISPONIBLES = ("es", "en")

_CATALOGOS: dict[str, Mapping[str, str]] = {"es": _ES, "en": _EN}


class ErrorTextoNoTraducido(KeyError):
    """Una clave de texto no existe en el catálogo del idioma pedido."""


def catalogo(idioma: str) -> Mapping[str, str]:
    """El catálogo completo de un idioma soportado; recibe ya un idioma resuelto."""
    try:
        return _CATALOGOS[idioma]
    except KeyError:
        raise ErrorTextoNoTraducido(
            f"idioma no soportado: {idioma!r} (disponibles: {IDIOMAS_DISPONIBLES})"
        ) from None


def texto(idioma: str, clave: str) -> str:
    """El texto de ``clave`` en ``idioma``; nunca en duro en las plantillas (NFR2)."""
    try:
        return catalogo(idioma)[clave]
    except KeyError:
        raise ErrorTextoNoTraducido(f"clave sin traducción en {idioma!r}: {clave!r}") from None


def resolver_idioma(solicitado: str | None) -> str:
    """Regla determinista de idioma: el pedido si está soportado, si no el por defecto.

    ``solicitado`` es el valor crudo del parámetro ``idioma`` de la petición (o ``None``
    si no se indicó); nunca lanza, para que una petición sin idioma o con uno desconocido
    siga sirviéndose en el idioma por defecto documentado (criterio 8 de B23).
    """
    if solicitado in IDIOMAS_DISPONIBLES:
        return solicitado
    return IDIOMA_POR_DEFECTO


__all__ = [
    "IDIOMAS_DISPONIBLES",
    "IDIOMA_POR_DEFECTO",
    "ErrorTextoNoTraducido",
    "catalogo",
    "resolver_idioma",
    "texto",
]
