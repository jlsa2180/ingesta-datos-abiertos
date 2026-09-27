# Interfaz Destino (plano de datos por origen), escritura atómica de versión y ayuda de columnas.

# Las anotaciones se guardan sin evaluar (PEP 563): DestinoRegistro y Repositorio solo se
# importan bajo TYPE_CHECKING y en Python <3.14 su evaluación al definir abrir_destino
# lanzaría NameError.
from __future__ import annotations

import csv
from abc import ABC, abstractmethod
from collections import Counter
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, ClassVar, Self

from .identificadores import normalizar_identificador
from .modelos import POLITICAS_VERSIONES, FilaDatos

if TYPE_CHECKING:
    from .modelos import DestinoRegistro
    from .repositorio import Repositorio

# Metacolumnas técnicas de las tablas del destino sqlite_interna, por lista explícita:
# cualquier otro nombre (incluso empezando por «_», como el de la columna «2023») es datos.
_COLUMNAS_META = ("_clave", "_hash", "_version")


@dataclass(frozen=True)
class VersionAEscribir:
    """Una versión lista para escribir en un destino: columnas técnicas y filas completas."""

    origen_id: str
    version_id: str
    hash_archivo: str
    columnas: tuple[str, ...]
    filas: tuple[FilaDatos, ...]
    politica_versiones: str = "solo_ultima"

    def __post_init__(self) -> None:
        if self.politica_versiones not in POLITICAS_VERSIONES:
            raise ValueError(f"Política de versiones no válida: {self.politica_versiones!r}")
        conteo = Counter(fila.clave for fila in self.filas)
        repetidas = sorted(clave for clave, veces in conteo.items() if veces > 1)
        if repetidas:
            raise ValueError(
                f"Filas con clave repetida dentro de la versión: {repetidas}. "
                "La clave debe identificar una sola fila; revisa la clave definida para el origen."
            )


def _evolucionar_columnas(
    previas: Sequence[str], actuales: Sequence[str], *, avisar: bool
) -> tuple[tuple[str, ...], list[str]]:
    """Mezcla las columnas previas con las actuales: añade nuevas, conserva desaparecidas.

    Devuelve (columnas finales, avisos para la ejecución). Los avisos solo se emiten
    si ya había una versión previa (``avisar``): la primera escritura no «cambia» nada.
    """
    previas_set = set(previas)
    finales = tuple(previas) + tuple(c for c in actuales if c not in previas_set)
    avisos: list[str] = []
    if avisar:
        actuales_set = set(actuales)
        avisos.extend(
            f"columna desaparecida: {c!r} (se conserva con NULL)"
            for c in previas
            if c not in actuales_set
        )
        avisos.extend(f"columna nueva: {c!r}" for c in actuales if c not in previas_set)
    return finales, avisos


def _citar(columnas: Iterable[str]) -> str:
    return ", ".join(f'"{c}"' for c in columnas)


def columnas_de_tabla(conexion, tabla: str) -> list[str]:
    """Columnas de datos de una tabla (sin las metacolumnas de ``_COLUMNAS_META``)."""
    return [
        fila["name"]
        for fila in conexion.execute("SELECT name FROM pragma_table_info(?)", (tabla,))
        if fila["name"] not in _COLUMNAS_META
    ]


def escribir_csv(ruta: Path, columnas: Sequence[str], filas: Iterable[Sequence[object]]) -> int:
    """Escribe un CSV en UTF-8 y devuelve el número de filas (sin contar la cabecera)."""
    total = 0
    with ruta.open("w", encoding="utf-8", newline="") as fichero:
        escritor = csv.writer(fichero)
        escritor.writerow(columnas)
        for fila in filas:
            escritor.writerow(fila)
            total += 1
    return total


