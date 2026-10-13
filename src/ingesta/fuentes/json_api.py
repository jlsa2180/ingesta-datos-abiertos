# Conector json_api: lee una API JSON configurada de forma declarativa (URL, ruta de
# registros, parámetros, paginación y mapeo) y entrega filas por el protocolo `Fuente`
# de nucleo; nunca persiste (el mapeo de campos se entrega al catálogo por el puerto
# INTF-catalogo-rutas-extraccion, que el ensamblado le inyecta).

import json
import math
from collections.abc import Callable, Iterable, Iterator, Mapping
from typing import Any

import httpx

from ingesta.catalogo import PuertoRutasExtraccion, validar_contexto_cambio

from ._config import (
    ConfiguracionJsonApi,
    ErrorConfiguracion,
    ErrorDato,
    ErrorHttp,
    ErrorPaginacion,
    ErrorRed,
    ErrorRespuesta,
    OrigenJsonApi,
    _ruta_texto,
    validar_configuracion,
)
from ._cortesia import CortesiaPorDominio
from ._reintentos import PoliticaReintentos

# Motivación del flujo automático (``origen_cambio="sistema"`` sin motivación
# declarada): el catálogo la exige siempre en el cambio de ruta (B30), y con ella
# también las altas quedan explicadas en el historial.
MOTIVACION_AUTOMATICA = (
    "mantenimiento automático del mapeo declarado en la configuración del origen"
)


