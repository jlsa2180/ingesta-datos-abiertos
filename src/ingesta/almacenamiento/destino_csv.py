# Destino csv: vigente.csv por origen y versiones/<version>.csv solo con política historico.

import csv
import os
from pathlib import Path

from .destino import Destino, EscrituraDestino, VersionAEscribir, _evolucionar_columnas
from .identificadores import normalizar_identificador

VIGENTE = "vigente.csv"


class EscrituraCsv(EscrituraDestino):
    """Escritura de una versión en ficheros temporales: solo el renombrado atómico confirma.

    Si el bloque falla, se borran los temporales y ``vigente.csv`` queda como estaba (P07/P13).
    La cabecera evoluciona como la tabla del destino ``sqlite_interna``: las columnas
    desaparecidas se conservan vacías, así la exportación es idéntica en ambos destinos.
    """

    def __init__(self, escritura: VersionAEscribir, carpeta_raiz: Path, origen_nombre: str) -> None:
        super().__init__(escritura)
        self._carpeta = carpeta_raiz / normalizar_identificador(origen_nombre)
        self._historico = escritura.politica_versiones == "historico"
        self._columnas, self._original_de = Destino.columnas_de(escritura)
        self._finales: tuple[str, ...] = ()
        self._temporales: list[Path] = []
        self._confirmados: list[Path] = []

    def _preparar(self) -> None:
        self._carpeta.mkdir(parents=True, exist_ok=True)
        previas = _cabecera(self._carpeta / VIGENTE)
        self._finales, avisos = _evolucionar_columnas(previas, self._columnas, avisar=bool(previas))
        self.avisos.extend(avisos)

    def aplicar(self) -> None:
        temporal_vigente = self._carpeta / f"{VIGENTE}.tmp"
        _escribir(
            temporal_vigente,
            self._finales,
            self._columnas,
            self._original_de,
            self._escritura.filas,
        )
        if self._historico:
            nombre = f"{normalizar_identificador(self._escritura.version_id)}.csv"
            temporal = self._carpeta / "versiones" / f"{nombre}.tmp"
            temporal.parent.mkdir(parents=True, exist_ok=True)
            _escribir(
                temporal, self._columnas, self._columnas, self._original_de, self._escritura.filas
            )
            self._temporales.append(temporal)
        # el vigente queda el último de la cola: renombrarlo es lo que hace visible la versión
        self._temporales.append(temporal_vigente)

    def _confirmar(self) -> None:
        # en orden: primero las versiones históricas y el vigente al final; así un fallo
        # a mitad solo deja ficheros nuevos sin referenciar, que deshacer() retira.
        for temporal in self._temporales:
            final = temporal.with_suffix("")
            os.replace(temporal, final)
            self._confirmados.append(final)

    def deshacer(self) -> None:
        """Retira lo que el renombrado confirmó y los temporales que quedaron pendientes."""
        for final in self._confirmados:
            final.unlink(missing_ok=True)
        self._confirmados.clear()
        self._descartar()

    def _descartar(self) -> None:
        for temporal in self._temporales:
            temporal.unlink(missing_ok=True)


class DestinoCsv(Destino):
    """Destino en ficheros: ``<carpeta>/<origen>/vigente.csv`` (ADR-0005); carpetas por origen."""

    tipo = "csv"

    def __init__(self, carpeta: Path, id_destino: str) -> None:
        super().__init__(id_destino)
        self._raiz = carpeta

    def abrir_escritura(self, escritura: VersionAEscribir, origen_nombre: str) -> EscrituraDestino:
        return EscrituraCsv(escritura, self._raiz, origen_nombre)

    def exportar(self, origen_nombre: str, ruta_csv: str | Path) -> int:
        ruta_vigente = self._carpeta_de(origen_nombre) / VIGENTE
        if not ruta_vigente.exists():
            raise FileNotFoundError(f"El origen {origen_nombre!r} no tiene datos en el destino")
        return _copiar(ruta_vigente, Path(ruta_csv))

    def eliminar_version(self, origen_nombre: str, version_id: str) -> None:
        nombre = f"{normalizar_identificador(version_id)}.csv"
        (self._carpeta_de(origen_nombre) / "versiones" / nombre).unlink(missing_ok=True)

    def ubicacion_vigente(self, origen_nombre: str) -> str:
        return f"{normalizar_identificador(origen_nombre)}/{VIGENTE}"

    def _carpeta_de(self, origen_nombre: str) -> Path:
        return self._raiz / normalizar_identificador(origen_nombre)


def _cabecera(ruta: Path) -> list[str]:
    if not ruta.exists():
        return []
    with ruta.open(encoding="utf-8", newline="") as fichero:
        leida = next(csv.reader(fichero), None)
    return leida or []


def _escribir(
    ruta: Path,
    cabecera: tuple[str, ...],
    columnas: tuple[str, ...],
    original_de: dict[str, str],
    filas,
) -> None:
    """Escribe un CSV con ``cabecera``; la fila aporta valores solo para sus ``columnas``.

    Las columnas de la cabecera que esta versión no trae (desaparecidas) quedan vacías,
    igual que los NULL que conserva la tabla del destino ``sqlite_interna``.
    """
    actuales = set(columnas)
    with ruta.open("w", encoding="utf-8", newline="") as fichero:
        escritor = csv.writer(fichero)
        escritor.writerow(cabecera)
        for fila in filas:
            escritor.writerow(
                [_valor(fila, c, original_de) if c in actuales else "" for c in cabecera]
            )


def _valor(fila, columna: str, original_de: dict[str, str]):
    bruto = fila.valores.get(original_de.get(columna))
    return "" if bruto is None else bruto


def _copiar(origen: Path, destino: Path) -> int:
    """Copia un CSV íntegro (cabecera incluida) y devuelve su número de filas de datos."""
    total = 0
    with (
        origen.open(encoding="utf-8", newline="") as entrada,
        destino.open("w", encoding="utf-8", newline="") as salida,
    ):
        lector = csv.reader(entrada)
        escritor = csv.writer(salida)
        for numero, fila in enumerate(lector):
            escritor.writerow(fila)
            total += numero > 0
    return total
