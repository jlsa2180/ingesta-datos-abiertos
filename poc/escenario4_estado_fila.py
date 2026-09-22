# PoC B02 · escenario 4: ADR-0005 — plano de control (EstadoFila) + destino por origen.
"""Dos orígenes con el MISMO conjunto de filas: uno con destino sqlite_interna y otro
con destino csv, ambos con clave (pais, anio). Dos cargas (v1 y v2): la segunda debe
identificar 1 fila nueva, 1 cambiada y 1 eliminada en cada origen, con los mismos
conteos, aunque el destino sea distinto. Orden NFR4: el EstadoFila y la ejecución solo
se confirman en el plano de control después de que el destino confirmó."""

import csv
import hashlib
import json
import os
import sqlite3
import sys
from datetime import datetime
from pathlib import Path

BASE = Path(__file__).resolve().parent
SALIDA = BASE / "datos" / "salida"
CONTROL = SALIDA / "control.db"
DATOS_INTERNA = SALIDA / "datos_interna.db"
CARPETA_CSV = SALIDA / "csv"
CAMPOS_CLAVE = ["pais", "anio"]

PLANO_CONTROL = """
CREATE TABLE destino (id INTEGER PRIMARY KEY, tipo TEXT NOT NULL, detalles TEXT);
CREATE TABLE origen (
    id INTEGER PRIMARY KEY, nombre TEXT UNIQUE NOT NULL,
    destino_id INTEGER NOT NULL REFERENCES destino(id), clave TEXT NOT NULL
);
CREATE TABLE version_datos (
    id INTEGER PRIMARY KEY AUTOINCREMENT, origen_id INTEGER NOT NULL,
    ejecucion_id INTEGER, creada TEXT NOT NULL
);
CREATE TABLE ejecucion (
    id INTEGER PRIMARY KEY AUTOINCREMENT, origen_id INTEGER NOT NULL, version_id INTEGER,
    inicio TEXT NOT NULL, fin TEXT, resultado TEXT NOT NULL,
    nuevas INTEGER, cambiadas INTEGER, eliminadas INTEGER, iguales INTEGER
);
CREATE TABLE estado_fila (
    origen_id INTEGER NOT NULL, clave TEXT NOT NULL, hash TEXT NOT NULL, version_id INTEGER,
    PRIMARY KEY (origen_id, clave)
);
"""


def clave_de(fila: dict) -> str:
    return "|".join(str(fila[campo]) for campo in CAMPOS_CLAVE)


def hash_de(fila: dict) -> str:
    canonico = json.dumps(
        fila, sort_keys=True, ensure_ascii=False, separators=(",", ":")
    )
    return hashlib.sha256(canonico.encode("utf-8")).hexdigest()


def tipo_sql(valor: object) -> str:
    if isinstance(valor, (bool, int)):
        return "INTEGER"
    if isinstance(valor, float):
        return "REAL"
    return "TEXT"


# --- escritores del plano de datos (uno por tipo de destino) -----------------------------


def escribir_sqlite_interna(
    nombre: str,
    columnas: list[str],
    filas: list[dict],
    claves_vigentes: set[str],
    version: int,
) -> None:
    """Una tabla por origen con columnas reales + _clave/_hash/_version, en transacción."""
    conexion = sqlite3.connect(DATOS_INTERNA)
    try:
        tabla = f"datos_{nombre}"
        columnas_sql = ", ".join(f'"{c}" {tipo_sql(filas[0][c])}' for c in columnas)
        conexion.execute(
            f'CREATE TABLE IF NOT EXISTS "{tabla}" ({columnas_sql}, '
            '"_clave" TEXT UNIQUE NOT NULL, "_hash" TEXT NOT NULL, "_version" INTEGER NOT NULL)'
        )
        with conexion:
            conexion.executemany(
                f'INSERT INTO "{tabla}" ({", ".join(chr(34) + c + chr(34) for c in columnas)}, _clave, _hash, _version) '
                f"VALUES ({', '.join(':' + c for c in columnas)}, :_clave, :_hash, :_version) "
                "ON CONFLICT(_clave) DO UPDATE SET "
                + ", ".join(f'"{c}" = excluded."{c}"' for c in columnas)
                + ", _hash = excluded._hash, _version = excluded._version",
                [
                    dict(f, _clave=clave_de(f), _hash=hash_de(f), _version=version)
                    for f in filas
                ],
            )
            if claves_vigentes:
                marcas = ", ".join("?" for _ in claves_vigentes)
                conexion.execute(
                    f'DELETE FROM "{tabla}" WHERE _clave NOT IN ({marcas})',
                    sorted(claves_vigentes),
                )
            else:
                conexion.execute(f'DELETE FROM "{tabla}"')
    finally:
        conexion.close()


