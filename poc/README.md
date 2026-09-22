# PoC B02 — núcleo: httpx + APScheduler + SQLite (y dlt)

> Rama `poc/B02-nucleo`: **no se fusiona nunca**. El veredicto formal por ADR vive en la
> §Notas de la tarjeta B02; este README documenta cómo reproducir lo que se midió.

## Reproducir desde limpio

```bash
cd poc
uv sync                       # crea .venv: httpx, APScheduler, dlt[sqlalchemy] (47 paquetes)
rm -rf datos/salida           # la salida es regenerable y está ignorada
uv run escenario1_httpx.py        # API simulada + httpx + APScheduler + SQLite WAL
uv run escenario2_dlt.py          # la misma API mediante dlt (rest_api → sqlite)
uv run escenario3_hdx.py          # consulta real de lectura a HDX CKAN (usa red)
uv run escenario4_estado_fila.py  # ADR-0005: EstadoFila + destinos sqlite_interna y csv
uv run verificar_fuentes_mvp.py   # fuentes MVP del inventario pendientes (usa red)
```

Entorno de las medidas: Python 3.14.7 (≥ 3.12), uv 0.11.23, macOS 15 arm64, 2026-09-22.
Los escenarios 1 y 2 no tocan la red (van contra `simulador_api.py`, 127.0.0.1); el 4
consume directamente los fixtures `datos/api_v*.json`; el 3 y la verificación de fuentes
usan red.

## Ficheros

| Fichero | Qué hace |
| --- | --- |
| `simulador_api.py` | API JSON simulada: paginada por enlace `siguiente`, 503 transitorio en la primera petición |
| `escenario1_httpx.py` | Ingestas programadas con APScheduler; httpx con cortesía (reintentos); registro en SQLite WAL |
| `escenario2_dlt.py` | La misma API con `dlt` (fuente `rest_api`, destino sqlalchemy/sqlite): carga append + carga merge |
| `escenario3_hdx.py` | Lectura real a HDX: `package_search` + lectura parcial (Range) del primer recurso CSV |
| `escenario4_estado_fila.py` | Dos planos de ADR-0005: control (`EstadoFila`) + datos (destino por origen) |
| `verificar_fuentes_mvp.py` | Comprueba en vivo NYC (Socrata), OWID (CSV) y Wikipedia (tabla HTML) |
| `datos/api_v1.json` · `datos/api_v2.json` | Fixtures: 8 filas; la v2 añade Paraguay, cambia Chile y elimina Venezuela |
| `datos/salida/` | BDs, CSVs y estado de dlt generados (ignorado por git) |

## Resultados medidos (2026-09-22)

| Escenario | Duración | Resultado |
| --- | --- | --- |
| 1 · httpx + APScheduler + SQLite | 6,3 s (3 ingestas cada 3 s) | 8 filas; 1.ª ingesta 0,21 s (incluye el reintento ante 503), 2.ª y 3.ª 0,004 s con 0 filas nuevas (idempotente por clave); `journal_mode=wal`; un hilo lector hizo 2 457 consultas en bucle, **352 con la transacción de escritura abierta (sin confirmar) y 0 `database is locked`** |
| 2 · dlt | ≈ 2,5 s (2 cargas) | Carga 1 (append): 8 filas, esquema inferido (`BIGINT`/`TEXT` + `_dlt_id`, `_dlt_load_id`). Carga 2 (merge por `pais`+`anio`): 9 filas — inserta Paraguay y actualiza Chile, pero **no elimina Venezuela** |
| 3 · HDX real | ≈ 2,8 s | `package_search q=health` → 200, 7 583 datasets; lectura Range 1 KiB del primer CSV → `302 → 206 text/csv` (la cadena de redirecciones queda visible en `respuesta.history`). Hallazgo: las URLs de recursos redirigen (302) → el conector necesita `follow_redirects=True` |
| 4 · EstadoFila | < 1 s | Carga 2 en **ambos** orígenes: nuevas=1, cambiadas=1, eliminadas=1, iguales=6; vigente final de 8 filas idéntico entre `datos_indicadores_a` (SQLite) y `csv/indicadores_b/vigente.csv`; 4 ejecuciones `ok` |
| Fuentes MVP | ≈ 4,3 s | NYC 200 JSON (1,2 s) · OWID 200 CSV (2,5 s) · Wikipedia 200 HTML con 2 wikitables (0,6 s) |

