# Subsistema: almacenamiento

ID: SUB-almacenamiento
RUTA: src/ingesta/almacenamiento/
ESTADO: produccion
RESPONSABILIDAD: plano de control SQLite (WAL) con migraciones versionadas, escritura atómica de datos por origen en destinos `sqlite_interna` y `csv`, job store persistente del scheduler (B22), traslado de configuración entre instalaciones (B15: exportar, previsualizar e importar el bundle por `RepositorioBundle`), desde B25 la persistencia de credenciales de un origen como valor opaco en `origen.credenciales_ref` (cifra antes de escribir vía `config.secretos`) y, desde B54, la persistencia del núcleo de avisos (`RepositorioAvisos`, migración 4: entidad con deduplicación por transición y entrega reintentable)
DEPENDE-DE: DEP-sqlite (stdlib `sqlite3`), stdlib `csv`/`json`, DEP-apscheduler (job store), catalogo (implementa `PuertoRutasExtraccion`, `PuertoOrigenes`, `PuertoEjecuciones`, `PuertoCarpetas` y `PuertoBundle` sobre el plano de control)
USADO-POR: nucleo (su ejecutor ejecuta ingestas vía `publicar_version`/`Repositorio`; el programador B22 consulta el catálogo y su composición monta el job store), `ingesta.composicion` (raíz de composición de B23: monta `RepositorioOrigenes`, `RepositorioEjecuciones` y `RepositorioCarpetas` y los inyecta en `web` a través de los puertos; `web` en sí nunca importa este subsistema)
PROBADO-POR: tests/integracion/test_repositorio.py, tests/integracion/test_transaccion.py (P07), tests/integracion/test_destinos.py (P13 atómica), tests/integracion/test_historial_rutas.py (B30), tests/integracion/test_puerto_ejecuciones.py (B24), tests/integracion/test_puerto_carpetas.py (B16), tests/integracion/test_programador_persistente.py (job store, B22; sonda de cierre, B36), tests/integracion/test_composicion.py (B36), tests/integracion/test_seguridad.py (credenciales y P08, B25), tests/unit/test_fachada_repositorio.py (API de la fachada), tests/integracion/test_web.py (B23, `RepositorioOrigenes`), tests/integracion/test_web_carpetas.py (B16, `RepositorioCarpetas`), tests/integracion/test_bundle.py (B15, `RepositorioBundle`), tests/integracion/test_puerto_avisos.py (B54, `RepositorioAvisos`), tests/e2e/test_historial.py (B24, P10), tests/e2e/test_carpetas.py (B16)
DOCS: definicion-tecnica.md §Modelo de datos, ADR-0003, ADR-0005, D3, D4, D7, D11, NFR4, NFR6, estudio-changedetection.md §5-6 (D2)
RIESGO: alto
VERIFICADO: 2026-10-26

## Objetivo y límites

Dos planos con frontera clara (ADR-0005):

- **Plano de control** (solo la SQLite interna): catálogo (Origen, Carpeta, Campo, Destino),
  Ejecucion, VersionDatos, EstadoFila y Configuracion. El `EstadoFila` solo se confirma si el
  destino confirmó.
- **Plano de datos** (interfaz `Destino`): filas vigentes de cada origen, historial si la política
  es `historico`, y exportación CSV de lo vigente.

**No hace:** detección de cambios ni conteos de filas nuevas/cambiadas/eliminadas (los calcula
el ejecutor de `nucleo` contra el `EstadoFila`); conexiones
externas `bd_externa` (B27, F03); HTTP (fuentes); ni exponer SQL fuera del subsistema (`nucleo` no
toca SQL: `make atlas-check` lo vigila).

## Ficheros por papel

Detalle completo: `awk -F '\t' '$2=="almacenamiento"' docs/atlas/generado/ARCHIVOS.tsv`

