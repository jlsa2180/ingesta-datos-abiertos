# B02 — PoC del núcleo: httpx + APScheduler + SQLite (y dlt)

ESTADO: En revisión
TIPO: tecnica
FASE: F00
PRIORIDAD: 1
CUBRE: R4
PRUEBAS: —
RESPONSABLE: Desarrollador
MODELO: GLM 5.3 Flash
CREADA: 2026-09-16
INICIO: 2026-09-22
CIERRE: 2026-09-22
RAMA: poc/B02-nucleo
BLOQUEO: —
APROBADO: —
VERSION: —

<!--
ESTADO: Backlog | Listo | En curso | En revisión | Bloqueada | Hecho | Descartada
TIPO: funcionalidad | defecto | tecnica | docs   (los defectos cuentan en los indicadores de calidad)
PRIORIDAD: número; menor = antes
CUBRE: O/CE/NFR/R del charter y riesgos (p. ej. "O1, NFR2"), o "—" si es técnica
PRUEBAS: casos P del plan de pruebas que esta tarjeta crea o debe pasar
MODELO: quién implementó — persona o IA con versión (p. ej. "GLM 5.3 Flash"); obligatorio desde En revisión
BLOQUEO: motivo · desde AAAA-MM-DD
APROBADO: PO · AAAA-MM-DD   (lo escribe el PO en un commit suyo: make verificar comprueba el autor)
VERSION: la rellena `make release`
-->

## Brief

- **Objetivo:** Confirmar o reabrir ADR-0001, ADR-0002, ADR-0003 y ADR-0005 con una PoC de media jornada antes del primer commit de producto
- **Contexto:** bloquea el cierre de F00 y, por tanto, el inicio de B19 · D1, D2, D3, D11 · ADR-0001, ADR-0002, ADR-0003 y ADR-0005 (aceptada) · `analisis-mercado.md` DM1
- **Ficheros:** rama `poc/B02-nucleo` (nunca se fusiona): `poc/README.md`, `poc/` (scripts, datos temporales ignorados y resultados resumidos)
- **Criterios de aceptación:**
  1. ejecutar tres escenarios reproducibles: API JSON simulada, la misma API mediante `dlt` y consulta real de lectura a HDX CKAN; documentar comando, duración y resultado de cada uno
  2. comparar `httpx` puro y `dlt` sobre la misma entrada: líneas y dependencias añadidas, paginación, normalización, manejo de error y encaje con una interfaz `Fuente`; concluir cuál se adopta
  3. probar ADR-0005 con el mismo conjunto de filas en dos orígenes: uno `sqlite_interna` y otro `csv`, ambos con clave configurada; una segunda carga debe identificar al menos una fila nueva, una cambiada y una eliminada mediante `EstadoFila`, con los mismos conteos
  4. registrar en §Notas un veredicto separado para cada ADR; cualquier rechazo o cambio material exige un ADR sustitutorio antes de B19
  5. completar únicamente las celdas marcadas «por verificar» de las cinco fuentes MVP en `inventario-fuentes.md`, citando la URL y la fecha comprobada
- **No-objetivos:** no crear la estructura de producto (B19); no convertir la PoC en tests de producto; no fusionar la rama `poc/B02-nucleo`; no modificar ADRs aceptadas
- **Cómo probar:** seguir desde limpio los comandos de `poc/README.md`; adjuntar en §Notas la salida resumida, la tabla comparativa, los conteos de ambos destinos y el veredicto por ADR

## Revisión

<!-- Plantilla C (la rellena el Validador). Una ronda = un bloque; si hay CAMBIOS, la siguiente ronda AÑADE otro bloque
     debajo (no se borra el anterior): así se mide el retrabajo. -->

```
Ronda 1 · Revisor: <rol · quién>   Modo: ligera | completa   Commit/rama revisada: …
Verificación: make verificar test → verde | rojo
Criterios de la tarjeta: cumplidos | falta X
Checklist de lineamientos: ✓ 1-8 | hallazgo en N
Hallazgos: 1. (BLOQUEANTE|menor) … | Ninguno
Veredicto: pendiente
```

## Cambios

<!-- Lo que irá al CHANGELOG al publicar (make release). Tipos: Añadido, Cambiado, Corregido, Eliminado, Seguridad.
     Si no hay nada visible para el usuario, escribe "- sin cambios visibles". -->

- Añadido: PoC del núcleo en `poc/` (rama `poc/B02-nucleo`, no se fusiona): simulador de API JSON, cuatro escenarios reproducibles y verificación en vivo de las fuentes MVP; celdas «por verificar» del inventario completadas
- Impacto en comportamiento: ninguno (no hay producto todavía; la PoC no se fusiona)
- Atlas actualizado: ninguno (`poc/` está fuera de los globs del atlas; `make atlas` sin cambios)

