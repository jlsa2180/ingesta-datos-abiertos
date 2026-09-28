# Traducción del formulario de alta a la solicitud del puerto de catálogo (criterio 2 de
# B23): valida aquí solo lo independiente del conector (campos obligatorios); el resto
# —tipo válido, JSON de configuración, destino— lo valida `catalogo.dar_de_alta` antes de
# escribir nada (criterio 6).

from dataclasses import dataclass

from ingesta.catalogo import ErrorAltaOrigen, SolicitudAltaOrigen, SolicitudDestino


@dataclass(frozen=True)
class ValoresFormularioOrigen:
    """Lo que el usuario tecleó, tal cual, para volver a mostrarlo si el alta falla."""

    nombre: str = ""
    descripcion: str = ""
    tipo: str = ""
    url: str = ""
    configuracion_extraccion: str = "{}"
    clave: str = ""
    politica_versiones: str = "solo_ultima"
    destino_tipo: str = "sqlite_interna"
    destino_carpeta: str = ""


def construir_solicitud(valores: ValoresFormularioOrigen) -> SolicitudAltaOrigen:
    """Convierte los valores en bruto del formulario en la solicitud del puerto de alta."""
    nombre = valores.nombre.strip()
    tipo = valores.tipo.strip()
    url = valores.url.strip()
    if not nombre:
        raise ErrorAltaOrigen("alta_error_nombre_obligatorio")
    if not tipo:
        raise ErrorAltaOrigen("alta_error_tipo_obligatorio")
    if not url:
        raise ErrorAltaOrigen("alta_error_url_obligatoria")
    clave = tuple(parte.strip() for parte in valores.clave.split(",") if parte.strip())
    return SolicitudAltaOrigen(
        nombre=nombre,
        tipo=tipo,
        url=url,
        configuracion_extraccion_json=valores.configuracion_extraccion,
        clave=clave,
        politica_versiones=valores.politica_versiones.strip() or "solo_ultima",
        descripcion=valores.descripcion.strip(),
        destino=SolicitudDestino(
            tipo=valores.destino_tipo.strip() or "sqlite_interna",
            carpeta=(valores.destino_carpeta.strip() or None),
        ),
    )