| Papel | Ficheros |
|---|---|
| Fachada (`__all__`) | `__init__.py` |
| Fachada del plano de control | `repositorio.py` (clase `Repositorio`: núcleo, ejecuciones y configuración) |
| Catálogo del plano de control (privado) | `_catalogo.py` (altas y consultas de destinos, orígenes y campos; programación de orígenes `origenes`/`cambiar_programacion` de B22; alta y cambio de `ruta_extraccion` con su evento, e historial) |
| Carpetas del plano de control (privado, B16) | `_carpetas.py` (mixin `MixinCarpetas`: `crear_carpeta`, `carpeta`, `carpetas`) |
| Versiones y estado de filas (privado) | `_versiones.py` (alta, consulta y compensación de `VersionDatos`/`EstadoFila`) |
| Job store del scheduler (B22) | `trabajos.py` (`AlmacenTrabajosSQLite`: trabajos persistidos de APScheduler en la tabla `job_programado`) |
| Puerto de alta/listado de orígenes (B23) | `puerto_origenes.py` (`RepositorioOrigenes`: implementa `catalogo.PuertoOrigenes` sobre `Repositorio`; desde B53, también `salud()`, que desde B60 recibe el inicio de programación por el callable del `PuertoTrabajos` y dispara la vigilancia de retrasos) |
| Puerto de consulta de ejecuciones (B24) | `puerto_ejecuciones.py` (`RepositorioEjecuciones`: implementa `catalogo.PuertoEjecuciones` sobre `Repositorio`) |
| Puerto de carpetas (B16) | `puerto_carpetas.py` (`RepositorioCarpetas`: implementa `catalogo.PuertoCarpetas` sobre `Repositorio`) |
| Puerto del bundle (B15) | `puerto_bundle.py` (`RepositorioBundle`: implementa `catalogo.PuertoBundle`) + `_bundle_plan.py` (privado: el plan de importación que comparten la vista previa y la importación) |
| Puerto del núcleo de avisos (B54) | `puerto_avisos.py` (`RepositorioAvisos`: implementa `catalogo.PuertoAvisos` sobre la migración 4) |
| Publicación y destinos | `publicar.py` (publicación atómica + retención), `destino_sqlite.py`, `destino_csv.py` |
| Interfaces | `destino.py` (`Destino`, `EscrituraDestino`, `VersionAEscribir`) |
| Tipos / modelos | `modelos.py` (registros de entidades y `FilaDatos`) |
| Infraestructura | `migraciones.py` (esquema versionado; migración 3 crea `job_programado`), `identificadores.py` (normalización SQL) |

`Repositorio` es la fachada pública: `_catalogo.py`, `_carpetas.py` y `_versiones.py` son
mixins privados de esa misma clase (comparten su conexión y su `transaccion()`); no se
importan fuera del subsistema.

## Interfaces que expone

| ID | Nombre | Ficha |
|---|---|---|
| API-almacenamiento-repositorio | `Repositorio` (plano de control) | [INTERFACES.md](../INTERFACES.md) |
| API-almacenamiento-publicar-version | `publicar_version` | [INTERFACES.md](../INTERFACES.md) |
| INTF-almacenamiento-destino | `Destino` / `EscrituraDestino` | [INTERFACES.md](../INTERFACES.md) |

## CHANGE-MAP

