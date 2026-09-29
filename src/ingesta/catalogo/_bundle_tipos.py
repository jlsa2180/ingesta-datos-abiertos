# Validadores escalares del esquema 1 del bundle (B15): cada campo, con su tipo exacto o
# `ErrorBundle` de código estable. Módulo privado: la API pública vive en `bundle.py` y
# las reglas de entidad en `_bundle_esquema.py`.

from .bundle import ErrorBundle


def texto_de(datos: dict, campo: str, entidad: str) -> str:
    valor = datos[campo]
    if not isinstance(valor, str) or not valor.strip():
        raise ErrorBundle(
            "bundle_error_tipo_campo", campo=campo, entidad=entidad, detalle="texto no vacío"
        )
    return valor


def texto_o_nulo_de(datos: dict, campo: str, entidad: str) -> str | None:
    valor = datos[campo]
    if valor is None:
        return None
    if not isinstance(valor, str):
        raise ErrorBundle(
            "bundle_error_tipo_campo", campo=campo, entidad=entidad, detalle="texto o nulo"
        )
    return valor


def bool_de(datos: dict, campo: str, entidad: str) -> bool:
    if not isinstance(datos[campo], bool):
        raise ErrorBundle(
            "bundle_error_tipo_campo", campo=campo, entidad=entidad, detalle="booleano"
        )
    return datos[campo]


def objeto_de(datos: dict, campo: str, entidad: str) -> dict:
    if not isinstance(datos[campo], dict):
        raise ErrorBundle("bundle_error_tipo_campo", campo=campo, entidad=entidad, detalle="objeto")
    return datos[campo]


def entero_o_nulo_de(datos: dict, campo: str, entidad: str) -> int | None:
    valor = datos[campo]
    if valor is None:
        return None
    if isinstance(valor, bool) or not isinstance(valor, int) or valor < 1:
        raise ErrorBundle(
            "bundle_error_tipo_campo",
            campo=campo,
            entidad=entidad,
            detalle="entero positivo o nulo",
        )
    return valor


def elegido_de(valor: object, campo: str, entidad: str, opciones: tuple[str, ...]) -> str:
    """Un valor cerrado: fuera del conjunto no viaja (criterio 3 de B15)."""
    if not isinstance(valor, str) or valor not in opciones:
        raise ErrorBundle(
            "bundle_error_valor_no_valido",
            campo=campo,
            entidad=entidad,
            valor=str(valor),
            opciones=", ".join(opciones),
        )
    return valor
