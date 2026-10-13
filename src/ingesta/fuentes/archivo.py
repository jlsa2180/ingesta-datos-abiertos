# Conector archivo: descarga un CSV o XLSX publicado (URL, hoja, fila de cabecera y
# mapeo declarativos) y entrega sus filas por el protocolo `Fuente` de nucleo; nunca
# persiste (el mapeo de campos se entrega al catálogo por el puerto
# INTF-catalogo-rutas-extraccion, que el ensamblado le inyecta) y no consulta
# persistencia para nada: el límite `tamano_maximo_fuente` llega inyectado de
# `Configuracion` al construirlo.

import csv
import zipfile
from collections.abc import Callable, Iterable, Iterator, Mapping
from contextlib import ExitStack, closing
from pathlib import Path
from typing import Any

import httpx
from openpyxl import load_workbook

from ingesta.catalogo import PuertoRutasExtraccion, validar_contexto_cambio

from ._celdas_archivo import hoja_de, sin_relleno, temporal, valor_csv, valor_xlsx
from ._config import ErrorConfiguracion, ErrorHttp, ErrorRed, ErrorRespuesta
from ._config_archivo import (
    FORMATO_CSV,
    ConfiguracionArchivo,
    ErrorTamano,
    OrigenArchivo,
    _entero_de,
    validar_configuracion,
)
from ._cortesia import CortesiaPorDominio
from ._reintentos import PoliticaReintentos
from .json_api import MOTIVACION_AUTOMATICA


