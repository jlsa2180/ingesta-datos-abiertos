# PoC B02 · escenario 1: httpx puro (paginación + cortesía) programado con APScheduler y registrado en SQLite WAL.
"""Tres ingestas de la API simulada, una cada 3 s, contra un SQLite en modo WAL:
ejercita reintento ante 503, paginación por enlace "siguiente" y lectura concurrente
real: un hilo lector consulta en bucle y el job mantiene la transacción de escritura
abierta un instante dentro de la propia transacción, de modo que el lector consulta
con escrituras sin confirmar. La prueba pasa solo si hubo lecturas durante la
transacción abierta y ninguna recibió "database is locked"."""

import sqlite3
import subprocess
import sys
import threading
import time
from datetime import datetime
from pathlib import Path

import httpx
from apscheduler.schedulers.blocking import BlockingScheduler

BASE = Path(__file__).resolve().parent
SALIDA = BASE / "datos" / "salida"
BD = SALIDA / "escenario1.db"
BASE_URL = "http://127.0.0.1:8960"
INTENTOS = 3
SEGUNDOS_ENTRE_INGESTAS = 3
INGESTAS = 3
VENTANA_TRANSACCION_ABIERTA_S = (
    0.3  # el job duerme dentro de la transacción: ventana para el lector
)

# estado compartido del hilo lector (los contadores solo los tocan el lector y el hilo principal los lee al final)
ventana_abierta = threading.Event()
parar_lector = threading.Event()
lecturas = {"totales": 0, "en_ventana": 0, "database_is_locked": 0, "filas_max": 0}


def pedir_con_cortesia(cliente: httpx.Client, url: str) -> httpx.Response:
    """GET con reintentos ante 5xx y espera exponencial (política de cortesía)."""
    for intento in range(1, INTENTOS + 1):
        respuesta = cliente.get(url)
        if respuesta.status_code < 500:
            respuesta.raise_for_status()
            return respuesta
        if intento == INTENTOS:
            respuesta.raise_for_status()
        time.sleep(0.2 * 2 ** (intento - 1))
    raise RuntimeError("inalcanzable")


def traer_todas_las_filas(cliente: httpx.Client) -> list[dict]:
    filas: list[dict] = []
    url: str | None = f"{BASE_URL}/registros?pagina=1&por_pagina=5"
    while url:
        cuerpo = pedir_con_cortesia(cliente, url).json()
        filas.extend(cuerpo["resultados"])
        url = cuerpo["metadatos"]["siguiente"]
    return filas


def preparar_bd() -> None:
    SALIDA.mkdir(parents=True, exist_ok=True)
    BD.unlink(missing_ok=True)
    conexion = sqlite3.connect(BD)
    conexion.execute("PRAGMA journal_mode=WAL")
    conexion.execute("PRAGMA synchronous=NORMAL")
    conexion.executescript(
        """
        CREATE TABLE registros (
            pais TEXT, anio INTEGER, indicador TEXT, valor INTEGER,
            PRIMARY KEY (pais, anio)
        );
        CREATE TABLE ejecuciones (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            inicio TEXT, fin TEXT, duracion_s REAL,
            filas_leidas INTEGER, filas_nuevas INTEGER, resultado TEXT
        );
        """
    )
    conexion.commit()
    conexion.close()


def hilo_lector() -> None:
    """Consulta en bucle por su propia conexión mientras el scheduler escribe."""
    lector = sqlite3.connect(f"file:{BD}?mode=ro", uri=True)
    try:
        while not parar_lector.is_set():
            try:
                filas = lector.execute("SELECT COUNT(*) FROM registros").fetchone()[0]
                lector.execute("SELECT COUNT(*) FROM ejecuciones").fetchone()
            except sqlite3.OperationalError as error:
                if "locked" in str(error):
                    lecturas["database_is_locked"] += 1
                else:
                    raise
            else:
                lecturas["totales"] += 1
                lecturas["filas_max"] = max(lecturas["filas_max"], filas)
                if ventana_abierta.is_set():
                    lecturas["en_ventana"] += 1
            time.sleep(0.002)
    finally:
        lector.close()