## Notas

<!-- Diario breve con fecha: qué avancé · qué bloquea · qué sigue. -->

- 2026-09-22 · PoC ejecutada en `poc/` (rama `poc/B02-nucleo`, nunca se fusiona). Comandos y duraciones reproducibles en `poc/README.md`; salida resumida:
  - **E1 · httpx+APScheduler+SQLite** (6,0 s): 3 ingestas cada 3 s contra la API simulada; 1.ª ingesta 0,21 s (incluye reintento ante el 503 inicial), 2.ª y 3.ª 0,006 s y 0 filas nuevas (idempotente por clave); `journal_mode=wal` y una segunda conexión leyendo durante las escrituras del scheduler.
  - **E2 · dlt** (≈2,5 s): carga append 8 filas con esquema inferido; carga merge (clave `pais`+`anio`) 9 filas: inserta la nueva y actualiza la cambiada, **no detecta la eliminada** (Venezuela sobrevive).
  - **E3 · HDX real** (≈2,8 s): `package_search q=health` → 200 con 7 583 datasets (0,8 s); lectura Range 1 KiB del primer recurso CSV → `206 text/csv` (1,9 s). Hallazgo para el conector: las URLs de recursos redirigen (302) → hace falta `follow_redirects=True`.
  - **E4 · EstadoFila**: misma entrada en dos orígenes con distinto destino; carga 2 = **nuevas 1 · cambiadas 1 · eliminadas 1 · iguales 6 en ambos** (`sqlite_interna` y `csv`); vigente final de 8 filas idéntico entre la tabla `datos_indicadores_a` y `csv/indicadores_b/vigente.csv`; 4 ejecuciones `ok`.
- **Comparativa httpx vs dlt** (misma entrada, criterio 2): httpx puro = 9 paquetes y ~30 líneas propias de paginación+cortesía; dlt = 47 paquetes (+38, añade `requests` como segundo stack HTTP), paginación declarativa y normalización automáticas, pero fragmenta la BD en un fichero por dataset, su `merge` no ve eliminadas y su modelo de pipelines duplica el modelo de orígenes propio. **Conclusión: se adopta httpx puro; dlt queda documentado como plan B de F03** (si la deuda de conectores propios crece).
- **Veredicto por ADR** (criterio 4; ningún rechazo ni cambio material → no hacen falta ADR sustitutorios):
  - **ADR-0001 (librerías ligeras, sin plataformas): aguanta.** httpx+APScheduler+sqlite3 cubren la ingesta programada sin servicios; la vía de «envolver» (dlt) pesa +38 paquetes y choca con la UI propia.
  - **ADR-0002 (Python 3.12+ / uv): aguanta.** uv creó y sincronizó el entorno sin fricción; stack completo operativo (la PoC corrió con Python 3.14.7).
  - **ADR-0003 (SQLite WAL + export CSV): aguanta.** WAL permitió lectura concurrente durante escrituras; transacciones/upsert triviales; CSV con renombrado atómico funcionó como destino. DuckDB no hizo falta en la PoC (sigue como capa de consulta/export).
  - **ADR-0005 (destino por origen + EstadoFila): aguanta.** Mismos conteos con `sqlite_interna` y `csv`; el plano de control detecta igual sea cual sea el destino; orden destino→control implementado (NFR4). El contraejemplo de dlt (sin eliminadas) refuerza el diseño propio.
- **Fuentes MVP** (criterio 5): #3 NYC (SODA `erm2-nwe9`), #4 OWID (`owid-co2-data.csv`) y #5 Wikipedia (2 wikitables) verificadas en vivo el 2026-09-22; celdas actualizadas con URL y fecha en `inventario-fuentes.md`. HDX (#2) re-confirmada en E3.
- Fricción detectada para tarjetas siguientes: redirecciones en recursos HDX (B10), `sqlite3` exige una conexión por hilo en jobs de APScheduler (B20/B22), descartar dlt evita 38 paquetes (B19 define el esqueleto sin ellos).
- ⏱ proceso: 80 min · 📖 leídos: AGENTS.md, AGENTS.proyecto.md, tarjeta B02, `docs/atlas/INDEX.md`, diario 2026-09-22, ADR-0001/0002/0003/0005, glosario, inventario-fuentes.md, tarjeta B01 (convención de cierre) · ⚠️ fricción: Python 3.14 es estricto con conexiones `sqlite3` entre hilos; la validación de config de dlt 1.30 rechazó `client.timeout` y su destino sqlite fragmenta por dataset.
