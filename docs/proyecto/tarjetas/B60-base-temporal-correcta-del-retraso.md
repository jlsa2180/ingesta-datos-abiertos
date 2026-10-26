# B60 — Base temporal correcta del retraso

ESTADO: Backlog
TIPO: funcionalidad
FASE: F02
PRIORIDAD: 66
CUBRE: CE2, NFR7, R8
PRUEBAS: P18
RESPONSABLE: Desarrollador
MODELO: —
CREADA: 2026-10-14
INICIO: —
CIERRE: —
RAMA: —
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
- **Contexto:** depende de B54 y B58. Recoge el criterio 4 y la parte temporal del criterio 6 del B58 original, más el hallazgo 3 de la ronda 1 de B58. SUB-nucleo §CHANGE-MAP de programación y disparo de avisos; SUB-catalogo §salud; API-nucleo-programador, API-nucleo-disparar-avisos, INTF-nucleo-trabajos, INTF-catalogo-avisos y CONTRACT-programacion-persistente. Hoy `calcular_salud(...)` recibe `creado_en` y la última ejecución completada, y toma como `referencia` el `iniciada` de esta o `creado_en`; `RepositorioOrigenes.salud()` aporta esos datos desde SQLite. Sin embargo, `Programador.programar()` —también usado por `reactivar()`— crea o reemplaza el trabajo desde el instante actual. `PuertoTrabajos` solo expone `intervalo(id)` e `ids()`; `TrabajosApscheduler` puede exponer `scheduler.get_job(id).next_run_time`, cuyo job store ya lo respalda en `job_programado.proxima_ejecucion`, sin SQL nuevo. Tras B58, tanto el hilo de `Despachador` como el executor del scheduler llaman a `disparar_avisos(resumen, puerto_avisos, notificador)` después de cerrar la ejecución, pero no se excluyen entre sí: la transición no puede decidirse solo con el `ResumenIngesta` local, sino con la última ejecución completada que siga persistida como vigente. La misma regla de vigencia se aplica a la vigilancia que abre o recupera `retraso`.
- **Ficheros:** `src/ingesta/nucleo/{ejecutor,programador,trabajos}.py`; `src/ingesta/catalogo/origenes.py`; `src/ingesta/almacenamiento/puerto_origenes.py` y `src/ingesta/almacenamiento/trabajos.py` solo mediante sus puertos; `src/ingesta/composicion.py`; `tests/unit/test_{catalogo_origenes,disparo_avisos,programador}.py`, pruebas del `Despachador`, `tests/integracion/test_{programador_persistente,composicion,puerto_avisos}.py` y atlas de núcleo, catálogo, almacenamiento e interfaces/contratos afectados.
- **Criterios de aceptación:**
  1. `PuertoTrabajos` gana `proxima_ejecucion(id_trabajo) -> datetime | None`; `TrabajosApscheduler` devuelve el `Job.next_run_time` obtenido con `scheduler.get_job(id)`, normalizado como fecha consciente, y `None` si no existe o está pausado. No consulta SQL: la persistencia continúa siendo `job_programado.proxima_ejecucion`. Dobles e integración cubren trabajo ausente, activo y reinicio con SQLite real.
  2. `calcular_salud` recibe explícitamente la próxima ejecución esperada y mantiene su reloj inyectable. Para un origen activo, su `referencia` es la evidencia más reciente entre la última ejecución completada y el inicio del intervalo vigente derivado como `proxima_ejecucion - cadencia`; nunca retrocede hasta `creado_en` si el trabajo acredita una programación posterior. Una reactivación tras una pausa superior a `cadencia + umbral` y la activación tardía de un origen creado en pausa permanecen `nunca_ejecutado` —no `retrasado`— hasta que venza la nueva ejecución esperada más el umbral. Fechas ausentes o incompatibles no producen una comparación ingenua ni ocultan un error de contrato.
  3. `RepositorioOrigenes.salud()` obtiene la próxima ejecución exclusivamente por `PuertoTrabajos`, la entrega a `calcular_salud` y conserva el comportamiento de orígenes pausados o sin trabajo reconciliable. Reiniciar sin reemplazar el trabajo conserva `proxima_ejecucion`, `referencia`, `retraso_segundos` y `estado` para el mismo instante de reloj. No se añade migración; si la evidencia no basta respetando los puertos, el Desarrollador se detiene y consulta al PO antes de ampliar el diseño.
  4. La vigilancia real de salud abre un único aviso `retraso` al cruzar el umbral, lo deduplica mientras persiste el episodio y lo cierra una sola vez cuando el estado vigente deja de ser `retrasado` (incluidas ejecución a tiempo, reprogramación y pausa). Usa el mismo `PuertoAvisos` y `Notificador` ensamblados por B58; transición, entrega y cualquier fallo del puerto quedan fuera del cálculo de salud y no impiden devolverlo. Pruebas con reloj controlado cubren cruce, repetición, recuperación, pausa, reactivación tardía y reinicio; B61 incorpora el recorrido a P18.
  5. Todas las transiciones por resultado (`fallo`, `rotura_estructural`) y por vigilancia (`retraso`) se deciden contra evidencia persistida vigente, no contra una captura local obsoleta. Antes de mutar avisos se vuelve a consultar la última ejecución completada del origen: un disparo cuyo `ejecucion.id` ya no sea el de esa última ejecución no abre, deduplica ni recupera categorías. La vigilancia confirma del mismo modo que la salud vigente aún es `retrasado` antes de abrirlo y no permite que una observación anterior recupere o reabra sobre evidencia posterior.
  6. Una prueba determinista con barreras reproduce el orden invertido del hallazgo 3 de B58 para el mismo origen: una ejecución `error` cierra primero, una `ok_*` cierra después y dispara, y por último intenta disparar la de `error`; el estado final no deja abiertos `fallo`, `rotura_estructural` ni `retraso`. La variante inversa deja exactamente las categorías que correspondan a la última ejecución persistida. La prueba no depende de `sleep`, y cubre los caminos manual (`Despachador`) y programado o un doble común que demuestre que ambos entregan la misma comprobación de vigencia.
