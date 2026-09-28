# Factoría de la app FastAPI (B23, criterio 9): recibe los puertos ya construidos por la
# composición. Importar este módulo no abre la base, no arranca hilos ni hace HTTP: todo
# lo real lo aporta quien llama a `crear_app`. Solo importa `ingesta.nucleo` y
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
    TIPOS_DESTINO_DISPONIBLES,
    TIPOS_ORIGEN_DISPONIBLES,
    ErrorAltaOrigen,
    PuertoOrigenes,
)
from ingesta.config import IDIOMAS_DISPONIBLES, resolver_idioma, texto
from ingesta.nucleo import PuertoDespacho

from .formularios import ValoresFormularioOrigen, construir_solicitud

_PLANTILLAS = Path(__file__).parent / "plantillas"


def _mensaje_de_error(error: ValueError, idioma: str) -> str:
    """El texto final del error, en el idioma de la sesión (criterio 8 de B23).

    `ErrorAltaOrigen` llega con código estable y parámetros: la plantilla del catálogo
    del idioma aporta el texto visible y los parámetros se interpolan tal cual (la
    plantilla Jinja2 los escapará junto al resto del HTML). Cualquier otro `ValueError`
    del repositorio —no previsto por el formulario— se presenta como mensaje genérico
    traducido, sin filtrar detalles técnicos ni textos ajenos al idioma elegido.
    """
    if isinstance(error, ErrorAltaOrigen):
        return texto(idioma, error.codigo).format(**error.parametros)
    return texto(idioma, "alta_error_interno")


def crear_app(
    *,
    origenes: PuertoOrigenes,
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

    return app
