# Factoría de la app FastAPI (B23 criterio 9, B24): recibe los puertos ya construidos por
# la composición. Importar este módulo no abre la base, no arranca hilos ni hace HTTP:
# todo lo real lo aporta quien llama a `crear_app`. Solo importa `ingesta.nucleo` e
# `ingesta.catalogo` (regla de dependencias de `web`): nada de `almacenamiento`,
# `fuentes`, `sqlite3` ni `httpx` aquí.

from collections.abc import AsyncIterator, Callable
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated

from fastapi import FastAPI, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates

from ingesta.catalogo import (
    FILTROS_EJECUCION,
    TIPOS_DESTINO_DISPONIBLES,
    TIPOS_ORIGEN_DISPONIBLES,
    ErrorAltaOrigen,
    ErrorFiltroEjecucion,
    PuertoEjecuciones,
    PuertoOrigenes,
    validar_filtro_ejecucion,
)
from ingesta.config import IDIOMAS_DISPONIBLES, resolver_idioma, texto
from ingesta.nucleo import PuertoDespacho

from .formularios import ValoresFormularioOrigen, construir_solicitud

_PLANTILLAS = Path(__file__).parent / "plantillas"


def _mensaje_de_error(error: ValueError, idioma: str) -> str:
    """El texto final del error, en el idioma de la sesión (criterio 8 de B23).

    `ErrorAltaOrigen` y `ErrorFiltroEjecucion` llegan con código estable y parámetros: la
    plantilla del catálogo del idioma aporta el texto visible y los parámetros se
    interpolan tal cual (la plantilla Jinja2 los escapará junto al resto del HTML).
    Cualquier otro `ValueError` del repositorio —no previsto por el formulario— se
    presenta como mensaje genérico traducido, sin filtrar detalles técnicos ni textos
    ajenos al idioma elegido.
    """
    if isinstance(error, (ErrorAltaOrigen, ErrorFiltroEjecucion)):
        return texto(idioma, error.codigo).format(**error.parametros)
    return texto(idioma, "alta_error_interno")


def _nombre_de_origen(origenes: PuertoOrigenes, origen_id: str) -> str:
    """El nombre visible del origen de la URL, o ``KeyError`` si no existe (→ 404).

    La web ya consume `PuertoOrigenes` para el listado; reutilizarlo evita duplicar la
    consulta de nombres en el puerto de ejecuciones. El catálogo es pequeño (edición
    personal): recorrerlo por petición no es un problema.
    """
    for origen in origenes.listar():
        if origen.id == origen_id:
            return origen.nombre
    raise KeyError(origen_id)