| Tipo de cambio | Ficheros a inspeccionar | Pruebas mínimas | Contratos / flujos afectados | Riesgos |
|---|---|---|---|---|
| Nueva migración de esquema | `migraciones.py` (añadir a `MIGRACIONES`, nunca editar una aplicada) | `make test` + abrir BD vieja y nueva | CONTRACT-esquema-versionado | pérdida de datos al reabrir; idempotencia |
| Nueva columna de entidad | `migraciones.py` + `modelos.py` + `_catalogo.py` o `_versiones.py` (según la entidad) | test_repositorio | CONTRACT-esquema-versionado | desalineo registro↔columna |
| Historial de rutas de extracción (B30) | `migraciones.py` (migración 2: tabla, secuencia y triggers UPDATE/DELETE/REPLACE) + `_catalogo.py` (`cambiar_ruta_extraccion`, `historial_rutas_extraccion`) + puerto en `catalogo` | test_historial_rutas + test_repositorio | CONTRACT-historial-rutas-atomico, CONTRACT-esquema-versionado | actualizar la ruta sin evento, aceptar un evento incompleto o reescribir uno por REPLACE |
| Job store del scheduler (B22) | `trabajos.py` + migración 3 (`job_programado`) | test_programador_persistente | CONTRACT-programacion-persistente, CONTRACT-esquema-versionado | trabajo irrecuperable que bloquee el scheduler; conexiones serializadas en el estado |
| Cambio en la escritura de datos | `destino_sqlite.py`, `destino_csv.py` | test_transaccion (P07) + test_destinos | CONTRACT-publicacion-atomica, P13 | romper atomicidad o paridad entre destinos |
| Cambio de retención | `publicar.py` (`_retener`) | test_destinos::versiones_max | NFR6 | borrar lo vigente |
| Nuevos límites/umbrales | `repositorio.py` (Configuracion) + `config` (SUB-config) | test_repositorio::versiones_max, test_configuracion (P09) | NFR6 | nada en duro |
| Alta/listado de orígenes (B23) | `puerto_origenes.py` + `_catalogo.py` (`destinos`) + `repositorio.py` (`ultima_ejecucion_completada`) + puerto en `catalogo/origenes.py` | test_web (integración) + test_web_origenes (e2e) | FLOW-web-alta-origen | exponer `almacenamiento` a `web`, registro parcial de origen, destino csv duplicado |
| Consulta del historial de ejecuciones (B24) | `puerto_ejecuciones.py` + `repositorio.py` (`ejecuciones_de`) + puerto en `catalogo/ejecuciones.py` | test_puerto_ejecuciones + test_web + test_historial (e2e, P10) | — (sin contrato nuevo: solo lectura) | filtro que se convierta en SQL libre, revelar ejecuciones de otro origen, recalcular o inventar datos de una ejecución |
| Organización en carpetas (B16) | `puerto_carpetas.py` + `_carpetas.py` (`carpetas`, `crear_carpeta`) + puerto en `catalogo/carpetas.py` | test_puerto_carpetas + test_web_carpetas + test_carpetas (e2e) | CONTRACT-carpetas-eliminacion-conserva | eliminar orígenes al borrar una carpeta, colisión o ciclo que deje cambios parciales, orden de árbol no determinista |
| Exportación/importación del bundle (B15) | `puerto_bundle.py` + `_bundle_plan.py` + puerto en `catalogo/bundle.py` | test_bundle + test_catalogo_bundle + test_fachada_repositorio | CONTRACT-bundle-traslado-configuracion, CONTRACT-historial-rutas-atomico | credenciales o datos operativos en el bundle, importación parcial ante fallo, evento de ruta sin contexto de importación, remapeo que pierda el árbol o el destino |
| Gestión de credenciales de un origen (B25) | `repositorio.py` (`guardar_credenciales`, `leer_credenciales`) + `config/secretos.py` (cifrado) + `composicion.py` (`clave_cifrados`) | test_seguridad (P08) + test_bundle (regresión con credenciales) + test_fachada_repositorio | CONTRACT-credenciales-locales, CONTRACT-sin-texto-claro-ni-telemetria, CONTRACT-bundle-traslado-configuracion | texto claro o clave en la base, en un mensaje, en un log o en el bundle; escribir sin cifrar; origen inexistente con error revelador; clave por defecto |
| Núcleo persistente de avisos (B54) | `puerto_avisos.py` + `migraciones.py` (migración 4: tabla `aviso`) + puerto en `catalogo/avisos.py` | test_puerto_avisos + test_catalogo_avisos | CONTRACT-esquema-versionado, CONTRACT-error-estructura | dos abiertos de la misma pareja, detalle sin sanear persistido, cierre reescrito o entrega perdida |

## Reglas locales

- `normalizar_identificador` es la **única** vía para formar identificadores SQL desde texto libre
  (tablas `datos_<origen>`, columnas de la fuente, nombres de fichero de versión). Siempre entrecomillar
  en DDL. CONFIRMADO EN CÓDIGO (`identificadores.py:9`, `destino.py` `Destino.columnas_de`),
  CONFIRMADO POR PRUEBA (`test_repositorio.py::test_nombre_de_origen_hostil_no_inyecta_sql`).
- El destino `sqlite_interna` comparte la conexión del `Repositorio`: sus escrituras solo confirman
  dentro de `repositorio.transaccion()`. CONFIRMADO EN CÓDIGO (`publicar.py:27-39`).
