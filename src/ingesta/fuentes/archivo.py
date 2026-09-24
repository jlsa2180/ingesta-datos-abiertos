# Conector archivo: descarga un CSV o XLSX publicado (URL, hoja, fila de cabecera y
# mapeo declarativos) y entrega sus filas por el protocolo `Fuente` de nucleo; nunca
# persiste (el mapeo de campos se entrega al catálogo por el puerto
# INTF-catalogo-rutas-extraccion, que el ensamblado le inyecta) y no consulta
# persistencia para nada: el límite `tamano_maximo_fuente` llega inyectado de
# `Configuracion` al construirlo.

import codecs
import csv
import math
import os
import tempfile
from collections.abc import Callable, Iterable, Iterator, Mapping
from contextlib import ExitStack, closing
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Protocol
from urllib.parse import urlsplit

import httpx
from openpyxl import load_workbook

from ingesta.catalogo import PuertoRutasExtraccion, validar_contexto_cambio

from ._config import (
    _CLAVE_TECNICA,
    ErrorConfiguracion,
    ErrorDato,
    ErrorHttp,
    ErrorLectura,
    ErrorRed,
    ErrorRespuesta,
    _rechazar_claves_desconocidas,
    _timeout_de,
)
from .json_api import MOTIVACION_AUTOMATICA

FORMATO_CSV = "csv"
FORMATO_EXCEL = "xlsx"
_TIPOS = {"archivo_csv": FORMATO_CSV, "archivo_excel": FORMATO_EXCEL}
_CLAVES_CSV = ("separador", "codificacion", "fila_cabecera", "mapeo")
_CLAVES_EXCEL = ("hoja", "fila_cabecera", "mapeo")
_EXCLUSIVAS_CSV = ("separador", "codificacion")


class ErrorTamano(ErrorLectura):
    """La descarga supera ``tamano_maximo_fuente``: se aborta antes de parsear."""


@dataclass(frozen=True)
class ConfiguracionArchivo:
    """La configuración declarativa ya validada, con el formato derivado del tipo."""

    url: str
    formato: str  # FORMATO_CSV | FORMATO_EXCEL, derivado de Origen.tipo
    fila_cabecera: int
    mapeo: dict[str, str] | None
    separador: str = ","
    codificacion: str = "utf-8"
    hoja: str | int | None = None  # solo XLSX: nombre o índice; None = primera hoja
    timeout: httpx.Timeout | None = None


class OrigenArchivo(Protocol):
    """Lo que el conector lee de un origen registrado (la forma de ``OrigenRegistro``)."""

    id: str
    tipo: str
    url: str
    configuracion_extraccion: Mapping[str, Any]
    cortesia: Mapping[str, Any]


def validar_configuracion(origen: OrigenArchivo) -> ConfiguracionArchivo:
    """Valida de una pasada toda la configuración declarativa del origen, antes de HTTP.

    El tipo del origen fija el formato (``archivo_csv`` o ``archivo_excel``): las
    claves exclusivas del otro formato se rechazan por su nombre y las desconocidas
    también. En CSV se valida el separador (un carácter) y la codificación (existe);
    en XLSX, la hoja (nombre no vacío o índice ≥ 0). El URL admite query string: no
    hay parámetros declarativos que la pisen.
    """
    formato = _TIPOS.get(origen.tipo)
    if formato is None:
        raise ErrorConfiguracion(
            f"el conector archivo no gestiona el tipo de origen {origen.tipo!r} "
            "(solo archivo_csv y archivo_excel)"
        )
    declarada = origen.configuracion_extraccion
    _rechazar_exclusivas(declarada, formato)
    _rechazar_claves_desconocidas(
        declarada,
        _CLAVES_CSV if formato == FORMATO_CSV else _CLAVES_EXCEL,
        "configuracion_extraccion",
    )
    es_csv = formato == FORMATO_CSV
    return ConfiguracionArchivo(
        url=_url_de(origen.url),
        formato=formato,
        fila_cabecera=_fila_cabecera_de(declarada),
        mapeo=_mapeo_de(declarada),
        separador=_separador_de(declarada) if es_csv else ",",
        codificacion=_codificacion_de(declarada) if es_csv else "utf-8",
        hoja=_hoja_de(declarada) if not es_csv else None,
        timeout=_timeout_de(origen),
    )