def crear_app(
    *,
    origenes: PuertoOrigenes,
    ejecuciones: PuertoEjecuciones,
    despachador: PuertoDespacho,
    al_iniciar: Callable[[], None] | None = None,
    al_apagar: Callable[[], None] | None = None,
) -> FastAPI:
    """Monta rutas y plantillas sobre los puertos inyectados; no abre ningún recurso.

    ``al_iniciar``/``al_apagar`` son ganchos opcionales del ciclo de vida ASGI (p. ej.
    arrancar y cerrar el programador real): la composición los inyecta; construir la app
    nunca los ejecuta por sí sola (criterio 9 de B23).
    """

    @asynccontextmanager
    async def ciclo_de_vida(_: FastAPI) -> AsyncIterator[None]:
        if al_iniciar is not None:
            al_iniciar()
        try:
            yield
        finally:
            if al_apagar is not None:
                al_apagar()

    app = FastAPI(title="Ingesta de datos abiertos", lifespan=ciclo_de_vida)
    plantillas = Jinja2Templates(directory=str(_PLANTILLAS))

    def _base(request: Request, idioma_pedido: str | None) -> dict:
        idioma = resolver_idioma(idioma_pedido)
        return {
            "request": request,
            "idioma": idioma,
            "idiomas_disponibles": IDIOMAS_DISPONIBLES,
            "t": lambda clave: texto(idioma, clave),
        }

    def _pagina_de_error(
        request: Request, contexto: dict, idioma: str, mensaje: str, estado: int
    ) -> HTMLResponse:
        """Una página legible para los 400/404 del historial (criterios 2 y 3 de B24)."""
        contexto["mensaje"] = mensaje
        return plantillas.TemplateResponse(request, "error.html", contexto, status_code=estado)

    @app.get("/origenes", response_class=HTMLResponse)
    async def listar_origenes(request: Request, idioma: str | None = None) -> HTMLResponse:
        contexto = _base(request, idioma)
        contexto["origenes"] = origenes.listar()
        return plantillas.TemplateResponse(request, "origenes_lista.html", contexto)

    @app.get("/origenes/nuevo", response_class=HTMLResponse)
    async def formulario_nuevo(request: Request, idioma: str | None = None) -> HTMLResponse:
        contexto = _base(request, idioma)
        contexto.update(
            valores=ValoresFormularioOrigen(),
            error=None,
            tipos=TIPOS_ORIGEN_DISPONIBLES,
            destinos=TIPOS_DESTINO_DISPONIBLES,
        )
        return plantillas.TemplateResponse(request, "origenes_nuevo.html", contexto)

    @app.post("/origenes", response_class=HTMLResponse)
    async def dar_de_alta_origen(
        request: Request,
        nombre: Annotated[str, Form()] = "",
        descripcion: Annotated[str, Form()] = "",
        tipo: Annotated[str, Form()] = "",
        url: Annotated[str, Form()] = "",
        configuracion_extraccion: Annotated[str, Form()] = "{}",
        clave: Annotated[str, Form()] = "",
        politica_versiones: Annotated[str, Form()] = "solo_ultima",
        destino_tipo: Annotated[str, Form()] = "sqlite_interna",
        destino_carpeta: Annotated[str, Form()] = "",
        idioma: Annotated[str | None, Form()] = None,
    ) -> HTMLResponse:
        valores = ValoresFormularioOrigen(
            nombre=nombre,
            descripcion=descripcion,
            tipo=tipo,
            url=url,
            configuracion_extraccion=configuracion_extraccion,
            clave=clave,
            politica_versiones=politica_versiones,
            destino_tipo=destino_tipo,
            destino_carpeta=destino_carpeta,
        )
        try:
            solicitud = construir_solicitud(valores)
            resumen = origenes.dar_de_alta(solicitud)
        except ValueError as error:
            contexto = _base(request, idioma)
            contexto.update(
                valores=valores,
                error=_mensaje_de_error(error, contexto["idioma"]),
                tipos=TIPOS_ORIGEN_DISPONIBLES,
                destinos=TIPOS_DESTINO_DISPONIBLES,
            )
            return plantillas.TemplateResponse(
                request, "origenes_nuevo.html", contexto, status_code=400
            )
        despachador.despachar(resumen.id, tipo="manual")
        idioma_resuelto = resolver_idioma(idioma)
        destino_url = f"/origenes?idioma={idioma_resuelto}"
        return RedirectResponse(destino_url, status_code=303)

    @app.get("/origenes/{origen_id}/ejecuciones", response_class=HTMLResponse)
    async def historial_ejecuciones(
        request: Request,
        origen_id: str,
        filtro: str | None = None,
        idioma: str | None = None,
    ) -> HTMLResponse:
        """El historial de un origen (B24 criterios 1 y 2): todas sus ejecuciones, en
        curso incluidas, de más reciente a más antigua, con filtro cerrado opcional."""
        contexto = _base(request, idioma)
        try:
            filtro_valido = validar_filtro_ejecucion(filtro)  # desconocido → 400
            nombre = _nombre_de_origen(origenes, origen_id)  # inexistente → 404
            historial = ejecuciones.listar(origen_id, filtro_valido)
        except ErrorFiltroEjecucion as error:
            return _pagina_de_error(
                request,
                contexto,
                contexto["idioma"],
                _mensaje_de_error(error, contexto["idioma"]),
                400,
            )
        except KeyError:
            return _pagina_de_error(
                request,
                contexto,
                contexto["idioma"],
                texto(contexto["idioma"], "error_no_encontrado"),
                404,
            )
        contexto.update(
            origen_id=origen_id,
            origen_nombre=nombre,
            ejecuciones=historial,
            filtros=FILTROS_EJECUCION,
            filtro_activo=filtro_valido or "",
        )
        return plantillas.TemplateResponse(request, "ejecuciones_lista.html", contexto)

    @app.get("/origenes/{origen_id}/ejecuciones/{ejecucion_id}", response_class=HTMLResponse)
    async def detalle_ejecucion(
        request: Request, origen_id: str, ejecucion_id: str, idioma: str | None = None
    ) -> HTMLResponse:
        """El detalle de una ejecución del origen de la URL (B24 criterio 3): inicio, fin,
        duración, tipo, resultado, conteos y error, tal como los escribió la ejecución."""
        contexto = _base(request, idioma)
        try:
            nombre = _nombre_de_origen(origenes, origen_id)
            ejecucion = ejecuciones.detalle(origen_id, ejecucion_id)
        except KeyError:
            # origen inexistente, ejecución inexistente o de otro origen: el mismo 404
            # legible, sin revelar datos de ningún otro origen
            return _pagina_de_error(
                request,
                contexto,
                contexto["idioma"],
                texto(contexto["idioma"], "error_no_encontrado"),
                404,
            )
        contexto.update(origen_id=origen_id, origen_nombre=nombre, ejecucion=ejecucion)
        return plantillas.TemplateResponse(request, "ejecucion_detalle.html", contexto)

    return app
