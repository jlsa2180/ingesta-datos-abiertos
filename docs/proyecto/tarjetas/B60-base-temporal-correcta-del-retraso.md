# B60 — Base temporal correcta del retraso

ESTADO: Hecho
TIPO: funcionalidad
FASE: F02
PRIORIDAD: 66
CUBRE: CE2, NFR7, R8
PRUEBAS: —
RESPONSABLE: Desarrollador
MODELO: GLM 5.3
CREADA: 2026-10-14
INICIO: 2026-10-26
CIERRE: 2026-11-07
RAMA: feat/B60-base-retraso
BLOQUEO: —
APROBADO: PO · 2026-11-07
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
- **Contexto:** depende de B54 y B58. Recoge el criterio 4 y la parte temporal del criterio 6 del B58 original. SUB-nucleo §CHANGE-MAP de programación y disparo de avisos; SUB-catalogo §salud; API-nucleo-programador, API-nucleo-disparar-avisos, INTF-nucleo-trabajos, INTF-catalogo-avisos y CONTRACT-programacion-persistente. B53 toma como base la última ejecución completada o, si no existe, la creación del origen. La ronda 1 demostró que derivar el intervalo vigente de `Job.next_run_time` introduce una regresión: APScheduler avanza ese valor en cada disparo aunque este no produzca una ejecución completada y hace inalcanzable `retrasado` con el scheduler real. Por decisión del PO, la evidencia estable será el inicio de la programación vigente: el `IntervalTrigger` persistido conserva `start_date` (primera ejecución = instante de programación + intervalo), lo renueva cada `programar()`/`reactivar()` mediante `replace_existing` y lo conserva al reiniciar. `PuertoTrabajos` lo expone por id, por ejemplo derivándolo como `start_date - intervalo`, sin SQL nuevo ni migración. La vigilancia usa la evidencia más reciente entre ese inicio y la última ejecución completada, de modo que no hereda una referencia anterior al intervalo vigente y sí detecta disparos que no completan una ejecución. El hallazgo 3 de B58 sobre disparos concurrentes por resultado queda como límite aceptado de F02 y se difiere a B62.
- **Ficheros:** `src/ingesta/nucleo/{programador,trabajos}.py`; `src/ingesta/catalogo/origenes.py`; `src/ingesta/almacenamiento/puerto_origenes.py` solo como consumidor del puerto, sin SQL nuevo; `src/ingesta/composicion.py`; `tests/unit/test_{catalogo_origenes,programador}.py`; `tests/integracion/test_{programador_persistente,composicion,puerto_avisos}.py` y atlas de núcleo, catálogo e interfaces/contratos afectados.
- **Criterios de aceptación:**
  1. `PuertoTrabajos` gana `inicio_programacion(id_trabajo) -> datetime | None`; `TrabajosApscheduler` consulta el trabajo por id y devuelve el inicio de la programación vigente como fecha consciente, derivado del `IntervalTrigger` persistido (por ejemplo, `start_date - intervalo`). Devuelve `None` si el trabajo no existe o no tiene un trigger de intervalo; la pausa no inventa ni adelanta la referencia y la salud conserva su estado `pausado`. No consulta SQL ni añade migración. El doble `TrabajosFalsos` cumple el puerto nuevo y las pruebas cubren trabajo ausente, activo, pausado/sin trigger de intervalo y reinicio con SQLite real.
  2. `calcular_salud` recibe explícitamente el inicio de la programación vigente y mantiene su reloj inyectable. Para un origen activo, su `referencia` nunca es anterior ni a ese inicio ni a la última ejecución completada según B53: usa la evidencia más reciente de ambas y solo cae a `creado_en` cuando no dispone de ninguna. Una reactivación tras una pausa superior a `cadencia + umbral` y la activación tardía de un origen creado en pausa permanecen `nunca_ejecutado` —no `retrasado`— hasta que transcurren la nueva cadencia y el umbral; reiniciar sin reemplazar el trabajo conserva el inicio, la `referencia`, `retraso_segundos` y el `estado`. Fechas incompatibles no producen una comparación ingenua ni ocultan un error de contrato.
  3. Una prueba de integración con `TrabajosApscheduler` real —o controlando su reloj y procesamiento de trabajos— demuestra que, tras un disparo que no produce una ejecución completada, el inicio de la programación no avanza y el origen sí acaba en `retrasado` al superar `cadencia + umbral`. La misma integración acredita que reemplazar mediante `programar()`/`reactivar()` renueva el inicio y que reiniciar lo conserva.
  4. `RepositorioOrigenes.salud()` obtiene el inicio de programación exclusivamente por `PuertoTrabajos` y lo entrega a `calcular_salud`. Conserva el comportamiento de orígenes pausados o sin trabajo reconciliable. Si la consulta al puerto falla, registra el error y degrada a «sin inicio de programación», usando la base de B53, sin tumbar la salud ni la vista de orígenes. Si la evidencia del trigger no basta respetando los puertos, el Desarrollador se detiene y consulta al PO antes de ampliar el diseño.
  5. La vigilancia real de salud abre un único aviso `retraso` al cruzar el umbral, lo deduplica mientras persiste el episodio y lo cierra una sola vez cuando el estado vigente deja de ser `retrasado` (incluidas ejecución a tiempo, reprogramación y pausa). Usa el mismo `PuertoAvisos` y `Notificador` ensamblados por B58; transición, entrega y cualquier fallo del puerto quedan fuera del cálculo de salud y no impiden devolverlo. Pruebas con reloj controlado cubren cruce, repetición, recuperación, pausa, reactivación tardía y reinicio; B61 incorpora el recorrido a P18.