class FuenteArchivo:
    """Conector declarativo de ficheros CSV y XLSX publicados en HTTP (B13).

    Implementa el protocolo ``Fuente`` de nucleo de forma estructural (no lo
    importa). Cliente HTTP, puerto del catálogo y límite ``tamano_maximo_fuente``
    (positivo, desde ``Configuracion``: B22 lo cableará con la configuración
    global) se inyectan al construir: nada consulta persistencia aquí. El timeout
    de cortesía del origen se aplica en cada petición, tanto con el cliente propio
    como con uno inyectado.

    La configuración se valida entera antes del primer HTTP. La descarga va por
    streaming al fichero temporal que el parser necesita: el límite se comprueba
    contra ``Content-Length`` si existe y también sobre los bytes acumulados (para
    cabeceras ausentes o falsas), de modo que se aborta antes de parsear y el
    temporal se limpia siempre, también ante error. CSV se lee con la biblioteca
    estándar y XLSX con openpyxl en ``read_only=True, data_only=True``; CSV y XLSX
    con el mismo contenido producen los mismos registros: claves de texto, celda
    vacía como nulo, tipos sin coaccionar (el número 1 y el texto "1" siguen siendo
    distintos) y nada que JSON no permita (NaN, Infinity, fechas).

    El contexto de auditoría (``actor``, ``motivacion``, ``origen_cambio``) lo
    aporta el llamador y acompaña a cada alta y cambio de ruta que se entrega al
    catálogo; con ``origen_cambio="importacion"`` o ``"manual"``, actor y motivación
    son obligatorios. En el flujo automático (``origen_cambio="sistema"``), una
    motivación sin declarar se sustituye por ``MOTIVACION_AUTOMATICA``. El mapeo se
    entrega solo después de descargar y validar la estructura del fichero (cabecera
    y columnas del mapeo): antes se planifican todas las altas y cambios y se
    valida su contexto, de modo que nada quede escrito a medias. Cada
    ``crear_campo`` y ``cambiar_ruta_extraccion`` es una operación auditada atómica
    por sí misma (CONTRACT-historial-rutas-atomico): la entrega NO es un lote
    atómico y no se envuelve en transacción alguna.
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

    def leer(self, origen: OrigenArchivo) -> Iterable[Mapping[str, object]]:
        """Descarga el fichero del origen y entrega una fila por línea/fila de datos.

        La configuración se valida antes de la primera petición; el mapeo de campos
        se entrega al catálogo solo después de descargar y validar la estructura del
        fichero. Un fallo de lectura propaga un error de la familia ``ErrorLectura``
        y nucleo lo registra cerrando la ejecución en error, sin datos parciales.
        """
        config = validar_configuracion(origen)
        return self._recorrer(origen, config)

    def _recorrer(
        self, origen: OrigenArchivo, config: ConfiguracionArchivo
    ) -> Iterator[Mapping[str, object]]:
        cliente_propio = self._cliente is None
        cliente = self._cliente or httpx.Client(timeout=config.timeout)
        ruta = _temporal(config.formato)
        try:
            self._descargar(cliente, config, ruta)
            with ExitStack() as pila:
                brutas, cabecera, normalizar = self._abrir(config, ruta, pila)
                # estructura descargada y validada (cabecera y mapeo): solo ahora se
                # entrega el mapeo al catálogo
                self._entregar_campos(origen, config)
                yield from self._datos(brutas, cabecera, config, normalizar)
        except (UnicodeDecodeError, csv.Error) as error:
            raise ErrorRespuesta(
                f"el contenido de {config.url} no se pudo leer como CSV con la "
                f"codificación declarada ({config.codificacion}): {error}"
            ) from error
        finally:
            Path(ruta).unlink(missing_ok=True)
            if cliente_propio:
                cliente.close()

    def _descargar(self, cliente: httpx.Client, config: ConfiguracionArchivo, ruta: str) -> None:
        """Descarga por streaming al temporal, con el límite en dos controles.

        ``Content-Length`` se comprueba al empezar (rechazo inmediato sin
        transferir); los bytes acumulados se comprueban en cada chunk y son la
        defensa real cuando la cabecera falta o miente. Un superávit aborta con
        ``ErrorTamano`` antes de parsear; el temporal queda a cero y lo limpia el
        ``finally`` de ``_recorrer``.
        """
        # el timeout de cortesía manda también sobre un cliente inyectado (por
        # petición, sin mutar el cliente propio del llamador)
        extra = {"timeout": config.timeout} if config.timeout is not None else {}
        acumulado = 0
        try:
            with cliente.stream("GET", config.url, **extra) as respuesta:
                if not 200 <= respuesta.status_code < 300:
                    raise ErrorHttp(
                        f"la descarga respondió {respuesta.status_code} para {config.url}"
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

    def _abrir(
        self, config: ConfiguracionArchivo, ruta: str, pila: ExitStack
    ) -> tuple[Iterator[Any], list[str], Callable[[Any, int, int], object]]:
        """Abre el fichero descargado con el parser del formato, sobre la pila del
        recorrido, y devuelve el iterador de filas brutas, la cabecera validada y la
        función que normaliza cada celda del formato."""
        if config.formato == FORMATO_CSV:
            # el fichero lo gestiona la pila del recorrido (SIM115): se cierra al
            # salir del with de _recorrer; strict rechaza el quoting malformado
            fichero = pila.enter_context(
                open(ruta, encoding=config.codificacion, newline="")  # noqa: SIM115
            )
            brutas: Iterator[Any] = csv.reader(fichero, delimiter=config.separador, strict=True)
            normalizar = self._valor_csv
        else:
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
                _sin_relleno(fila)
                for fila in self._hoja_de(libro, config).iter_rows(values_only=True)
            )
            normalizar = self._valor_xlsx
        cabecera = self._cabecera_de(brutas, config)
        return brutas, cabecera, normalizar

    @staticmethod
    def _hoja_de(libro: Any, config: ConfiguracionArchivo) -> Any:
        if config.hoja is None:
            return libro.worksheets[0]
        if isinstance(config.hoja, str):
            if config.hoja not in libro.sheetnames:
                raise ErrorRespuesta(
                    f"la hoja {config.hoja!r} no existe (hojas: {libro.sheetnames})"
                )
            return libro[config.hoja]
        if config.hoja >= len(libro.worksheets):
            raise ErrorRespuesta(
                f"el índice de hoja {config.hoja} está fuera de rango "
                f"({len(libro.worksheets)} hojas)"
            )
        return libro.worksheets[config.hoja]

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

    def _datos(
        self,
        brutas: Iterator[Any],
        cabecera: list[str],
        config: ConfiguracionArchivo,
        normalizar: Any,
    ) -> Iterator[dict[str, object]]:
        """Entrega las filas de datos ya normalizadas y con el mapeo aplicado.

        Una fila con más celdas que la cabecera se rechaza; las celdas ausentes se
        completan con ``None`` y una fila toda vacía (línea en blanco del CSV, fila
        sin contenido del XLSX) se salta. Sin mapeo pasan todas las columnas con su
        nombre de cabecera; con mapeo, solo las declaradas renombradas a su campo
        técnico.
        """
        if config.mapeo is None:
            seleccion = list(range(len(cabecera)))
        else:
            posicion_de = {nombre: posicion for posicion, nombre in enumerate(cabecera)}
            faltan = [columna for columna in config.mapeo.values() if columna not in posicion_de]
            if faltan:
                raise ErrorRespuesta(
                    f"el mapeo declara columnas que no están en la cabecera: {faltan} "
                    f"(cabecera: {cabecera})"
                )
            seleccion = [posicion_de[columna] for columna in config.mapeo.values()]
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

    @staticmethod
    def _valor_csv(celda: str, numero: int, posicion: int) -> object:
        """La celda vacía de un CSV es un nulo: así coincide con la celda vacía de XLSX."""
        return None if celda == "" else celda

    @staticmethod
    def _valor_xlsx(celda: Any, numero: int, posicion: int) -> object:
        """Conserva tipos y nulos JSON tal cual y rechaza lo que JSON no permite.

        El número 1 y el texto "1" siguen siendo distintos: nada se coerciona (así
        son equivalentes un CSV y un XLSX con el mismo contenido textual). NaN e
        Infinity no son JSON (RFC 8259) y las fechas de Excel no serializan: se
        rechazan con error explícito (``data_only=True`` ya entrega el valor
        calculado de las fórmulas, no la fórmula).
        """
        if celda is None or isinstance(celda, (str, bool, int)):
            return celda
        if isinstance(celda, float):
            if not math.isfinite(celda):
                raise ErrorDato(
                    f"la celda {posicion} de la fila {numero} es {celda}: JSON no "
                    "permite NaN ni Infinity"
                )
            return celda
        raise ErrorDato(
            f"la celda {posicion} de la fila {numero} es de tipo "
            f"{type(celda).__name__}: no es serializable a JSON"
        )

    def _entregar_campos(self, origen: OrigenArchivo, config: ConfiguracionArchivo) -> None:
        """Entrega el mapeo al catálogo por el puerto de rutas de extracción.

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