- Retiro de filas por `_version` (un `DELETE ... WHERE _version <> ?`) y `EstadoFila` por borrado total
  + lote: nunca un parámetro SQL por clave. CONFIRMADO POR PRUEBA
  (`test_destinos.py::test_el_retiro_masivo_supera_el_limite_de_variables_de_sqlite`, 40 000 filas).
- `versiones_max`: override por origen o global en Configuracion; si no hay ninguno, `ValueError` (NFR6:
  nada en duro). CONFIRMADO EN CÓDIGO (`repositorio.py` `versiones_max_de`).
- El id de versión lo aporta quien orquesta y es único en todo el plano de control: es el mismo en
  `version_datos.id`, `_version` de las filas, `estado_fila.version_id` y el fichero `versiones/<id>.csv`.
  CONFIRMADO EN CÓDIGO (`_versiones.py` `registrar_version`).
- Ubicaciones derivadas del **nombre** del origen normalizado (`datos_worldbank`,
  `<carpeta>/worldbank/vigente.csv`): renombrar un origen cambiaría su ubicación física. No hay API de
  renombrado; si B23 la añade, debe migrar la ubicación. DECLARADO EN DOCUMENTACIÓN (esta ficha).
- El sufijo `__historico` está **reservado**: `crear_origen` rechaza un nombre cuya forma normalizada
  es la de otro origen o la de otro más ese sufijo, en cualquier orden de creación (si no, la tabla
  de datos de uno sería la histórica del otro). La reserva vale sea cual sea la política o el destino.
  CONFIRMADO EN CÓDIGO (`_catalogo.py` `crear_origen`, `identificadores.py` `SUFIJO_HISTORICO`),
  CONFIRMADO POR PRUEBA (`test_repositorio.py::test_rechaza_origen_que_ocuparia_la_historica_de_otro_publicado`).
- El historial de rutas es **append-only e inmutable también en el plano de control**: la
  migración 2 crea `campo_ruta_evento` con triggers que abortan cualquier `UPDATE` o
  `DELETE` y un trigger `BEFORE INSERT` que rechaza un `id` ya existente o una colisión
  de `UNIQUE (campo_id, secuencia)`: así un `INSERT OR REPLACE`/`REPLACE` no puede
  reescribir un evento (sin él, SQLite resuelve el REPLACE borrando la fila y los
  triggers de DELETE no llegan a dispararse con `recursive_triggers` off).
  `crear_campo`/`cambiar_ruta_extraccion` confirman ruta e evento en la misma
  `transaccion()` (validación previa, nada a medias ante fallo inyectado o CHECK real).
  CONFIRMADO EN CÓDIGO (`migraciones.py:101`, `_catalogo.py:218`), CONFIRMADO POR PRUEBA
  (test_historial_rutas.py::test_los_eventos_rechazan_update_y_delete_en_el_plano,
  ::test_insert_or_replace_no_reescribe_un_evento_existente,
  ::test_un_fallo_entre_actualizar_el_campo_y_anexar_el_evento_hace_rollback,
  ::test_un_check_real_de_la_base_hace_rollback).
- La consulta del historial ordena por `fecha, secuencia`: la fecha se persiste
  normalizada a UTC (un reloj con cualquier huso da el mismo orden cronológico) y el
  desempate es la `secuencia`, un consecutivo explícito del campo calculado dentro del
  `BEGIN IMMEDIATE`, no el `rowid` (que SQLite no promete conservar en VACUUM en tablas
  sin clave entera). Devuelve registros inmutables de `catalogo`, nunca filas SQL.
  CONFIRMADO EN CÓDIGO (`_catalogo.py:256`, `_catalogo.py:276`, `_catalogo.py:329`),
  CONFIRMADO POR PRUEBA
  (test_historial_rutas.py::test_un_reloj_con_huso_distinto_de_utc_se_normaliza_y_se_ordenan_bien,
  ::test_el_desempate_a_igual_fecha_es_estable_por_insercion,
  ::test_la_secuencia_es_un_consecutivo_explicito_del_campo).
- `cambiar_ruta_extraccion` lee la ruta vigente **dentro** del `BEGIN IMMEDIATE`
  (otro proceso no puede colar un cambio entre la lectura y la escritura: la cadena del
  historial no se encadena contra una ruta obsoleta) y, si la ruta nueva es idéntica a
  la vigente, es un **no-op**: devuelve el campo sin anexar evento. CONFIRMADO EN CÓDIGO
  (`_catalogo.py:218`), CONFIRMADO POR PRUEBA
  (test_historial_rutas.py::test_cambiar_a_la_misma_ruta_es_un_no_op_sin_evento).
