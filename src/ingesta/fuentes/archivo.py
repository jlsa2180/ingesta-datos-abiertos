# Conector archivo: descarga un CSV o XLSX publicado (URL, hoja, fila de cabecera y
# mapeo declarativos) y entrega sus filas por el protocolo `Fuente` de nucleo; nunca
# persiste (el mapeo de campos se entrega al catálogo por el puerto
# INTF-catalogo-rutas-extraccion, que el ensamblado le inyecta) y no consulta
# persistencia para nada: el límite `tamano_maximo_fuente` llega inyectado de
# `Configuracion` al construirlo.

import csv
import math
import os
import tempfile
from collections.abc import Callable, Iterable, Iterator, Mapping
from contextlib import ExitStack, closing
from pathlib import Path
from typing import Any

import httpx
from openpyxl import load_workbook

from ingesta.catalogo import PuertoRutasExtraccion, validar_contexto_cambio

from ._config import ErrorConfiguracion, ErrorDato, ErrorHttp, ErrorRed, ErrorRespuesta
from ._config_archivo import (
    FORMATO_CSV,
    ConfiguracionArchivo,
    ErrorTamano,
    OrigenArchivo,
    _entero_de,
    validar_configuracion,
)
from .json_api import MOTIVACION_AUTOMATICA


class FuenteArchivo:
    """Conector declarativo de ficheros CSV y XLSX publicados en HTTP (B13).

    Implementa el protocolo ``Fuente`` de nucleo de forma estructural (no lo
    importa). Cliente HTTP, puerto del catálogo y límite ``tamano_maximo_fuente``
    (positivo, desde ``Configuracion``: B22 lo cableará) se inyectan al construir:
    nada consulta persistencia aquí. Detalle completo en
    CONTRACT-archivo-declarativa (docs/atlas/CONTRATOS.md): resumen —

    - la configuración se valida entera antes del primer HTTP (``validar_configuracion``);
    - la descarga va por streaming al temporal que el parser necesita, con el límite
      comprobado contra ``Content-Length`` y también sobre los bytes acumulados:
      se aborta antes de parsear y el temporal se limpia siempre, también ante error;
    - CSV (stdlib) y XLSX (openpyxl ``read_only=True, data_only=True``) con el mismo
      contenido producen los mismos registros: claves de texto, celda vacía como
      nulo, tipos sin coaccionar y nada que JSON no permita;
    - el mapeo se entrega al catálogo solo tras descargar y validar la estructura del
      fichero, con el plan previo de B09 (nada escrito a medias, contexto auditado,
      motivación automática en el flujo ``sistema``); cada operación del catálogo es
      atómica por sí misma y la entrega NO es un lote (no hay transacción externa).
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
