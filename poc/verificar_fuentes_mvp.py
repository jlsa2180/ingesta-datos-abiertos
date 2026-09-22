# PoC B02 · verificación de las celdas «por verificar» de las fuentes MVP del inventario.
"""Comprueba en vivo (solo lectura) las tres fuentes MVP que B01 dejó pendientes:
NYC Open Data (Socrata), Our World in Data (CSV en GitHub) y Wikipedia (tabla HTML).
World Bank y HDX ya estaban verificadas (HDX se re-confirma en el escenario 3)."""

import sys
import time

import httpx

UA = {"User-Agent": "poc-b02-ingesta/0.1 (B02 source check)"}
COMPROBACIONES = [
    (
        "NYC Open Data · Socrata (SODA)",
        "https://data.cityofnewyork.us/resource/erm2-nwe9.json?$limit=2",
        "application/json",
    ),
    (
        "Our World in Data · CSV en GitHub (co2-data)",
        "https://raw.githubusercontent.com/owid/co2-data/master/owid-co2-data.csv",
        "text/plain",
    ),
    (
        "Wikipedia · tabla PIB nominal",
        "https://en.wikipedia.org/wiki/List_of_countries_by_GDP_(nominal)",
        "text/html",
    ),
]


def main() -> int:
    fallos = 0
    with httpx.Client(timeout=30, follow_redirects=True, headers=UA) as cliente:
        for nombre, url, tipo_esperado in COMPROBACIONES:
            t0 = time.perf_counter()
            respuesta = cliente.get(url)
            duracion = time.perf_counter() - t0
            tipo = respuesta.headers.get("Content-Type", "?").split(";")[0]
            evidencia = ""
            if nombre.startswith("NYC"):
                cuerpos = respuesta.json()
                evidencia = f"· {len(cuerpos)} registros, claves p. ej. {sorted(cuerpos[0])[:4]}"
            elif nombre.startswith("Our World"):
                cabezera = respuesta.text.split("\n", 1)[0]
                evidencia = f"· cabecera: {cabezera[:60]!r}"
            else:
                tablas = respuesta.text.count('class="wikitable')
                evidencia = f"· {tablas} tablas wikitables en la página"
            ok = respuesta.status_code == 200 and tipo == tipo_esperado
            fallos += 0 if ok else 1
            print(
                f"{'✓' if ok else '✗'} {nombre}: {respuesta.status_code} {tipo} en {duracion:.2f} s {evidencia}"
            )
    if fallos:
        print(f"fuentes MVP: {fallos} comprobación(es) en ✗")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
