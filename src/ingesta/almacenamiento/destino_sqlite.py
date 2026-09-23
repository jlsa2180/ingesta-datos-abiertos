# Destino sqlite_interna: tabla por origen con filas vigentes e historico en la SQLite interna.

import sqlite3
from pathlib import Path

from .destino import (
    Destino,
    EscrituraDestino,
    VersionAEscribir,
    _citar,
    _evolucionar_columnas,
    columnas_de_tabla,
    escribir_csv,
)
from .identificadores import tabla_datos, tabla_historico

_COLUMNA_CLAVE = "_clave TEXT NOT NULL PRIMARY KEY"
_COLUMNAS_META = ("_clave", "_hash", "_version")


class EscrituraSqlite(EscrituraDestino):
    """Escritura de una versión en ``datos_<origen>``: upsér por clave y retiro por ``_version``.

    La transacción la lleva el ``Repositorio`` (misma conexión): si el bloque falla,
    SQLite revierte datos, historico y estado de filas a la vez.
    """

    def __init__(
        self, escritura: VersionAEscribir, conexion: sqlite3.Connection, origen_nombre: str
    ) -> None:
        super().__init__(escritura)
        self._conexion = conexion
        self._tabla = tabla_datos(origen_nombre)
        self._tabla_historico = tabla_historico(origen_nombre)
        self._historico = escritura.politica_versiones == "historico"
        self._columnas, self._original_de = Destino.columnas_de(escritura)

    def _preparar(self) -> None:
        previas = columnas_de_tabla(self._conexion, self._tabla)
        finales, avisos = _evolucionar_columnas(previas, self._columnas, avisar=bool(previas))
        self.avisos.extend(avisos)
        self._asegurar_tabla(self._tabla, finales, clave_unica=True)
        if self._historico:
            self._asegurar_tabla(self._tabla_historico, finales, clave_unica=False)
            self._conexion.execute(
                f"CREATE INDEX IF NOT EXISTS idx_{self._tabla_historico}_version"
                f' ON "{self._tabla_historico}" (_version)'
            )

    def _asegurar_tabla(self, tabla: str, finales: tuple[str, ...], *, clave_unica: bool) -> None:
        previas = columnas_de_tabla(self._conexion, tabla)
        if not previas:
            clave = _COLUMNA_CLAVE if clave_unica else "_clave TEXT NOT NULL"
            columnas = ", ".join(
                [clave, "_hash TEXT NOT NULL", "_version TEXT NOT NULL", *(_citar(finales),)]
            )
            self._conexion.execute(f'CREATE TABLE IF NOT EXISTS "{tabla}" ({columnas})')
            return
        previas_set = set(previas)
        for columna in finales:
            if columna not in previas_set:
                self._conexion.execute(f'ALTER TABLE "{tabla}" ADD COLUMN "{columna}"')

    def aplicar(self) -> None:
        version_id = self._escritura.version_id
        columnas = (*_COLUMNAS_META, *self._columnas)
        valores = (
            (
                fila.clave,
                fila.hash,
                version_id,
                *(fila.valores.get(self._original_de[c]) for c in self._columnas),
            )
            for fila in self._escritura.filas
        )
        self._conexion.executemany(
            f'INSERT OR REPLACE INTO "{self._tabla}" ({_citar(columnas)})'
            f" VALUES ({', '.join('?' * len(columnas))})",
            valores,
        )
        # Retiro de filas ya no vigentes: marcadas por _version, sin un parámetro por clave.
        self._conexion.execute(f'DELETE FROM "{self._tabla}" WHERE _version <> ?', (version_id,))
        if self._historico:
            self._conexion.execute(
                f'INSERT INTO "{self._tabla_historico}" '
                f"({_citar((*_COLUMNAS_META, *self._columnas))}) "
                f"SELECT {_citar((*_COLUMNAS_META, *self._columnas))} "
                f'FROM "{self._tabla}" WHERE _version = ?',
                (version_id,),
            )

    def _confirmar(self) -> None:
        pass  # el COMMIT lo hace la transacción del Repositorio al salir


class DestinoSqliteInterna(Destino):
    """Destino por defecto: filas vigentes consultables en la SQLite interna (ADR-0005)."""

    tipo = "sqlite_interna"

    def __init__(self, conexion: sqlite3.Connection, id_destino: str) -> None:
        super().__init__(id_destino)
        self._conexion = conexion

    def abrir_escritura(self, escritura: VersionAEscribir, origen_nombre: str) -> EscrituraDestino:
        return EscrituraSqlite(escritura, self._conexion, origen_nombre)

    def exportar(self, origen_nombre: str, ruta_csv: str | Path) -> int:
        tabla = tabla_datos(origen_nombre)
        if (
            self._conexion.execute(
                "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = ?", (tabla,)
            ).fetchone()
            is None
        ):
            raise FileNotFoundError(f"El origen {origen_nombre!r} no tiene datos en el destino")
        columnas = columnas_de_tabla(self._conexion, tabla)
        filas = (
            [fila[c] for c in columnas]
            for fila in self._conexion.execute(f'SELECT {_citar(columnas)} FROM "{tabla}"')
        )
        return escribir_csv(Path(ruta_csv), columnas, filas)

    def eliminar_version(self, origen_nombre: str, version_id: str) -> None:
        tabla = tabla_historico(origen_nombre)
        existe = self._conexion.execute(
            "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = ?", (tabla,)
        ).fetchone()
        if existe:
            self._conexion.execute(f'DELETE FROM "{tabla}" WHERE _version = ?', (version_id,))

    def ubicacion_vigente(self, origen_nombre: str) -> str:
        return tabla_datos(origen_nombre)
