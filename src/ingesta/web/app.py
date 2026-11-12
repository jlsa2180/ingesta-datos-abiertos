# Factoría de la app FastAPI (B23 criterio 9, B24, B16): recibe los puertos ya construidos
# por la composición. Importar este módulo no abre la base, no arranca hilos ni hace HTTP:
# todo lo real lo aporta quien llama a `crear_app`. Las rutas de carpetas viven en
# `rutas_carpetas.py` (mismo tamaño máximo de fichero) y las ayudas compartidas en
# `ayudas.py`: este módulo solo importa `ingesta.nucleo`, `ingesta.catalogo` y esos dos
# módulos internos (regla de dependencias de `web`): nada de `almacenamiento`, `fuentes`,
# `sqlite3` ni `httpx` aquí.

from collections.abc import AsyncIterator, Callable
from contextlib import asynccontextmanager
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Annotated

from fastapi import FastAPI, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates

from ingesta.catalogo import (
    FILTROS_EJECUCION,
    TIPOS_DESTINO_DISPONIBLES,
    TIPOS_ORIGEN_DISPONIBLES,
    AvisoConsulta,
    ErrorFiltroEjecucion,
    PuertoAvisos,
    PuertoCarpetas,
    PuertoEjecuciones,
    PuertoOrigenes,
    ResumenOrigen,
    SaludOrigen,
    buscar_nodo,
    camino_hasta,
    detalle_error_seguro,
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


@dataclass(frozen=True)
class _VistaOrigen:
    """La fila del listado de orígenes lista para presentar (B57, criterio 1).

    Une el `ResumenOrigen` del catálogo con su `SaludOrigen` (B53) y lleva el
    ``detalle_error`` ya saneado por la capa de catálogo: la plantilla no decide nada
    y ningún secreto de la evidencia persistida puede colarse en el HTML. ``estado``
    es uno de `ESTADOS_SALUD` (los seis estados de la salud, ``retrasado`` incluido).
    """

    id: str
    nombre: str
    tipo: str
    destino_tipo: str
    estado: str
    iniciada: datetime | None
    resultado: str | None
    detalle_error: str | None  # ya sin credenciales, query ni fragmento de sus URLs
    frecuencia: str | None
    cadencia_segundos: int | None


def _vista_de_origen(origen: ResumenOrigen, salud: SaludOrigen | None) -> _VistaOrigen:
    """La fila del origen: identidad del `ResumenOrigen` y salud de B53 ya saneada.

    ``salud`` puede faltar si un alta se confirma entre `listar()` y `salud()` (dos
    lecturas del catálogo persistido): la fila sale con el estado del resumen y sin
    evidencia, no un 500 (hallazgo 6, ronda 1 de B57).
    """
    if salud is None:
        return _VistaOrigen(
            id=origen.id,
            nombre=origen.nombre,
            tipo=origen.tipo,
            destino_tipo=origen.destino_tipo,
            estado=origen.estado,
            iniciada=None,
            resultado=None,
            detalle_error=None,
            frecuencia=None,
            cadencia_segundos=None,
        )
    return _VistaOrigen(
        id=origen.id,
        nombre=origen.nombre,
        tipo=origen.tipo,
        destino_tipo=origen.destino_tipo,
        estado=salud.estado,
        iniciada=salud.iniciada,
        resultado=salud.resultado,
        detalle_error=detalle_error_seguro(salud.detalle_error),
        frecuencia=salud.frecuencia,
        cadencia_segundos=salud.cadencia_segundos,
    )


@dataclass(frozen=True)
class _VistaAviso:
    """Un aviso listo para presentar (B61): identidad, categoría y evidencia mínima.

    El ``detalle`` vuelve a pasar por ``detalle_error_seguro`` al construir la vista
    aunque el puerto ya lo entregue saneado (criterio 3): la vista no confía. Sin
    ``ejecucion_id`` no hay enlace que construir: la evidencia del retraso no tiene
    ejecución (criterio 2). El estado de entrega NO viaja: el canal silencioso de F02
    puede dejar el aviso ``entregado`` sin salida visible, así que nada aquí se presenta
    como «visto por el usuario» (criterio 1).
    """

    id: str
    origen_id: str
    origen_nombre: str
    categoria: str
    detalle: str | None  # re-saneado al construir la vista
    ejecucion_id: str | None
    primera_ocurrencia: datetime
    ultima_ocurrencia: datetime
    ocurrencias: int
    cerrado_en: datetime | None


def _vista_de_aviso(aviso: AvisoConsulta, nombre_de_origen: dict[str, str]) -> _VistaAviso:
    """La fila del aviso: el nombre visible de su origen y el detalle ya re-saneado.

    Si el origen ya no está en el catálogo (no hay borrado de orígenes en F02, pero la
    vista no debe fiarse), la fila identifica el origen por su id: nunca un 500.
    """
    return _VistaAviso(
        id=aviso.id,
        origen_id=aviso.origen_id,
        origen_nombre=nombre_de_origen.get(aviso.origen_id, aviso.origen_id),
        categoria=aviso.categoria,
        detalle=detalle_error_seguro(aviso.detalle),
        ejecucion_id=aviso.ejecucion_id,
        primera_ocurrencia=aviso.primera_ocurrencia,
        ultima_ocurrencia=aviso.ultima_ocurrencia,
        ocurrencias=aviso.ocurrencias,
        cerrado_en=aviso.cerrado_en,
    )


def crear_app(
    *,
    origenes: PuertoOrigenes,
    ejecuciones: PuertoEjecuciones,
    carpetas: PuertoCarpetas,
    despachador: PuertoDespacho,
    avisos: PuertoAvisos,
    al_iniciar: Callable[[], None] | None = None,
    al_apagar: Callable[[], None] | None = None,
) -> FastAPI:
    """Monta rutas y plantillas sobre los puertos inyectados; no abre ningún recurso.

    ``al_iniciar``/``al_apagar`` son ganchos opcionales del ciclo de vida ASGI (p. ej.
    arrancar y cerrar el programador real): la composición los inyecta; construir la app
    nunca los ejecuta por sí sola (criterio 9 de B23). B16 añadió ``carpetas`` y B61
    ``avisos`` (ambos requeridos): cambios de firma deliberados de la misma rama que
    actualizó a todos los llamadores (estabilidad experimental, como `ejecuciones` en
    B24). La composición inyecta el MISMO ``RepositorioAvisos`` que ya comparten el
    disparo manual, el programado y la vigilancia de ``salud()``.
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
        """La vista de orígenes (B16 criterio 3; salud de B57 criterio 1): la raíz y el
        árbol navegable siempre visibles, y en la carpeta pedida (la raíz si no se
        indica) sus subcarpetas y sus orígenes directos con la salud de B53 — última
        ejecución, resultado, último error saneado, frecuencia y cadencia."""
        contexto = contexto_base(request, idioma)
        try:
            arbol = carpetas.arbol()
            carpeta_actual = carpetas.carpeta(carpeta) if carpeta else None
        except KeyError:
            return error_404(plantillas, request, contexto, contexto["idioma"])
        id_carpeta = carpeta_actual.id if carpeta_actual else None
        nodo_actual = buscar_nodo(arbol, id_carpeta) if id_carpeta else None
        salud_por_origen = {s.origen_id: s for s in origenes.salud()}
        contexto.update(
            arbol=arbol,
            camino=camino_hasta(arbol, id_carpeta) if id_carpeta else (),
            id_carpeta_actual=id_carpeta,
            subcarpetas=nodo_actual.subcarpetas if nodo_actual else arbol,
            origenes=[
                # .get y no [id]: un alta confirmada entre las dos lecturas deja al
                # origen sin fila de salud y la vista la presenta sin evidencia
                _vista_de_origen(origen, salud_por_origen.get(origen.id))
                for origen in origenes.listar()
                if origen.carpeta_id == id_carpeta
            ],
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
        duración, tipo, resultado y conteos tal como los escribió la ejecución; el error
        por el mismo saneador del listado (decisión del PO en B57, hallazgo 3 de la
        ronda 1): el `detalle_error` persistido queda intacto."""
        contexto = contexto_base(request, idioma)
        try:
            nombre = _nombre_de_origen(origenes, origen_id)
            ejecucion = ejecuciones.detalle(origen_id, ejecucion_id)
        except KeyError:
            # origen inexistente, ejecución inexistente o de otro origen: el mismo 404
            # legible, sin revelar datos de ningún otro origen
            return error_404(plantillas, request, contexto, contexto["idioma"])
        contexto.update(
            origen_id=origen_id,
            origen_nombre=nombre,
            ejecucion=ejecucion,
            detalle_error=detalle_error_seguro(ejecucion.detalle_error),
        )
        return plantillas.TemplateResponse(request, "ejecucion_detalle.html", contexto)

    @app.get("/avisos", response_class=HTMLResponse)
    async def avisos_abiertos_y_historial(
        request: Request, idioma: str | None = None
    ) -> HTMLResponse:
        """La sección de avisos (B61): abiertos e historial por separado, con sus estados
        vacíos. Cada aviso identifica su origen y solo enlaza al detalle de ejecución
        cuando tiene ``ejecucion_id``; el retraso, sin ejecución, no inventa enlace. El
        estado de entrega no se presenta: no es señal de lectura del usuario."""
        contexto = contexto_base(request, idioma)
        nombre_de_origen = {origen.id: origen.nombre for origen in origenes.listar()}
        vistas = [_vista_de_aviso(aviso, nombre_de_origen) for aviso in avisos.avisos()]
        contexto.update(
            abiertos=[vista for vista in vistas if vista.cerrado_en is None],
            historial=[vista for vista in vistas if vista.cerrado_en is not None],
        )
        return plantillas.TemplateResponse(request, "avisos.html", contexto)

    return app