- El job store (`trabajos.py`) guarda cada trabajo de APScheduler en `job_programado`
  (migración 3): id, próxima ejecución como marca temporal UTC y el estado serializado
  del Job; al restaurar, un trabajo irrecuperable se registra y se elimina en vez de
  bloquear el scheduler para siempre. Abre **conexión propia** (`check_same_thread=False`
  + cerrojo) porque el bucle del scheduler corre en su hilo: no comparte la conexión del
  `Repositorio`, conviven en WAL sobre el mismo fichero. Ciclo de vida (B36): `shutdown()`
  —que llama el propio APScheduler al apagar, ANTES de unir su hilo— no cierra la
  conexión (el hilo hace todavía una última pasada que la consultaría: la carrera
  heredada de B22); la cierra `close()` (idempotente, bajo cerrojo) cuando el propietario
  sabe que el bucle ya no puede consultar. CONFIRMADO EN CÓDIGO (`trabajos.py`),
  CONFIRMADO POR PRUEBA
  (test_programador_persistente.py::test_persistencia_unicidad_y_proxima_conservada_tras_reabrir
  y la sonda determinista de cierre,
  ::test_el_cierre_espera_al_scheduler_y_no_consulta_el_store_tras_cerrarlo).
- `cambiar_programacion` solo persiste lo que el programador ya validó: la forma canónica
  de la frecuencia (texto decimal en segundos) se produce en `config`/`nucleo`, no aquí.
  CONFIRMADO EN CÓDIGO (`_catalogo.py` `cambiar_programacion`).
- `RepositorioOrigenes` (B23) abre una **conexión nueva por llamada** (`repositorio_fabrica()`
  inyectada), nunca una compartida: sqlite3 exige que cada conexión se use desde el hilo
  que la creó, y el hilo que atiende una petición ASGI (uvicorn o `TestClient`) no tiene
  por qué ser el que montó la composición — mismo patrón que ya usa
  `nucleo.Despachador`. `dar_de_alta` resuelve el destino (reutiliza un `csv` existente
  por carpeta, o usa el `sqlite_interna` por defecto) y crea el origen dentro de la misma
  conexión abierta para esa llamada. CONFIRMADO EN CÓDIGO (`puerto_origenes.py`),
  CONFIRMADO POR PRUEBA (`test_web.py`, `test_web_origenes.py`).
- `ultima_ejecucion_completada` (B23) ignora una ejecución con `resultado` aún nulo (en
  curso): el estado que ve `web` no se rompe mientras el despachador tiene una ejecución
  a medias. CONFIRMADO EN CÓDIGO (`repositorio.py`), CONFIRMADO POR PRUEBA
  (`test_web_origenes.py`).
- `RepositorioOrigenes.salud()` (B53) deriva la salud de TODOS los orígenes en una
  conexión propia por llamada, SIN migración y sin escribir: solo evidencia existente —
  `origen` (`creado_en`, `programacion_activa`, `frecuencia`), la última ejecución
  completada de cada uno (mismo ignorar-abiertas que `listar`) y
  `umbral_retraso_segundos`, leída de `Configuracion` con `config.leer_umbral_retraso`
  (sin la clave, `ErrorConfiguracion` que la nombra; NFR6: nada en duro). El reloj es
  el del `Repositorio` de la llamada (`repo.ahora()`, inyectable en pruebas): el
  `SaludOrigen` se reproduce tras cerrar y reabrir la aplicación. Desde B60 (criterios
  3-4): el inicio de programación llega SOLO por el callable inyectado del `PuertoTrabajos`
  (la composición lo cablea con `id_trabajo`; aquí no hay SQL nuevo ni el prefijo del
  trabajo duplicado) y, cerrada la conexión del cálculo, `vigilar_retrasos` traduce la
  salud a transiciones de `retraso` con los mismos `PuertoAvisos`/`Notificador` de
  B58 — por contrato jamás lanza, así el fallo del puerto no impide devolver la salud.
  CONFIRMADO EN CÓDIGO (`puerto_origenes.py` `salud`), CONFIRMADO POR PRUEBA
  (`test_web.py`, sección B53; `test_puerto_avisos.py`, sección B60).
