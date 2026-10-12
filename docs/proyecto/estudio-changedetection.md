# Estudio B14 — changedetection.io ante el monitor de salud y los avisos locales de F02

> **Fecha:** 2026-10-03 (revisada 2026-10-11, ronda 2) · **Estado:** propuesto (pendiente de decisión del PO) · **Ámbito:** tarjeta B14, insumo para B53/B54
> Hechos de changedetection.io contrastados con fuentes primarias (recuadro «Fuentes primarias»). Lo propio de este proyecto se marca como tal y es hipótesis o recomendación, nunca función existente.

## 1. Qué hace changedetection.io (hechos contrastados)

changedetection.io es un **monitor de cambios de contenido por página**: un *watch* (una URL)
se revisa periódicamente, el contenido se reduce a texto (o a lo que devuelvan selectores
CSS/XPath/JSONPath/jq) y se compara con el texto del snapshot anterior; si el *checksum* del
contenido coincide con el previo se salta la comparación (`previous_md5` /
`checksumFromPreviousCheckWasTheSame`), y si no, el cambio se describe con un diff de texto por
palabra, línea o carácter. Es detección binaria «cambió / no cambió» sobre la página completa:
no conoce filas, claves ni bases de datos.

- **Historial:** cada watch guarda un índice `history.txt` con líneas `timestamp,fichero`; cada
  revisión con contenido nuevo añade un snapshot fechado (`.txt`/`.html`), con recorte por
  longitud máxima (`history_trim`). El historial se consulta por UI, API REST (OpenAPI) y RSS.
- **Salud:** no existe un concepto de salud o uptime. Lo más cercano son evidencias sueltas del
  último ciclo: `last_error` (texto o `False`), `last-error.txt` y captura de error en disco,
  `check_count`, `fetch_time`, cabecera `remote_server_reply`, `page_title`.
- **Fallos y recuperación:** un fallo de fetch (HTTP ≠ 200 u otra excepción) marca `last_error`
  y corta el ciclo; no hay reintento en el worker ni contador de fallos HTTP consecutivos. La
  recuperación es pasiva: `last_error = False` más limpieza de los artefactos de error
  (`cleanup_error_artifacts`); **no se envía ninguna notificación de recuperación**.
- **Notificaciones:** vía Apprise (email, Discord, Telegram, HTTP POST/JSON, syslog…), con URLs
  resueltas por niveles watch → tag → global, plantillas Jinja2 con variables como `{diff}`,
  `{diff_full}`, `{current_snapshot}`, `{base_url}`, y silenciado por watch
  (`notification_muted`). El aviso por cambio se envía solo cuando el historial ya tiene dos
  snapshots (`history_n >= 2`): la «segunda revisión» es en rigor el segundo snapshot, es decir,
  el primer cambio respecto de la línea base; nunca en la primera toma. Fallos de filtro tienen
  aviso con umbral solo si el watch tiene `filter_failure_notification_send` activo (por defecto
  no): cuando `consecutive_filter_failures` alcanza
  `filter_failure_notification_threshold_attempts` envía un aviso y **resetea el contador a 0**
  (un fallo persistente vuelve a avisar cada N ciclos; con umbral 0 avisa en cada fallo).
- **Deduplicación:** inherente al modelo: el watch solo guarda snapshot si el contenido cambió o
  es la primera toma (`worker.py`), con timestamp único; no deduplica filas ni valores: no sabe
  qué es una fila.

## 2. Hash por página frente a hash por fila