def escribir_csv(nombre: str, columnas: list[str], filas: list[dict]) -> None:
    """vigente.csv completo, escrito a temporal y renombrado en atómico (sin transacción)."""
    carpeta = CARPETA_CSV / nombre
    carpeta.mkdir(parents=True, exist_ok=True)
    temporal = carpeta / ".vigente.tmp"
    with temporal.open("w", newline="", encoding="utf-8") as manejador:
        escritor = csv.DictWriter(manejador, fieldnames=columnas)
        escritor.writeheader()
        escritor.writerows(filas)
    os.replace(temporal, carpeta / "vigente.csv")


# --- motor de ingesta: detecta cambios contra EstadoFila y coordina ambos planos ---------


def cargar(
    conexion: sqlite3.Connection, origen: sqlite3.Row, filas: list[dict]
) -> dict:
    inicio = datetime.now().astimezone().isoformat(timespec="seconds")
    columnas = list(filas[0].keys())
    actuales = {clave_de(f): hash_de(f) for f in filas}
    previas = {
        fila["clave"]: fila["hash"]
        for fila in conexion.execute(
            "SELECT clave, hash FROM estado_fila WHERE origen_id = ?", (origen["id"],)
        )
    }
    nuevas = sorted(set(actuales) - set(previas))
    cambiadas = sorted(
        c for c in set(actuales) & set(previas) if actuales[c] != previas[c]
    )
    eliminadas = sorted(set(previas) - set(actuales))
    conteos = {
        "nuevas": len(nuevas),
        "cambiadas": len(cambiadas),
        "eliminadas": len(eliminadas),
        "iguales": len(set(actuales) & set(previas)) - len(cambiadas),
    }

    with conexion:
        version = conexion.execute(
            "INSERT INTO version_datos (origen_id, creada) VALUES (?, ?)",
            (origen["id"], datetime.now().astimezone().isoformat(timespec="seconds")),
        ).lastrowid

    destino = conexion.execute(
        "SELECT * FROM destino WHERE id = ?", (origen["destino_id"],)
    ).fetchone()
    try:
        # plano de datos primero; si falla, abajo se revierte la versión y el EstadoFila queda intacto
        if destino["tipo"] == "sqlite_interna":
            escribir_sqlite_interna(
                origen["nombre"], columnas, filas, set(actuales), version
            )
        elif destino["tipo"] == "csv":
            escribir_csv(origen["nombre"], columnas, filas)
        else:
            raise ValueError(f"destino no soportado en la PoC: {destino['tipo']}")
    except Exception as error:  # noqa: BLE001 - la ejecución registra el fallo sin tocar el EstadoFila
        with conexion:
            conexion.execute("DELETE FROM version_datos WHERE id = ?", (version,))
            conexion.execute(
                "INSERT INTO ejecucion (origen_id, inicio, fin, resultado) VALUES (?, ?, ?, 'error')",
                (
                    origen["id"],
                    inicio,
                    datetime.now().astimezone().isoformat(timespec="seconds"),
                ),
            )
        return {**conteos, "resultado": f"error: {error}"}

    with conexion:  # plano de control: solo tras confirmar el destino
        conexion.executemany(
            "INSERT INTO estado_fila (origen_id, clave, hash, version_id) VALUES (?, ?, ?, ?)"
            " ON CONFLICT(origen_id, clave) DO UPDATE SET hash = excluded.hash, version_id = excluded.version_id",
            [(origen["id"], c, actuales[c], version) for c in nuevas + cambiadas],
        )
        conexion.executemany(
            "DELETE FROM estado_fila WHERE origen_id = ? AND clave = ?",
            [(origen["id"], c) for c in eliminadas],
        )
        cursor = conexion.execute(
            "INSERT INTO ejecucion (origen_id, version_id, inicio, fin, resultado, nuevas, cambiadas, eliminadas, iguales)"
            " VALUES (?, ?, ?, ?, 'ok', ?, ?, ?, ?)",
            (
                origen["id"],
                version,
                inicio,
                datetime.now().astimezone().isoformat(timespec="seconds"),
                conteos["nuevas"],
                conteos["cambiadas"],
                conteos["eliminadas"],
                conteos["iguales"],
            ),
        )
        conexion.execute(
            "UPDATE version_datos SET ejecucion_id = ? WHERE id = ?",
            (cursor.lastrowid, version),
        )
    return {**conteos, "resultado": "ok"}