- `RepositorioEjecuciones` + `ejecuciones_de` (B24) son **solo lectura** y devuelven los
  DTO congelados de `catalogo.ejecuciones`, nunca `EjecucionRegistro`: `web` consulta el
  historial sin importar este subsistema. La consulta ordena `iniciada DESC, rowid DESC`
  (más reciente primero; a igual `iniciada`, el orden de inserción — mismo desempate
  estable que `ultima_ejecucion_completada`), incluye las ejecuciones abiertas y traduce
  el filtro cerrado (`FILTROS_EJECUCION`, re-validado aquí aunque `catalogo` ya lo haga)
  a una condición **parametrizada**, nunca a SQL libre. Origen inexistente, ejecución
  inexistente o de otro origen salen como el mismo `KeyError`, así nada delata
  ejecuciones ajenas. `RepositorioEjecuciones` abre una conexión nueva por llamada
  (`repositorio_fabrica`), igual que `RepositorioOrigenes`. CONFIRMADO EN CÓDIGO
  (`repositorio.py` `ejecuciones_de`, `puerto_ejecuciones.py`), CONFIRMADO POR PRUEBA
  (`test_puerto_ejecuciones.py`, `test_web.py`, `tests/e2e/test_historial.py` P10).
- `RepositorioCarpetas` (B16) implementa `PuertoCarpetas` con la misma conexión nueva
  por llamada (`repositorio_fabrica`) que los puertos de B23/B24. Las validaciones
  (nombre, colisión normalizada entre hermanas vía `carpeta_padre_id IS ?`, ciclo
  cargando el mapa de padres) se ejecutan DENTRO del `BEGIN IMMEDIATE` y antes de la
  escritura: ningún rechazo deja cambios parciales y dos escrituras concurrentes no se
  cuelan entre la comprobación y el alta. `eliminar` reubica PRIMERO (hijas directas y
  orígenes directos al padre, o a la raíz; las claves ajenas inmediatas de `carpeta`
  rechazarían borrar con hijos) y borra DESPUÉS, todo en la misma transacción:
  conservar identificadores y subárbol es estructural (solo se re-apadrinan hijos
  directos). NUNCA ejecuta `DELETE FROM origen`. CONFIRMADO EN CÓDIGO
  (`puerto_carpetas.py`), CONFIRMADO POR PRUEBA (test_puerto_carpetas.py, incluida la
  inyección de fallo antes del DELETE que comprueba el rollback).
- `guardar_credenciales`/`leer_credenciales` (B25, CONTRACT-credenciales-locales): el
  cifrado ocurre ANTES de abrir la transacción (una clave inválida o un valor de tipo
  no admitido no escriben nada); en `origen.credenciales_ref` solo entra el valor opaco
  de `config.secretos` (`credencial.v1:<base64url>`, nunca texto claro) y eliminar SOLO
  ocurre guardando `None` o un mapeo sin entradas — cualquier otro tipo, también los
  falsy como `[]`, `""` o `0`, se rechaza con `ErrorCredencial` sin alterar lo guardado
  —, con la clave exigida y validada en todas las operaciones: también al eliminar y
  al leer un origen sin credenciales (con `credenciales_ref` NULL, una clave válida
  sigue devolviendo `None`). El
  `repr`/`str` de `OrigenRegistro` y `DestinoRegistro` ocultan el opaco
  (`field(repr=False)`). La lectura SOLO ocurre en `leer_credenciales` con la clave
  explícita: ni `origen()` ni `origenes()` ni el bundle descifran nunca. Origen
  inexistente es el `KeyError` estable de siempre. No hay migración nueva: la columna
  ya existía en la migración 1. CONFIRMADO EN CÓDIGO (`repositorio.py`, `modelos.py`),
  CONFIRMADO POR PRUEBA (test_seguridad.py: opaco único en base y volcado, lectura solo
  con clave, leer sin credenciales también valida la clave, actualización que
  inaccesibiliza el valor anterior, falsy de otro tipo
  rechazados, eliminar exige clave válida, repr sin opaco, KeyError sin secretos;
  test_bundle.py: el origen con credenciales se exporta e importa sin ningún secreto).