## Comparativa httpx puro vs dlt (mismo simulador, misma entrada)

| Aspecto | httpx puro | dlt 1.30 (`rest_api` + destino sqlite) |
| --- | --- | --- |
| Líneas de la parte de ingesta | ~30 propias (paginación + cortesía) | ~25 declarativas, pero atadas al modelo de dlt |
| Líneas del script completo | 144 (incluye APScheduler y registro en SQLite) | 119 (dlt no programa nada) |
| Dependencias | 9 paquetes | 47 paquetes (+38; añade un segundo stack HTTP: `requests`) |
| Paginación | La nuestra (enlace `siguiente`): trivial | Declarativa; muchos estilos ya resueltos |
| Normalización | Nuestra: el escritor crea columnas reales | Automática (tipos inferidos + `_dlt_*`); fragmenta la BD en un fichero por dataset (`escenario2.dlt__simulador.db`) |
| Manejo de error | Reintento propio con cortesía (probado ante 503) | Reintentos propios (probado), con su semántica de excepciones |
| Detección de cambios | `EstadoFila`: nuevas, cambiadas **y eliminadas** (escenario 4) | el `merge` por defecto inserta/actualiza pero no ve eliminadas (Venezuela sobrevive); dlt ofrece `hard_delete`/`scd2`, que exigen más esquema y estado propios |
| Encaje con la interfaz `Fuente` | Directo: el conector devuelve filas y el núcleo decide | El pipeline de dlt manda (schemas, estado, destinos): duplica el modelo de orígenes del usuario |

**Conclusión: httpx puro.** dlt resuelve mucho de fábrica (y su merge se puede completar
con `hard_delete`/`scd2`), pero cuesta 5× más paquetes, fragmenta el almacenamiento y su
modelo de pipelines choca con la interfaz propia para usuarios no técnicos (el punto
central de ADR-0001). dlt queda documentado como plan B si en F03 la deuda de conectores
propios crece.

## Veredicto por ADR (resumen; el formal está en la tarjeta B02 §Notas)

- **ADR-0001 (librerías ligeras): confirmada.** httpx + APScheduler + sqlite3 cubren la
  ingesta programada sin plataformas; la alternativa de envolver (dlt) pesa +38 paquetes
  y no encaja con la UI propia.
- **ADR-0002 (Python 3.12+ / uv): confirmada.** uv gestionó venv y dependencias sin
  fricción; todo el stack instaló y corrió (la PoC usó Python 3.14.7).
- **ADR-0003 (SQLite WAL + export CSV): confirmada.** WAL probado bajo concurrencia real: 352 lecturas del hilo lector con la transacción de escritura abierta y 0 `database is locked`; transacciones/upsert triviales; el CSV atómico funcionó como destino. DuckDB no hizo falta aquí; se mantiene como capa de consulta/export (ADR-0003).
- **ADR-0005 (destino por origen + `EstadoFila`): confirmada.** Mismos conteos (1/1/1/6)
  con destino `sqlite_interna` y `csv`; el plano de control detecta igual para cualquier
  destino; orden destino→control implementado (NFR4).
- **httpx vs dlt: httpx** (tabla de arriba).

## Límites de la PoC

- El simulador ejerce paginación por enlace y un 503 puntual; rate-limits y cabeceras
  reales quedan para los conectores (B09/B10 con fixtures).
- El escritor CSV reescribe `vigente.csv` completo; el histórico (`versiones/<version>.csv`)
  y `versiones_max` no se prueban (B21).
- `bd_externa` no se prueba (F03, B27).
- APScheduler en proceso único con un job; misfire/coalescing y pausas quedan para B22.
- DuckDB no hizo falta aquí; se mantiene como capa de consulta/export (ADR-0003).