def ingesta(cliente: httpx.Client) -> dict:
    """Una ingesta: abre su propia conexión y dentro de la transacción deja una ventana
    abierta para que el lector consulte con la escritura aún sin confirmar."""
    inicio = time.perf_counter()
    marca = datetime.now().astimezone().isoformat(timespec="seconds")
    filas = traer_todas_las_filas(cliente)
    conexion = sqlite3.connect(BD)
    try:
        with conexion:  # la transacción se confirma solo al salir del bloque
            antes = conexion.total_changes
            conexion.executemany(
                "INSERT OR IGNORE INTO registros VALUES (:pais, :anio, :indicador, :valor)",
                filas,
            )
            nuevas = conexion.total_changes - antes
            conexion.execute(
                "INSERT INTO ejecuciones (inicio, fin, duracion_s, filas_leidas, filas_nuevas, resultado)"
                " VALUES (?, ?, ?, ?, ?, ?)",
                (
                    marca,
                    datetime.now().astimezone().isoformat(timespec="seconds"),
                    round(time.perf_counter() - inicio, 3),
                    len(filas),
                    nuevas,
                    "ok",
                ),
            )
            ventana_abierta.set()  # escritura sin confirmar en pantalla: el lector consulta ahora
            time.sleep(VENTANA_TRANSACCION_ABIERTA_S)
            ventana_abierta.clear()
    finally:
        conexion.close()
    return {
        "filas": len(filas),
        "nuevas": nuevas,
        "duracion_s": round(time.perf_counter() - inicio, 3),
    }


def main() -> int:
    simulador = subprocess.Popen(
        [
            sys.executable,
            str(BASE / "simulador_api.py"),
            "--datos",
            str(BASE / "datos" / "api_v1.json"),
        ],
        stdout=subprocess.DEVNULL,
    )
    lector_hilo: threading.Thread | None = None
    try:
        preparar_bd()
        cliente = httpx.Client(timeout=5)
        with cliente:
            for _ in range(30):
                try:
                    cliente.get(f"{BASE_URL}/salud").raise_for_status()
                    break
                except httpx.HTTPError:
                    time.sleep(0.1)

            lector_hilo = threading.Thread(target=hilo_lector, name="lector-wal")
            lector_hilo.start()

            planificador = BlockingScheduler()
            terminadas: list[dict] = []

            def ingesta_programada() -> None:
                terminadas.append(resumen := ingesta(cliente))
                print(f"  ingesta {len(terminadas)}: {resumen}")
                if len(terminadas) >= INGESTAS:
                    planificador.shutdown(wait=False)  # desde el hilo del job: sin join

            planificador.add_job(
                ingesta_programada,
                "interval",
                seconds=SEGUNDOS_ENTRE_INGESTAS,
                next_run_time=datetime.now().astimezone(),
                max_instances=1,
            )
            t0 = time.perf_counter()
            planificador.start()  # bloquea hasta shutdown
        parar_lector.set()
        lector_hilo.join(timeout=5)
        total = round(time.perf_counter() - t0, 1)
        conexion = sqlite3.connect(f"file:{BD}?mode=ro", uri=True)
        modo = conexion.execute("PRAGMA journal_mode").fetchone()[0]
        filas_finales = conexion.execute("SELECT COUNT(*) FROM registros").fetchone()[0]
        ejecuciones = conexion.execute("SELECT COUNT(*) FROM ejecuciones").fetchone()[0]
        duraciones = [
            f[0]
            for f in conexion.execute("SELECT duracion_s FROM ejecuciones ORDER BY id")
        ]
        conexion.close()

        assert lecturas["en_ventana"] > 0, (
            "el lector no llegó a consultar con la transacción abierta"
        )
        assert lecturas["database_is_locked"] == 0, (
            "el lector sufrió 'database is locked'"
        )
        assert lecturas["filas_max"] == filas_finales == 8
        print(
            f"escenario 1 ✓  ingestas={ejecuciones} filas={filas_finales} journal_mode={modo} duraciones={duraciones}"
        )
        print(
            f"  lectura concurrente: {lecturas['totales']} consultas del hilo lector, "
            f"{lecturas['en_ventana']} con la transacción de escritura abierta, "
            f"database is locked = {lecturas['database_is_locked']}"
        )
        print(
            f"  {INGESTAS} ingestas cada {SEGUNDOS_ENTRE_INGESTAS} s ocuparon {total} s en total"
        )
    finally:
        parar_lector.set()
        if lector_hilo is not None:
            lector_hilo.join(timeout=5)
        simulador.terminate()
        simulador.wait(timeout=5)
    return 0


if __name__ == "__main__":
    sys.exit(main())