- **No-objetivos:** no ordenar las transiciones de `fallo`, `rotura_estructural` y `retraso` por la última ejecución persistida ni resolver la carrera Despachador/programado de B58 (B62); no crear la sección web ni completar P18 (B61); no cambiar el resultado ni el aislamiento de fallos de la ingesta de B58; no serializar manual y programado ni añadir un cerrojo global; no añadir SQL fuera de almacenamiento, migración, canal externo, dependencia, reaviso, purga o silenciamiento; no cambiar cadencias o umbrales de `Configuracion`.
- **Cómo probar:** reloj controlado sobre programación, activación tardía, reactivación y salud; integración de `TrabajosApscheduler` real que compruebe renovación y persistencia del inicio y que un disparo sin ejecución completada termina en `retrasado` tras `cadencia + umbral`; ramas de trabajo ausente, pausado/sin trigger de intervalo, doble conforme al puerto y fallo de la consulta degradado con log sin tumbar la vista; transiciones deduplicadas y recuperación de `retraso`; `uv run pytest tests/unit/test_catalogo_origenes.py tests/unit/test_programador.py tests/integracion/test_programador_persistente.py tests/integracion/test_composicion.py tests/integracion/test_puerto_avisos.py tests/integracion/test_web.py`; `make verificar test`. La parte temporal y las transiciones de `retraso` quedan incorporadas a P18 en B61.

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