class EscrituraDestino(ABC):
    """Escritura de una versión en curso: solo confirma al salir el bloque sin error.

    Ante cualquier excepción (corte a mitad de ingesta) deja el destino tal estaba:
    eso aplica la parte atómica de P07 y P13.
    """

    def __init__(self, escritura: VersionAEscribir) -> None:
        self._escritura = escritura
        self.avisos: list[str] = []

    def __enter__(self) -> Self:
        self._preparar()
        return self

    def __exit__(self, tipo_exc: object, exc: object, tb: object) -> bool:
        if tipo_exc is None:
            self._confirmar()
        else:
            self._descartar()
        return False

    @abstractmethod
    def _preparar(self) -> None: ...

    @abstractmethod
    def aplicar(self) -> None:
        """Escribe las filas de la versión; aún reversible hasta salir del bloque."""

    @abstractmethod
    def _confirmar(self) -> None:
        """Hace visible la escritura (COMMIT lo pone la transacción o el renombrado aquí)."""

    def _descartar(self) -> None:  # noqa: B027 — gancho opcional: no todo destino guarda estado
        """Deshace lo posible ante un fallo; por defecto nada (la transacción revierte)."""

    def deshacer(self) -> None:  # noqa: B027 — gancho opcional: solo el csv renombra ficheros
        """Compensa una confirmación ya aplicada, por si el plano de control falla después.

        Solo lo usa ``publicar_version`` con destinos no transaccionales (csv): si el
        renombrado llegó a confirmar ficheros y algo falla después, aquí se retiran.
        """


class Destino(ABC):
    """Plano de datos de uno o varios orígenes (ADR-0005): sqlite_interna, csv, bd_externa."""

    tipo: ClassVar[str]

    def __init__(self, id_destino: str) -> None:
        self.id = id_destino

    @abstractmethod
    def abrir_escritura(self, escritura: VersionAEscribir, origen_nombre: str) -> EscrituraDestino:
        """Abre la escritura de una versión; confirmar depende de salir del bloque sin error."""

    @abstractmethod
    def exportar(self, origen_nombre: str, ruta_csv: str | Path) -> int:
        """Vuelca la versión vigente a un CSV y devuelve el número de filas."""

    @abstractmethod
    def eliminar_version(self, origen_nombre: str, version_id: str) -> None:
        """Retira del destino los datos de una versión histórica (retención ``versiones_max``)."""

    @abstractmethod
    def ubicacion_vigente(self, origen_nombre: str) -> str:
        """Ubicación canónica de lo vigente (tabla o fichero), para ``VersionDatos``."""

    @staticmethod
    def columnas_de(escritura: VersionAEscribir) -> tuple[tuple[str, ...], dict[str, str]]:
        """Normaliza las columnas de la versión; devuelve (normalizadas, normalizada→original).

        Única vía para convertir nombres de la fuente en identificadores SQL seguros;
        rechaza las que colisionan entre sí tras normalizar y las que caerían sobre una
        metacolumna reservada (``_clave``, ``_hash``, ``_version``).
        """
        normalizadas = tuple(normalizar_identificador(c) for c in escritura.columnas)
        if len(set(normalizadas)) != len(normalizadas):
            raise ValueError(f"Columnas que colisionan al normalizar: {escritura.columnas}")
        for original, normalizada in zip(escritura.columnas, normalizadas, strict=True):
            if normalizada in _COLUMNAS_META:
                raise ValueError(
                    f"La columna {original!r} normaliza a la metacolumna reservada "
                    f"{normalizada!r}: renómbrala en la fuente o exclúyela del origen"
                )
        return normalizadas, dict(zip(normalizadas, escritura.columnas, strict=True))


def abrir_destino(registro: DestinoRegistro, repositorio: Repositorio) -> Destino:
    """Construye la implementación de ``Destino`` según el registro; ``bd_externa`` llega en F03."""
    if registro.tipo == "sqlite_interna":
        from .destino_sqlite import DestinoSqliteInterna

        return DestinoSqliteInterna(repositorio.conexion, registro.id)
    if registro.tipo == "csv":
        from .destino_csv import DestinoCsv

        carpeta = registro.configuracion.get("carpeta")
        if not carpeta:
            raise ValueError(
                f"El destino csv {registro.nombre!r} necesita 'carpeta' en su configuración"
            )
        return DestinoCsv(Path(carpeta), registro.id)
    raise NotImplementedError(f"El tipo de destino {registro.tipo!r} llega en F03 (B27)")
