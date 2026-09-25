# Conector ckan: descubre datasets y recursos de un portal CKAN (`package_search`)
# y ejecuta la ingesta declarativa de UN recurso CSV/XLSX elegido por identidad
# estable (ids de dataset y recurso): en cada `leer` resuelve su URL vigente con
# `package_show` y delega toda la descarga y el parseo en `FuenteArchivo` (B13)
# con la vista `archivo_csv|archivo_excel` del mismo origen; nunca persiste (el
# mapeo lo entrega FuenteArchivo por el puerto INTF-catalogo-rutas-extraccion).

import json
from collections.abc import Iterable, Iterator, Mapping
from dataclasses import dataclass
from typing import Any
from urllib.parse import urlsplit

import httpx

from ingesta.catalogo import PuertoRutasExtraccion

from ._config import ErrorHttp, ErrorRed, ErrorRespuesta
from ._config_ckan import (
    ConfiguracionCkan,
    ErrorRecurso,
    OrigenCkan,
    validar_configuracion,
    validar_descubrimiento,
)
from .archivo import FuenteArchivo

# Los formatos que CKAN declara en `format` (texto libre, hay portales que usan
# mayúsculas, minúsculas o variantes) y sus MIME habituales, mapeados al tipo del
# conector archivo. Todo lo demás (SHP, ZIP, GeoJSON, XLS heredado…) se muestra
# en el descubrimiento como no compatible y se rechaza al seleccionar.
_COMPATIBLES: tuple[tuple[str, frozenset[str]], ...] = (
    (
        "archivo_csv",
        frozenset(
            {
                "csv",
                "text/csv",
                "application/csv",
                "text/comma-separated-values",
            }
        ),
    ),
    (
        "archivo_excel",
        frozenset(
            {
                "xlsx",
                "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            }
        ),
    ),
)
_ACCION_BUSCAR = "package_search"
_ACCION_MOSTRAR = "package_show"


@dataclass(frozen=True)
class RecursoDescubierto:
    """Un recurso de un dataset encontrado: inmutable, compatible o no.

    ``tipo_archivo`` es ``archivo_csv`` o ``archivo_excel`` si el formato es
    ingerible (CSV/XLSX) y ``None`` si no: los no compatibles se conservan para
    mostrarlos, pero solo los compatibles pueden seleccionarse para ingesta.
    """

    dataset_id: str
    id: str
    nombre: str
    titulo: str
    formato: str
    url: str
    tipo_archivo: str | None

    @property
    def compatible(self) -> bool:
        return self.tipo_archivo is not None


@dataclass(frozen=True)
class DatasetDescubierto:
    """Un dataset encontrado por la búsqueda, con sus recursos y el total del portal."""

    id: str
    nombre: str
    titulo: str
    total: int  # result.count de la búsqueda: cuántos datasets hay en el portal
    recursos: tuple[RecursoDescubierto, ...]


@dataclass(frozen=True)
class RecursoResuelto:
    """El recurso localizado en `package_show`, listo para delegar en B13."""

    tipo_archivo: str  # archivo_csv | archivo_excel
    url: str  # la URL VIGENTE en CKAN: puede cambiar entre ejecuciones sin reconfigurar


class FuenteCkan:
    """Conector de portales CKAN con descubrimiento y selección por id (B10).

    Implementa el protocolo ``Fuente`` de nucleo de forma estructural (no lo
    importa). Cliente HTTP, puerto del catálogo y límite ``tamano_maximo_fuente``
    se inyectan al construir y viajan juntos a la ``FuenteArchivo`` interna, que
    asume toda la descarga y el parseo (streaming, límites, normalización y
    entrega auditada del mapeo): aquí solo se descubre y se resuelve. El
    ``timeout`` de cortesía de la búsqueda se inyecta al construir (sin origen
    que lo declare); la resolución y la descarga usan el ``cortesia.timeout``
    del origen, igual que B09/B13.

    - ``descubrir`` recibe la URL base del portal (http/https, SIN el endpoint
      ``/api/3/action``), una consulta no vacía y un límite entero positivo, y
      construye ``GET <base>/api/3/action/package_search?q=…&rows=…``. Toda
      configuración inválida falla antes del primer HTTP.
    - ``leer`` valida la configuración completa (ids estables + sección archivo)
      ANTES de consultar CKAN, llama a ``package_show?id=<dataset_id>`` y
      localiza exactamente el ``resource_id``: ausente, duplicado, sin URL
      absoluta o con formato no soportado es un ``ErrorRecurso`` antes de
      descargar nada. La URL la decide CKAN en cada ejecución: si el recurso
      cambió de ubicación, se usa la nueva sin reconfigurar el origen.
    """

    def __init__(
        self,
        *,
        tamano_maximo_fuente: int,
        cliente: httpx.Client | None = None,
        catalogo: PuertoRutasExtraccion | None = None,
        actor: str = "sistema",
        motivacion: str = "",
        origen_cambio: str = "sistema",
        timeout: httpx.Timeout | None = None,
    ) -> None:
        # el límite y el contexto de auditoría los valida FuenteArchivo al
        # construirse: un solo criterio para ambos conectores (el mismo que B13)
        self._archivo = FuenteArchivo(
            tamano_maximo_fuente=tamano_maximo_fuente,
            cliente=cliente,
            catalogo=catalogo,
            actor=actor,
            motivacion=motivacion,
            origen_cambio=origen_cambio,
        )
        self._cliente = cliente
        self._timeout = timeout

    def descubrir(
        self, *, url_base: str, consulta: str, limite: int
    ) -> tuple[DatasetDescubierto, ...]:
        """Busca datasets en el portal y los devuelve con sus recursos etiquetados.

        Los registros son inmutables y conservan también los recursos no
        compatibles (SHP, ZIP…): solo CSV y XLSX son ingeribles. No pagina todo
        el portal: devuelve hasta ``limite`` resultados, el total viaja en
        ``DatasetDescubierto.total``.
        """
        config = validar_descubrimiento(
            url_base=url_base, consulta=consulta, limite=limite, timeout=self._timeout
        )
        documento = self._accion(
            config.url_base,
            _ACCION_BUSCAR,
            {"q": config.consulta, "rows": config.limite},
            config.timeout,
        )
        return _datasets_de(documento)

    def leer(self, origen: OrigenCkan) -> Iterable[Mapping[str, object]]:
        """Resuelve el recurso declarado y entrega sus filas vía ``FuenteArchivo``.

        La configuración del origen se valida completa antes del primer HTTP;
        después ``package_show`` da la URL vigente del recurso y la delegación
        construye la vista ``archivo_csv|archivo_excel`` del mismo origen: los
        registros son exactamente los canónicos de B13 y el mapeo se entrega al
        catálogo auditado, preservando ``nombre_visible`` e ``incluido``.
        """
        config = validar_configuracion(origen)
        return self._entregar(origen, config)

    def _entregar(
        self, origen: OrigenCkan, config: ConfiguracionCkan
    ) -> Iterator[Mapping[str, object]]:
        recurso = self._resolver(config)
        yield from self._archivo.leer(_vista_de(origen, config, recurso))

    def _resolver(self, config: ConfiguracionCkan) -> RecursoResuelto:
        """Localiza el recurso declarado por id en el dataset devuelto por CKAN.

        Exige el dataset solicitado y exactamente un recurso con el id; un
        recurso sin URL absoluta o con formato ajeno a CSV/XLSX se rechaza aquí,
        antes de mover un byte del fichero.
        """
        documento = self._accion(
            config.url_base,
            _ACCION_MOSTRAR,
            {"id": config.dataset_id},
            config.timeout,
        )
        resultado = _sobre_de(documento, _ACCION_MOSTRAR)
        if resultado.get("id") != config.dataset_id:
            raise ErrorRespuesta(
                f"{_ACCION_MOSTRAR} devolvió el dataset {resultado.get('id')!r} y se "
                f"pidió {config.dataset_id!r}"
            )
        recursos = resultado.get("resources")
        if not isinstance(recursos, list):
            raise ErrorRespuesta(f"{_ACCION_MOSTRAR} no trae 'result.resources' como lista")
        for posicion, recurso in enumerate(recursos):
            if not isinstance(recurso, Mapping):
                raise ErrorRespuesta(
                    f"el recurso {posicion} del dataset {config.dataset_id!r} no es un objeto JSON"
                )
        coincidentes = [recurso for recurso in recursos if recurso.get("id") == config.resource_id]
        if not coincidentes:
            raise ErrorRecurso(
                f"el dataset {config.dataset_id!r} no tiene ningún recurso con id "
                f"{config.resource_id!r}"
            )
        if len(coincidentes) > 1:
            raise ErrorRecurso(
                f"el dataset {config.dataset_id!r} tiene {len(coincidentes)} recursos "
                f"con id {config.resource_id!r}: la identidad del recurso debe ser única"
            )
        return _recurso_resuelto_de(coincidentes[0], config)

    def _accion(
        self,
        url_base: str,
        accion: str,
        parametros: dict[str, str | int],
        timeout: httpx.Timeout | None,
    ) -> Any:
        """Ejecuta una acción de la API de CKAN y devuelve el documento JSON.

        Construye ``GET <base>/api/3/action/<accion>`` con los parámetros dados.
        Los fallos de red, HTTP no 2xx y JSON malformado se traducen a la
        jerarquía de errores de ``fuentes`` sin incluir el cuerpo completo.
        """
        cliente_propio = self._cliente is None
        cliente = self._cliente or httpx.Client()
        url = f"{url_base}/api/3/action/{accion}"
        extra = {"timeout": timeout} if timeout is not None else {}
        try:
            try:
                respuesta = cliente.get(url, params=parametros, **extra)
            except httpx.TimeoutException as error:
                raise ErrorRed(f"timeout llamando a {accion} de {url_base}: {error}") from error
            except httpx.HTTPError as error:
                raise ErrorRed(
                    f"fallo de red llamando a {accion} de {url_base}: {error}"
                ) from error
            if not 200 <= respuesta.status_code < 300:
                raise ErrorHttp(
                    f"la API de {accion} respondió {respuesta.status_code} para {url_base}"
                )
            try:
                documento = json.loads(respuesta.text)
            except json.JSONDecodeError as error:
                raise ErrorRespuesta(
                    f"la respuesta de {accion} no es JSON válido: {error}"
                ) from error
            return documento
        finally:
            if cliente_propio:
                cliente.close()


def _datasets_de(documento: Any) -> tuple[DatasetDescubierto, ...]:
    """Valida el sobre de `package_search` completo y devuelve los datasets.

    ``success`` true, ``result.count`` entero (el total del portal) y
    ``result.results`` lista; cualquier otra forma es ``ErrorRespuesta`` con la
    causa útil, sin el cuerpo entero.
    """
    resultado = _sobre_de(documento, _ACCION_BUSCAR)
    total = resultado.get("count")
    if isinstance(total, bool) or not isinstance(total, int):
        raise ErrorRespuesta(f"{_ACCION_BUSCAR} no trae 'result.count' entero: {total!r}")
    encontrados = resultado.get("results")
    if not isinstance(encontrados, list):
        raise ErrorRespuesta(f"{_ACCION_BUSCAR} no trae 'result.results' como lista")
    return tuple(_dataset_de(item, posicion, total) for posicion, item in enumerate(encontrados))


def _dataset_de(item: Any, posicion: int, total: int) -> DatasetDescubierto:
    if not isinstance(item, Mapping):
        raise ErrorRespuesta(f"el dataset {posicion} de {_ACCION_BUSCAR} no es un objeto JSON")
    recursos = item.get("resources", [])
    if not isinstance(recursos, list):
        raise ErrorRespuesta(f"los recursos del dataset {posicion} no son una lista")
    identificador = _texto_de(item, "id", f"dataset {posicion} de {_ACCION_BUSCAR}")
    return DatasetDescubierto(
        id=identificador,
        nombre=_texto_de(item, "name", f"dataset {identificador!r}"),
        titulo=_texto_de(item, "title", f"dataset {identificador!r}", vacio_si_falta=True),
        total=total,
        recursos=tuple(
            _recurso_descubierto_de(recurso, identificador, indice)
            for indice, recurso in enumerate(recursos)
        ),
    )


def _recurso_descubierto_de(item: Any, dataset_id: str, posicion: int) -> RecursoDescubierto:
    if not isinstance(item, Mapping):
        raise ErrorRespuesta(
            f"el recurso {posicion} del dataset {dataset_id!r} no es un objeto JSON"
        )
    identificador = _texto_de(item, "id", f"recurso {posicion} del dataset {dataset_id!r}")
    formato = _texto_de(item, "format", f"recurso {identificador!r}", vacio_si_falta=True)
    mime = _texto_de(item, "mimetype", f"recurso {identificador!r}", vacio_si_falta=True)
    return RecursoDescubierto(
        dataset_id=dataset_id,
        id=identificador,
        nombre=_texto_de(item, "name", f"recurso {identificador!r}", vacio_si_falta=True),
        titulo=_texto_de(item, "title", f"recurso {identificador!r}", vacio_si_falta=True),
        formato=formato or mime,
        url=_texto_de(item, "url", f"recurso {identificador!r}", vacio_si_falta=True),
        tipo_archivo=_tipo_archivo_de(formato, mime),
    )


def _sobre_de(documento: Any, accion: str) -> Mapping[str, Any]:
    """El `result` del sobre CKAN: ``success`` true y objeto; si no, error claro."""
    if not isinstance(documento, Mapping):
        raise ErrorRespuesta(f"la respuesta de {accion} no es un objeto JSON")
    if documento.get("success") is not True:
        raise ErrorRespuesta(
            f"la API de {accion} devolvió success=false: {_detalle_ckan(documento)}"
        )
    resultado = documento.get("result")
    if not isinstance(resultado, Mapping):
        raise ErrorRespuesta(f"la respuesta de {accion} no trae 'result' como objeto")
    return resultado


def _detalle_ckan(documento: Mapping[str, Any]) -> str:
    """El mensaje de error del sobre CKAN, si lo trae; nunca el cuerpo completo."""
    error = documento.get("error")
    if isinstance(error, Mapping):
        mensaje = error.get("message")
        if isinstance(mensaje, str) and mensaje.strip():
            return mensaje
    return "sin detalle en la respuesta"


def _texto_de(item: Mapping[str, Any], clave: str, de: str, *, vacio_si_falta: bool = False) -> str:
    """Un campo texto del sobre; si falta y el campo es prescindible, vacío."""
    valor = item.get(clave)
    if valor is None and vacio_si_falta:
        return ""
    if not isinstance(valor, str) or (not valor.strip() and not vacio_si_falta):
        raise ErrorRespuesta(f"el campo {clave!r} de {de} no es texto: {valor!r}")
    return valor


def _tipo_archivo_de(formato: str, mime: str) -> str | None:
    """`archivo_csv`/`archivo_excel` si el formato o el MIME es CSV/XLSX; si no, None."""
    declarados = {texto.strip().lower() for texto in (formato, mime) if texto}
    for tipo, conocidos in _COMPATIBLES:
        if declarados & conocidos:
            return tipo
    return None


def _recurso_resuelto_de(recurso: Mapping[str, Any], config: ConfiguracionCkan) -> RecursoResuelto:
    """Comprueba URL absoluta y formato del recurso localizado y lo devuelve."""
    url = recurso.get("url")
    partes = urlsplit(url) if isinstance(url, str) else None
    if partes is None or partes.scheme not in ("http", "https") or not partes.netloc:
        raise ErrorRecurso(
            f"el recurso {config.resource_id!r} del dataset {config.dataset_id!r} no "
            f"tiene una URL absoluta http(s): {url!r}"
        )
    formato = recurso.get("format")
    mime = recurso.get("mimetype")
    tipo = _tipo_archivo_de(
        formato if isinstance(formato, str) else "",
        mime if isinstance(mime, str) else "",
    )
    if tipo is None:
        raise ErrorRecurso(
            f"el recurso {config.resource_id!r} del dataset {config.dataset_id!r} tiene "
            f"formato {formato!r} (MIME {mime!r}): solo CSV y XLSX se pueden ingerir"
        )
    return RecursoResuelto(tipo_archivo=tipo, url=url)


def _vista_de(origen: OrigenCkan, config: ConfiguracionCkan, recurso: RecursoResuelto) -> Any:
    """La vista `archivo_csv|archivo_excel` del mismo origen, con el recurso vigente.

    Satisface estructuralmente ``OrigenArchivo``: misma id de origen (el
    catálogo no ve un origen nuevo), el tipo que dicta el formato del recurso,
    la URL resuelta, la sección declarativa de archivo y la cortesía del
    origen, de la que FuenteArchivo saca su timeout por petición.
    """
    return _VistaArchivo(
        id=origen.id,
        tipo=recurso.tipo_archivo,
        url=recurso.url,
        configuracion_extraccion=config.archivo,
        cortesia=origen.cortesia,
    )


@dataclass(frozen=True)
class _VistaArchivo:
    """Lo que ``FuenteArchivo`` lee de un origen, ya resuelto para ckan."""

    id: str
    tipo: str
    url: str
    configuracion_extraccion: Mapping[str, Any]
    cortesia: Mapping[str, Any]
