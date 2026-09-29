# Factoría de la app FastAPI (B23 criterio 9, B24, B16): recibe los puertos ya construidos
# por la composición. Importar este módulo no abre la base, no arranca hilos ni hace HTTP:
# todo lo real lo aporta quien llama a `crear_app`. Las rutas de carpetas viven en
# `rutas_carpetas.py` (mismo tamaño máximo de fichero) y las ayudas compartidas en
# `ayudas.py`: este módulo solo importa `ingesta.nucleo`, `ingesta.catalogo` y esos dos
# módulos internos (regla de dependencias de `web`): nada de `almacenamiento`, `fuentes`,
# `sqlite3` ni `httpx` aquí.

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
    ErrorFiltroEjecucion,
    PuertoCarpetas,
    PuertoEjecuciones,
    PuertoOrigenes,
    buscar_nodo,
    camino_hasta,
    validar_filtro_ejecucion,
)
from ingesta.config import resolver_idioma
from ingesta.nucleo import PuertoDespacho

from .ayudas import (
    contexto_base,
    error_404,
    mensaje_de_error,
    pagina_de_error,
    url_origenes,
)
from .formularios import ValoresFormularioOrigen, construir_solicitud
from .rutas_carpetas import registrar_rutas_carpetas

_PLANTILLAS = Path(__file__).parent / "plantillas"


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
    carpetas: PuertoCarpetas,
    despachador: PuertoDespacho,
    al_iniciar: Callable[[], None] | None = None,
    al_apagar: Callable[[], None] | None = None,
) -> FastAPI:
    """Monta rutas y plantillas sobre los puertos inyectados; no abre ningún recurso.

    ``al_iniciar``/``al_apagar`` son ganchos opcionales del ciclo de vida ASGI (p. ej.
    arrancar y cerrar el programador real): la composición los inyecta; construir la app
    nunca los ejecuta por sí sola (criterio 9 de B23). B16 añadió ``carpetas``
    (requerido): cambio de firma deliberado de la misma rama que actualizó a todos los
    llamadores (estabilidad experimental, como `ejecuciones` en B24).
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
    registrar_rutas_carpetas(app, carpetas=carpetas, plantillas=plantillas)

    @app.get("/origenes", response_class=HTMLResponse)
    async def listar_origenes(
        request: Request, idioma: str | None = None, carpeta: str | None = None
    ) -> HTMLResponse:
        """La vista de orígenes (B16 criterio 3): la raíz y el árbol navegable siempre
        visibles, y en la carpeta pedida (la raíz si no se indica) sus subcarpetas y
        sus orígenes directos."""
        contexto = contexto_base(request, idioma)
        try:
            arbol = carpetas.arbol()
            carpeta_actual = carpetas.carpeta(carpeta) if carpeta else None
        except KeyError:
            return error_404(plantillas, request, contexto, contexto["idioma"])
        id_carpeta = carpeta_actual.id if carpeta_actual else None
        nodo_actual = buscar_nodo(arbol, id_carpeta) if id_carpeta else None
        contexto.update(
            arbol=arbol,
            camino=camino_hasta(arbol, id_carpeta) if id_carpeta else (),
            id_carpeta_actual=id_carpeta,
            subcarpetas=nodo_actual.subcarpetas if nodo_actual else arbol,
            origenes=[o for o in origenes.listar() if o.carpeta_id == id_carpeta],
        )
        return plantillas.TemplateResponse(request, "origenes_lista.html", contexto)

    @app.get("/origenes/nuevo", response_class=HTMLResponse)
    async def formulario_nuevo(request: Request, idioma: str | None = None) -> HTMLResponse:
        contexto = contexto_base(request, idioma)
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
            contexto = contexto_base(request, idioma)
            contexto.update(
                valores=valores,
                error=mensaje_de_error(error, contexto["idioma"]),
                tipos=TIPOS_ORIGEN_DISPONIBLES,
                destinos=TIPOS_DESTINO_DISPONIBLES,
            )
            return plantillas.TemplateResponse(
                request, "origenes_nuevo.html", contexto, status_code=400
            )
        despachador.despachar(resumen.id, tipo="manual")
        return RedirectResponse(url_origenes(resolver_idioma(idioma), None), status_code=303)

    @app.get("/origenes/{origen_id}/ejecuciones", response_class=HTMLResponse)
    async def historial_ejecuciones(
        request: Request,
        origen_id: str,
        filtro: str | None = None,
        idioma: str | None = None,
    ) -> HTMLResponse:
        """El historial de un origen (B24 criterios 1 y 2): todas sus ejecuciones, en
        curso incluidas, de más reciente a más antigua, con filtro cerrado opcional."""
        contexto = contexto_base(request, idioma)
        try:
            filtro_valido = validar_filtro_ejecucion(filtro)  # desconocido → 400
            nombre = _nombre_de_origen(origenes, origen_id)  # inexistente → 404
            historial = ejecuciones.listar(origen_id, filtro_valido)
        except ErrorFiltroEjecucion as error:
            return pagina_de_error(
                plantillas,
                request,
                contexto,
                contexto["idioma"],
                mensaje_de_error(error, contexto["idioma"]),
                400,
            )
        except KeyError:
            return error_404(plantillas, request, contexto, contexto["idioma"])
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
        contexto = contexto_base(request, idioma)
        try:
            nombre = _nombre_de_origen(origenes, origen_id)
            ejecucion = ejecuciones.detalle(origen_id, ejecucion_id)
        except KeyError:
            # origen inexistente, ejecución inexistente o de otro origen: el mismo 404
            # legible, sin revelar datos de ningún otro origen
            return error_404(plantillas, request, contexto, contexto["idioma"])
        contexto.update(origen_id=origen_id, origen_nombre=nombre, ejecucion=ejecucion)
        return plantillas.TemplateResponse(request, "ejecucion_detalle.html", contexto)

    return app