def _temporal(formato: str) -> str:
    """Un fichero temporal vacío para la descarga; ``_recorrer`` lo borra siempre."""
    descriptor, ruta = tempfile.mkstemp(suffix=f".{formato}")
    os.close(descriptor)
    return ruta


def _sin_relleno(fila: tuple[Any, ...]) -> tuple[Any, ...]:
    """Recorta los ``None`` finales que read_only añade hasta el ancho de la hoja."""
    final = len(fila)
    while final and fila[final - 1] is None:
        final -= 1
    return fila[:final]


def _rechazar_exclusivas(declarada: Mapping[str, Any], formato: str) -> None:
    """Las opciones del otro formato se rechazan por su nombre, no como «desconocidas»."""
    exclusivas = _EXCLUSIVAS_CSV if formato == FORMATO_EXCEL else ("hoja",)
    formato_otro = FORMATO_CSV if formato == FORMATO_EXCEL else FORMATO_EXCEL
    for clave in exclusivas:
        if clave in declarada:
            raise ErrorConfiguracion(
                f"la clave {clave!r} es exclusiva del formato {formato_otro} y este origen no lo es"
            )


def _url_de(url: str) -> str:
    if not isinstance(url, str) or not url or any(c.isspace() for c in url):
        raise ErrorConfiguracion(f"URL no válida: {url!r}")
    partes = urlsplit(url)
    if partes.scheme not in ("http", "https") or not partes.netloc:
        raise ErrorConfiguracion(f"URL no válida: {url!r} (se requiere http o https)")
    return url


