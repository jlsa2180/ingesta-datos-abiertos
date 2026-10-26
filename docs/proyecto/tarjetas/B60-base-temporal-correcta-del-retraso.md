# B60 — Base temporal correcta del retraso

ESTADO: En revisión
TIPO: funcionalidad
FASE: F02
PRIORIDAD: 66
CUBRE: CE2, NFR7, R8
PRUEBAS: —
RESPONSABLE: Desarrollador
MODELO: GLM 5.3
CREADA: 2026-10-14
INICIO: 2026-10-26
CIERRE: —
RAMA: feat/B60-base-retraso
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
APROBADO: PO · AAAA-MM-DD   (SOLO el PO, en un commit suyo: make verificar comprueba el autor.
             El Validador no aprueba: da VISTO BUENO en §Revisión)
VERSION: la rellena `make release`
-->

## Brief

- **Objetivo:** Corregir la base temporal del retraso y generar sus transiciones de aviso desde la vigilancia de cadencia, sin falsos retrasos tras programar o reactivar.
- **Contexto:** depende de B54 y B58. Recoge el criterio 4 y la parte temporal del criterio 6 del B58 original. SUB-nucleo §CHANGE-MAP de programación y disparo de avisos; SUB-catalogo §salud; API-nucleo-programador, API-nucleo-disparar-avisos, INTF-nucleo-trabajos, INTF-catalogo-avisos y CONTRACT-programacion-persistente. Hoy `calcular_salud(...)` recibe `creado_en` y la última ejecución completada, y toma como `referencia` el `iniciada` de esta o `creado_en`; `RepositorioOrigenes.salud()` aporta esos datos desde SQLite. Sin embargo, `Programador.programar()` —también usado por `reactivar()`— crea o reemplaza el trabajo desde el instante actual. `PuertoTrabajos` solo expone `intervalo(id)` e `ids()`; `TrabajosApscheduler` puede exponer `scheduler.get_job(id).next_run_time`, cuyo job store ya lo respalda en `job_programado.proxima_ejecucion`, sin SQL nuevo. La vigilancia debe usar esa evidencia para que una programación efectiva reciente, una reactivación tras pausa larga o una activación tardía no hereden una referencia anterior al intervalo vigente. El hallazgo 3 de B58 sobre disparos concurrentes por resultado queda como límite aceptado de F02 y se difiere a B62.
- **Ficheros:** `src/ingesta/nucleo/{programador,trabajos}.py`; `src/ingesta/catalogo/origenes.py`; `src/ingesta/almacenamiento/trabajos.py` solo mediante su puerto; `src/ingesta/composicion.py`; `tests/unit/test_{catalogo_origenes,programador}.py`; `tests/integracion/test_{programador_persistente,composicion,puerto_avisos}.py` y atlas de núcleo, catálogo, almacenamiento e interfaces/contratos afectados.
- **Criterios de aceptación:**
  1. `PuertoTrabajos` gana `proxima_ejecucion(id_trabajo) -> datetime | None`; `TrabajosApscheduler` devuelve el `Job.next_run_time` obtenido con `scheduler.get_job(id)`, normalizado como fecha consciente, y `None` si no existe o está pausado. No consulta SQL: la persistencia continúa siendo `job_programado.proxima_ejecucion`. Dobles e integración cubren trabajo ausente, activo y reinicio con SQLite real.
  2. `calcular_salud` recibe explícitamente la próxima ejecución esperada y mantiene su reloj inyectable. Para un origen activo, su `referencia` es la evidencia más reciente entre la última ejecución completada y el inicio del intervalo vigente derivado como `proxima_ejecucion - cadencia`; nunca retrocede hasta `creado_en` si el trabajo acredita una programación posterior. Una reactivación tras una pausa superior a `cadencia + umbral` y la activación tardía de un origen creado en pausa permanecen `nunca_ejecutado` —no `retrasado`— hasta que venza la nueva ejecución esperada más el umbral. Fechas ausentes o incompatibles no producen una comparación ingenua ni ocultan un error de contrato.
  3. `RepositorioOrigenes.salud()` obtiene la próxima ejecución exclusivamente por `PuertoTrabajos`, la entrega a `calcular_salud` y conserva el comportamiento de orígenes pausados o sin trabajo reconciliable. Reiniciar sin reemplazar el trabajo conserva `proxima_ejecucion`, `referencia`, `retraso_segundos` y `estado` para el mismo instante de reloj. No se añade migración; si la evidencia no basta respetando los puertos, el Desarrollador se detiene y consulta al PO antes de ampliar el diseño.
  4. La vigilancia real de salud abre un único aviso `retraso` al cruzar el umbral, lo deduplica mientras persiste el episodio y lo cierra una sola vez cuando el estado vigente deja de ser `retrasado` (incluidas ejecución a tiempo, reprogramación y pausa). Usa el mismo `PuertoAvisos` y `Notificador` ensamblados por B58; transición, entrega y cualquier fallo del puerto quedan fuera del cálculo de salud y no impiden devolverlo. Pruebas con reloj controlado cubren cruce, repetición, recuperación, pausa, reactivación tardía y reinicio; B61 incorpora el recorrido a P18.