| Aspecto | changedetection.io (hash/checksum por página) | Este proyecto (hash por fila) |
|---|---|---|
| Unidad comparada | Texto de la página completa (tras selectores) | Cada fila, con SHA-256 sobre JSON canónico (`cambios.py`) |
| Identidad de lo comparado | Ninguna: solo «el contenido cambió» | Clave canónica de `Origen.clave` (o el propio hash de fila) |
| Resultado | Binario: hay diff de texto o no lo hay | Conteos estructurados de nuevas / cambiadas / eliminadas |
| Reordenación de filas | **Hipótesis propia:** puede producir un diff espurio según el texto resultante (inferencia de este estudio, no contrastada en las fuentes) | No genera versión: `hash_archivo` ordena los hashes de fila (CONTRACT-cambios-por-hash) |
| Qué persiste | Snapshots de texto completos, fechados | `EstadoFila` (clave + hash) y `VersionDatos` publicadas con conteos |
| Aviso asociado | Uno por cambio de página, con el diff incrustado | Los avisos se derivarían de ejecuciones y estados, no del hash directamente |

El `hash_archivo` de este proyecto es el análogo funcional del checksum por página de
changedetection.io: ambos responden «¿cambió el conjunto?»; lo que changedetection.io **no**
tiene es la granularidad por fila con clave, que ya existe aquí y es la base de las versiones y
los conteos que verá la web (API-nucleo-ejecutar-ingesta, CONTRACT-cambios-por-hash).

## 3. Ideas reutilizables para B53/B54

1. **Umbral antes de avisar de fallos repetidos.** El patrón `consecutive_filter_failures` +
   umbral + aviso evita ruido ante un fallo persistente de extracción. Análogo directo para el
   retraso de cadencia de B53: umbral en `Configuracion` (NFR6) y reloj inyectable.
2. **Segundo snapshot como condición de aviso.** `history_n >= 2` impide avisar en la primera
   toma. Aquí: `nunca_ejecutado` no es un fallo y no genera aviso; el primer éxito tampoco.
3. **Evidencia persistida, no logs.** changedetection.io guarda `last-error.txt` y captura de
   error consultables por UI/API. Aquí ya existe el historial de ejecuciones
   (INTF-catalogo-ejecuciones, P10) y NFR7 exige consulta sin logs crudos: el aviso de B54 debe
   enlazar a esa evidencia, no reproducirla.
4. **Restauración explícita del estado.** `last_error = False` + limpieza de artefactos es la
   mitad buena de su recuperación; le falta avisar. B54: cerrar el aviso abierto una sola vez y
   dejar que `calcular_estado_origen` derive el estado resultante.
5. **Resolución por niveles y silenciado.** Watch → tag → global y `notification_muted` son un
   modelo cómodo. Análogo aquí sería carpeta/origen → global; hoy solo hay configuración global
   (pregunta 3 abajo).
6. **Límites de longitud por canal.** Su wiki advierte que exceder el límite del canal (p. ej.
   2000 caracteres de Discord) **falla en silencio**. Para cualquier canal opt-in de B54:
   plantilla con variables estructuradas (NFR2, catálogos i18n) y truncado explícito, nunca
   silencioso.

> La deduplicación por transición que proponen §5 y D2 (un aviso abierto por (origen, categoría)
> absorbe repeticiones) **no** es una idea reutilizable de changedetection.io: el producto no
> tiene noción de aviso abierto ni de transición. Es propuesta propia de este proyecto para B54.

## 4. Qué no aplica (y por qué)

- **No cubre R8 ni el criterio 2 de B53.** changedetection.io no detecta ciclos omitidos ni
  retrasos: solo se entera cuando la próxima revisión sí ocurre. R8 (anfitrión dormido, P11 con
  21 de 72 intervalos) exige lo contrario: comparar la última ejecución persistida contra la
  cadencia esperada con reloj inyectable, visible tras reiniciar. No hay nada que copiar aquí.
- **No hay aviso de recuperación ni de errores HTTP consecutivos.** La recuperación es silenciosa
  y el único umbral es el de fallos de filtro. B54 exige aviso de recuperación una sola vez y no
  avalancha en repetición: hay que construirlo, no es estándar del producto estudiado.
