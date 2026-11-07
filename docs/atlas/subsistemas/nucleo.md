# Subsistema: nucleo

ID: SUB-nucleo
RUTA: src/ingesta/nucleo/
ESTADO: produccion
RESPONSABILIDAD: ejecutar la ingesta de un origen y detectar cambios por hash (filas nuevas, cambiadas y eliminadas), programar la ingesta periódica por origen con trabajos persistidos y reconciliados al arrancar, despachar en segundo plano la primera ingesta de un alta manual (B23) y, desde B58, disparar tras cada disparo real (manual y programado) las transiciones persistentes de avisos de fallo y recuperación con una regla única —que desde B60 también cierra `retraso` tras una ejecución a tiempo—
DEPENDE-DE: almacenamiento (API-almacenamiento-repositorio, API-almacenamiento-publicar-version, INTF-almacenamiento-destino, AlmacenTrabajosSQLite en la composición), catalogo (INTF-catalogo-avisos: `PuertoAvisos`, `Notificador`, `categoria_de_fallo`, `entregar_pendientes`), config (API-config-limites), DEP-apscheduler
USADO-POR: web (B23, a través de la composición: `PuertoDespacho` dispara la primera ingesta de un alta; el programador y las ejecuciones siguen sin exponerse en la UI), fuentes (B09 implementa INTF-nucleo-fuente)
PROBADO-POR: tests/unit/test_hash.py (P12), tests/unit/test_programador.py, tests/unit/test_despachador.py, tests/unit/test_disparo_avisos.py (B58), tests/e2e/test_cambio_detectado.py (P01 y conteos de P13), tests/e2e/test_web_origenes.py, tests/integracion/test_programador_persistente.py, tests/integracion/test_composicion.py (B36 y B58)
DOCS: definicion-tecnica.md §Modelo de datos, D4, D5, D11, ADR-0005, plan-pruebas.md (P01, P05, P09, P12, P13)
RIESGO: alto
VERIFICADO: 2026-10-26

## Objetivo y límites

Ejecuta **una** ingesta: extrae las filas vía una `Fuente`, las compara contra el estado de
filas del plano de control (`EstadoFila`, sea cual sea el destino) y, si hay cambios, publica
la versión nueva con `publicar_version` (B21), que confirma destino y plano de forma atómica.
La ejecución termina exactamente en `ok_sin_cambios`, `ok_con_cambios` o `error`.

Además mantiene la **programación por origen** (B22): exactamente un trabajo persistido por
origen activo (`ingesta:<origen_id>`) en el job store de la SQLite interna, reconciliado contra
el catálogo (la fuente de verdad) en cada arranque, con `max_instances=1` por origen,
coalescencia de vencimientos acumulados y `misfire_gracia_segundos` de `Configuracion`.

**No hace:** conectores ni HTTP (`fuentes`, B09 — el programador y el despachador reciben
una factoría de fuentes inyectada); ninguna persistencia ni SQL directo (usa la fachada
`Repositorio` y `abrir_destino`; el job store de APScheduler vive en `almacenamiento`);
salud derivada del origen la calcula `catalogo` (`calcular_estado_origen`, B23), aquí solo
vive el resultado crudo de la `Ejecucion`; retención de versiones (delega en B21); cola
distribuida ni reparto entre procesos (el despachador es un `ThreadPoolExecutor` local, una
única instancia de proceso); garantía exactamente-una-vez tras una caída (F03); cron
arbitrario ni zonas horarias por origen (solo intervalos).

## Ficheros por papel

Detalle completo: `awk -F '\t' '$2=="nucleo"' docs/atlas/generado/ARCHIVOS.tsv`

| Papel | Ficheros |
|---|---|
| Fachada (`__all__`) | `__init__.py` |
| Ejecutor | `ejecutor.py` (`ejecutar_ingesta`, protocolo `Fuente`, `ResumenIngesta`; desde B58, `disparar_avisos`) |
| Detección de cambios | `cambios.py` (`hash_fila`, `clave_canonica`, `hash_archivo`, `Deteccion`, `detectar_cambios`) |
| Programador (B22) | `programador.py` (`Programador`, `DependenciasEjecucion`, `ResumenSincronizacion`, `ejecutar_ingesta_programada`, `id_trabajo`) |
| Puerto de trabajos (B22; cierre B36; inicio de programación B60) | `trabajos.py` (`PuertoTrabajos`, `TrabajosApscheduler`) |
| Despacho no bloqueante (B23) | `despachador.py` (`Despachador`, `PuertoDespacho`) |

## Interfaces que expone

