# Conector tabla_html: descarga una página estática (selector CSS de la tabla y
# mapeo de columnas declarativos) y entrega sus filas por el protocolo `Fuente` de
# nucleo; nunca persiste (el mapeo de campos se entrega al catálogo por el puerto
# INTF-catalogo-rutas-extraccion, que el ensamblado le inyecta) y no consulta
# persistencia para nada: el límite `tamano_maximo_fuente` llega inyectado de
# `Configuracion` al construirlo. Con la cortesía del origen: consulta el
# robots.txt del mismo origen con un User-Agent identificable, aplica
# `cortesia.timeout` a ambas peticiones y respeta `cortesia.rate_limit` (o el
# global heredado) por dominio con reloj y espera inyectables, compartidos con
# los demás conectores por la `CortesiaPorDominio` inyectada. Con la
# `PoliticaReintentos` inyectada (B56), robots y página reintentan sus fallos
# transitorios con esperas acotadas (`cortesia.reintentos` del origen sobre el
# global `reintentos_default`), reservando el turno de cada intento en la cortesía
# que viaja dentro de la política.

from collections.abc import Callable, Iterable, Iterator, Mapping
from typing import Any

import httpx

from ingesta.catalogo import PuertoRutasExtraccion, validar_contexto_cambio

from ._config import ErrorConfiguracion, ErrorHttp, ErrorRed, ErrorRespuesta
from ._config_archivo import ErrorTamano, _entero_de
from ._config_tabla_html import (
    ConfiguracionTablaHtml,
    ErrorRobots,
    OrigenTablaHtml,
    validar_configuracion,
)
from ._cortesia import CortesiaPorDominio
from ._reintentos import PoliticaReintentos
from ._robots import permite, reglas_de, url_robots
from ._tabla_sencilla import cabecera_de, celdas_de, seleccion_de, tabla_de
from .json_api import MOTIVACION_AUTOMATICA