def preparar() -> sqlite3.Connection:
    SALIDA.mkdir(parents=True, exist_ok=True)
    for fichero in (CONTROL, DATOS_INTERNA):
        fichero.unlink(missing_ok=True)
    conexion = sqlite3.connect(CONTROL)
    conexion.row_factory = sqlite3.Row
    conexion.execute("PRAGMA journal_mode=WAL")
    with conexion:
        conexion.executescript(PLANO_CONTROL)
        conexion.execute(
            "INSERT INTO destino (id, tipo, detalles) VALUES (1, 'sqlite_interna', ?)",
            (str(DATOS_INTERNA),),
        )
        conexion.execute(
            "INSERT INTO destino (id, tipo, detalles) VALUES (2, 'csv', ?)",
            (str(CARPETA_CSV),),
        )
        conexion.execute(
            "INSERT INTO origen (id, nombre, destino_id, clave) VALUES (1, 'indicadores_a', 1, ?)",
            (json.dumps(CAMPOS_CLAVE),),
        )
        conexion.execute(
            "INSERT INTO origen (id, nombre, destino_id, clave) VALUES (2, 'indicadores_b', 2, ?)",
            (json.dumps(CAMPOS_CLAVE),),
        )
    return conexion


def main() -> int:
    conexion = preparar()
    origenes = {
        fila["nombre"]: fila for fila in conexion.execute("SELECT * FROM origen")
    }
    resumen: dict[str, list[dict]] = {nombre: [] for nombre in origenes}

    for etiqueta, fichero in [
        ("carga 1 · v1", "api_v1.json"),
        ("carga 2 · v2", "api_v2.json"),
    ]:
        filas = json.loads((BASE / "datos" / fichero).read_text(encoding="utf-8"))
        for nombre, origen in origenes.items():
            destino = conexion.execute(
                "SELECT tipo FROM destino WHERE id = ?", (origen["destino_id"],)
            ).fetchone()[0]
            resumen[nombre].append(cargar(conexion, origen, filas))
            print(f"{etiqueta} · {nombre} (destino {destino}): {resumen[nombre][-1]}")

    a, b = resumen["indicadores_a"], resumen["indicadores_b"]
    assert a[1] == b[1], f"los conteos difieren entre destinos: {a[1]} vs {b[1]}"
    esperado = {
        "nuevas": 1,
        "cambiadas": 1,
        "eliminadas": 1,
        "iguales": 6,
        "resultado": "ok",
    }
    assert a[1] == esperado, f"carga 2 no detectó lo esperado: {a[1]}"

    interna = sqlite3.connect(DATOS_INTERNA)
    filas_a = interna.execute(
        'SELECT pais, valor FROM "datos_indicadores_a" ORDER BY pais'
    ).fetchall()
    versiones = interna.execute(
        'SELECT DISTINCT _version FROM "datos_indicadores_a"'
    ).fetchall()
    interna.close()
    with (CARPETA_CSV / "indicadores_b" / "vigente.csv").open(
        encoding="utf-8"
    ) as manejador:
        filas_b = sorted(
            (fila["pais"], int(fila["valor"])) for fila in csv.DictReader(manejador)
        )
    assert [tuple(f) for f in filas_a] == filas_b, (
        f"el vigente difiere entre destinos:\n{filas_a}\n{filas_b}"
    )
    assert (
        ("Paraguay", 6) in filas_b
        and ("Chile", 20) in filas_b
        and ("Venezuela", 28) not in filas_b
    )

    filas_control = conexion.execute("SELECT COUNT(*) FROM estado_fila").fetchone()[0]
    ejecuciones = [
        tuple(f)
        for f in conexion.execute(
            "SELECT resultado, COUNT(*) FROM ejecucion GROUP BY resultado"
        )
    ]
    print(
        f"\nescenario 4 ✓  conteos idénticos en ambos destinos; vigente = {len(filas_a)} filas"
    )
    print(
        f"  estado_fila = {filas_control} filas (8 por origen) · ejecuciones = {ejecuciones}"
    )
    print(
        f"  destinos consultables: tabla datos_indicadores_a (versiones escritas: {len(versiones)}) y csv/indicadores_b/vigente.csv"
    )
    conexion.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