class FuenteJsonApi:
    """Conector declarativo de APIs JSON: GET + paginación por página (B09, D5).

    Implementa el protocolo ``Fuente`` de nucleo de forma estructural (no lo importa).
    El cliente HTTP y el puerto del catálogo se inyectan: sin cliente se abre uno
    propio, que se cierra al terminar; sin puerto no se toca el catálogo. El timeout
    de cortesía del origen se aplica en cada petición, tanto con el cliente propio
    como con uno inyectado (se pasa por petición, sin mutar el cliente del llamador).
    La cortesía por dominio (B50) espacia cada petición según ``cortesia.rate_limit``
    del origen o el global ``rate_limit_default_por_dominio`` que viaja en la
    ``CortesiaPorDominio`` inyectada: la composición comparte una instancia entre
    todos los conectores, también entre orígenes concurrentes. Con la
    ``PoliticaReintentos`` inyectada (B56) cada petición reintenta sus fallos
    transitorios con esperas acotadas (``cortesia.reintentos`` del origen sobre el
    global ``reintentos_default``); la política lleva dentro la cortesía compartida y
    reserva el turno de cada intento, también el primero.

    El contexto de auditoría (``actor``, ``motivacion``, ``origen_cambio``) lo aporta
    el llamador y acompaña a cada alta y cambio de ruta que se entrega al catálogo;
    con ``origen_cambio="importacion"`` o ``"manual"``, actor y motivación son
    obligatorios (lo valida el propio catálogo y aquí, antes de HTTP). En el flujo
    automático (``origen_cambio="sistema"``), una motivación sin declarar se
    sustituye por ``MOTIVACION_AUTOMATICA``: el cambio de ruta del catálogo la exige
    siempre y así toda operación queda auditada. Antes de escribir nada se
    planifican todas las altas y cambios y se valida su contexto con las reglas del
    propio catálogo: un contexto inválido se rechaza con ``ErrorConfiguracion`` sin
    dejar altas parciales. Cada ``crear_campo`` y ``cambiar_ruta_extraccion`` es una
    operación auditada atómica por sí misma (CONTRACT-historial-rutas-atomico): la
    entrega de varios campos NO es un lote atómico.
    """

    def __init__(
        self,
        *,
        cliente: httpx.Client | None = None,
        catalogo: PuertoRutasExtraccion | None = None,
        actor: str = "sistema",
        motivacion: str = "",
        origen_cambio: str = "sistema",
        cortesia: CortesiaPorDominio | None = None,
        reintentos: PoliticaReintentos | None = None,
    ) -> None:
        if origen_cambio == "sistema" and not motivacion.strip():
            motivacion = MOTIVACION_AUTOMATICA
        # validación estricta: todo contexto aceptado sirve para altas y para el
        # cambio de ruta, que exige motivación siempre
        validar_contexto_cambio(actor, motivacion, origen_cambio)
        self._cliente = cliente
        self._catalogo = catalogo
        self._actor = actor
        self._motivacion = motivacion
        self._origen_cambio = origen_cambio
        self._reintentos = reintentos
        # con política, la cortesía que viaja DENTRO de ella es la que manda en las
        # peticiones (es una sola pieza: mismo reloj y misma espera); sin política,
        # la cortesía inyectada o una propia
        self._cortesia = (
            reintentos._cortesia if reintentos is not None else cortesia or CortesiaPorDominio()
        )

    def leer(self, origen: OrigenJsonApi) -> Iterable[Mapping[str, object]]:
        """Recorre las páginas del origen y entrega una fila por registro.

        La configuración se valida antes de la primera petición; el mapeo de campos
        se entrega al catálogo solo después de recibir y validar la primera página,
        de modo que una API que falla no deja campos dados de alta. Un fallo de
        lectura propaga ``ErrorLectura`` y nucleo lo registra cerrando la ejecución
        en error, sin datos parciales.
        """
        config = validar_configuracion(origen)
        return self._recorrer(origen, config)

    def _recorrer(
        self, origen: OrigenJsonApi, config: ConfiguracionJsonApi
    ) -> Iterator[Mapping[str, object]]:
        cliente_propio = self._cliente is None
        cliente = self._cliente or httpx.Client(timeout=config.timeout)
        try:
            pagina = config.paginacion.primera_pagina if config.paginacion else 0
            pedidas = 0
            primera = True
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
                registros = self._pagina(cliente, config, pagina, origen.cortesia)
                pedidas += 1
                if primera:
                    # primera página recibida y validada (JSON, ruta y estados HTTP):
                    # solo ahora se entrega el mapeo al catálogo (hallazgo 4)
                    self._entregar_campos(origen, config)
                    primera = False
                if not registros:  # página final vacía: así termina el recorrido
                    return
                for posicion, registro in enumerate(registros):
                    yield _fila_de(registro, config.mapeo, pagina, posicion)
                pagina += 1
        finally:
            if cliente_propio:
                cliente.close()

    def _pagina(
        self,
        cliente: httpx.Client,
        config: ConfiguracionJsonApi,
        pagina: int,
        seccion_cortesia: Mapping[str, Any] | None,
    ) -> list[Any]:
        parametros = dict(config.parametros)
        if config.paginacion is not None:
            parametros[config.paginacion.parametro_pagina] = pagina
            if config.paginacion.parametro_tamano is not None:
                parametros[config.paginacion.parametro_tamano] = config.paginacion.tamano_pagina
        # el timeout de cortesía manda también sobre un cliente inyectado (hallazgo 5):
        # por petición para no mutar el cliente propio del llamador; sin cortesía no se
        # toca nada y manda el timeout del cliente
        extra = {"timeout": config.timeout} if config.timeout is not None else {}

        def pedir() -> list[Any]:
            try:
                respuesta = cliente.get(config.url, params=parametros, **extra)
            except httpx.TimeoutException as error:
                raise ErrorRed(f"timeout pidiendo {config.url}: {error}") from error
            except httpx.HTTPError as error:
                raise ErrorRed(f"fallo de red pidiendo {config.url}: {error}") from error
            if not 200 <= respuesta.status_code < 300:
                raise ErrorHttp(
                    f"la API respondió {respuesta.status_code} para {respuesta.request.url}",
                    estado=respuesta.status_code,
                    retry_after=respuesta.headers.get("retry-after"),
                )
            try:
                documento = json.loads(respuesta.text)
            except json.JSONDecodeError as error:
                raise ErrorRespuesta(f"la respuesta no es JSON válido: {error}") from error
            return _registros_de(documento, config.ruta_registros)

        # turno de cortesía (B50) e intentos de la política inyectada (B56): el rate
        # limit y los reintentos vigentes salen de la sección cortesía del origen
        return self._pedir(config.url, config.rate_limit, seccion_cortesia, pedir)

    def _pedir(
        self,
        url: str,
        rate_limit: float | None,
        seccion_cortesia: Mapping[str, Any] | None,
        accion: Callable[[], list[Any]],
    ) -> list[Any]:
        """Ejecuta una petición con turno de cortesía y, si la hay, reintentos.

        Sin política inyectada es el comportamiento de B50 (turno y una petición);
        con ella, cada intento —el primero incluido— reserva turno en la cortesía
        que viaja dentro de la política y los fallos transitorios esperan y se
        reintentan según la sección ``cortesia`` del origen.
        """
        if self._reintentos is None:
            self._cortesia.esperar_turno(url, rate_limit)
            return accion()
        return self._reintentos.ejecutar(
            accion, url=url, rate_limit=rate_limit, cortesia=seccion_cortesia
        )

    def _entregar_campos(self, origen: OrigenJsonApi, config: ConfiguracionJsonApi) -> None:
        """Entrega el mapeo al catálogo por el puerto de rutas de extracción.

        Los campos que faltan se dan de alta; los que ya existen solo actualizan
        ``ruta_extraccion`` si cambió (es un no-op sin evento si coincide):
        ``nombre_visible``, ``incluido`` y la demás edición del usuario nunca se
        reescriben, y los campos retirados del mapeo no se borran. Nada se escribe
        hasta tener el plan completo de altas y cambios y validarlo contra las
        reglas del propio catálogo (colisiones normalizadas y contexto de
        auditoría de cada tipo de operación), de modo que un mapeo o un contexto
        inválido no deje altas a medias. Cada operación se invoca por separado,
        sin transacción externa: son atómicas individualmente, no como lote. Sin
        puerto inyectado o sin mapeo no se toca el catálogo.
        """
        if self._catalogo is None or config.mapeo is None:
            return
        existentes = {campo.nombre_tecnico: campo for campo in self._catalogo.campos_de(origen.id)}
        contexto = {
            "actor": self._actor,
            "motivacion": self._motivacion,
            "origen_cambio": self._origen_cambio,
        }
        rutas = {tecnico: _ruta_texto(pasos) for tecnico, pasos in config.mapeo.items()}
        altas: list[tuple[str, str]] = []
        cambios: list[tuple[str, str]] = []
        for tecnico in rutas:  # nada se escribe hasta planificar todas
            if tecnico not in existentes:
                self._rechazar_colision(tecnico, existentes)
        for tecnico, ruta in rutas.items():
            campo = existentes.get(tecnico)
            if campo is None:
                altas.append((tecnico, ruta))
            elif campo.ruta_extraccion != ruta:
                cambios.append((campo.id, ruta))
        self._validar_plan(altas, cambios, contexto)
        for tecnico, ruta in altas:
            self._catalogo.crear_campo(
                origen.id, tecnico, tecnico, ruta_extraccion=ruta, **contexto
            )
        for campo_id, ruta in cambios:
            self._catalogo.cambiar_ruta_extraccion(campo_id, ruta, **contexto)

    def _validar_plan(
        self,
        altas: list[tuple[str, str]],
        cambios: list[tuple[str, str]],
        contexto: Mapping[str, str],
    ) -> None:
        """Valida el contexto de cada tipo de operación del plan antes de escribir.

        Reproduce las reglas con que el catálogo admitirá cada una: la alta releva
        la motivación solo en el flujo automático (``sistema``) y el cambio de
        ruta la exige siempre (B30). Si alguna no cuadra, se rechaza con el error
        propio del conector y sin haber escrito nada.
        """
        if altas:
            self._validar_contexto(contexto, motivacion_opcional=self._origen_cambio == "sistema")
        if cambios:
            self._validar_contexto(contexto, motivacion_opcional=False)

    @staticmethod
    def _validar_contexto(contexto: Mapping[str, str], *, motivacion_opcional: bool) -> None:
        try:
            validar_contexto_cambio(**contexto, motivacion_opcional=motivacion_opcional)
        except ValueError as error:
            raise ErrorConfiguracion(
                f"el contexto de auditoría no sirve para entregar el mapeo al catálogo: {error}"
            ) from error

    def _rechazar_colision(self, tecnico: str, existentes: Mapping[str, Any]) -> None:
        forma = tecnico.lower()
        for existente in existentes:
            if existente != tecnico and existente.lower() == forma:
                raise ErrorConfiguracion(
                    f"el campo {tecnico!r} del mapeo colisiona normalizado con el campo "
                    f"existente {existente!r} del catálogo: serían la misma columna del "
                    "destino; unifica el nombre técnico en el mapeo o en el catálogo"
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
