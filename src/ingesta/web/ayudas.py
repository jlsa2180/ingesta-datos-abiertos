# Ayudas compartidas de las rutas web: contexto de idioma, errores legibles y URLs de
# retorno (B23/B24/B16). Módulo interno de `web`: solo importa `catalogo` y `config`
# (regla de dependencias del subsistema), nunca `almacenamiento` ni `sqlite3`.

from fastapi import Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

from ingesta.catalogo import ErrorAltaOrigen, ErrorCarpeta, ErrorFiltroEjecucion
from ingesta.config import IDIOMAS_DISPONIBLES, resolver_idioma, texto


def contexto_base(request: Request, idioma_pedido: str | None) -> dict:
    """El contexto común de todas las plantillas, con el idioma ya resuelto."""
    idioma = resolver_idioma(idioma_pedido)
    return {
        "request": request,
        "idioma": idioma,
        "idiomas_disponibles": IDIOMAS_DISPONIBLES,
        "t": lambda clave: texto(idioma, clave),
    }


def pagina_de_error(
    plantillas: Jinja2Templates,
    request: Request,
    contexto: dict,
    idioma: str,
    mensaje: str,
    estado: int,
) -> HTMLResponse:
    """Una página legible para los 400/404 del historial, el alta y las carpetas."""
    contexto["mensaje"] = mensaje
    return plantillas.TemplateResponse(request, "error.html", contexto, status_code=estado)


def error_404(
    plantillas: Jinja2Templates, request: Request, contexto: dict, idioma: str
) -> HTMLResponse:
    return pagina_de_error(
        plantillas, request, contexto, idioma, texto(idioma, "error_no_encontrado"), 404
    )


def mensaje_de_error(
    error: ValueError, idioma: str, codigo_interno: str = "alta_error_interno"
) -> str:
    """El texto final del error, en el idioma de la sesión (criterio 8 de B23).

    `ErrorAltaOrigen`, `ErrorFiltroEjecucion` y `ErrorCarpeta` llegan con código estable
    y parámetros: la plantilla del catálogo del idioma aporta el texto visible y los
    parámetros se interpolan tal cual (la plantilla Jinja2 los escapará junto al resto
    del HTML). Cualquier otro `ValueError` del puerto —no previsto— se presenta como
    mensaje genérico traducido (``codigo_interno``), sin filtrar detalles técnicos ni
    textos ajenos al idioma elegido.
    """
    if isinstance(error, (ErrorAltaOrigen, ErrorCarpeta, ErrorFiltroEjecucion)):
        return texto(idioma, error.codigo).format(**error.parametros)
    return texto(idioma, codigo_interno)


def url_origenes(idioma: str, carpeta_id: str | None) -> str:
    """La vista de una carpeta (o de la raíz) en el idioma de la sesión."""
    url = f"/origenes?idioma={idioma}"
    if carpeta_id:
        url += f"&carpeta={carpeta_id}"
    return url
