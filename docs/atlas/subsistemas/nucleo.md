# Subsistema: nucleo

ID: SUB-nucleo
RUTA: src/ingesta/nucleo/
ESTADO: produccion
RESPONSABILIDAD: ejecutar la ingesta de un origen y detectar cambios por hash (filas nuevas, cambiadas y eliminadas), y programar la ingesta periódica por origen con trabajos persistidos y reconciliados al arrancar
DEPENDE-DE: almacenamiento (API-almacenamiento-repositorio, API-almacenamiento-publicar-version, INTF-almacenamiento-destino, AlmacenTrabajosSQLite en la composición), config (API-config-limites), DEP-apscheduler
USADO-POR: web (B23 disparará ingestas, programará orígenes y consultará ejecuciones), fuentes (B09 implementa INTF-nucleo-fuente)
PROBADO-POR: tests/unit/test_hash.py (P12), tests/unit/test_programador.py, tests/e2e/test_cambio_detectado.py (P01 y conteos de P13), tests/integracion/test_programador_persistente.py
DOCS: definicion-tecnica.md §Modelo de datos, D5, D11, ADR-0005, plan-pruebas.md (P01, P09, P12, P13)
RIESGO: alto
VERIFICADO: 2026-09-24

## Objetivo y límites

Ejecuta **una** ingesta: extrae las filas vía una `Fuente`, las compara contra el estado de
filas del plano de control (`EstadoFila`, sea cual sea el destino) y, si hay cambios, publica
la versión nueva con `publicar_version` (B21), que confirma destino y plano de forma atómica.
La ejecución termina exactamente en `ok_sin_cambios`, `ok_con_cambios` o `error`.

Además mantiene la **programación por origen** (B22): exactamente un trabajo persistido por
origen activo (`ingesta:<origen_id>`) en el job store de la SQLite interna, reconciliado contra
el catálogo (la fuente de verdad) en cada arranque, con `max_instances=1` por origen,
coalescencia de vencimientos acumulados y `misfire_gracia_segundos` de `Configuracion`.

**No hace:** conectores ni HTTP (`fuentes`, B09 — el programador recibe una factoría de
fuentes inyectada); ninguna persistencia ni SQL directo (usa la fachada `Repositorio` y
`abrir_destino`; el job store de APScheduler vive en `almacenamiento`); salud derivada del
origen (tarjeta propia de F01); retención de versiones (delega en B21); cola concurrente,
reparto entre procesos ni garantía exactamente-una-vez tras una caída (F03); cron arbitrario
ni zonas horarias por origen (solo intervalos).

## Ficheros por papel

Detalle completo: `awk -F '\t' '$2=="nucleo"' docs/atlas/generado/ARCHIVOS.tsv`

| Papel | Ficheros |
|---|---|
| Fachada (`__all__`) | `__init__.py` |
| Ejecutor | `ejecutor.py` (`ejecutar_ingesta`, protocolo `Fuente`, `ResumenIngesta`) |
| Detección de cambios | `cambios.py` (`hash_fila`, `clave_canonica`, `hash_archivo`, `Deteccion`, `detectar_cambios`) |
| Programador (B22) | `programador.py` (`Programador`, `PuertoTrabajos`, `TrabajosApscheduler`, `ejecutar_ingesta_programada`, `DependenciasEjecucion`, `ResumenSincronizacion`, `id_trabajo`) |

## Interfaces que expone

| ID | Nombre | Ficha |
|---|---|---|
| API-nucleo-ejecutar-ingesta | `ejecutar_ingesta` | [INTERFACES.md](../INTERFACES.md) |
| API-nucleo-programador | `Programador` | [INTERFACES.md](../INTERFACES.md) |
| INTF-nucleo-fuente | `Fuente` (protocolo estructural) | [INTERFACES.md](../INTERFACES.md) |
| INTF-nucleo-trabajos | `PuertoTrabajos` (protocolo) | [INTERFACES.md](../INTERFACES.md) |

## CHANGE-MAP

| Tipo de cambio | Ficheros a inspeccionar | Pruebas mínimas | Contratos / flujos afectados | Riesgos |
|---|---|---|---|---|
| Cambiar el cálculo de hash o de clave | `cambios.py` | `make test-rapido` (test_hash, P12) | CONTRACT-cambios-por-hash, FLOW-ingesta-con-cambio | cambios fantasma o silenciados; P13 deja de cuadrar |
| Cambiar estados finales o conteos | `ejecutor.py` | test_cambio_detectado (P01) | CONTRACT-cambios-por-hash, P10 | conteos parciales publicados en error |
| Nueva política de entrada (vacío, duplicados, clave ausente) | `cambios.py` + `ejecutor.py` | test_cambio_detectado | CONTRACT-cambios-por-hash | colapso silencioso (hallazgo 5 de B02) |
| Añadir parámetros de ejecución (salud, tipo) | `ejecutor.py` | test_cambio_detectado | — | valores de producto en duro (NFR6) |
| Cambiar la sincronización o el disparo de trabajos | `programador.py` (+ `almacenamiento/trabajos.py`) | test_programador + test_programador_persistente | CONTRACT-programacion-persistente | trabajos duplicados o perdidos, ejecuciones solapadas, objetos con conexiones serializados en el job store |