| ID | Nombre | Ficha |
|---|---|---|
| API-nucleo-ejecutar-ingesta | `ejecutar_ingesta` | [INTERFACES.md](../INTERFACES.md) |
| API-nucleo-disparar-avisos | `disparar_avisos` (B58) | [INTERFACES.md](../INTERFACES.md) |
| API-nucleo-programador | `Programador` | [INTERFACES.md](../INTERFACES.md) |
| INTF-nucleo-fuente | `Fuente` (protocolo estructural) | [INTERFACES.md](../INTERFACES.md) |
| INTF-nucleo-trabajos | `PuertoTrabajos` (protocolo) | [INTERFACES.md](../INTERFACES.md) |
| INTF-nucleo-despacho | `PuertoDespacho` (protocolo) | [INTERFACES.md](../INTERFACES.md) |

## CHANGE-MAP

| Tipo de cambio | Ficheros a inspeccionar | Pruebas mínimas | Contratos / flujos afectados | Riesgos |
|---|---|---|---|---|
| Cambiar el cálculo de hash o de clave | `cambios.py` | `make test-rapido` (test_hash, P12) | CONTRACT-cambios-por-hash, FLOW-ingesta-con-cambio | cambios fantasma o silenciados; P13 deja de cuadrar |
| Cambiar estados finales o conteos | `ejecutor.py` | test_cambio_detectado (P01) | CONTRACT-cambios-por-hash, P10 | conteos parciales publicados en error |
| Nueva política de entrada (vacío, duplicados, clave ausente) | `cambios.py` + `ejecutor.py` | test_cambio_detectado | CONTRACT-cambios-por-hash | colapso silencioso (hallazgo 5 de B02) |
| Añadir parámetros de ejecución (salud, tipo) | `ejecutor.py` | test_cambio_detectado | — | valores de producto en duro (NFR6) |
| Cambiar la sincronización o el disparo de trabajos | `programador.py` + `trabajos.py` (+ `almacenamiento/trabajos.py`) | test_programador + test_programador_persistente + test_composicion | CONTRACT-programacion-persistente | trabajos duplicados o perdidos, ejecuciones solapadas, objetos con conexiones serializados en el job store, acceso al store tras su cierre |
| Cambiar el despacho no bloqueante | `despachador.py` | test_despachador + test_web_origenes (e2e) | FLOW-web-alta-origen | bloquear la petición HTTP, más de una ejecución simultánea por origen, conexión SQLite compartida entre hilos |
| Disparo de avisos tras la ingesta (B58; cierre de `retraso` desde B60) | `ejecutor.py` (`disparar_avisos`) + `despachador.py` + `programador.py` + `composicion.py` (ensamblado) | test_disparo_avisos + test_despachador + test_programador + test_composicion | CONTRACT-error-estructura (vía `categoria_de_fallo`) | que un fallo del puerto altere el resultado cerrado, que la regla se duplique entre caminos o que se ABRA `retraso` aquí (la abre la vigilancia de `calcular_salud`/`vigilar_retrasos`, B60) |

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
- Propiedad de conexiones y cierre (B36): el `Programador` abre una conexión dedicada por
  operación y por ejecución de trabajo (`repositorio_fabrica`, el patrón del `Despachador`)
  y la cierra siempre — ninguna conexión cruza de hilo, y la composición es segura bajo el
  hilo de ciclo de vida de `TestClient` (LIMIT-nucleo-programador-hilo-unico cerrada). El
  apagado tiene orden único: impedir nuevas ingestas, resolver lo aceptado, detener y
  ESPERAR al scheduler (`TrabajosApscheduler.close`, idempotente), cerrar el job store
  (`AlmacenTrabajosSQLite.close`) y cerrar el repositorio del plano de control; el propio
  ciclo de APScheduler 3.x marca el almacén agotado antes de que el hilo haga su última
  pasada, así la conexión no se cierra mientras su bucle pueda consultarla. CONFIRMADO EN
  CÓDIGO (`programador.py`, `almacenamiento/trabajos.py`, `composicion.py`), CONFIRMADO POR
  PRUEBA (test_programador_persistente.py sonda de cierre sin sleep,
  test_composicion.py).
- Un origen activo cuya frecuencia no es reconciliable (ausente, no canónica o fuera de los
  límites vigentes) no se programa —o se retira si lo estaba— y queda listado en
  `ResumenSincronizacion.descartadas` con su motivo: no bloquea a los demás orígenes.
  CONFIRMADO EN CÓDIGO (`programador.py` `sincronizar`), CONFIRMADO POR PRUEBA
  (test_programador.py::test_activo_con_frecuencia_no_reconciliable_no_bloquea_a_los_demas).
- nucleo no importa `sqlite3` ni `httpx`: `atlas.config.json` §dependencias_prohibidas y
  `make atlas-check` lo vigilan. CONFIRMADO EN CÓDIGO (imports de `ejecutor.py` y
  `programador.py`).
