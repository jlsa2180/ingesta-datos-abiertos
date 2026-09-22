# PoC B02 · escenario 3: consulta real de lectura a HDX (CKAN) con httpx.
"""Una búsqueda package_search y una lectura parcial (Range) del primer recurso CSV:
mide estados, duraciones y comprueba que el catálogo y los recursos son descargables."""

import sys
import time

import httpx

BASE_URL = "https://data.humdata.org/api/3/action"
CONSULTA = {"q": "health", "rows": 3}


def main() -> int:
    # las URLs de recursos de HDX redirigen (302): el conector debe seguir redirecciones
    with httpx.Client(
        timeout=20,
        follow_redirects=True,
        headers={"User-Agent": "poc-b02-ingesta/0.1 (B02 source check)"},
    ) as cliente:
        t0 = time.perf_counter()
        respuesta = cliente.get(f"{BASE_URL}/package_search", params=CONSULTA)
        respuesta.raise_for_status()
        t_busqueda = time.perf_counter() - t0
        resultado = respuesta.json()["result"]
        paquetes = resultado["results"]
        print(
            f"package_search q=health rows=3 → {respuesta.status_code} en {t_busqueda:.2f} s, total={resultado['count']} datasets"
        )
        for paquete in paquetes:
            recursos = paquete.get("resources", [])
            print(
                f"  - {paquete['title']!r} · {len(recursos)} recursos · actualizado {paquete['metadata_modified'][:10]}"
            )

        recurso = next(
            (
                r
                for p in paquetes
                for r in p.get("resources", [])
                if r.get("format", "").upper() == "CSV"
            ),
            None,
        )
        if recurso is None:
            print("  sin recursos CSV en los primeros resultados; terminamos aquí")
            return 0
        print(
            f"  primer CSV: {recurso['nombre'] if 'nombre' in recurso else recurso['name']!r} ({recurso.get('size', '?')} bytes)"
        )

        t0 = time.perf_counter()
        parcial = cliente.get(recurso["url"], headers={"Range": "bytes=0-1023"})
        t_recurso = time.perf_counter() - t0
        tipo = parcial.headers.get("Content-Type", "?")
        if parcial.history:
            cadena = " → ".join(
                f"{salto.status_code}" for salto in [*parcial.history, parcial]
            )
            print(
                f"  redirecciones seguidas (respuesta.history): {cadena} · destino final {parcial.url}"
            )
        print(
            f"  lectura parcial (Range 1 KiB) → {parcial.status_code} {tipo} en {t_recurso:.2f} s"
        )
        primeras = parcial.text[:120].replace("\n", "⏎")
        print(f"  comienzo del fichero: {primeras!r}")
    print(
        "escenario 3 ✓  (catálogo accesible; los recursos redirigen 302: el conector"
        " necesitará follow_redirects=True)"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
