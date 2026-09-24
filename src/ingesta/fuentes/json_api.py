# Conector json_api: lee una API JSON configurada de forma declarativa (URL, ruta de
# registros, parámetros, paginación y mapeo) y entrega filas por el protocolo `Fuente`
# de nucleo; nunca persiste (el mapeo de campos se entrega al catálogo vía
# `ReceptorCampos`, la interfaz estructural que satisface el Repositorio).

import json
import math
import re
from collections.abc import Iterable, Iterator, Mapping
from dataclasses import dataclass
from typing import Any, Protocol
from urllib.parse import urlsplit

import httpx

TIPO_ORIGEN = "json_api"

_CLAVES_CONFIG = ("metodo", "ruta_registros", "parametros", "paginacion", "mapeo")
_CLAVES_PAGINACION = (
    "parametro_pagina",
    "parametro_tamano",
    "tamano_pagina",
    "primera_pagina",
    "paginas_max",
)
# Un nombre técnico acaba siendo columna del destino (CONTRACT-identificadores-sql):
# se restringe desde aquí a lo que normaliza sin ambigüedad.
_CLAVE_TECNICA = re.compile(r"[A-Za-z0-9_]+")
# Un paso de ruta es una clave de objeto o un índice entre corchetes: «country[0].value».
_PASO = re.compile(r"\[(\d+)\]|[^.\[\]]+")


class ErrorConfiguracion(ValueError):
    """La configuración declarativa del origen no es válida; se detecta antes de HTTP."""


class ErrorLectura(Exception):
    """Base de los fallos de extracción: la ejecución queda en error, sin datos parciales."""


class ErrorRed(ErrorLectura):
    """La petición no llegó o no se pudo completar (timeout, conexión)."""


class ErrorHttp(ErrorLectura):
    """La API respondió un estado HTTP no exitoso."""


class ErrorRespuesta(ErrorLectura):
    """La respuesta llegó pero no tiene la forma que declara la configuración."""


class ErrorDato(ErrorLectura):
    """Un valor de la respuesta no puede entregarse como JSON estándar."""


class ErrorPaginacion(ErrorLectura):
    """Se superó ``paginas_max`` sin llegar a una página vacía: la paginación no termina."""


@dataclass(frozen=True)
class Paginacion:
    """Paginación por número de página, declarada en la configuración del origen."""

    parametro_pagina: str
    parametro_tamano: str | None = None
    tamano_pagina: int | None = None
    primera_pagina: int = 1
    paginas_max: int | None = None


@dataclass(frozen=True)
class ConfiguracionJsonApi:
    """La configuración declarativa ya validada y resuelta a pasos de ruta."""

    url: str
    ruta_registros: tuple[str | int, ...]
    parametros: dict[str, str | int | float | bool | None]
    paginacion: Paginacion | None
    mapeo: dict[str, tuple[str | int, ...]] | None
    timeout: httpx.Timeout | None = None


class OrigenJsonApi(Protocol):
    """Lo que el conector lee de un origen registrado (la forma de ``OrigenRegistro``)."""

    id: str
    tipo: str
    url: str
    configuracion_extraccion: Mapping[str, Any]
    cortesia: Mapping[str, Any]


class ReceptorCampos(Protocol):
    """La parte del catálogo que el conector necesita para entregar el mapeo de campos.

    Interfaz estructural: la satisface el Repositorio del plano de control
    (``campos_de``, ``crear_campo``) sin que fuentes importe almacenamiento; quien
    ensambla la ingesta inyecta el receptor y el alta de campos es suya, no nuestra.
    """

    def campos_de(self, origen_id: str) -> Iterable[Any]: ...

    def crear_campo(
        self,
        origen_id: str,
        nombre_tecnico: str,
        nombre_visible: str,
        *,
        descripcion: str = "",
        tipo_dato: str | None = None,
        ruta_extraccion: str | None = None,
        incluido: bool = True,
    ) -> Any: ...