- **No-objetivos:** no ordenar las transiciones de `fallo`, `rotura_estructural` y `retraso` por la última ejecución persistida ni resolver la carrera Despachador/programado de B58 (B62); no crear la sección web ni completar P18 (B61); no cambiar el resultado ni el aislamiento de fallos de la ingesta de B58; no serializar manual y programado ni añadir un cerrojo global; no añadir SQL fuera de almacenamiento, migración, canal externo, dependencia, reaviso, purga o silenciamiento; no cambiar cadencias o umbrales de `Configuracion`.
- **Cómo probar:** reloj controlado sobre programación, activación tardía, reactivación y salud; integración de `TrabajosApscheduler` con persistencia y reinicio; transiciones deduplicadas y recuperación de `retraso`; `uv run pytest tests/unit/test_catalogo_origenes.py tests/unit/test_programador.py tests/integracion/test_programador_persistente.py tests/integracion/test_composicion.py tests/integracion/test_puerto_avisos.py`; `make verificar test`. La parte temporal y las transiciones de `retraso` quedan incorporadas a P18 en B61.

## Revisión

<!-- Plantilla C (la rellena el Validador). Una ronda = un bloque; si hay CAMBIOS, la siguiente ronda AÑADE otro bloque
     debajo (no se borra el anterior): así se mide el retrabajo. -->

```text
Ronda 1 · Revisor: <rol · quién>   Modo: ligera | completa   Commit/rama revisada: …
Verificación: make verificar test → verde | rojo
Criterios de la tarjeta: cumplidos | falta X
Checklist de lineamientos: ✓ 1-8 | hallazgo en N
Hallazgos: 1. (BLOQUEANTE|menor) … | Ninguno
Veredicto: pendiente | VISTO BUENO | CAMBIOS   (el Validador nunca escribe APROBADO: eso es del PO)
```