- **No-objetivos:** no crear la sección web ni completar P18 (B61); no cambiar el resultado ni el aislamiento de fallos de la ingesta de B58; no serializar manual y programado ni añadir un cerrojo global; no añadir SQL fuera de almacenamiento, migración, canal externo, dependencia, reaviso, purga o silenciamiento; no cambiar cadencias o umbrales de `Configuracion`.
- **Cómo probar:** reloj controlado sobre programación, reactivación y salud; integración de `TrabajosApscheduler` con persistencia y reinicio; transiciones deduplicadas y recuperación de `retraso`; carrera determinista con ejecuciones cerradas y disparos en orden inverso; `uv run pytest tests/unit/test_catalogo_origenes.py tests/unit/test_disparo_avisos.py tests/unit/test_despachador.py tests/unit/test_programador.py tests/integracion/test_programador_persistente.py tests/integracion/test_composicion.py tests/integracion/test_puerto_avisos.py`; `make verificar test`. La parte temporal queda incorporada a P18 en B61.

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

## Cambios

<!-- Lo que irá al CHANGELOG al publicar (make release). Tipos: Añadido, Cambiado, Corregido, Eliminado, Seguridad.
     Si no hay nada visible para el usuario, escribe "- sin cambios visibles".
     Una entrada puede ocupar varios renglones: sangra los de continuación; terminan en la siguiente viñeta,
     encabezado o línea en blanco (make release y make fe-erratas los leen completos). -->

- Añadido: …
- Impacto en comportamiento: …
- Atlas actualizado: generado · subsistemas/… · INTERFACES API-… · CONTRATOS … · ninguno

## Notas

<!-- Diario breve con fecha: qué avancé · qué bloquea · qué sigue. -->

- 2026-10-14 · Creada por decisión del PO al aceptar el corte de B58. Depende de B54, es
  independiente de B58 y queda en Backlog con prioridad 66.
- 2026-10-26 · Brief contrastado tras B58 con las firmas y persistencia reales. Incorpora
  el disparo y la recuperación de `retraso` decididos el 2026-10-14 y el hallazgo 3 de
  su revisión: toda transición se valida contra la última ejecución completada que siga
  vigente, con una carrera determinista de cierre/disparo invertidos. Límite aceptado de
  F02 (hallazgo 4): dos hilos pueden ejecutar `entregar_pendientes()` a la vez e intentar
  dos veces el mismo aviso; es inocuo con `NotificadorSilencioso`. La tarjeta que añada
  un canal real deberá definir la exclusión o idempotencia de la entrega.
- 2026-10-26 · Estimación para GLM 5.3 en modo grande: no cabe con margen en una sesión
  de 45 min. Cruza la ampliación de `PuertoTrabajos` y su adaptador/integración persistente,
  la referencia pura y su consumidor, el disparo/recuperación de `retraso`, y la corrección
  concurrente común a tres categorías con pruebas de barreras en dos caminos. Se mantiene
  en Backlog, sin partirla por decisión unilateral. Corte propuesto al PO con el siguiente
  id confirmado por `make ids` (`B62`): B60 conserva base temporal + vigilancia/transición
  de `retraso`; B62 hace autoritativas por última ejecución persistida todas las transiciones
  y añade la prueba determinista del orden invertido. B61 pasaría a depender también de B62.