def validar_configuracion(origen: OrigenJsonApi) -> ConfiguracionJsonApi:
    """Valida de una pasada toda la configuración declarativa del origen, antes de HTTP.

    Rechaza URL no http(s), métodos distintos de GET, rutas mal formadas, parámetros
    no escalares, paginación incoherente y mapeos con nombres técnicos ambiguos.
    """
    if origen.tipo != TIPO_ORIGEN:
        raise ErrorConfiguracion(
            f"el conector {TIPO_ORIGEN} no gestiona el tipo de origen {origen.tipo!r}"
        )
    _rechazar_claves_desconocidas(
        origen.configuracion_extraccion, _CLAVES_CONFIG, "configuracion_extraccion"
    )
    _metodo_de(origen.configuracion_extraccion)
    return ConfiguracionJsonApi(
        url=_url_de(origen.url),
        ruta_registros=_ruta_registros_de(origen.configuracion_extraccion),
        parametros=_parametros_de(origen.configuracion_extraccion),
        paginacion=_paginacion_de(origen.configuracion_extraccion),
        mapeo=_mapeo_de(origen.configuracion_extraccion),
        timeout=_timeout_de(origen),
    )


class FuenteJsonApi:
    """Conector declarativo de APIs JSON: GET + paginación por página (B09, D5).

    Implementa el protocolo ``Fuente`` de nucleo de forma estructural (no lo importa).
    El cliente HTTP y el receptor de campos se inyectan: sin cliente se abre uno por
    lectura con el timeout de cortesía del origen; sin receptor no se toca el catálogo.
    """

    def __init__(
        self,
        *,
        cliente: httpx.Client | None = None,
        receptor_campos: ReceptorCampos | None = None,
    ) -> None:
        self._cliente = cliente
        self._receptor_campos = receptor_campos

    def leer(self, origen: OrigenJsonApi) -> Iterable[Mapping[str, object]]:
        """Recorre las páginas del origen y entrega una fila por registro.

        La configuración se valida y el mapeo de campos se entrega al catálogo antes
        de la primera petición; un fallo de lectura propaga ``ErrorLectura`` y nucleo
        lo registra cerrando la ejecución en error, sin datos parciales.
        """
        config = validar_configuracion(origen)
        self._entregar_campos(origen, config)
        return self._recorrer(origen, config)

    def _recorrer(
        self, origen: OrigenJsonApi, config: ConfiguracionJsonApi
    ) -> Iterator[Mapping[str, object]]:
        cliente_propio = self._cliente is None
        cliente = self._cliente or httpx.Client(timeout=config.timeout)
        try:
            pagina = config.paginacion.primera_pagina if config.paginacion else 0
            pedidas = 0
            while True:
                if config.paginacion is None and pedidas == 1:
                    return
                if (
                    config.paginacion is not None
                    and config.paginacion.paginas_max is not None
                    and pedidas >= config.paginacion.paginas_max
                ):
                    raise ErrorPaginacion(
                        f"se superó paginas_max={config.paginacion.paginas_max} sin llegar "
                        f"a una página vacía: la paginación declarada no termina"
                    )
                registros = self._pagina(cliente, config, pagina)
                pedidas += 1
                if not registros:  # página final vacía: así termina el recorrido
                    return
                for posicion, registro in enumerate(registros):
                    yield _fila_de(registro, config.mapeo, pagina, posicion)
                pagina += 1
        finally:
            if cliente_propio:
                cliente.close()

    def _pagina(
        self, cliente: httpx.Client, config: ConfiguracionJsonApi, pagina: int
    ) -> list[Any]:
        parametros = dict(config.parametros)
        if config.paginacion is not None:
            parametros[config.paginacion.parametro_pagina] = pagina
            if config.paginacion.parametro_tamano is not None:
                parametros[config.paginacion.parametro_tamano] = config.paginacion.tamano_pagina
        try:
            respuesta = cliente.get(config.url, params=parametros)
        except httpx.TimeoutException as error:
            raise ErrorRed(f"timeout pidiendo {config.url}: {error}") from error
        except httpx.HTTPError as error:
            raise ErrorRed(f"fallo de red pidiendo {config.url}: {error}") from error
        if not 200 <= respuesta.status_code < 300:
            raise ErrorHttp(
                f"la API respondió {respuesta.status_code} para {respuesta.request.url}"
            )
        try:
            documento = json.loads(respuesta.text)
        except json.JSONDecodeError as error:
            raise ErrorRespuesta(f"la respuesta no es JSON válido: {error}") from error
        return _registros_de(documento, config.ruta_registros)

    def _entregar_campos(self, origen: OrigenJsonApi, config: ConfiguracionJsonApi) -> None:
        """Crea en el catálogo los campos del mapeo que falten (criterio 3 de B09).

        Sin receptor inyectado no se toca el catálogo. Los campos que ya existen se
        dejan como estén —nombre_visible, incluido… son decisión del usuario—: el
        mapeo declarativo añade los que faltan, no reescribe los que hay. Sin mapeo
        (registros tal cual) no hay campos que entregar.
        """
        if self._receptor_campos is None or config.mapeo is None:
            return
        existentes = {campo.nombre_tecnico for campo in self._receptor_campos.campos_de(origen.id)}
        for tecnico, pasos in config.mapeo.items():
            if tecnico not in existentes:
                self._receptor_campos.crear_campo(
                    origen.id, tecnico, tecnico, ruta_extraccion=_ruta_texto(pasos)
                )