```text
Ronda 1 · Revisor: Validador · Claude Opus 5.5   Modo: completa   Commit/rama revisada: 7dc71ed (feat/B60-base-retraso, diff contra main)
Verificación: make verificar test → verde (1175 passed, cobertura 98 %, ATLAS OK; avisos conocidos
  origenes.py 429 y archivo.py 437 líneas). No pude ejecutar el guion de reproducción con
  APScheduler real (el sandbox pidió aprobación); el hallazgo 1 se sostiene leyendo el código
  instalado de APScheduler 3.x (citado abajo).
Criterios de la tarjeta: 1 casi (falta el doble, hallazgo 2) · 2 cumplido en la función pura, pero
  incumplido con el scheduler real (hallazgo 1) · 3 cumplido (callable del puerto, sin SQL ni
  migración, reinicio conserva la referencia) · 4 incumplido con el scheduler real (hallazgo 1)
Checklist de lineamientos: ✓ 1-8 salvo el hallazgo en 4 (pruebas que congelan la próxima ejecución
  en un valor que el adaptador real nunca devuelve mientras el scheduler corre)
Hallazgos:
1. (BLOQUEANTE) La referencia `próxima_ejecucion − cadencia` anula la detección de `retrasado` en la
   composición real (falso negativo y regresión frente a main). APScheduler avanza
   `next_run_time` en CADA disparo aunque no haya ejecución completada:
   `.venv/.../apscheduler/schedulers/base.py:1195-1229` lo recalcula tras `submit_job` incluso
   con `MaxInstancesReachedError`, y el misfire/coalesce también lo adelanta. Con el scheduler
   en marcha, `próxima − cadencia` es siempre el último disparo (≤ cadencia antes de `ahora`),
   luego `retraso_segundos ≤ cadencia < cadencia + umbral` y `retrasado` es inalcanzable.
   Casos reales que main sí detectaba y B60 oculta: ingesta colgada más de una cadencia
   (max_instances=1 salta los disparos siguientes), disparo programado rechazado por el
   Despachador o que muere antes de registrar la ejecución, y la vuelta tras una parada larga
   (la ejecución vencida se descarta por misfire, `next_run_time` salta al futuro y la
   referencia se rejuvenece). Solo queda `retrasado` con el scheduler parado o en pausa. Eso
   contradice el propio criterio 2 («permanecen nunca_ejecutado … HASTA QUE venza la nueva
   ejecución esperada más el umbral»: con el adaptador real, ese vencimiento nunca llega) y deja
   el criterio 4 sin efecto real. Las pruebas no lo ven porque inyectan la próxima ejecución
   con un dict fijo (`test_puerto_avisos.py`, fixture `vigilancia`) que no avanza al disparar.
   Corresponde a la cláusula del criterio 3 («si la evidencia no basta respetando los puertos,
   el Desarrollador se detiene y consulta al PO»). Pista para el PO/Coordinador, sin SQL ni
   migración: el `IntervalTrigger` persistido guarda `start_date = instante de programación +
   intervalo` (`apscheduler/triggers/interval.py:69`, serializado en `__getstate__`), que NO
   avanza al disparar, se renueva con cada `añadir` (programar/reactivar con replace_existing)
   y se conserva al reiniciar. Exponer por el puerto ese «inicio de la programación vigente»
   (o derivarlo como `start_date − intervalo`) daría la referencia «nunca anterior al último
   cambio efectivo de programación» sin enmascarar los disparos que no producen ejecución.
   Cambia el texto del criterio 1/2 (que fija `next_run_time`), así que lo decide el PO. Debe
   llegar con una prueba de integración con `TrabajosApscheduler` real (reloj del scheduler
   o `_process_jobs` controlado) en la que un disparo sin ejecución completada SÍ acaba en
   `retrasado` tras `cadencia + umbral`.
2. (menor) El doble `TrabajosFalsos` de `tests/unit/test_programador.py:72` no implementa
   `proxima_ejecucion`, así que ya no cumple `PuertoTrabajos`; el criterio 1 pide que los dobles
   cubran ausente/activo/reinicio. Tampoco hay prueba de la rama `next_run_time is None`
   (trabajo pausado en APScheduler) del adaptador real.
3. (menor) Un fallo de `PuertoTrabajos.proxima_ejecucion` (p. ej. el job store SQLite al
   deserializar en `lookup_job`) sale de `RepositorioOrigenes.salud()` y tumba la vista de
   `web/app.py:168` entera. El criterio 4 solo exige aislar el puerto de avisos, así que no
   bloquea, pero conviene decidir si se degrada a «sin próxima ejecución» (base de B53) con
   registro en log, o si se documenta como error de contrato deliberado.
4. (menor · nota para B61/PO) La vigilancia solo corre cuando alguien pide `salud()` (hoy, la
   página de orígenes): el aviso `retraso` se abre al mirar el panel, no al cruzar el umbral, y
   cada GET escribe en avisos (recuperación por origen + `entregar_pendientes`). Con el
   `NotificadorSilencioso` actual no tiene impacto visible; con un canal real sí.
5. (menor · nota para B62) Instantánea obsoleta: si una ejecución `ok_*` cierra `retraso` (vía
   `disparar_avisos`) entre el cálculo de la salud y `vigilar_retrasos`, este lo reabre con la
   salud ya caducada hasta la siguiente consulta. Es de la misma familia que el límite aceptado
   de B58; anotarlo en B62.
6. (menor) §Cambios: «generado: pendiente de `make atlas`» ya no es cierto (el commit trae el
   generado y `make verificar` da ATLAS OK); y la primera entrada es una corrección del
   hallazgo 1 de B53, mejor como «Corregido».
Comprobado sin hallazgo: consulta por id sin SQL y normalizada consciente; persistencia sigue en
  `job_programado.proxima_ejecucion`; reactivación tras pausa larga y alta tardía no dan falso
  retraso; reinicio conserva referencia; origen sin trabajo o pausado conserva la base de B53;
  frecuencia no canónica → sin cadencia; `proxima` ingenua → ValueError (sin comparación
  ingenua); límite estricto `> cadencia + umbral` intacto; apertura deduplicada y cierre único
  de `retraso` reutilizan el `PuertoAvisos`/`Notificador` de B58 y no se mezcla con
  fallo/rotura_estructural; `vigilar_retrasos` corre tras cerrar la conexión y no lanza; sin
  migración, dependencias, red ni canales nuevos; `catalogo`/`nucleo` sin SQL ni HTTP;
  `detalle_error_seguro` no cambia; pruebas con reloj inyectado y sin sleep.
Veredicto: CAMBIOS
```

## Cambios

<!-- Lo que irá al CHANGELOG al publicar (make release). Tipos: Añadido, Cambiado, Corregido, Eliminado, Seguridad.
     Si no hay nada visible para el usuario, escribe "- sin cambios visibles".
     Una entrada puede ocupar varios renglones: sangra los de continuación; terminan en la siguiente viñeta,
     encabezado o línea en blanco (make release y make fe-erratas los leen completos). -->

