# Conector tabla_html: descarga una página estática (selector CSS de la tabla y
# mapeo de columnas declarativos) y entrega sus filas por el protocolo `Fuente` de
# nucleo; nunca persiste (el mapeo de campos se entrega al catálogo por el puerto
# INTF-catalogo-rutas-extraccion, que el ensamblado le inyecta) y no consulta
# persistencia para nada: el límite `tamano_maximo_fuente` llega inyectado de
# `Configuracion` al construirlo. Con la cortesía del origen: consulta el
# robots.txt del mismo origen con un User-Agent identificable, aplica
# `cortesia.timeout` a ambas peticiones y respeta `cortesia.rate_limit` por
# dominio con reloj y espera inyectables.

import time
from collections.abc import Callable, Iterable, Iterator, Mapping
from typing import Any
from urllib.parse import urlsplit

import httpx
from selectolax.parser import HTMLParser

from ingesta.catalogo import PuertoRutasExtraccion, validar_contexto_cambio

from ._config import ErrorConfiguracion, ErrorHttp, ErrorRed, ErrorRespuesta
from ._config_archivo import ErrorTamano, _entero_de
from ._config_tabla_html import (
    ConfiguracionTablaHtml,
    ErrorRobots,
    OrigenTablaHtml,
    validar_configuracion,
)
from ._robots import permite, reglas_de, url_robots
from .json_api import MOTIVACION_AUTOMATICA