def _fila_cabecera_de(config: Mapping[str, Any]) -> int:
    valor = config.get("fila_cabecera", 0)
    if isinstance(valor, bool) or not isinstance(valor, int) or valor < 0:
        raise ErrorConfiguracion(f"fila_cabecera debe ser un entero ≥ 0: {valor!r}")
    return valor


def _separador_de(config: Mapping[str, Any]) -> str:
    separador = config.get("separador", ",")
    if not isinstance(separador, str) or len(separador) != 1:
        raise ErrorConfiguracion(
            f"separador debe ser un carácter, no {separador!r} (sin autodetección)"
        )
    return separador


def _codificacion_de(config: Mapping[str, Any]) -> str:
    codificacion = config.get("codificacion", "utf-8")
    if not isinstance(codificacion, str) or not codificacion.strip():
        raise ErrorConfiguracion(f"codificacion debe ser el nombre de un codec: {codificacion!r}")
    try:
        codecs.lookup(codificacion)
    except LookupError as error:
        raise ErrorConfiguracion(
            f"codificacion desconocida: {codificacion!r} (sin autodetección)"
        ) from error
    return codificacion


def _hoja_de(config: Mapping[str, Any]) -> str | int | None:
    hoja = config.get("hoja")
    if hoja is None:
        return None
    if isinstance(hoja, str):
        if not hoja.strip():
            raise ErrorConfiguracion(f"hoja no puede ser un nombre vacío: {hoja!r}")
        return hoja
    if isinstance(hoja, bool) or not isinstance(hoja, int) or hoja < 0:
        raise ErrorConfiguracion(f"hoja debe ser un nombre o un índice entero ≥ 0: {hoja!r}")
    return hoja


def _mapeo_de(config: Mapping[str, Any]) -> dict[str, str] | None:
    if "mapeo" not in config:
        return None
    mapeo = config["mapeo"]
    if not isinstance(mapeo, Mapping):
        raise ErrorConfiguracion("mapeo debe ser un objeto campo_técnico → columna")
    if not mapeo:
        raise ErrorConfiguracion("mapeo vacío: omítelo para pasar todas las columnas")
    vistos: dict[str, str] = {}
    resuelto: dict[str, str] = {}
    for tecnico, columna in mapeo.items():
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
        if not isinstance(columna, str) or not columna.strip():
            raise ErrorConfiguracion(
                f"la columna de {tecnico!r} debe ser el nombre de la cabecera, no {columna!r}"
            )
        resuelto[tecnico] = columna
    return resuelto


def _entero_de(valor: str | None) -> int | None:
    """El entero de una cabecera HTTP, o ``None`` si falta o miente (no es número)."""
    if valor is None:
        return None
    try:
        return int(valor)
    except ValueError:
        return None
