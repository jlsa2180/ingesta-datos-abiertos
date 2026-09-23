# B02 — PoC del núcleo: httpx + APScheduler + SQLite (y dlt)

ESTADO: Hecho
TIPO: tecnica
FASE: F00
PRIORIDAD: 1
CUBRE: R4
PRUEBAS: —
RESPONSABLE: Desarrollador
MODELO: GLM 5.3 Flash
CREADA: 2026-09-16
INICIO: 2026-09-22
CIERRE: 2026-09-23
RAMA: poc/B02-nucleo
BLOQUEO: —
APROBADO: PO · 2026-09-23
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

```text
Ronda 1 · Revisor: <rol · quién>   Modo: ligera | completa   Commit/rama revisada: …
Verificación: make verificar test → verde | rojo
Criterios de la tarjeta: cumplidos | falta X
Checklist de lineamientos: ✓ 1-8 | hallazgo en N
Hallazgos: 1. (BLOQUEANTE|menor) … | Ninguno
Veredicto: pendiente
```

```text
Ronda 1 · Revisor: Claude (Validador) · Modo: completa (núcleo, almacenamiento, fuentes y destinos · ADR-0005) · Commit revisado: b7924e6 (rama poc/B02-nucleo; diff propio e7dafd6..b7924e6)
Verificación: make verificar test → verde (0 errores, 3 avisos de cobertura CE1/CE3/NFR3 ajenos; ATLAS OK; sin pyproject de producto hasta B19).
  Reproducido desde limpio en poc/: uv sync (47 paquetes, coincide), E1 6,0 s · 3 ingestas 8/0/0 · WAL; E2 8→9 filas, Venezuela sobrevive;
  E4 1/1/1/6 en ambos destinos. E3 y verificar_fuentes_mvp no se relanzaron (red real). Sonda propia de NFR4 sobre E4 (fallo simulado del
  destino CSV): ejecución en `error`, EstadoFila intacto → orden destino→control correcto.
Criterios de la tarjeta:
  1 cumplido (tres escenarios con comando, duración y resultado; E4 extra) · 2 cumplido (tabla comparativa y conclusión httpx) ·
  3 cumplido (reproducido) · 4 cumplido en forma, pero la evidencia de ADR-0003 está sobredimensionada (hallazgo 1) ·
  5 cumplido (tres celdas con URL/enlace de la fila y fecha).
Checklist de lineamientos: 1 hallazgo 1 · 2 n/a (PoC; no-objetivo convertirla en tests; E4 se autoverifica con asserts) · 3 ✓ (sin secretos; solo UA) ·
  4 ✓ (poc/ fuera de src/, reglas de módulos n/a) · 5 ✓ (dlt y demás solo en poc/pyproject.toml, no llegan al producto) ·
  6 hallazgos 1 y 3 · 7 n/a (PoC) · 8 ✓ (poc/ fuera de los globs; atlas sin cambios)
Hallazgos:
  1. (BLOQUEANTE) La lectura concurrente con WAL no está demostrada. README, §Notas (E1) y el veredicto de ADR-0003 afirman que «una segunda
     conexión leyó durante las escrituras del scheduler», pero en poc/escenario1_httpx.py:118-151 el `lector` solo se consulta después de que
     `planificador.start()` retorna, con todas las escrituras ya terminadas. Es la única prueba de WAL que sostiene ADR-0003. Arreglo: hacer
     que el lector lea mientras la transacción de escritura está abierta (p. ej., un hilo lector en bucle o una lectura dentro del job antes
     del commit) y comprobar que no recibe `database is locked`; o retirar la afirmación y rebajar el veredicto de ADR-0003 a «aguanta, WAL
     sin probar bajo concurrencia».
  2. (menor · decisión PO/Coordinador) Hay trabajo que debe llegar a main desde una rama que nunca se fusiona: veredicto por ADR (§Notas),
     inventario-fuentes.md, backlog.md y esta §Revisión. Además, la rama parte de e7dafd6 (docs/B02-preparar-semana-1, sin fusionar).
     Propuesta: llevar solo docs/ a main mediante una PR de docs (cherry-pick sin poc/) después de fusionar docs/B02-preparar-semana-1.
  3. (menor) El README (§Reproducir) dice que «los escenarios 1, 2 y 4 [van] contra simulador_api.py», pero E4 lee los fixtures directamente
     (escenario4_estado_fila.py:249). No afecta al criterio 3 (mismas filas); hay que corregir la frase.
  4. (menor · nota para B20) E4 guarda `origen.clave` pero detecta con la constante global CAMPOS_CLAVE (l. 46-47). En producto, la clave
     debe leerse del Origen.
  5. (menor · nota para B20) Casos límite comprobados con la sonda: (a) una carga vacía revienta con IndexError en `filas[0]` (l. 127)
     antes de registrar la ejecución; en producto debe terminar en `error` registrado o tratarse como «todas eliminadas» según la política.
     (b) Las claves duplicadas en la entrada se colapsan en silencio (gana la última, l. 128); B20 debería detectarlas y registrarlas.
  6. (menor · nota para B21) En escribir_sqlite_interna, `nombre` se interpola en identificadores SQL (l. 78-90): hay que validar o
     normalizar el nombre del origen. Además, `DELETE … NOT IN (?,?,…)` usa un parámetro por clave (l. 96-101) y chocará con el límite de
     variables de SQLite en orígenes grandes: mejor marcar por `_version` o usar una tabla temporal.
  7. (menor) E3 y fuentes MVP: el 302 de HDX no aparece en la salida del script (convendría imprimir `respuesta.history`), y el mensaje
     final «sin configuración especial» (escenario3_hdx.py:62) contradice el propio hallazgo de `follow_redirects`. Por su parte,
     verificar_fuentes_mvp.py devuelve 0 aunque alguna comprobación salga ✗ (l. 52).
  8. (menor) Comparativa: «merge no ve eliminadas» vale para el merge por defecto de dlt; dlt ofrece `hard_delete`/`scd2`. La conclusión
     (httpx) se sostiene por las otras razones: +38 paquetes, BD fragmentada y un modelo de pipelines ajeno. Conviene matizar la frase.
Veredicto: CAMBIOS (hallazgo 1; los menores 3, 7 y 8 son de texto y conviene resolverlos en la misma ronda; 4-6 pasan como notas a B20/B21; 2 lo decide el PO)
```