def _metodo_de(config: Mapping[str, Any]) -> str:
    """El método declarado; solo GET (no-objetivos de B09: sin POST ni autenticación)."""
    metodo = config.get("metodo", "GET")
    if not isinstance(metodo, str) or metodo.upper() != "GET":
        raise ErrorConfiguracion(f"metodo debe ser GET, no {metodo!r}")
    return "GET"


def _url_de(url: str) -> str:
    if not isinstance(url, str) or not url or any(c.isspace() for c in url):
        raise ErrorConfiguracion(f"URL no válida: {url!r}")
    partes = urlsplit(url)
    if partes.scheme not in ("http", "https") or not partes.netloc:
        raise ErrorConfiguracion(f"URL no válida: {url!r} (se requiere http o https)")
    return url


def _ruta_registros_de(config: Mapping[str, Any]) -> tuple[str | int, ...]:
    if "ruta_registros" not in config:
        raise ErrorConfiguracion("falta ruta_registros: la clave donde está la lista de registros")
    ruta = config["ruta_registros"]
    if not isinstance(ruta, str):
        raise ErrorConfiguracion(f"ruta_registros debe ser texto, no {type(ruta).__name__}")
    return _pasos(ruta, "ruta_registros")


def _parametros_de(config: Mapping[str, Any]) -> dict[str, str | int | float | bool | None]:
    parametros = config.get("parametros", {})
    if not isinstance(parametros, Mapping):
        raise ErrorConfiguracion("parametros debe ser un objeto de valores escalares")
    for clave, valor in parametros.items():
        if not isinstance(clave, str) or not clave:
            raise ErrorConfiguracion(f"nombre de parámetro no válido: {clave!r}")
        if not _es_escalar(valor):
            raise ErrorConfiguracion(f"el parámetro {clave!r} no es un valor escalar: {valor!r}")
        if isinstance(valor, float) and not math.isfinite(valor):
            raise ErrorConfiguracion(f"el parámetro {clave!r} no es finito: {valor!r}")
    return dict(parametros)


def _paginacion_de(config: Mapping[str, Any]) -> Paginacion | None:
    if "paginacion" not in config:
        return None
    paginacion = config["paginacion"]
    if not isinstance(paginacion, Mapping):
        raise ErrorConfiguracion("paginacion debe ser un objeto declarativo")
    _rechazar_claves_desconocidas(paginacion, _CLAVES_PAGINACION, "paginacion")
    parametro_pagina = paginacion.get("parametro_pagina")
    if not isinstance(parametro_pagina, str) or not parametro_pagina:
        raise ErrorConfiguracion("paginacion necesita parametro_pagina (el nombre del parámetro)")
    parametro_tamano = paginacion.get("parametro_tamano")
    tamano_pagina = paginacion.get("tamano_pagina")
    if (parametro_tamano is None) != (tamano_pagina is None):
        raise ErrorConfiguracion(
            "parametro_tamano y tamano_pagina se declaran juntos o no se declaran"
        )
    _entero_de(paginacion, "tamano_pagina", minimo=1)
    _entero_de(paginacion, "primera_pagina", minimo=0)
    _entero_de(paginacion, "paginas_max", minimo=1)
    return Paginacion(
        parametro_pagina=parametro_pagina,
        parametro_tamano=parametro_tamano,
        tamano_pagina=tamano_pagina,
        primera_pagina=paginacion.get("primera_pagina", 1),
        paginas_max=paginacion.get("paginas_max"),
    )


