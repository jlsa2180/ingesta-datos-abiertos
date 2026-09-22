# PoC B02 · escenario 2: la misma API simulada ingerida con dlt (fuente rest_api) hacia destino sqlite.
"""Dos cargas con dlt sobre el simulador: v1 en modo append y v2 en modo merge con clave
(pais, anio). Sirve para medir líneas, dependencias y comportamiento (normalización de
esquema, paginación, reintentos) frente al httpx puro del escenario 1."""

import sqlite3
import subprocess
import sys
import time
from pathlib import Path

import dlt
import httpx
from dlt.sources.rest_api import rest_api_source

BASE = Path(__file__).resolve().parent
SALIDA = BASE / "datos" / "salida"
BD = SALIDA / "escenario2.dlt.db"
BASE_URL = "http://127.0.0.1:8960"


def arrancar_simulador(datos: Path) -> subprocess.Popen:
    proceso = subprocess.Popen(
        [sys.executable, str(BASE / "simulador_api.py"), "--datos", str(datos)],
        stdout=subprocess.DEVNULL,
    )
    for _ in range(30):
        try:
            httpx.get(f"{BASE_URL}/salud", timeout=2).raise_for_status()
            return proceso
        except httpx.HTTPError:
            time.sleep(0.1)
    proceso.terminate()
    raise RuntimeError("el simulador no arrancó")


def fuente() -> object:
    return rest_api_source(
        {
            "client": {"base_url": BASE_URL},
            "resources": [
                {
                    "name": "registros",
                    "endpoint": {
                        "path": "/registros",
                        "params": {"por_pagina": 5},
                        "paginator": {
                            "type": "json_response",
                            "next_url_path": "metadatos.siguiente",
                        },
                        "data": {"type": "json", "path": "resultados"},
                    },
                }
            ],
        }
    )


def contar_y_esquema() -> tuple[int, list[tuple[str, str]]]:
    # el destino sqlalchemy fragmenta por dataset: crea "<pipeline>__<dataset>.db"
    ficheros = sorted(SALIDA.glob("escenario2*.db"))
    for fichero in ficheros:
        conexion = sqlite3.connect(fichero)
        try:
            hallada = conexion.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name LIKE '%registros%'"
            ).fetchone()
            if not hallada:
                continue
            tabla = hallada[0]
            total = conexion.execute(f'SELECT COUNT(*) FROM "{tabla}"').fetchone()[0]
            esquema = conexion.execute(f'PRAGMA table_info("{tabla}")').fetchall()
            return total, [(columna[1], columna[2]) for columna in esquema]
        finally:
            conexion.close()
    raise RuntimeError(f"no hay tabla de registros en {ficheros}")


def main() -> int:
    SALIDA.mkdir(parents=True, exist_ok=True)
    BD.unlink(missing_ok=True)
    pipeline = dlt.pipeline(
        pipeline_name="poc_b02_dlt",
        destination=dlt.destinations.sqlalchemy(f"sqlite:///{BD}"),
        dataset_name="simulador",
        pipelines_dir=str(SALIDA / "pipelines_dlt"),
    )

    for etiqueta, datos, disposition, clave in [
        ("carga 1 (v1, append)", BASE / "datos" / "api_v1.json", "append", None),
        (
            "carga 2 (v2, merge)",
            BASE / "datos" / "api_v2.json",
            "merge",
            ["pais", "anio"],
        ),
    ]:
        simulador = arrancar_simulador(datos)
        try:
            t0 = time.perf_counter()
            argumentos = {"write_disposition": disposition}
            if clave:
                argumentos["primary_key"] = clave
            pipeline.run(fuente(), **argumentos)
            total, esquema = contar_y_esquema()
            print(
                f"{etiqueta}: {total} filas en {round(time.perf_counter() - t0, 1)} s"
            )
            if etiqueta.startswith("carga 1"):
                print(f"  esquema inferido por dlt: {esquema}")
        finally:
            simulador.terminate()
            simulador.wait(timeout=5)

    conexion = sqlite3.connect(SALIDA / "escenario2.dlt__simulador.db")
    tabla = conexion.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name LIKE '%registros%'"
    ).fetchone()[0]
    venezuela = conexion.execute(
        f"SELECT COUNT(*) FROM \"{tabla}\" WHERE pais = 'Venezuela'"
    ).fetchone()[0]
    chile = conexion.execute(
        f"SELECT valor FROM \"{tabla}\" WHERE pais = 'Chile'"
    ).fetchone()[0]
    paraguay = conexion.execute(
        f"SELECT COUNT(*) FROM \"{tabla}\" WHERE pais = 'Paraguay'"
    ).fetchone()[0]
    conexion.close()
    print(
        f"tras merge: Venezuela sigue presente={venezuela > 0} (eliminada upstream), Chile valor={chile}, Paraguay={paraguay > 0}"
    )
    print("escenario 2 ✓  (merge actualiza/inserta pero no detecta la fila eliminada)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