class FuenteTablaHtml:
    """Conector declarativo de tablas HTML estáticas (B12).

    Implementa el protocolo ``Fuente`` de nucleo de forma estructural (no lo
    importa). Cliente HTTP, puerto del catálogo, User-Agent identificable, límite
    ``tamano_maximo_fuente`` (positivo, desde ``Configuracion``: B22 lo cableará)
    y la cortesía por dominio compartida —o su par reloj/espera, nunca ambos— se
    inyectan al construir: nada consulta persistencia aquí. Detalle completo en
    CONTRACT-tabla-html-declarativa (docs/atlas/CONTRATOS.md); resumen del
    recorrido de cada ``leer``:

    - la configuración se valida entera antes del primer HTTP
      (``validar_configuracion``, con el validador de mapeos de B13);
    - antes de pedir la página se consulta el robots.txt del mismo origen con el
      User-Agent inyectado: una regla que deniegue la URL aborta con
      ``ErrorRobots`` sin pedir el HTML; un robots.txt ausente (404) permite
      continuar; timeouts, red y otros estados no exitosos se traducen a la
      jerarquía de errores de ``fuentes`` sin cuerpos ni credenciales;
    - robots.txt y página se descargan por streaming con el límite comprobado
      contra ``Content-Length`` y contra los bytes acumulados: se aborta antes de
      parsear; ``cortesia.timeout`` manda en ambas peticiones, también con
      cliente inyectado (por petición, sin mutar el del llamador);
    - ``cortesia.rate_limit`` (peticiones máximas por segundo) espacia por
      dominio las peticiones de robots y de página con el reloj y la espera
      inyectados; sin rate limit declarado hereda el global
      ``rate_limit_default_por_dominio`` que viaja en la ``CortesiaPorDominio``
      (compartida por la composición con los demás conectores, también entre
      orígenes concurrentes); sin ninguno no hay espera artificial;
    - el HTML se parsea con selectolax y el selector debe resolver exactamente
      una ``<table>`` sencilla: una única fila de cabecera ``<th>`` y filas de
      datos ``<td>`` sin rowspan/colspan (tabla ausente, selector no único,
      cabeceras necesarias cambiadas, spans, tablas anidadas, filas
      incompatibles o mapeo no resoluble son ``ErrorEstructura``, la categoría
      estable de B52 que consumen el monitor y las alertas);
    - el mapeo se resuelve contra la cabecera normalizada y se entrega al
      catálogo solo cuando la tabla completa ya está validada (nada a medias),
      con el plan previo de B09; las filas se entregan con el texto de cada
      celda —nulos si está vacía—, sin inferencia ni coerción de tipos.
    """

    def __init__(
        self,
        *,
        tamano_maximo_fuente: int,
        user_agent: str,
        cliente: httpx.Client | None = None,
        catalogo: PuertoRutasExtraccion | None = None,
        actor: str = "sistema",
        motivacion: str = "",
        origen_cambio: str = "sistema",
        reloj: Callable[[], float] | None = None,
        espera: Callable[[float], None] | None = None,
        cortesia: CortesiaPorDominio | None = None,
        reintentos: PoliticaReintentos | None = None,
    ) -> None:
        if (
            isinstance(tamano_maximo_fuente, bool)
            or not isinstance(tamano_maximo_fuente, int)
            or tamano_maximo_fuente <= 0
        ):
            raise ErrorConfiguracion(
                f"tamano_maximo_fuente debe ser un entero positivo, no {tamano_maximo_fuente!r}"
            )
        if not isinstance(user_agent, str) or not user_agent.strip():
            raise ErrorConfiguracion(
                f"user_agent debe ser un texto identificable no vacío: {user_agent!r}"
            )
        if origen_cambio == "sistema" and not motivacion.strip():
            motivacion = MOTIVACION_AUTOMATICA
        # validación estricta: todo contexto aceptado sirve para altas y para el
        # cambio de ruta, que exige motivación siempre
        validar_contexto_cambio(actor, motivacion, origen_cambio)
        self._tamano_maximo = tamano_maximo_fuente
        self._user_agent = user_agent.strip()
        self._cliente = cliente
        self._catalogo = catalogo
        self._actor = actor
        self._motivacion = motivacion
        self._origen_cambio = origen_cambio
        # la cortesía inyectada (compartida) manda; el par reloj/espera solo gobierna
        # la cortesía propia de la fuente: dar ambos es ambiguo (¿qué pasa con el par?)
        # y se rechaza al construir en vez de ignorarse sin aviso
        if cortesia is not None and (reloj is not None or espera is not None):
            raise ErrorConfiguracion(
                "cortesia y reloj/espera son excluyentes: el reloj y la espera de la "
                "cortesía compartida se inyectan en la propia CortesiaPorDominio"
            )
        self._cortesia = cortesia or CortesiaPorDominio(reloj=reloj, espera=espera)
        self._reintentos = reintentos
        # con política, la cortesía que viaja DENTRO de ella es la que manda en las
        # peticiones (es una sola pieza: mismo reloj y misma espera): el par
        # reloj/espera propio queda solo para la cortesía sin política
        if reintentos is not None:
            self._cortesia = reintentos._cortesia

    def leer(self, origen: OrigenTablaHtml) -> Iterable[Mapping[str, object]]:
        """Descarga robots.txt y página del origen y entrega una fila por ``<tr>`` de datos.

        La configuración se valida antes de la primera petición; el mapeo de
        campos se resuelve contra la cabecera y se entrega al catálogo solo
        después de validar la tabla completa. Un fallo de lectura propaga un
        error de la familia ``ErrorLectura`` y nucleo lo registra cerrando la
        ejecución en error, sin datos parciales.
        """
        config = validar_configuracion(origen)
        return self._recorrer(origen, config)

    def _recorrer(
        self, origen: OrigenTablaHtml, config: ConfiguracionTablaHtml
    ) -> Iterator[Mapping[str, object]]:
        cliente_propio = self._cliente is None
        cliente = self._cliente or httpx.Client(timeout=config.timeout)
        try:
            self._respetar_robots(cliente, config, origen.cortesia)
            contenido = self._descargar_pagina(cliente, config, origen.cortesia)
            tabla = tabla_de(contenido, config.selector, config.url)
            cabecera = cabecera_de(tabla, config.url)
            celdas = celdas_de(tabla, len(cabecera), config.url)
            # mapeo resuelto contra la cabecera: la entrega al catálogo no va a medias
            seleccion = seleccion_de(cabecera, config.mapeo, config.url)
            self._entregar_campos(origen, config, cabecera, seleccion)
            for valores in celdas:
                yield dict(
                    zip(config.mapeo, (valores[posicion] for posicion in seleccion), strict=True)
                )
        finally:
            if cliente_propio:
                cliente.close()

    def _respetar_robots(
        self,
        cliente: httpx.Client,
        config: ConfiguracionTablaHtml,
        seccion_cortesia: Mapping[str, Any] | None,
    ) -> None:
        """Consulta el robots.txt del mismo origen y aborta si deniega la URL.

        Un robots.txt ausente (404) permite continuar; otro estado no exitoso,
        un timeout o un fallo de red se traducen a la jerarquía de errores de
        ``fuentes``. La consulta cuenta como petición del dominio en el rate
        limit y descarga por streaming con el mismo límite de tamaño que la
        página: nada del servidor entra en memoria sin acotar.
        """
        url = url_robots(config.url)
        texto = self._pedir(
            url,
            config.rate_limit,
            seccion_cortesia,
            lambda: self._descargar_robots(cliente, url, config.timeout),
        )
        if texto is not None and not permite(reglas_de(texto), config.url, self._user_agent):
            raise ErrorRobots(
                f"el robots.txt de {url} deniega la URL declarada: no se pide la página "
                f"(agente {self._user_agent!r})"
            )

    def _descargar_robots(
        self, cliente: httpx.Client, url: str, timeout: httpx.Timeout | None
    ) -> str | None:
        """Descarga el robots.txt y lo devuelve como texto; ``None`` si no existe (404)."""
        # el timeout de cortesía manda también sobre un cliente inyectado (por
        # petición, sin mutar el cliente propio del llamador)
        extra = {"timeout": timeout} if timeout is not None else {}
        try:
            with cliente.stream("GET", url, headers=self._cabeceras(), **extra) as respuesta:
                if respuesta.status_code == 404:
                    return None
                if not 200 <= respuesta.status_code < 300:
                    raise ErrorHttp(
                        f"la consulta de robots.txt respondió {respuesta.status_code} para {url}",
                        estado=respuesta.status_code,
                        retry_after=respuesta.headers.get("retry-after"),
                    )
                bruto = self._bytes_de(respuesta, url)
        except httpx.TimeoutException as error:
            raise ErrorRed(f"timeout consultando {url}: {error}") from error
        except httpx.HTTPError as error:
            raise ErrorRed(f"fallo de red consultando {url}: {error}") from error
        try:
            return bruto.decode("utf-8")
        except UnicodeDecodeError as error:
            raise ErrorRespuesta(f"el robots.txt de {url} no es UTF-8 legible: {error}") from error

    def _descargar_pagina(
        self,
        cliente: httpx.Client,
        config: ConfiguracionTablaHtml,
        seccion_cortesia: Mapping[str, Any] | None,
    ) -> bytes:
        def descargar() -> bytes:
            extra = {"timeout": config.timeout} if config.timeout is not None else {}
            try:
                with cliente.stream(
                    "GET", config.url, headers=self._cabeceras(), **extra
                ) as respuesta:
                    if not 200 <= respuesta.status_code < 300:
                        raise ErrorHttp(
                            f"la página respondió {respuesta.status_code} para {config.url}",
                            estado=respuesta.status_code,
                            retry_after=respuesta.headers.get("retry-after"),
                        )
                    return self._bytes_de(respuesta, config.url)
            except httpx.TimeoutException as error:
                raise ErrorRed(f"timeout descargando {config.url}: {error}") from error
            except httpx.HTTPError as error:
                raise ErrorRed(f"fallo de red descargando {config.url}: {error}") from error

        return self._pedir(config.url, config.rate_limit, seccion_cortesia, descargar)

    def _bytes_de(self, respuesta: Any, url: str) -> bytes:
        """Lee la respuesta por streaming con el límite en dos controles.

        ``Content-Length`` se comprueba al empezar (rechazo inmediato sin
        transferir); los bytes acumulados se comprueban en cada chunk y son la
        defensa real cuando la cabecera falta o miente. Un superávit aborta con
        ``ErrorTamano`` antes de parsear.
        """
        declarado = _entero_de(respuesta.headers.get("content-length"))
        if declarado is not None and declarado > self._tamano_maximo:
            raise ErrorTamano(
                f"la descarga de {url} declara Content-Length {declarado} y supera "
                f"tamano_maximo_fuente={self._tamano_maximo}"
            )
        trozos: list[bytes] = []
        acumulado = 0
        for trozo in respuesta.iter_bytes():
            acumulado += len(trozo)
            if acumulado > self._tamano_maximo:
                raise ErrorTamano(
                    f"la descarga de {url} supera tamano_maximo_fuente={self._tamano_maximo} "
                    f"({acumulado} bytes acumulados, sin Content-Length fiable)"
                )
            trozos.append(trozo)
        return b"".join(trozos)

    def _pedir(
        self,
        url: str,
        rate_limit: float | None,
        seccion_cortesia: Mapping[str, Any] | None,
        accion: Callable[[], Any],
    ) -> Any:
        """Ejecuta una petición con turno de cortesía y, si la hay, reintentos.

        Delega en la cortesía por dominio compartida (B50): el rate limit del
        origen manda y, si no declara ninguno, hereda el global que viaja en el
        objeto; sin ninguno no introduce espera artificial. El turno se reserva
        bajo cerrojo, así que robots y página —y los orígenes concurrentes del
        mismo dominio— quedan espaciados aunque esperen en hilos distintos. Con
        la política de reintentos inyectada (B56), cada intento —el primero
        incluido— reserva turno en la cortesía que viaja dentro de ella y los
        fallos transitorios esperan y se reintentan según la sección
        ``cortesia`` del origen.
        """
        if self._reintentos is None:
            self._cortesia.esperar_turno(url, rate_limit)
            return accion()
        return self._reintentos.ejecutar(
            accion, url=url, rate_limit=rate_limit, cortesia=seccion_cortesia
        )

    def _entregar_campos(
        self,
        origen: OrigenTablaHtml,
        config: ConfiguracionTablaHtml,
        cabecera: list[str],
        seleccion: list[int],
    ) -> None:
        """Entrega el mapeo al catálogo por el puerto de rutas de extracción.

        Llega llamado con la tabla y el mapeo ya resueltos (``_recorrer``).
        Igual que B09/B13: los campos que faltan se dan de alta con la cabecera
        visible como ``ruta_extraccion``; los que ya existen solo actualizan la
        ruta si cambió (no-op sin evento si coincide): ``nombre_visible``,
        ``incluido`` y la demás edición del usuario nunca se reescriben, y los
        campos retirados del mapeo no se borran. Nada se escribe hasta tener el
        plan completo de altas y cambios y validarlo contra las reglas del propio
        catálogo (colisiones normalizadas y contexto de auditoría). Cada
        operación se invoca por separado, sin transacción externa. Sin puerto
        inyectado no se toca el catálogo.
        """
        if self._catalogo is None:
            return
        existentes = {campo.nombre_tecnico: campo for campo in self._catalogo.campos_de(origen.id)}
        contexto = {
            "actor": self._actor,
            "motivacion": self._motivacion,
            "origen_cambio": self._origen_cambio,
        }
        rutas = {
            tecnico: cabecera[posicion]
            for tecnico, posicion in zip(config.mapeo, seleccion, strict=True)
        }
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

        La alta releva la motivación solo en el flujo automático (``sistema``) y
        el cambio de ruta la exige siempre (B30). Si alguna no cuadra, se
        rechaza con ``ErrorConfiguracion`` sin haber escrito nada.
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

    @staticmethod
    def _rechazar_colision(tecnico: str, existentes: Mapping[str, Any]) -> None:
        forma = tecnico.lower()
        for existente in existentes:
            if existente != tecnico and existente.lower() == forma:
                raise ErrorConfiguracion(
                    f"el campo {tecnico!r} del mapeo colisiona normalizado con el campo "
                    f"existente {existente!r} del catálogo: serían la misma columna del "
                    "destino; unifica el nombre técnico en el mapeo o en el catálogo"
                )

    def _cabeceras(self) -> dict[str, str]:
        """El User-Agent identificable inyectado, en ambas peticiones (robots y página)."""
        return {"user-agent": self._user_agent}