class FuenteTablaHtml:
    """Conector declarativo de tablas HTML estáticas (B12).

    Implementa el protocolo ``Fuente`` de nucleo de forma estructural (no lo
    importa). Cliente HTTP, puerto del catálogo, User-Agent identificable, límite
    ``tamano_maximo_fuente`` (positivo, desde ``Configuracion``: B22 lo cableará)
    y el par reloj/espera de la cortesía se inyectan al construir: nada consulta
    persistencia aquí. Detalle completo en CONTRACT-tabla-html-declarativa
    (docs/atlas/CONTRATOS.md); resumen del recorrido de cada ``leer``:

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
      inyectados; sin rate limit declarado no hay espera artificial;
    - el HTML se parsea con selectolax y el selector debe resolver exactamente
      una ``<table>`` sencilla: una única fila de cabecera ``<th>`` y filas de
      datos ``<td>`` sin rowspan/colspan (cabeceras vacías o duplicadas, spans,
      tablas anidadas o filas con otro número de celdas son ``ErrorRespuesta``);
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
        self._reloj = reloj or time.monotonic
        self._espera = espera or time.sleep
        self._ultimo_por_dominio: dict[str, float] = {}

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
            self._respetar_robots(cliente, config)
            contenido = self._descargar_pagina(cliente, config)
            tabla = self._tabla_de(contenido, config)
            cabecera = self._cabecera_de(tabla)
            celdas = self._celdas_de(tabla, len(cabecera))
            # mapeo resuelto contra la cabecera: la entrega al catálogo no va a medias
            seleccion = self._seleccion_de(cabecera, config)
            self._entregar_campos(origen, config, cabecera, seleccion)
            for valores in celdas:
                yield dict(
                    zip(config.mapeo, (valores[posicion] for posicion in seleccion), strict=True)
                )
        finally:
            if cliente_propio:
                cliente.close()

    def _respetar_robots(self, cliente: httpx.Client, config: ConfiguracionTablaHtml) -> None:
        """Consulta el robots.txt del mismo origen y aborta si deniega la URL.

        Un robots.txt ausente (404) permite continuar; otro estado no exitoso,
        un timeout o un fallo de red se traducen a la jerarquía de errores de
        ``fuentes``. La consulta cuenta como petición del dominio en el rate
        limit y descarga por streaming con el mismo límite de tamaño que la
        página: nada del servidor entra en memoria sin acotar.
        """
        url = url_robots(config.url)
        self._esperar_turno(url, config.rate_limit)
        texto = self._descargar_robots(cliente, url, config.timeout)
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
                        f"la consulta de robots.txt respondió {respuesta.status_code} para {url}"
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

    def _descargar_pagina(self, cliente: httpx.Client, config: ConfiguracionTablaHtml) -> bytes:
        self._esperar_turno(config.url, config.rate_limit)
        extra = {"timeout": config.timeout} if config.timeout is not None else {}
        try:
            with cliente.stream("GET", config.url, headers=self._cabeceras(), **extra) as respuesta:
                if not 200 <= respuesta.status_code < 300:
                    raise ErrorHttp(
                        f"la página respondió {respuesta.status_code} para {config.url}"
                    )
                return self._bytes_de(respuesta, config.url)
        except httpx.TimeoutException as error:
            raise ErrorRed(f"timeout descargando {config.url}: {error}") from error
        except httpx.HTTPError as error:
            raise ErrorRed(f"fallo de red descargando {config.url}: {error}") from error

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

    def _esperar_turno(self, url: str, rate_limit: float | None) -> None:
        """Espacia las peticiones por dominio según ``rate_limit`` (peticiones por segundo).

        Si al dominio ya se le pidió algo, espera con el reloj y la espera
        inyectados lo que falte para cumplir el intervalo; sin rate limit
        declarado no introduce ninguna espera artificial. La marca se toma
        después de la espera: mide el momento real de la petición.
        """
        if rate_limit is None:
            return
        dominio = urlsplit(url).netloc
        intervalo = 1.0 / rate_limit
        ahora = self._reloj()
        ultimo = self._ultimo_por_dominio.get(dominio)
        if ultimo is not None:
            falta = intervalo - (ahora - ultimo)
            if falta > 0:
                self._espera(falta)
                ahora = self._reloj()
        self._ultimo_por_dominio[dominio] = ahora

    def _tabla_de(self, contenido: bytes, config: ConfiguracionTablaHtml) -> Any:
        """Resuelve el selector contra el HTML y devuelve la única tabla sencilla.

        Un selector que no resuelva nada, que resuelva varios nodos o que acierte
        en algo que no es una ``<table>`` es ``ErrorRespuesta``; una tabla con
        tablas anidadas o celdas con rowspan/colspan también: es el alcance
        sencillo de B12, no un parser de wikitables arbitrarias.
        """
        try:
            texto = contenido.decode("utf-8")
        except UnicodeDecodeError as error:
            raise ErrorRespuesta(f"el HTML de {config.url} no es UTF-8 legible: {error}") from error
        coincidentes = HTMLParser(texto).css(config.selector)
        if not coincidentes:
            raise ErrorRespuesta(
                f"el selector {config.selector!r} no resolvió ninguna <table> en {config.url}"
            )
        if len(coincidentes) > 1:
            raise ErrorRespuesta(
                f"el selector {config.selector!r} resolvió {len(coincidentes)} nodos: "
                "debe resolver exactamente una <table>"
            )
        tabla = coincidentes[0]
        if tabla.tag != "table":
            raise ErrorRespuesta(
                f"el selector {config.selector!r} resolvió un <{tabla.tag}>, no una <table>"
            )
        if _contiene_tabla(tabla):
            raise ErrorRespuesta(
                "la tabla seleccionada contiene tablas anidadas: fuera del alcance de "
                "tablas sencillas"
            )
        self._rechazar_spans(tabla)
        return tabla

    def _rechazar_spans(self, tabla: Any) -> None:
        for celda in tabla.css("th") + tabla.css("td"):
            if "rowspan" in celda.attributes or "colspan" in celda.attributes:
                raise ErrorRespuesta(
                    "la tabla usa rowspan/colspan: fuera del alcance de tablas sencillas"
                )

    def _cabecera_de(self, tabla: Any) -> list[str]:
        """El texto normalizado de la única fila de cabecera ``<th>``.

        Una tabla sin filas, una primera fila que mezcle ``<td>`` o que no lleve
        ``<th>``, celdas de cabecera vacías o dos con el mismo texto normalizado
        son ``ErrorRespuesta``: sin cabecera no hay mapeo posible.
        """
        filas = tabla.css("tr")
        if not filas:
            raise ErrorRespuesta("la tabla no tiene filas: falta la fila de cabecera <th>")
        if filas[0].css("td"):
            raise ErrorRespuesta(
                "la primera fila mezcla <td> con la cabecera: la cabecera debe ser "
                "una única fila de celdas <th>"
            )
        ths = filas[0].css("th")
        if not ths:
            raise ErrorRespuesta("la primera fila no es una cabecera de celdas <th>")
        nombres = [_normalizado(_texto_de(th)) for th in ths]
        for posicion, nombre in enumerate(nombres):
            if not nombre:
                raise ErrorRespuesta(f"la celda {posicion} de la cabecera de la tabla está vacía")
        duplicadas = sorted({nombre for nombre in nombres if nombres.count(nombre) > 1})
        if duplicadas:
            raise ErrorRespuesta(f"la cabecera de la tabla tiene columnas duplicadas: {duplicadas}")
        return nombres

    def _celdas_de(self, tabla: Any, ancho: int) -> list[list[str | None]]:
        """Lee y valida todas las filas de datos ``<td>`` antes de entregar nada.

        Cada fila debe llevar exactamente el número de celdas de la cabecera y
        ninguna ``<th>``; la celda vacía es un nulo y el resto, texto visible
        normalizado, sin inferencia ni coerción de tipos. Se materializa la tabla
        (pequeña por el alcance y el límite de tamaño) para que la entrega del
        mapeo al catálogo no llegue nunca con filas inválidas por descubrir.
        """
        celdas: list[list[str | None]] = []
        for numero, fila in enumerate(tabla.css("tr")[1:], start=2):
            if fila.css("th"):
                raise ErrorRespuesta(f"la fila {numero} mezcla <th> con las celdas <td> de datos")
            tds = fila.css("td")
            if not tds:
                raise ErrorRespuesta(f"la fila {numero} no tiene celdas <td>")
            if len(tds) != ancho:
                raise ErrorRespuesta(
                    f"la fila {numero} tiene {len(tds)} celdas y la cabecera {ancho} columnas"
                )
            celdas.append([_normalizado(_texto_de(td)) or None for td in tds])
        return celdas

    @staticmethod
    def _seleccion_de(cabecera: list[str], config: ConfiguracionTablaHtml) -> list[int]:
        """Resuelve contra la cabecera la posición que alimenta cada campo del mapeo.

        El mapeo declara cabeceras visibles: se comparan normalizadas con la
        cabecera de la tabla. Un mapeo hacia una cabecera que no está falla aquí,
        ANTES de entregar nada al catálogo: el alta no se hace a medias.
        """
        posicion_de = {nombre: posicion for posicion, nombre in enumerate(cabecera)}
        faltan = [
            visible for visible in config.mapeo.values() if _normalizado(visible) not in posicion_de
        ]
        if faltan:
            raise ErrorRespuesta(
                f"el mapeo declara cabeceras que no están en la tabla: {faltan} "
                f"(cabecera: {cabecera})"
            )
        return [posicion_de[_normalizado(visible)] for visible in config.mapeo.values()]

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


def _texto_de(nodo: Any) -> str:
    """El texto visible del nodo, descendiendo por los hijos y decodificando entidades."""
    return nodo.text(deep=True, separator=" ", strip=True)


def _contiene_tabla(nodo: Any) -> bool:
    """¿Hay alguna ``<table>`` en el subárbol del nodo, excluido él mismo?

    El CSS de selectolax incluye al propio nodo en la búsqueda, así que la
    detección de tablas anidadas va por recorrido recursivo del subárbol.
    """
    hijo = nodo.child
    while hijo is not None:
        if hijo.tag == "table" or _contiene_tabla(hijo):
            return True
        hijo = hijo.next
    return False


def _normalizado(texto: str) -> str:
    """Colapsa las rachas de blancos internas a un espacio y recorta los bordes."""
    return " ".join(texto.split())