- **No hay estado de salud derivado ni consultable.** Sus evidencias viven colgadas del watch en
  su disco, no como entidad con puerto. Aquí `estado_salud` y `ultimo_error` están en el modelo
  (`definicion-tecnica.md` §Modelo de datos) y `calcular_estado_origen` es función pura sobre
  primitivos: el monitor debe alimentarse del plano de control, no de artefactos de disco.
- **Su detección textual no sirve para ingesta por fila.** Los selectores y filtros
  JSONPath/jq deciden *si* cambió; no extraen filas consolidadas ni detectan cambios
  estructurales de tabla (materia de B52). Comparar snapshots de texto no sustituye
  `detectar_cambios`.
- **Apprise como dependencia contradice NFR5 si se toma por defecto.** Apprise da cientos de
  canales pero casi todos salen por red; un canal por defecto debe ser local y verificable
  (recomendación en §5). CONTRACT-sin-texto-claro-ni-telemetria ya veta SDK de telemetría.
- **Su modo de fallo silencioso no es imitable.** Notificaciones que fallan sin rastro violarían
  NFR7; el fallo de entrega debe registrarse y reintentarse sin afectar al resultado de la
  ingesta (criterio 3 de B54).

## 5. Recomendación de canal local de avisos (para el brief de B54)

**Canal primario (por defecto, sin red):** el aviso como **entidad persistida en el plano de
control** —nuevo puerto en `catalogo` o `nucleo`, implementado en `almacenamiento` con migración
propia— más una **sección de avisos en la web** (pendientes e historial). Cumple CE2 («alerta si
falla»), NFR5 (cero salida de red) y NFR7 (consultable sin logs), sobrevive a reinicios y no
añade dependencias.

**Canal secundario opt-in (opcional, desactivado por defecto):** una notificación local del
sistema de escritorio (p. ej. `notify-send`/D-Bus en Linux u `osascript` en macOS) o un webhook
apuntado a `localhost`, activado solo con configuración y consentimiento explícitos (NFR5),
mediante una interfaz propia de notificador (estilo Apprise pero mínima, con un solo canal
configurado), nunca con Apprise como dependencia por defecto. El email u otros servicios remotos
quedan fuera por defecto.

**Consecuencia contractual de los canales opt-in (NFR5, P08):** hoy
CONTRACT-sin-texto-claro-ni-telemetria veta todo cliente HTTP fuera de SUB-fuentes, y el cerco
de red de P08 (`tests/integracion/test_seguridad.py`) hace fallar y registra cualquier conexión
saliente no simulada, incluida una a `localhost`. Por tanto el webhook de arriba **exigiría
cambiar ese contrato (y probablemente un ADR)**, además de abrir un hueco explícito en el
cerco; la notificación de escritorio no toca el contrato, pero añade una dependencia o invoca
un binario del sistema, así que **exigiría revisar el inventario de DEPENDENCIAS.md**. Ninguno
de los dos es gratis: forman parte de lo que el PO decide al aprobar D3.

**Comportamiento requerido (independiente del canal):**

- **Al reiniciar:** los avisos pendientes e historial viven en el plano de control, así que
  sobreviven al reinicio; ninguna ejecución abierta se cierra inventada (coherencia con
  PuertoEjecuciones: `resultado` nulo ⇒ resto nulo).
- **Fallo repetido:** deduplicación por transición — un aviso abierto por (origen, categoría)
  absorbe las repeticiones (se actualiza su última ocurrencia y un contador); el umbral de
  reaviso, si el PO quiere uno, va en `Configuracion` (NFR6).
- **Recuperación:** el aviso abierto se cierra una sola vez con registro de recuperación; sin
  aviso abierto no hay «recuperación» que notificar (evita avisos de recuperación fantasma).
- **Fallo de entrega del aviso:** se registra para reintento y no altera el resultado de la
  ingesta ni el estado de filas (dónde vive esa cola: pregunta 6 de §6).