```text
Ronda 2 · Revisor: Validador · Claude Opus 5.5   Modo: completa   Commit/rama revisada: 0aefd80 (feat/B60-base-retraso; diff de la corrección sobre 7006005)
Verificación: make verificar test → verde (1178 passed, cobertura 98 %, ATLAS OK; solo los avisos
  conocidos de tamaño origenes.py 430 y archivo.py 437, fuera de B60, y avisos de seguimiento
  ajenos). make lint → ruff check y ruff format --check limpios.
  Sonda propia (fuera del repo, reutiliza el fixture `montaje` y `_anclar_reloj_del_scheduler`):
  APScheduler real, DOS vencimientos procesados con `_process_jobs` (alta+600 y alta+1200) cuyo
  disparo cae antes de abrir la ejecución, salud en alta+1502 → `retrasado`, referencia = alta,
  retraso 1502; con la base de la ronda 1 (`next_run_time − cadencia` = alta+1200) habría
  sido 302 s, sin retraso. Hallazgo 1 de la ronda 1 cerrado también con disparos continuos.
Criterios de la tarjeta: 1 cumplido (puerto + adaptador por id sin SQL; `start_date − interval`
  consciente; None si ausente o trigger no de intervalo; pause_job conserva el inicio; doble
  conforme; reinicio con SQLite real conserva el inicio exacto) · 2 cumplido (inicio explícito,
  reloj inyectable, máximo de evidencias, `creado_en` solo sin ninguna; reactivación tardía y alta
  en pausa → nunca_ejecutado; reinicio conserva referencia/retraso/estado; ingenua → ValueError)
  · 3 cumplido (scheduler real con reloj anclado: next_run_time avanza, el inicio no, acaba
  `retrasado`; reactivar() y programar() renuevan; reiniciar conserva) · 4 cumplido (solo por el
  callable del puerto; `_inicio_de` registra con REGISTRO.exception y degrada a la base de B53 sin
  lanzar; pausado/sin trabajo intactos) · 5 cumplido (sin cambios en la vigilancia; las 7 pruebas
  de cruce, repetición, recuperación, pausa, reactivación tardía, reinicio y fallo del puerto de
  avisos siguen verdes con el inicio en lugar de la próxima)
Checklist de lineamientos: ✓ 1-8 (hallazgos menores en 4 y 7)
Hallazgos:
1. (menor) La prueba `test_un_disparo_sin_ejecucion_completada_no_mueve_el_inicio_y_acaba_retrasado`
   procesa UN solo vencimiento y luego salta el reloj a alta+1502 sin procesar el de alta+1200.
   Con eso, su aserción `estado == "retrasado"` también pasaría con la base de la ronda 1
   (retraso 902 > 900, por 2 s); lo que de verdad discrimina son `inicio_programacion == alta`
   tras el disparo y `referencia == alta`, que sí fallarían con la ronda 1, así que la prueba no es
   vacía y el criterio 3 se cumple. Para que el propio `retrasado` sea la evidencia, conviene
   procesar cada vencimiento hasta el instante de la salud, como haría el hilo del scheduler (mi
   sonda lo hace y pasa). No bloquea.
2. (menor · cosmético) Docstring «se rechaza aquí misma» en
   `tests/unit/test_catalogo_origenes.py` (era «aquí mismo»); en `docs/atlas/subsistemas/catalogo.md`
   la edición a mano dejó un renglón de ~120 columnas («o `ValueError` … Así una reactivación»);
   `CONTRATOS.md` CONTRACT-programacion-persistente, citado por el brief, no menciona en PROBADO-POR
   que el reinicio también conserva el inicio de programación (lo dice INTF-nucleo-trabajos, así
   que la información no falta en el atlas).
Ronda 1, estado: 1 CERRADO (criterios 1-3 y sonda) · 2 CERRADO (`TrabajosFalsos.inicio_programacion`
  y prueba ausente/alta/disparo/pausa/reactivación; rama pause_job y trigger `date` con el
  adaptador real) · 3 CERRADO (degradación con log; prueba con OperationalError: salud `ok` por la
  base de B53 y sin falso aviso) · 4 y 5 trasladados como notas a B61 y B62 (comprobadas en sus
  tarjetas) · 6 CERRADO (§Cambios: «Corregido» y «generado actualizado», veraz).
Comprobado sin hallazgo: scheduler de la composición y del montaje en `timezone=UTC` (y, en otra
  zona, `now(tz)+interval` y `start_date−interval` son simétricos en hora de pared: sin desfase
  DST); la pausa del programador retira el trabajo (None → `pausado` por catálogo) y la de
  APScheduler no toca el trigger; frecuencia no canónica → sin cadencia aunque llegue un inicio;
  límite estricto `> cadencia + umbral` intacto; un inicio posterior a `ahora` da retraso 0 (max);
  tras una parada larga el inicio se conserva y el origen sale `retrasado` (verdadero, no falso
  positivo); aviso `retraso` aislado de fallo/rotura_estructural y deduplicado como en la ronda 1;
  sin migración ni SQL nuevo (las referencias restantes a `proxima_ejecucion` son la columna del
  job store, no evidencia de salud); `almacenamiento` no importa `nucleo` (callable cableado en
  composicion.py); el monkeypatch de `datetime` se restaura antes del apagado del fixture; sin
  red, sin sleep, sin dependencias nuevas.
Veredicto: VISTO BUENO
```