def _mapeo_de(config: Mapping[str, Any]) -> dict[str, tuple[str | int, ...]] | None:
    if "mapeo" not in config:
        return None
    mapeo = config["mapeo"]
    if not isinstance(mapeo, Mapping):
        raise ErrorConfiguracion("mapeo debe ser un objeto campo_técnico → ruta")
    if not mapeo:
        raise ErrorConfiguracion("mapeo vacío: omítelo para pasar los registros tal cual")
    vistos: dict[str, str] = {}
    resuelto: dict[str, tuple[str | int, ...]] = {}
    for tecnico, ruta in mapeo.items():
        if not isinstance(tecnico, str) or not _CLAVE_TECNICA.fullmatch(tecnico):
            raise ErrorConfiguracion(
                f"nombre técnico de campo no válido: {tecnico!r} (letras, dígitos y _)"
            )
        forma = tecnico.lower()
        if forma in vistos:
            raise ErrorConfiguracion(
                f"los campos {vistos[forma]!r} y {tecnico!r} normalizan a la misma columna"
            )
        vistos[forma] = tecnico
        if not isinstance(ruta, str):
            raise ErrorConfiguracion(
                f"la ruta de {tecnico!r} debe ser texto, no {type(ruta).__name__}"
            )
        resuelto[tecnico] = _pasos(ruta, f"mapeo[{tecnico}]")
    return resuelto


def _pasos(ruta: str, de: str) -> tuple[str | int, ...]:
    """Convierte «country[0].value» en pasos; la cadena vacía es la raíz del documento.

    Un paso se separa del anterior por un punto, salvo el índice entre corchetes,
    que va pegado a lo que acota («country[0]», «[0][1]»).
    """
    pasos: list[str | int] = []
    posicion = 0
    reconocido = False
    for coincidencia in _PASO.finditer(ruta):
        es_indice = coincidencia.group(1) is not None
        if reconocido:
            pegado = coincidencia.start() == posicion
            con_punto = coincidencia.start() == posicion + 1 and ruta[posicion] == "."
            if (pegado and not es_indice) or (not pegado and not con_punto):
                # «a..b», «[1]x» o «.a»: ni pegado a un índice ni tras punto
                raise ErrorConfiguracion(f"ruta {de} no válida: {ruta!r}")
        elif coincidencia.start() != 0:
            raise ErrorConfiguracion(f"ruta {de} no válida: {ruta!r}")
        reconocido = True
        posicion = coincidencia.end()
        pasos.append(int(coincidencia.group(1)) if es_indice else coincidencia.group(0))
    if not reconocido and ruta != "":
        raise ErrorConfiguracion(f"ruta {de} no válida: {ruta!r}")
    if reconocido and posicion != len(ruta):  # p. ej. «a.»: separador sin paso que lo siga
        raise ErrorConfiguracion(f"ruta {de} no válida: {ruta!r}")
    return tuple(pasos)


def _ruta_texto(pasos: tuple[str | int, ...]) -> str:
    """Reconstruye la ruta declarativa («country.value», «[1]») para ruta_extraccion."""
    partes: list[str] = []
    for paso in pasos:
        partes.append(
            f"[{paso}]" if isinstance(paso, int) else (paso if not partes else f".{paso}")
        )
    return "".join(partes)


def _registros_de(documento: Any, pasos: tuple[str | int, ...]) -> list[Any]:
    lista = _valor_en(documento, pasos, "ruta_registros")
    if not isinstance(lista, list):
        raise ErrorRespuesta(
            f"ruta_registros no apunta a la lista de registros: es {type(lista).__name__}"
        )
    for posicion, registro in enumerate(lista):
        if not isinstance(registro, Mapping):
            raise ErrorRespuesta(f"el registro {posicion} de la página no es un objeto JSON")
    return lista