- Añadido: el retraso de un origen activo se mide desde la evidencia más reciente entre
  la última ejecución completada y el intervalo vigente del trabajo programado
  (próxima ejecución − cadencia): reactivar tras una pausa larga o activar tarde un
  origen creado en pausa ya no aparece retrasado hasta que vence la nueva ejecución
  esperada más el umbral (cerraba el hallazgo 1 de B53), y el reinicio sin cambiar el
  trabajo conserva la referencia.
- Añadido: el aviso de `retraso` se abre al cruzar el umbral, se deduplica mientras
  dura el episodio y se cierra una sola vez al dejar de estar retrasado (ejecución a
  tiempo, reprogramación o pausa), por el mismo canal persistente de F02.
- Impacto en comportamiento: una ejecución correcta ahora cierra también el episodio de
  `retraso` abierto (antes `retraso` no se disparaba en absoluto); la salud consulta la
  próxima ejecución solo por el puerto de trabajos, sin migración ni SQL nuevos.
- Atlas actualizado: subsistemas/nucleo.md · subsistemas/catalogo.md ·
  subsistemas/almacenamiento.md · INTERFACES API-nucleo-disparar-avisos,
  INTF-nucleo-trabajos, INTF-catalogo-avisos, INTF-catalogo-origenes · generado:
  pendiente de `make atlas` (sandbox de la sesión bloqueó `make`; lo regenera el
  Asistente del PO).

## Notas

<!-- Diario breve con fecha: qué avancé · qué bloquea · qué sigue. -->

- 2026-10-14 · Creada por decisión del PO al aceptar el corte de B58. Depende de B54, es
  independiente de B58 y queda en Backlog con prioridad 66.
- 2026-10-26 · Decisión del PO: no se introduce el corte B60/B62 dentro de F02 por falta
  de holgura. B60 conserva la base temporal completa y el disparo/recuperación de `retraso`,
  pero excluye ordenar todas las transiciones por la última ejecución persistida. La carrera
  Despachador/programado del hallazgo 3 de B58 queda como límite aceptado de F02: existe una
  ventana muy estrecha solo si dos ejecuciones del mismo origen cierran casi a la vez y el
  disparo de la `error` corre después que el de la `ok`; puede quedar un aviso abierto que
  se corrige solo en la siguiente `ok`. B62 lo abordará en F03 y no bloquea B61 ni B55.
- 2026-10-26 · Estimación revisada para GLM 5.3 en modo grande: el alcance reducido cabe,
  con margen ajustado, en una sesión de hasta 45 min. Comprende la consulta por id en
  `PuertoTrabajos`/`TrabajosApscheduler`, la referencia temporal pura y su consumidor, y
  el disparo, deduplicación y recuperación de `retraso`, con pruebas de reloj y reinicio.
  Cumple DoR y pasa a Listo; B61 sigue dependiendo solo de B58 y B60.
- 2026-10-26 · Implementada (GLM 5.3). Decisiones: (1) `disparar_avisos` (B58) cierra
  `retraso` con `ok_*` —la ejecución a tiempo ES la renovación de la cadencia—; la
  APERTURA vive en `vigilar_retrasos` (catalogo/avisos.py), que `RepositorioOrigenes.salud()`
  invoca tras cerrar su conexión: mismo `PuertoAvisos`/`Notificador` de B58 y aislamiento
  idéntico (jamás lanza; un fallo del puerto no impide devolver la salud). (2) La próxima
  ejecución llega a `RepositorioOrigenes` como callable inyectado por la composición
  (`trabajos.proxima_ejecucion(id_trabajo(origen_id))`): la arista almacenamiento→nucleo
  está prohibida y así no se duplica `id_trabajo` fuera de nucleo. (3) `calcular_salud`
  rechaza una `proxima_ejecucion` ingenua con `ValueError` (error de contrato visible,
  sin comparación ingenua). Pruebas: +8 unitarias de la base temporal, +7 de vigilancia
  con SQLite real (cruce, repetición, recuperación, pausa, reactivación tardía, reinicio,
  fallo del puerto) y +1 de `proxima_ejecucion` con job store real y reinicio; suite
  completa 1175 en verde con `uv run pytest` (el sandbox bloqueó `make verificar test`,
  `make lint` y `make tablero`/`make atlas`: pendientes del Asistente del PO; lint
  revisado a mano —sin líneas >100 en lo nuevo—). La prueba de B58
  «ok nunca cierra retraso» se actualizó conforme a su propio comentario («retraso es
  B60»). Pendiente: `make atlas` (generado), tablero, commit/push.