## Cambios

<!-- Lo que irá al CHANGELOG al publicar (make release). Tipos: Añadido, Cambiado, Corregido, Eliminado, Seguridad.
     Si no hay nada visible para el usuario, escribe "- sin cambios visibles".
     Una entrada puede ocupar varios renglones: sangra los de continuación; terminan en la siguiente viñeta,
     encabezado o línea en blanco (make release y make fe-erratas los leen completos). -->

- Corregido: el retraso de un origen activo se mide desde la evidencia más reciente entre
  la última ejecución completada y el inicio de la programación vigente del trabajo:
  reactivar tras una pausa larga o activar tarde un
  origen creado en pausa ya no aparece retrasado hasta que vence la nueva ejecución
  esperada más el umbral (cerraba el hallazgo 1 de B53), y el reinicio sin cambiar el
  trabajo conserva la referencia.
- Añadido: el aviso de `retraso` se abre al cruzar el umbral, se deduplica mientras
  dura el episodio y se cierra una sola vez al dejar de estar retrasado (ejecución a
  tiempo, reprogramación o pausa), por el mismo canal persistente de F02.
- Impacto en comportamiento: una ejecución correcta ahora cierra también el episodio de
  `retraso` abierto (antes `retraso` no se disparaba en absoluto); la salud consulta el
  inicio de la programación solo por el puerto de trabajos, sin migración ni SQL nuevos.
- Atlas actualizado: subsistemas/nucleo.md · subsistemas/catalogo.md ·
  subsistemas/almacenamiento.md · INTERFACES API-nucleo-disparar-avisos,
  INTF-nucleo-trabajos, INTF-catalogo-avisos, INTF-catalogo-origenes · generado actualizado.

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
- 2026-10-26 · Decisión del PO tras CAMBIOS en ronda 1: sustituir `next_run_time` por el
  inicio estable de la programación vigente expuesto por `PuertoTrabajos`, sin SQL ni
  migración, y acreditar con APScheduler real que un disparo sin ejecución completada
  acaba retrasado. También se exige cubrir el doble, la rama pausada/sin trigger y la
  degradación con log ante fallo del puerto. La tarjeta vuelve a En curso para ronda 2.
- 2026-10-26 · Límite operativo aceptado de F02 (hallazgo 4): la vigilancia solo corre al
  pedir `salud()`, por lo que el aviso `retraso` se abre al mirar el panel. Nota trasladada
  a B61 para que su recorrido web y P18 hagan visible esta semántica.
- 2026-10-26 · Límite de concurrencia aceptado de F02 (hallazgo 5): la instantánea puede
  quedar obsoleta entre `salud()` y `vigilar_retrasos`, y reabrir temporalmente un aviso
  recién cerrado hasta la siguiente consulta. Nota trasladada a B62 para ordenar allí
  estas transiciones.
- 2026-10-27 · Ronda 2 (GLM 5.3): sustituido `proxima_ejecucion` por
  `inicio_programacion` en puerto, `calcular_salud`, `RepositorioOrigenes.salud()` y
  composición; degradación con log si falla el puerto; prueba de integración con
  `TrabajosApscheduler` real (un disparo sin ejecución completada no mueve el inicio y
  acaba `retrasado`). La sesión del Desarrollador se cortó por límite de uso de Z.AI
  (429) antes de cerrar la tarjeta.
- 2026-11-07 · Remate por el Asistente del PO (no es trabajo de GLM): arreglado un import
  sin usar (`UTC`) en `tests/unit/test_programador.py`, `ruff format`, atlas corregido a
  mano en INTERFACES y fichas de catálogo, núcleo y almacenamiento, `make atlas`, tarjeta
  a En revisión. El Validador debe revisar el diff completo contra los 5 criterios.
