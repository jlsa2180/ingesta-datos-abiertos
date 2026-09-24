# Conector json_api: lee una API JSON configurada de forma declarativa (URL, ruta de
# registros, parámetros, paginación y mapeo) y entrega filas por el protocolo `Fuente`
# de nucleo; nunca persiste (el mapeo de campos se entrega al catálogo vía
# `ReceptorCampos`, la interfaz estructural que satisface el Repositorio).

import json
import math
from collections.abc import Iterable, Iterator, Mapping
from typing import Any

import httpx

from ._config import (
    ConfiguracionJsonApi,
    ErrorDato,
    ErrorHttp,
    ErrorPaginacion,
    ErrorRed,
    ErrorRespuesta,
    OrigenJsonApi,
    ReceptorCampos,
    _ruta_texto,
    validar_configuracion,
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