## 6. Decisiones y preguntas para B53/B54

**Decisiones propuestas (las aprueba el PO; ninguna es función existente):**

- D1 · B53 deriva el retraso de cadencia comparando la última ejecución persistida contra la
  programación del origen (campo `programacion` del Origen: `activo` + frecuencia, según
  `definicion-tecnica.md` §Modelo de datos; contrato CONTRACT-programacion-persistente). El
  umbral de retraso sería **otra clave nueva** de `Configuracion` (NFR6), distinta de
  `misfire_gracia_segundos`, que ya existe y cubre el margen del disparo (API-nucleo-programador,
  `CLAVE_MISFIRE_GRACIA` en `src/ingesta/config/limites.py`). La detección vive en SUB-nucleo
  (CHANGE-MAP «Cambiar la sincronización o el disparo de trabajos»; interfaz
  API-nucleo-programador) y su resultado debe verse en la web también tras reiniciar (SUB-web
  CHANGE-MAP «Nueva ruta o cambio de una existente»; SUB-almacenamiento CHANGE-MAP de
  migraciones si falta evidencia).
- D2 · B54 modela el aviso como entidad persistente con deduplicación por transición (§5), puerto
  nuevo y migración; disparo en `nucleo` (`ejecutor`/`programador`), presentación en `web`,
  textos en i18n (NFR2). No se imita la recuperación silenciosa de changedetection.io.
- D3 · Canal: web + plano de control por defecto; notificación local de escritorio opt-in; nada
  de red por defecto (NFR5). Esta nota es el insumo que citan B53 y B54 al pasar a Listo.

**Preguntas abiertas (decide el PO):**

1. ¿Se quiere umbral de reaviso para un fallo que persiste (estilo
   `filter_failure_notification_threshold_attempts`) o un aviso abierto basta hasta recuperación?
2. ¿Retención de avisos propia (análoga a `versiones_max`) o el historial de ejecuciones basta
   como evidencia enlazada?
3. ¿Silenciado por origen/carpeta (§3.5) en F02 o queda para fases posteriores?
4. ¿La rotura estructural de B52 genera su propia categoría de aviso (criterio 3 de B53) o se
   notifica como `error` genérico con detalle?
5. ¿Qué categorías de aviso existen en total? B54 necesita fijarlas **antes de diseñar el
   puerto** (la pregunta 4 es un caso particular: rotura estructural como categoría propia o
   como `error` genérico).
6. ¿Dónde vive la cola de reintento de entrega del aviso (criterio 3 de B54, §5): migración
   propia o reutilizar la persistencia de avisos del canal primario?

## Fuentes primarias

Consultadas el 2026-10-03 (rama `master` del repositorio):

- README del proyecto: <https://github.com/dgtlmoon/changedetection.io> (detección y diff,
  filtros y condiciones, Apprise, casos de uso de privacidad, ausencia de uptime/health).
- Wiki «Notification configuration notes»:
  <https://raw.githubusercontent.com/wiki/dgtlmoon/changedetection.io/Notification-configuration-notes.md>
  (Apprise, Jinja2, tokens `{diff}`/`{diff_full}`/`{current_snapshot}`/`{base_url}`, límites de
  longitud y fallos silenciosos por canal).
- `changedetectionio/model/Watch.py`:
  <https://raw.githubusercontent.com/dgtlmoon/changedetection.io/master/changedetectionio/model/Watch.py>
  (`last_error`, `last_notification_error`, índice `history.txt`, `save_history_blob`,
  `history_trim`, `previous_md5`).
- `changedetectionio/worker.py`:
  <https://raw.githubusercontent.com/dgtlmoon/changedetection.io/master/changedetectionio/worker.py>
  (fallos de fetch, `cleanup_error_artifacts`, `checksumFromPreviousCheckWasTheSame`,
  `history_n >= 2`, `consecutive_filter_failures` y umbral).