- Despacho (B23): `Despachador.despachar` recibe solo un `origen_id` (nunca un
  `OrigenRegistro`), para que ninguna capa por encima de `nucleo` —en particular
  `web`— necesite conocer ese tipo de `almacenamiento`. Cada tarea abre su propia
  conexión al plano de control con `repositorio_fabrica()` (sqlite3 exige que cada
  conexión se use desde el hilo que la creó) y su propia `Fuente` con
  `factoria_fuentes(origen, repositorio)`, recibiendo esa misma conexión para que un
  conector que hable con `catalogo` no cruce de hilo. Como máximo una ejecución en
  curso por origen: una segunda petición de despacho mientras la primera sigue viva se
  descarta (`despachar` devuelve `False`), no se encola. `cerrar()` espera a que el
  pool termine lo que tenía en marcha (cierre ordenado). CONFIRMADO EN CÓDIGO
  (`despachador.py`), CONFIRMADO POR PRUEBA (`test_despachador.py`,
  `test_web_origenes.py`).
- Disparo de avisos (B58): la regla es UNA (`disparar_avisos` en `ejecutor.py`) y se
  llama DESPUÉS de que `ejecutar_ingesta` haya fijado y persistido el estado final,
  fuera del camino que decide `ok_*`/`error`: el `Despachador` la invoca en el `else`
  de su red de seguridad y `ejecutar_ingesta_programada` tras cerrar la conexión de la
  ejecución (el puerto abre las suyas). Con `error` registra `fallo` o
  `rotura_estructural` según `categoria_de_fallo(detalle_error)`; con `ok_*` cierra
  una sola vez esas categorías abiertas y, desde B60, también `retraso` (la ejecución
  a tiempo ES la renovación de la cadencia); la APERTURA del `retraso` no está aquí,
  la vigila la salud (`vigilar_retrasos` desde `RepositorioOrigenes.salud()`, B60),
  porque entre ejecuciones no hay resultado que traducir. Después entrega pendientes.
  JAMÁS lanza: un fallo del `PuertoAvisos` —SQLite bloqueada al consultar pendientes o
  registrar el intento incluido— queda en el log sin alterar el resultado cerrado, sin
  segundo cierre y sin escapar como fallo de la ingesta manual o programada. La
  composición inyecta el MISMO `RepositorioAvisos` y el `NotificadorSilencioso` de F02
  (el canal es la entidad persistida que la web local consulta, B61) a ambos disparos.
  CONFIRMADO EN CÓDIGO (`ejecutor.py`, `despachador.py`, `programador.py`,
  `composicion.py`), CONFIRMADO POR PRUEBA (`test_disparo_avisos.py`,
  `test_despachador.py`, `test_programador.py`, `test_composicion.py`).
- Inicio de programación por el puerto (B60): `PuertoTrabajos.inicio_programacion(id)`
  devuelve `start_date - intervalo` del `IntervalTrigger` persistido —fecha consciente;
  `None` si el trabajo no existe o no tiene trigger de intervalo— sin SQL nuevo ni
  migración. A diferencia de `Job.next_run_time`, que APScheduler avanza en cada
  vencimiento aunque no haya ejecución completada, el trigger no cambia al disparar:
  es la evidencia con la que `calcular_salud` (catalogo) mide el retraso, así la
  referencia nunca es anterior al último `programar()`/`reactivar()` efectivos, un
  disparo sin ejecución acaba en `retrasado` y el reinicio la conserva. La composición cablea
  el callable con `id_trabajo` hacia `RepositorioOrigenes.salud()`. CONFIRMADO EN
  CÓDIGO (`trabajos.py`, `composicion.py`, `almacenamiento/puerto_origenes.py`),
  CONFIRMADO POR PRUEBA (`test_programador_persistente.py`, `test_puerto_avisos.py`).

## Limitaciones conocidas

LIMIT-nucleo-avisos-sin-persistir: los avisos de evolución de columnas no se persisten en la
entidad `Ejecucion` (no tiene columna); vuelven en `ResumenIngesta` y B23 decidirá su
presentación (detalle en [LIMITACIONES.md](../LIMITACIONES.md)).
LIMIT-nucleo-una-vez-aproximada: tras una caída del proceso, un vencimiento ya consumido pero
sin ejecutar se pierde y uno ejecutado sin registrar puede repetirse;
`misfire_gracia_segundos` acota la ventana y el reinicio no duplica por sí mismo; la garantía
exactamente-una-vez queda para F03 (detalle en [LIMITACIONES.md](../LIMITACIONES.md)).
LIMIT-nucleo-programador-hilo-unico: cerrada en B36 — el `Programador` usa conexiones
dedicadas por operación/ejecución y la composición abre su conexión del ciclo de vida en el
hilo del lifespan, así la composición completa (con `Programador` real) se prueba bajo
`TestClient` sin `ProgrammingError` (detalle en [LIMITACIONES.md](../LIMITACIONES.md)).