## Reglas locales

- La clave de fila sale **siempre** de `Origen.clave`, nunca de una constante global
  (hallazgo 4 de la revisión de B02). Sin clave declarada, el hash de fila hace de clave y
  no existe la categoría «cambiada». CONFIRMADO EN CÓDIGO (`cambios.py` `clave_canonica`),
  CONFIRMADO POR PRUEBA (`test_hash.py`).
- Hash determinista: SHA-256 sobre JSON canónico con columnas ordenadas; el hash de archivo
  se calcula sobre los hashes de fila ordenados, así el orden de las filas de la entrada no
  crea versiones falsas. CONFIRMADO POR PRUEBA (`test_hash.py`, Hypothesis).
- Estados finales exactos: `ok_sin_cambios` / `ok_con_cambios` / `error` (nunca `ok`). En
  `error` no se publican conteos parciales y la versión anterior sigue vigente; la entrada
  vacía termina en `error` por política (no elimina lo ingerido); las claves duplicadas se
  rechazan listándolas. CONFIRMADO POR PRUEBA (`test_cambio_detectado.py`).
- Los valores de las filas deben ser JSON-serializables (los conectores normalizan tipos y
  nulos); si no lo son, la ejecución se registra en `error`. DECLARADO EN DOCUMENTACIÓN
  (INTERFACES.md INTF-nucleo-fuente), CONFIRMADO POR PRUEBA (`test_hash.py`).
- El id de versión lo genera el ejecutor (`uuid4` hexadecimal) y es único en todo el plano
  de control: `registrar_version` (B21) rechaza colisiones. CONFIRMADO EN CÓDIGO
  (`ejecutor.py`), CONFIRMADO POR PRUEBA (P13: versiones distintas por origen, mismos conteos).
- Programación (B22): un origen activo tiene exactamente un trabajo `ingesta:<origen_id>`;
  el trabajo persiste solo una función por ruta de importación y primitivos (`origen_id`),
  nunca `Repositorio`, conexiones ni conectores — las dependencias de ejecución las registra
  el proceso (`registrar_dependencias`) antes de arrancar; `iniciar` arranca en pausa,
  reconcilia contra el catálogo y reanuda después; una operación de programación valida el
  intervalo contra los límites de `config` antes de escribir el catálogo y compensa si el
  job store falla. CONFIRMADO EN CÓDIGO (`programador.py`), CONFIRMADO POR PRUEBA
  (test_programador.py, test_programador_persistente.py;
  CONTRACT-programacion-persistente).
- Un origen activo cuya frecuencia no es reconciliable (ausente, no canónica o fuera de los
  límites vigentes) no se programa —o se retira si lo estaba— y queda listado en
  `ResumenSincronizacion.descartadas` con su motivo: no bloquea a los demás orígenes.
  CONFIRMADO EN CÓDIGO (`programador.py` `sincronizar`), CONFIRMADO POR PRUEBA
  (test_programador.py::test_activo_con_frecuencia_no_reconciliable_no_bloquea_a_los_demas).
- nucleo no importa `sqlite3` ni `httpx`: `atlas.config.json` §dependencias_prohibidas y
  `make atlas-check` lo vigilan. CONFIRMADO EN CÓDIGO (imports de `ejecutor.py` y
  `programador.py`).

## Limitaciones conocidas

LIMIT-nucleo-avisos-sin-persistir: los avisos de evolución de columnas no se persisten en la
entidad `Ejecucion` (no tiene columna); vuelven en `ResumenIngesta` y B23 decidirá su
presentación (detalle en [LIMITACIONES.md](../LIMITACIONES.md)).
LIMIT-nucleo-una-vez-aproximada: tras una caída del proceso, un vencimiento ya consumido pero
sin ejecutar se pierde y uno ejecutado sin registrar puede repetirse;
`misfire_gracia_segundos` acota la ventana y el reinicio no duplica por sí mismo; la garantía
exactamente-una-vez queda para F03 (detalle en [LIMITACIONES.md](../LIMITACIONES.md)).
