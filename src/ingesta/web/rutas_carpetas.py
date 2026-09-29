# Rutas web de carpetas y subcarpetas (B16, API-web-rutas-carpetas): crear, renombrar,
# mover y eliminar carpetas (con confirmación y reubicación que nunca borra orígenes) y
# mover orígenes entre cualquier carpeta y la raíz. Registradas por `crear_app` sobre el
# `PuertoCarpetas` inyectado: solo importa `catalogo` y `config` (regla de dependencias
# de `web`); cada operación válida responde 303 y el estado persistido se ve al recargar.

from typing import Annotated

from fastapi import FastAPI, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates

from ingesta.catalogo import ErrorCarpeta, PuertoCarpetas
from ingesta.config import texto

from .ayudas import contexto_base, error_404, mensaje_de_error, pagina_de_error, url_origenes


def registrar_rutas_carpetas(
    app: FastAPI, *, carpetas: PuertoCarpetas, plantillas: Jinja2Templates
) -> None:
    """Registra las seis rutas de carpetas sobre la app; nada se ejecuta al llamarla."""

    def _rechazo_invalido(request: Request, contexto: dict, error: ValueError) -> HTMLResponse:
        """Un 400 legible: el código del puerto en el idioma de la sesión, o el genérico."""
        return pagina_de_error(
            plantillas,
            request,
            contexto,
            contexto["idioma"],
            mensaje_de_error(error, contexto["idioma"], "carpetas_error_interno"),
            400,
        )

    def _error_interno(request: Request, contexto: dict) -> HTMLResponse:
        return pagina_de_error(
            plantillas,
            request,
            contexto,
            contexto["idioma"],
            texto(contexto["idioma"], "carpetas_error_interno"),
            400,
        )

    @app.post("/carpetas", response_class=HTMLResponse)
    async def crear_carpeta(
        request: Request,
        nombre: Annotated[str, Form()] = "",
        carpeta_padre_id: Annotated[str, Form()] = "",
        idioma: Annotated[str | None, Form()] = None,
    ) -> HTMLResponse:
        """Crea una subcarpeta en la carpeta pedida (o en la raíz); un padre inexistente
        es 404 y un nombre vacío o en colisión es 400, sin crear nada (B16 criterio 5)."""
        contexto = contexto_base(request, idioma)
        try:
            nueva = carpetas.crear(nombre, carpeta_padre_id.strip() or None)
        except ErrorCarpeta as error:
            return _rechazo_invalido(request, contexto, error)
        except KeyError:
            return error_404(plantillas, request, contexto, contexto["idioma"])
        except ValueError:
            return _error_interno(request, contexto)
        return RedirectResponse(
            url_origenes(contexto["idioma"], nueva.carpeta_padre_id), status_code=303
        )

    @app.post("/carpetas/{carpeta_id}/renombrar", response_class=HTMLResponse)
    async def renombrar_carpeta(
        request: Request,
        carpeta_id: str,
        nombre: Annotated[str, Form()] = "",
        idioma: Annotated[str | None, Form()] = None,
    ) -> HTMLResponse:
        contexto = contexto_base(request, idioma)
        try:
            renombrada = carpetas.renombrar(carpeta_id, nombre)
        except ErrorCarpeta as error:
            return _rechazo_invalido(request, contexto, error)
        except KeyError:
            return error_404(plantillas, request, contexto, contexto["idioma"])
        except ValueError:
            return _error_interno(request, contexto)
        return RedirectResponse(url_origenes(contexto["idioma"], renombrada.id), status_code=303)

    @app.post("/carpetas/{carpeta_id}/mover", response_class=HTMLResponse)
    async def mover_carpeta(
        request: Request,
        carpeta_id: str,
        nuevo_padre_id: Annotated[str, Form()] = "",
        idioma: Annotated[str | None, Form()] = None,
    ) -> HTMLResponse:
        contexto = contexto_base(request, idioma)
        try:
            movida = carpetas.mover(carpeta_id, nuevo_padre_id.strip() or None)
        except ErrorCarpeta as error:
            return _rechazo_invalido(request, contexto, error)
        except KeyError:
            return error_404(plantillas, request, contexto, contexto["idioma"])
        except ValueError:
            return _error_interno(request, contexto)
        return RedirectResponse(
            url_origenes(contexto["idioma"], movida.carpeta_padre_id), status_code=303
        )

    @app.get("/carpetas/{carpeta_id}/eliminar", response_class=HTMLResponse)
    async def confirmar_eliminar_carpeta(
        request: Request, carpeta_id: str, idioma: str | None = None
    ) -> HTMLResponse:
        """La confirmación previa (B16 criterio 4): informa cuántos orígenes directos y
        subcarpetas se verán afectados antes de que nadie elimine nada."""
        contexto = contexto_base(request, idioma)
        try:
            carpeta_datos = carpetas.carpeta(carpeta_id)
            contenido = carpetas.contenido(carpeta_id)
        except KeyError:
            return error_404(plantillas, request, contexto, contexto["idioma"])
        contexto.update(carpeta=carpeta_datos, contenido=contenido)
        return plantillas.TemplateResponse(request, "carpeta_eliminar.html", contexto)

    @app.post("/carpetas/{carpeta_id}/eliminar", response_class=HTMLResponse)
    async def eliminar_carpeta(
        request: Request,
        carpeta_id: str,
        confirmar: Annotated[str, Form()] = "",
        idioma: Annotated[str | None, Form()] = None,
    ) -> HTMLResponse:
        """Elimina reubicando (nunca borrando) orígenes y subcarpetas en el padre, en
        una operación atómica. Exige confirmación explícita: sin ella, 400 (B16
        criterios 4 y 5); carpeta inexistente, 404."""
        contexto = contexto_base(request, idioma)
        try:
            carpetas.carpeta(carpeta_id)  # el recurso ausente es 404 aunque no se confirme
        except KeyError:
            return error_404(plantillas, request, contexto, contexto["idioma"])
        if confirmar != "si":
            return pagina_de_error(
                plantillas,
                request,
                contexto,
                contexto["idioma"],
                texto(contexto["idioma"], "carpetas_error_confirmacion"),
                400,
            )
        try:
            resumen = carpetas.eliminar(carpeta_id)
        except ValueError:
            return _error_interno(request, contexto)
        return RedirectResponse(
            url_origenes(contexto["idioma"], resumen.carpeta_padre_id), status_code=303
        )

    @app.post("/origenes/{origen_id}/mover", response_class=HTMLResponse)
    async def mover_origen(
        request: Request,
        origen_id: str,
        carpeta_id: Annotated[str, Form()] = "",
        idioma: Annotated[str | None, Form()] = None,
    ) -> HTMLResponse:
        """Mueve un origen a una carpeta o a la raíz (destino vacío), sin tocar sus
        datos; origen o carpeta inexistente, 404 (B16 criterio 1)."""
        contexto = contexto_base(request, idioma)
        destino = carpeta_id.strip() or None
        try:
            carpetas.mover_origen(origen_id, destino)
        except KeyError:
            return error_404(plantillas, request, contexto, contexto["idioma"])
        return RedirectResponse(url_origenes(contexto["idioma"], destino), status_code=303)