class FuenteArchivo:
    """Conector declarativo de ficheros CSV y XLSX publicados en HTTP (B13).

    Implementa el protocolo ``Fuente`` de nucleo de forma estructural (no lo
    importa). Cliente HTTP, puerto del catálogo y límite ``tamano_maximo_fuente``
    (positivo, desde ``Configuracion``: B22 lo cableará) se inyectan al construir:
    nada consulta persistencia aquí. Detalle completo en
    CONTRACT-archivo-declarativa (docs/atlas/CONTRATOS.md): resumen —

    - la configuración se valida entera antes del primer HTTP (``validar_configuracion``);
      sin autodetección: un CSV con BOM exige declarar ``codificacion: utf-8-sig``;
    - la cortesía por dominio (B50) espacia la descarga según ``cortesia.rate_limit``
      del origen o el global ``rate_limit_default_por_dominio`` que viaja en la
      ``CortesiaPorDominio`` inyectada (la composición comparte una instancia entre
      todos los conectores, también entre orígenes concurrentes); con la
      ``PoliticaReintentos`` inyectada (B56) la descarga reintenta sus fallos
      transitorios con esperas acotadas (``cortesia.reintentos`` del origen sobre el
      global ``reintentos_default``): cada intento reserva turno en la cortesía que
      viaja dentro de la política;
    - la descarga va por streaming al temporal que el parser necesita, con el límite
      comprobado contra ``Content-Length`` y también sobre los bytes acumulados;
      en XLSX el límite cubre además el contenido descomprimido (el fichero es un
      ZIP y openpyxl lo expande sin tope propio): se aborta antes de parsear y el
      temporal se limpia siempre, también ante error;
    - CSV (stdlib) y XLSX (openpyxl ``read_only=True, data_only=True``) con el mismo
      contenido producen los mismos registros: claves de texto, celda vacía como
      nulo, tipos sin coaccionar y nada que JSON no permita;
    - el mapeo se resuelve contra la cabecera y se entrega al catálogo solo tras
      descargar y validar la estructura del fichero, con el plan previo de B09
      (nada escrito a medias, contexto auditado, motivación automática en el flujo
      ``sistema``); cada operación del catálogo es atómica por sí misma y la entrega
      NO es un lote (no hay transacción externa). Se entrega tras la estructura, no
      tras leer el fichero entero: un error en filas posteriores puede llegar con el
      mapeo ya dado de alta; no se materializa el fichero completo para evitarlo.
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
        if origen_cambio == "sistema" and not motivacion.strip():
            motivacion = MOTIVACION_AUTOMATICA
        # validación estricta: todo contexto aceptado sirve para altas y para el
        # cambio de ruta, que exige motivación siempre
        validar_contexto_cambio(actor, motivacion, origen_cambio)
        self._tamano_maximo = tamano_maximo_fuente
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

    def leer(self, origen: OrigenArchivo) -> Iterable[Mapping[str, object]]:
        """Descarga el fichero del origen y entrega una fila por línea/fila de datos.

        La configuración se valida antes de la primera petición; el mapeo de campos
        se resuelve contra la cabecera y se entrega al catálogo solo después de
        descargar y validar la estructura del fichero. Un fallo de lectura propaga
        un error de la familia ``ErrorLectura`` y nucleo lo registra cerrando la
        ejecución en error, sin datos parciales.
        """
        config = validar_configuracion(origen)
        return self._recorrer(origen, config)

    def _recorrer(
        self, origen: OrigenArchivo, config: ConfiguracionArchivo
    ) -> Iterator[Mapping[str, object]]:
        cliente_propio = self._cliente is None
        cliente = self._cliente or httpx.Client(timeout=config.timeout)
        ruta = temporal(config.formato)
        try:
            self._descargar(cliente, config, ruta, origen.cortesia)
            with ExitStack() as pila:
                brutas, cabecera, normalizar = self._abrir(config, ruta, pila)
                # mapeo resuelto contra la cabecera: la entrega al catálogo no va a medias
                seleccion = self._seleccion_de(cabecera, config)
                self._entregar_campos(origen, config)
                yield from self._datos(brutas, cabecera, config, normalizar, seleccion)
        except (UnicodeDecodeError, csv.Error) as error:
            raise ErrorRespuesta(
                f"el contenido de {config.url} no se pudo leer como CSV con la "
                f"codificación declarada ({config.codificacion}): {error}"
            ) from error
        finally:
            Path(ruta).unlink(missing_ok=True)
            if cliente_propio:
                cliente.close()

    def _descargar(
        self,
        cliente: httpx.Client,
        config: ConfiguracionArchivo,
        ruta: str,
        seccion_cortesia: Mapping[str, Any] | None,
    ) -> None:
        """Descarga por streaming al temporal, con el límite en dos controles.

        ``Content-Length`` se comprueba al empezar (rechazo inmediato sin
        transferir); los bytes acumulados se comprueban en cada chunk y son la
        defensa real cuando la cabecera falta o miente. Un superávit aborta con
        ``ErrorTamano`` antes de parsear; el temporal queda a cero y lo limpia el
        ``finally`` de ``_recorrer``. La petición espera su turno de cortesía por
        dominio (el rate limit del origen, o el global heredado) y, con la política
        inyectada (B56), reintenta sus fallos transitorios según la sección
        ``cortesia`` del origen.
        """

        def descargar() -> None:
            # el timeout de cortesía manda también sobre un cliente inyectado (por
            # petición, sin mutar el cliente propio del llamador)
            extra = {"timeout": config.timeout} if config.timeout is not None else {}
            acumulado = 0
            try:
                with cliente.stream("GET", config.url, **extra) as respuesta:
                    if not 200 <= respuesta.status_code < 300:
                        raise ErrorHttp(
                            f"la descarga respondió {respuesta.status_code} para {config.url}",
                            estado=respuesta.status_code,
                            retry_after=respuesta.headers.get("retry-after"),
                        )
                    declarado = _entero_de(respuesta.headers.get("content-length"))
                    if declarado is not None and declarado > self._tamano_maximo:
                        raise ErrorTamano(
                            f"la descarga de {config.url} declara Content-Length "
                            f"{declarado} y supera tamano_maximo_fuente={self._tamano_maximo}"
                        )
                    with open(ruta, "wb") as fichero:
                        for trozo in respuesta.iter_bytes():
                            acumulado += len(trozo)
                            if acumulado > self._tamano_maximo:
                                raise ErrorTamano(
                                    f"la descarga de {config.url} supera "
                                    f"tamano_maximo_fuente={self._tamano_maximo} "
                                    f"({acumulado} bytes acumulados, sin Content-Length "
                                    "fiable)"
                                )
                            fichero.write(trozo)
            except httpx.TimeoutException as error:
                raise ErrorRed(f"timeout descargando {config.url}: {error}") from error
            except httpx.HTTPError as error:
                raise ErrorRed(f"fallo de red descargando {config.url}: {error}") from error

        self._pedir(config.url, config.rate_limit, seccion_cortesia, descargar)

    def _pedir(
        self,
        url: str,
        rate_limit: float | None,
        seccion_cortesia: Mapping[str, Any] | None,
        accion: Callable[[], Any],
    ) -> Any:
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

    def _abrir(
        self, config: ConfiguracionArchivo, ruta: str, pila: ExitStack
    ) -> tuple[Iterator[Any], list[str], Callable[[Any, int, int], object]]:
        """Abre el fichero descargado con el parser del formato, sobre la pila del
        recorrido, y devuelve el iterador de filas brutas, la cabecera validada y la
        función que normaliza cada celda del formato."""
        if config.formato == FORMATO_CSV:
            # el fichero lo gestiona la pila del recorrido (SIM115): se cierra al
            # salir del with de _recorrer; strict rechaza el quoting malformado;
            # sin autodetección: un BOM exige declarar utf-8-sig (si no queda
            # dentro de la primera clave)
            fichero = pila.enter_context(
                open(ruta, encoding=config.codificacion, newline="")  # noqa: SIM115
            )
            brutas: Iterator[Any] = csv.reader(fichero, delimiter=config.separador, strict=True)
            normalizar = valor_csv
        else:
            # el límite manda también sobre lo descomprimido, antes de que openpyxl
            # expanda el ZIP
            self._limitar_xlsx(ruta, config)
            try:
                libro = load_workbook(ruta, read_only=True, data_only=True)
            except Exception as error:  # openpyxl abre una zoo (BadZipFile, InvalidFileException…)
                raise ErrorRespuesta(
                    f"el XLSX de {config.url} no es legible (contenido corrupto): {error}"
                ) from error
            pila.enter_context(closing(libro))
            # read_only rellena cada fila con None hasta el ancho de la hoja: el
            # relleno final no son celdas presentes, se recorta (una celda vacía
            # intermedia o un vacío explícito de CSV siguen siendo celdas)
            brutas = (
                sin_relleno(fila) for fila in hoja_de(libro, config).iter_rows(values_only=True)
            )
            normalizar = valor_xlsx
        cabecera = self._cabecera_de(brutas, config)
        return brutas, cabecera, normalizar

    def _limitar_xlsx(self, ruta: str, config: ConfiguracionArchivo) -> None:
        """Acota el contenido descomprimido del XLSX con ``tamano_maximo_fuente``.

        Un XLSX es un ZIP y openpyxl lo expande sin tope propio: una descarga
        dentro del límite puede ocupar gigas en memoria (contenido muy
        compresible). Se suma el tamaño descomprimido de las entradas del ZIP;
        un superávit aborta con ``ErrorTamano`` y un ZIP ilegible es
        ``ErrorRespuesta``, igual que el resto de contenido corrupto.
        """
        try:
            with zipfile.ZipFile(ruta) as comprimido:
                expandido = sum(entrada.file_size for entrada in comprimido.infolist())
        except zipfile.BadZipFile as error:
            raise ErrorRespuesta(
                f"el XLSX de {config.url} no es legible (contenido corrupto): {error}"
            ) from error
        if expandido > self._tamano_maximo:
            raise ErrorTamano(
                f"el XLSX de {config.url} expande {expandido} bytes descomprimidos y "
                f"supera tamano_maximo_fuente={self._tamano_maximo}"
            )

    def _cabecera_de(self, brutas: Iterator[Any], config: ConfiguracionArchivo) -> list[str]:
        for numero, celdas in enumerate(brutas):
            if numero < config.fila_cabecera:
                continue  # preámbulo antes de la fila de cabecera declarada
            return self._validar_cabecera(celdas, numero)
        raise ErrorRespuesta(
            f"no hay fila de cabecera en el índice {config.fila_cabecera}: el fichero "
            "se agotó antes"
        )

    def _validar_cabecera(self, celdas: Iterable[Any], numero: int) -> list[str]:
        nombres: list[str] = []
        for posicion, celda in enumerate(celdas):
            if not isinstance(celda, str) or not celda.strip():
                raise ErrorRespuesta(
                    f"la celda {posicion} de la cabecera (fila {numero}) está vacía o "
                    f"no es texto: {celda!r}"
                )
            nombres.append(celda)
        duplicadas = sorted({nombre for nombre in nombres if nombres.count(nombre) > 1})
        if duplicadas:
            raise ErrorRespuesta(
                f"la cabecera de la fila {numero} tiene columnas duplicadas: {duplicadas}"
            )
        return nombres

    @staticmethod
    def _seleccion_de(cabecera: list[str], config: ConfiguracionArchivo) -> list[int]:
        """Resuelve contra la cabecera las posiciones que alimentan cada registro.

        Sin mapeo pasan todas las columnas con su nombre de cabecera; con mapeo,
        la posición de cada columna declarada. Un mapeo hacia una columna que no
        está falla aquí, ANTES de entregar nada al catálogo: el alta no se hace
        a medias.
        """
        if config.mapeo is None:
            return list(range(len(cabecera)))
        posicion_de = {nombre: posicion for posicion, nombre in enumerate(cabecera)}
        faltan = [columna for columna in config.mapeo.values() if columna not in posicion_de]
        if faltan:
            raise ErrorRespuesta(
                f"el mapeo declara columnas que no están en la cabecera: {faltan} "
                f"(cabecera: {cabecera})"
            )
        return [posicion_de[columna] for columna in config.mapeo.values()]

    def _datos(
        self,
        brutas: Iterator[Any],
        cabecera: list[str],
        config: ConfiguracionArchivo,
        normalizar: Any,
        seleccion: list[int],
    ) -> Iterator[dict[str, object]]:
        """Entrega las filas de datos ya normalizadas y con la selección aplicada.

        ``seleccion`` es la que resolvió ``_seleccion_de`` contra la cabecera.
        Una fila con más celdas que la cabecera se rechaza; las celdas ausentes se
        completan con ``None`` y una fila toda vacía (línea en blanco del CSV, fila
        sin contenido del XLSX) se salta. Los errores de filas posteriores (una
        fila irregular, una celda no serializable) pueden llegar con el mapeo ya
        entregado al catálogo: es el momento que fija ``_recorrer``, no se
        materializa el fichero entero para retrasar la entrega.
        """
        for numero, celdas in enumerate(brutas, start=config.fila_cabecera + 1):
            if len(celdas) > len(cabecera):
                raise ErrorRespuesta(
                    f"la fila {numero} tiene {len(celdas)} celdas y la cabecera "
                    f"{len(cabecera)} columnas"
                )
            valores = [normalizar(celda, numero, posicion) for posicion, celda in enumerate(celdas)]
            if all(valor is None for valor in valores):
                continue  # fila en blanco: no es un registro todo nulos
            valores.extend([None] * (len(cabecera) - len(valores)))
            elegidos = [valores[posicion] for posicion in seleccion]
            if config.mapeo is None:
                yield dict(zip(cabecera, elegidos, strict=True))
            else:
                yield dict(zip(config.mapeo, elegidos, strict=True))

    def _entregar_campos(self, origen: OrigenArchivo, config: ConfiguracionArchivo) -> None:
        """Entrega el mapeo al catálogo por el puerto de rutas de extracción.

        Llega llamado con el mapeo ya resuelto contra la cabecera (``_recorrer``).
        Igual que B09: los campos que faltan se dan de alta con la columna como
        ``ruta_extraccion``; los que ya existen solo actualizan la ruta si cambió
        (no-op sin evento si coincide): ``nombre_visible``, ``incluido`` y la demás
        edición del usuario nunca se reescriben, y los campos retirados del mapeo no
        se borran. Nada se escribe hasta tener el plan completo de altas y cambios y
        validarlo contra las reglas del propio catálogo (colisiones normalizadas y
        contexto de auditoría). Cada operación se invoca por separado, sin
        transacción externa. Sin puerto inyectado o sin mapeo no se toca el catálogo.
        """
        if self._catalogo is None or config.mapeo is None:
            return
        existentes = {campo.nombre_tecnico: campo for campo in self._catalogo.campos_de(origen.id)}
        contexto = {
            "actor": self._actor,
            "motivacion": self._motivacion,
            "origen_cambio": self._origen_cambio,
        }
        altas: list[tuple[str, str]] = []
        cambios: list[tuple[str, str]] = []
        for tecnico in config.mapeo:  # nada se escribe hasta planificar todas
            if tecnico not in existentes:
                self._rechazar_colision(tecnico, existentes)
        for tecnico, columna in config.mapeo.items():
            campo = existentes.get(tecnico)
            if campo is None:
                altas.append((tecnico, columna))
            elif campo.ruta_extraccion != columna:
                cambios.append((campo.id, columna))
        self._validar_plan(altas, cambios, contexto)
        for tecnico, columna in altas:
            self._catalogo.crear_campo(
                origen.id, tecnico, tecnico, ruta_extraccion=columna, **contexto
            )
        for campo_id, columna in cambios:
            self._catalogo.cambiar_ruta_extraccion(campo_id, columna, **contexto)

    def _validar_plan(
        self,
        altas: list[tuple[str, str]],
        cambios: list[tuple[str, str]],
        contexto: Mapping[str, str],
    ) -> None:
        """Valida el contexto de cada tipo de operación del plan antes de escribir.

        La alta releva la motivación solo en el flujo automático (``sistema``) y el
        cambio de ruta la exige siempre (B30). Si alguna no cuadra, se rechaza con
        ``ErrorConfiguracion`` sin haber escrito nada.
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
