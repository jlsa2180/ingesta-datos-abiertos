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
from ._cortesia import CortesiaPorDominio
from ._reintentos import PoliticaReintentos
from ._sobre_ckan import (
    ACCION_BUSCAR,
    ACCION_MOSTRAR,
    DatasetDescubierto,
    datasets_de,
    sobre_de,
    tipo_archivo_de,
)
from .archivo import FuenteArchivo


@dataclass(frozen=True)
class RecursoResuelto:
    """El recurso localizado en `package_show`, listo para delegar en B13."""

    tipo_archivo: str  # archivo_csv | archivo_excel
    url: str  # la URL VIGENTE en CKAN: puede cambiar entre ejecuciones sin reconfigurar


class FuenteCkan:
    """Conector de portales CKAN con descubrimiento y selección por id (B10).

    Implementa el protocolo ``Fuente`` de nucleo de forma estructural (no lo
    importa). Cliente HTTP, puerto del catálogo, cortesía por dominio, política de
    reintentos (B56) y límite ``tamano_maximo_fuente`` se inyectan al construir y
    viajan juntos a la ``FuenteArchivo`` interna, que asume toda la descarga y el
    parseo (streaming, límites, normalización y entrega auditada del mapeo): aquí
    solo se descubre y se resuelve. El ``timeout`` de cortesía de la búsqueda se
    inyecta al construir (sin origen que lo declare); la resolución y la descarga
    usan el ``cortesia.timeout`` del origen, igual que B09/B13. La cortesía por
    dominio (B50) espacia la resolución y cada descarga: el rate limit del origen
    manda, sin él hereda el global que viaja en la ``CortesiaPorDominio`` compartida,
    y la descarga puede caer en un dominio distinto del portal (cada uno con su
    turno propio). La política de reintentos cubre la cadena completa CKAN →
    archivo: cada acción de la API y la descarga delegada reintenta sus fallos
    transitorios con la MISMA política, que reserva el turno de cada intento en la
    cortesía que viaja dentro de ella.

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
        cortesia: CortesiaPorDominio | None = None,
        reintentos: PoliticaReintentos | None = None,
    ) -> None:
        # la MISMA cortesía gobierna la resolución y la descarga delegada: los
        # turnos por dominio (y el global heredado) viajan con el objeto compartido.
        # Con política, la cortesía que viaja DENTRO de ella es la que manda (una
        # sola pieza: mismo reloj y misma espera); sin política, la inyectada o una
        # propia
        self._reintentos = reintentos
        self._cortesia = (
            reintentos._cortesia if reintentos is not None else cortesia or CortesiaPorDominio()
        )
        # el límite y el contexto de auditoría los valida FuenteArchivo al
        # construirse: un solo criterio para ambos conectores (el mismo que B13);
        # la política viaja con la cortesía para que la cadena CKAN → archivo
        # reintente con la misma (criterio 2 de B56)
        self._archivo = FuenteArchivo(
            tamano_maximo_fuente=tamano_maximo_fuente,
            cliente=cliente,
            catalogo=catalogo,
            actor=actor,
            motivacion=motivacion,
            origen_cambio=origen_cambio,
            cortesia=self._cortesia,
            reintentos=reintentos,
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
            ACCION_BUSCAR,
            {"q": config.consulta, "rows": config.limite},
            config.timeout,
            None,  # sin origen que declare rate limit: hereda el global de la cortesía
            None,  # y sin sección cortesía: hereda los reintentos del global
        )
        return datasets_de(documento)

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
        recurso = self._resolver(config, origen.cortesia)
        yield from self._archivo.leer(_vista_de(origen, config, recurso))

    def _resolver(
        self, config: ConfiguracionCkan, seccion_cortesia: Mapping[str, Any] | None
    ) -> RecursoResuelto:
        """Localiza el recurso declarado por id en el dataset devuelto por CKAN.

        Exige el dataset solicitado y exactamente un recurso con el id; un
        recurso sin URL absoluta o con formato ajeno a CSV/XLSX se rechaza aquí,
        antes de mover un byte del fichero.
        """
        documento = self._accion(
            config.url_base,
            ACCION_MOSTRAR,
            {"id": config.dataset_id},
            config.timeout,
            config.rate_limit,
            seccion_cortesia,
        )
        resultado = sobre_de(documento, ACCION_MOSTRAR)
        if resultado.get("id") != config.dataset_id:
            raise ErrorRespuesta(
                f"{ACCION_MOSTRAR} devolvió el dataset {resultado.get('id')!r} y se "
                f"pidió {config.dataset_id!r}"
            )
        recursos = resultado.get("resources")
        if not isinstance(recursos, list):
            raise ErrorRespuesta(f"{ACCION_MOSTRAR} no trae 'result.resources' como lista")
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
        rate_limit: float | None,
        seccion_cortesia: Mapping[str, Any] | None,
    ) -> Any:
        """Ejecuta una acción de la API de CKAN y devuelve el documento JSON.

        Construye ``GET <base>/api/3/action/<accion>`` con los parámetros dados.
        La petición espera su turno de cortesía por dominio (el rate limit del
        origen, o el global heredado) y, con la política inyectada (B56), reintenta
        sus fallos transitorios según la sección ``cortesia`` del origen. Los
        fallos de red, HTTP no 2xx y JSON malformado se traducen a la jerarquía de
        errores de ``fuentes`` sin incluir el cuerpo completo.
        """

        def pedir() -> Any:
            extra = {"timeout": timeout} if timeout is not None else {}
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
                    f"la API de {accion} respondió {respuesta.status_code} para {url_base}",
                    estado=respuesta.status_code,
                    retry_after=respuesta.headers.get("retry-after"),
                )
            try:
                documento = json.loads(respuesta.text)
            except json.JSONDecodeError as error:
                raise ErrorRespuesta(
                    f"la respuesta de {accion} no es JSON válido: {error}"
                ) from error
            return documento

        cliente_propio = self._cliente is None
        cliente = self._cliente or httpx.Client()
        url = f"{url_base}/api/3/action/{accion}"
        try:
            if self._reintentos is None:
                self._cortesia.esperar_turno(url, rate_limit)
                return pedir()
            return self._reintentos.ejecutar(
                pedir, url=url, rate_limit=rate_limit, cortesia=seccion_cortesia
            )
        finally:
            if cliente_propio:
                cliente.close()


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
    tipo = tipo_archivo_de(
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