```text
Ronda 2 · Revisor: Claude (Validador) · Modo: completa (solo lo corregido) · Commit revisado: 49a6b24 (rama poc/B02-nucleo; diff e522df1..49a6b24)
Verificación: make verificar → verde (0 errores, los 3 avisos ajenos de siempre; ATLAS OK). Reproducidos desde limpio E1, E2 y E4;
  E3 y verificar_fuentes_mvp siguen sin relanzarse (red real). Árbol limpio, local y remoto alineados, sin force-push.
Criterios de la tarjeta: los 5 cumplidos; el 4 ya sin la reserva de la ronda 1 (la evidencia de ADR-0003 existe).
Checklist de lineamientos: ✓ 1-8 en lo tocado (1 y 6 resueltos; el resto sin cambios respecto a la ronda 1).
Hallazgos:
  1. (RESUELTO, era BLOQUEANTE) Lectura concurrente demostrada y reproducida por mí: escenario1_httpx.py abre un hilo lector con conexión
     propia de solo lectura (l. 85-100) y el job deja una ventana de 0,3 s dentro de la transacción, después de escribir y antes del commit
     (l. 133-135). Mi ejecución: 2 504 consultas, 362 con la transacción de escritura abierta, 0 `database is locked`, y el lector solo ve
     las 8 filas tras el commit. Los tres asserts (l. 194-201) hacen que el escenario falle si no se da la concurrencia, así que la prueba
     no puede pasar en vacío. Los textos de README, §Notas y el veredicto de ADR-0003 ahora dicen exactamente lo que el escenario mide.
  2. (menor · nueva, no bloquea · nota para B21) La prueba demuestra lo que pedí (lecturas con escritura sin confirmar y 0 locked), pero no
     aísla el mérito de WAL: comprobé aparte que con `journal_mode=DELETE` el lector también lee sin bloquearse mientras la transacción está
     abierta (el escritor solo toma el lock exclusivo al confirmar). Lo que WAL evita de verdad es el bloqueo durante el commit. Con 3 commits
     y 2 504 lecturas sin un solo locked, la evidencia basta para una PoC y el veredicto de ADR-0003 se sostiene; para B21 conviene una prueba
     que lea justo durante el commit (o un escritor concurrente) si se quiere un contraste WAL vs rollback journal.
  3. (RESUELTO) README §Reproducir distingue E1/E2 (simulador), E4 (fixtures) y E3 + fuentes (red).
  7. (RESUELTO) escenario3_hdx.py imprime la cadena de `respuesta.history` y su mensaje final ya avisa de `follow_redirects=True`;
     verificar_fuentes_mvp.py acumula fallos y devuelve 1 si alguna comprobación sale ✗ (l. 30, 50, 55-57). Revisado por lectura: ambos
     tocan red y no los reejecuté; el Desarrollador reporta 3×✓ y salida 0.
  8. (RESUELTO) Comparativa, conclusión y §Notas dicen «merge por defecto» y citan `hard_delete`/`scd2`; la conclusión (httpx) no cambia.
  4, 5 y 6: no se tocaron, como estaba previsto, y siguen registrados en la ronda 1. Pendiente: el Coordinador aún no los ha anotado en
     B20 ni en B21 (no aparecen en esas tarjetas en esta rama); que se pierdan es el único riesgo, porque esta rama no se fusiona.
  2 de la ronda 1 (llevar docs/ a main desde una rama que no se fusiona): sigue abierto, es decisión del PO.
Nada de lo aprobado en la ronda 1 se ha roto: E2 y E4 dan los mismos resultados (8→9 filas con Venezuela viva; 1/1/1/6 en ambos destinos,
  16 filas en estado_fila, 4 ejecuciones `ok`) y el resto del diff es solo texto.
Veredicto: APROBADO (queda para el PO la decisión 2 de la ronda 1 y para el Coordinador anotar 4-6 en B20/B21 antes de cerrar la tarjeta)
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
  - **E1 · httpx+APScheduler+SQLite** (6,3 s): 3 ingestas cada 3 s contra la API simulada; 1.ª ingesta 0,21 s (incluye reintento ante el 503 inicial), 2.ª y 3.ª 0,004 s y 0 filas nuevas (idempotente por clave); `journal_mode=wal`. **Lectura concurrente demostrada (ronda 1, hallazgo 1):** un hilo lector con conexión propia consulta en bucle mientras el job mantiene la transacción de escritura abierta (ventana de 0,3 s dentro de la transacción, antes del commit): 2 457 consultas, 352 con la transacción abierta, **0 `database is locked`** (el escenario falla con assert si no se dan las tres condiciones).
  - **E2 · dlt** (≈2,5 s): carga append 8 filas con esquema inferido; carga merge (clave `pais`+`anio`) 9 filas: inserta la nueva y actualiza la cambiada, **no detecta la eliminada en el merge por defecto** (Venezuela sobrevive; dlt ofrece `hard_delete`/`scd2`, con más esquema y estado).
  - **E3 · HDX real** (≈2,8 s): `package_search q=health` → 200 con 7 583 datasets (0,8 s); lectura Range 1 KiB del primer recurso CSV → `302 → 206 text/csv` (cadena de redirecciones visible en `respuesta.history`). Hallazgo para el conector: las URLs de recursos redirigen (302) → hace falta `follow_redirects=True`.
  - **E4 · EstadoFila**: misma entrada en dos orígenes con distinto destino; carga 2 = **nuevas 1 · cambiadas 1 · eliminadas 1 · iguales 6 en ambos** (`sqlite_interna` y `csv`); vigente final de 8 filas idéntico entre la tabla `datos_indicadores_a` y `csv/indicadores_b/vigente.csv`; 4 ejecuciones `ok`.
- **Comparativa httpx vs dlt** (misma entrada, criterio 2): httpx puro = 9 paquetes y ~30 líneas propias de paginación+cortesía; dlt = 47 paquetes (+38, añade `requests` como segundo stack HTTP), paginación declarativa y normalización automáticas, pero fragmenta la BD en un fichero por dataset, su `merge` por defecto no ve eliminadas (completable con `hard_delete`/`scd2`) y su modelo de pipelines duplica el modelo de orígenes propio. **Conclusión: se adopta httpx puro; dlt queda documentado como plan B de F03** (si la deuda de conectores propios crece).
- **Veredicto por ADR** (criterio 4; ningún rechazo ni cambio material → no hacen falta ADR sustitutorios):
  - **ADR-0001 (librerías ligeras, sin plataformas): aguanta.** httpx+APScheduler+sqlite3 cubren la ingesta programada sin servicios; la vía de «envolver» (dlt) pesa +38 paquetes y choca con la UI propia.
  - **ADR-0002 (Python 3.12+ / uv): aguanta.** uv creó y sincronizó el entorno sin fricción; stack completo operativo (la PoC corrió con Python 3.14.7).
  - **ADR-0003 (SQLite WAL + export CSV): aguanta.** WAL probado bajo concurrencia real (ronda 1, hallazgo 1): 352 lecturas del hilo lector con la transacción de escritura abierta y 0 `database is locked`; transacciones/upsert triviales; CSV con renombrado atómico funcionó como destino. DuckDB no hizo falta en la PoC (sigue como capa de consulta/export).
  - **ADR-0005 (destino por origen + EstadoFila): aguanta.** Mismos conteos con `sqlite_interna` y `csv`; el plano de control detecta igual sea cual sea el destino; orden destino→control implementado (NFR4). El contraejemplo de dlt (sin eliminadas) refuerza el diseño propio.
- **Fuentes MVP** (criterio 5): #3 NYC (SODA `erm2-nwe9`), #4 OWID (`owid-co2-data.csv`) y #5 Wikipedia (2 wikitables) verificadas en vivo el 2026-09-22; celdas actualizadas con URL y fecha en `inventario-fuentes.md`. HDX (#2) re-confirmada en E3.
- Fricción detectada para tarjetas siguientes: redirecciones en recursos HDX (B10), `sqlite3` exige una conexión por hilo en jobs de APScheduler (B20/B22), descartar dlt evita 38 paquetes (B19 define el esqueleto sin ellos).
- ⏱ proceso: 80 min · 📖 leídos: AGENTS.md, AGENTS.proyecto.md, tarjeta B02, `docs/atlas/INDEX.md`, diario 2026-09-22, ADR-0001/0002/0003/0005, glosario, inventario-fuentes.md, tarjeta B01 (convención de cierre) · ⚠️ fricción: Python 3.14 es estricto con conexiones `sqlite3` entre hilos; la validación de config de dlt 1.30 rechazó `client.timeout` y su destino sqlite fragmenta por dataset.
- 2026-09-22 · Ronda 1 (veredicto CAMBIOS) resuelta en la misma rama: **hallazgo 1 (bloqueante)** — la lectura concurrente con WAL ahora se demuestra en E1 (hilo lector en bucle + ventana de transacción abierta dentro del job, asserts de lecturas en ventana, 0 locked y estado final; sin esa prueba el veredicto de ADR-0003 se habría rebajado); **hallazgo 3** — README §Reproducir ya dice que E1/E2 van contra el simulador y E4 contra los fixtures; **hallazgo 7** — E3 imprime `respuesta.history` (302 → 206) y su mensaje final pide `follow_redirects=True`, y `verificar_fuentes_mvp.py` devuelve 1 si alguna comprobación sale ✗ (Reejecutado: 3×✓, exit 0); **hallazgo 8** — comparativa y §Notas matizan que el merge por defecto es lo que no ve eliminadas y que dlt ofrece `hard_delete`/`scd2`; la conclusión (httpx) no cambia. Los hallazgos 4-6 quedan en manos del Coordinador (B20/B21) y el 2 lo decide el PO. El veredicto de ADR-0003 se mantiene «aguanta», ahora con prueba.
- ⏱ proceso (ronda 2): 23 min · 📖 leídos: §Revisión de B02 (ronda 1 completa) · ⚠️ fricción: el working tree estaba en `docs/B02-preparar-semana-1` (commits B20/B21 del Coordinador) y la tarjeta parecía revertida; bastó volver a `poc/B02-nucleo` (e522df1), sin force-push: local y remoto coinciden.
- 2026-09-22 · Sesión abierta con el aviso «B02 vuelve con CAMBIOS», pero en §Revisión la última ronda es la 2 con veredicto **APROBADO** (y sin ronda 3 en ninguna rama del repo): no hay BLOQUEANTES ni menores de esta tarjeta pendientes. Lo corregido de la ronda 1 sigue en 49a6b24 y verificado; las notas 4-6 ya están anotadas por el Coordinador en B20/B21 (rama `docs/B02-preparar-semana-1`, commits efcb7f7/b08c605/27f2a5d) y el 2 de la ronda 1 sigue siendo decisión del PO. No se tocó código ni estado de la tarjeta; `make verificar` en verde.
- 2026-09-22 · PO decide el hallazgo 2 de la ronda 1: fusionar primero `docs/B02-preparar-semana-1` y, ya en `main`, abrir una segunda PR que traiga solo los `docs/` de esta rama (veredicto por ADR, `inventario-fuentes.md`, backlog, esta §Revisión) sin tocar `poc/`. Abierta [PR #4](https://github.com/jlsa2180/ingesta-datos-abiertos/pull/4) (`docs/B02-preparar-semana-1` → `main`, solo docs, sin cambios de código). Pendiente: que el PO fusione esa PR; después, PR de docs de B02 hacia `main`; y por último que el PO rellene `APROBADO`/`VERSION`/mueva la tarjeta a Hecho.