- `RepositorioBundle` (B15) implementa `PuertoBundle` con la misma conexión nueva por
  llamada. `exportar` copia lo exportable (nunca `credenciales_ref`, `ultimo_error`,
  fechas ni el destino interno como algo más que su tipo lógico) y AUTOVALIDA la salida
  contra el mismo esquema 1 del importador: un bundle no importable no se produce. La
  vista previa y la importación comparten `_bundle_plan.planificar` (las mismas reglas
  canónicas: reutiliza el destino interno local y todo csv con la misma carpeta como el
  alta de B23, reutiliza carpetas por forma canónica entre hermanas como B16, y
  conflicta orígenes por `normalizar_identificador` con la reserva `__historico` de
  `crear_origen`, también entre orígenes del propio bundle, y destinos cuyo nombre ya
  exista con otra configuración —el UNIQUE de destino.nombre; sin renombrar—; un hijo
  de una carpeta que sea alta es siempre alta bajo ese padre lógico: jamás se
  reutiliza contra una carpeta raíz local homónima). La importación exige la
  decisión `DECISION_SIN_CONFLICTOS`, rehace el plan DENTRO del `BEGIN IMMEDIATE` y
  escribe TODO el lote con SQL directo en UNA transacción — NO llama a
  `crear_campo`/`crear_origen` (abren transacción propia y no anida): replica sus
  INSERTs y anexa a mano el evento inicial de cada campo con
  `origen_cambio="importacion"`, actor y motivación validados antes de escribir. Un
  fallo en cualquier punto (p. ej. un campo profundo inyectado) revierte carpetas,
  destinos, orígenes, campos y eventos por completo. CONFIRMADO EN CÓDIGO
  (`puerto_bundle.py`, `_bundle_plan.py`), CONFIRMADO POR PRUEBA (test_bundle.py:
  secretos señuelo ausentes, vista previa sin escrituras, JSON/versión/referencias
  inválidas sin tocar la instalación, colisiones y decisión explícita, remapeo y
  reutilización, rollback con fallo inyectado, auditoría de rutas, round-trip entre
  dos SQLite temporales sin red).

- `RepositorioAvisos` (B54) persiste el aviso en la migración 4 con conexión nueva por
  llamada (como los puertos de B23/B24/B16). La deduplicación por transición es
  estructural: el índice único parcial `(origen_id, categoria) WHERE cerrado_en IS NULL`
  impide dos abiertos de la misma pareja, y `registrar_fallo` busca el abierto DENTRO
  del `BEGIN IMMEDIATE` antes de insertar/absorber (la absorción actualiza última
  ocurrencia, contador y evidencia reciente; SIN reaviso, no toca el estado de entrega).
  `registrar_recuperacion` cierra una sola vez (`cerrado_en`) y sin aviso abierto
  devuelve `None` (sin recuperaciones fantasma). El detalle se sanea con
  `catalogo.detalle_error_seguro` ANTES de escribir y la entrega (`pendiente` /
  `entregado` / `fallida`, con intentos y último intento) vive en la MISMA fila y
  transacción: sin cola ni migración separadas. CONFIRMADO EN CÓDIGO
  (`puerto_avisos.py`, `migraciones.py`), CONFIRMADO POR PRUEBA (test_puerto_avisos.py:
  absorción, cierre único, historial, saneado en la fila cruda, reintento, índice del
  esquema, migración sobre BD existente y persistencia tras reabrir).

## Limitaciones conocidas

LIMIT-almacenamiento-bd-externa: `bd_externa` no implementado; `abrir_destino` y `publicar_version`
lanzan NotImplementedError (F03, B27).
LIMIT-almacenamiento-csv-un-escritor: el destino CSV asume un único proceso escribiendo (edición
personal, monousuario); no hay bloqueo entre procesos.
LIMIT-almacenamiento-ventana-csv-plano: un corte del proceso entre el COMMIT del plano y el
renombrado del CSV deja plano v2 con `vigente.csv` v1 hasta la siguiente publicación; el renombrado
fallido sí se compensa, el corte no puede. Salida prevista: reconciliar al arrancar o al volver a
publicar (detalle en [LIMITACIONES.md](../LIMITACIONES.md)).