def _fila_de(
    registro: Mapping[str, Any],
    mapeo: dict[str, tuple[str | int, ...]] | None,
    pagina: int,
    posicion: int,
) -> dict[str, object]:
    """Extrae los campos declarados (o el registro entero, sin mapeo) de un registro."""
    if mapeo is None:
        return {clave: _normalizar(valor, str(clave)) for clave, valor in registro.items()}
    fila: dict[str, object] = {}
    for tecnico, pasos in mapeo.items():
        try:
            fila[tecnico] = _normalizar(_valor_en(registro, pasos, f"mapeo[{tecnico}]"), tecnico)
        except ErrorRespuesta as error:
            raise ErrorRespuesta(f"registro {posicion} de la página {pagina}: {error}") from error
    return fila


def _valor_en(documento: Any, pasos: tuple[str | int, ...], de: str) -> Any:
    valor = documento
    for paso in pasos:
        if isinstance(paso, int):
            if not isinstance(valor, list) or paso >= len(valor):
                raise ErrorRespuesta(f"la ruta {de} no existe (índice {paso} fuera de la lista)")
            valor = valor[paso]
        else:
            if not isinstance(valor, Mapping) or paso not in valor:
                raise ErrorRespuesta(f"la ruta {de} no existe (falta la clave {paso!r})")
            valor = valor[paso]
    return valor


def _normalizar(valor: Any, ruta: str) -> object:
    """Conserva tipos y nulos JSON tal cual y rechaza lo que JSON no permite.

    El número 1 y el texto \"1\" siguen siendo distintos: nada se coerciona. NaN e
    Infinity no son JSON (RFC 8259): se rechazan con error explícito en lugar de
    producir un documento no estándar aguas abajo (hash canónico, SQLite, CSV).
    """
    if valor is None or isinstance(valor, (str, bool)):
        return valor
    if isinstance(valor, int):
        return valor
    if isinstance(valor, float):
        if math.isnan(valor) or math.isinf(valor):
            raise ErrorDato(f"el valor de {ruta} es {valor}: JSON no permite NaN ni Infinity")
        return valor
    if isinstance(valor, Mapping):
        return {clave: _normalizar(item, f"{ruta}.{clave}") for clave, item in valor.items()}
    if isinstance(valor, (list, tuple)):
        return [_normalizar(item, f"{ruta}[{posicion}]") for posicion, item in enumerate(valor)]
    raise ErrorDato(
        f"el valor de {ruta} es de tipo {type(valor).__name__}: no es serializable a JSON"
    )


def _timeout_de(origen: OrigenJsonApi) -> httpx.Timeout | None:
    """El timeout de cortesía del origen; sin él manda el valor por defecto de httpx.

    Nada de valores de producto en duro (NFR6): el global lo definirá Configuracion
    (B22) y llegará por la cortesía del origen.
    """
    timeout = (origen.cortesia or {}).get("timeout")
    if timeout is None:
        return None
    if isinstance(timeout, bool) or not isinstance(timeout, (int, float)) or timeout <= 0:
        raise ErrorConfiguracion(f"cortesia.timeout no válido: {timeout!r}")
    return httpx.Timeout(timeout)


def _es_escalar(valor: Any) -> bool:
    return valor is None or isinstance(valor, (str, bool, int, float))


def _entero_de(paginacion: Mapping[str, Any], clave: str, *, minimo: int) -> int | None:
    valor = paginacion.get(clave)
    if valor is None:
        return None
    if isinstance(valor, bool) or not isinstance(valor, int) or valor < minimo:
        raise ErrorConfiguracion(f"paginacion.{clave} debe ser un entero ≥ {minimo}: {valor!r}")
    return valor


def _rechazar_claves_desconocidas(
    declarado: Mapping[str, Any], validas: tuple[str, ...], de: str
) -> None:
    desconocidas = sorted(set(declarado) - set(validas))
    if desconocidas:
        raise ErrorConfiguracion(
            f"claves no reconocidas en {de}: {desconocidas} (válidas: {list(validas)})"
        )
