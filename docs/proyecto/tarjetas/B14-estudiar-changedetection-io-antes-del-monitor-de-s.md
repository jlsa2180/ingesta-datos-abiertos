# B14 — Estudiar changedetection.io antes del monitor de salud

ESTADO: Hecho
TIPO: docs
FASE: F02
PRIORIDAD: 10
CUBRE: CE2, R1
PRUEBAS: —
RESPONSABLE: Coordinador + Desarrollador
MODELO: GLM 5.3 Flash (IA, agente Desarrollador)
CREADA: 2026-09-18
INICIO: 2026-10-03
CIERRE: 2026-10-11
RAMA: —
BLOQUEO: —
APROBADO: PO · 2026-10-11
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

- **Objetivo:** Decidir qué patrones de changedetection.io sirven al monitor de salud y las alertas locales de F02.
- **Contexto:** `analisis-mercado.md` DM3; SUB-nucleo §CHANGE-MAP «Cambiar estados finales o conteos»; SUB-catalogo §`calcular_estado_origen`; API-nucleo-ejecutar-ingesta, INTF-catalogo-origenes y CONTRACT-cambios-por-hash. El hash ya opera por fila; B53/B54 usarán esta nota antes de implementar.
- **Ficheros:** nota breve nueva bajo `docs/proyecto/` (o propuesta de ADR si la decisión cambia una interfaz de largo plazo); referencia desde esta tarjeta.
- **Criterios de aceptación:**
  1. Comparar detección, historial de salud, deduplicación y recuperación de avisos con la ingesta local por fila; separar ideas reutilizables de las inaplicables.
  2. Recomendar un canal de aviso local verificable sin revisar logs, sin salida de red por defecto, y especificar qué pasa al reiniciar, repetir el mismo fallo y recuperarse.
  3. Dejar decisiones y preguntas para B53/B54 con referencias concretas al atlas y a CE2/NFR5/NFR7; no presentar una hipótesis como función existente.
- **No-objetivos:** no implementar monitor, conectores ni avisos; no asumir que changedetection.io persiste o compara filas como este producto.
- **Cómo probar:** revisión de la nota contra los tres criterios y las interfaces citadas; `make verificar test`.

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

```text
Ronda 1 · Revisor: Validador · Claude Sonnet 5.5   Modo: ligera (tarjeta docs)   Commit/rama revisada: 55151c2 · docs/B14-estudiar-changedetection
Verificación: make verificar test → verde (0 errores, 2 avisos ajenos de diario 2026-09-27/28; atlas OK; sin secretos; 827 passed, cobertura 98 %)
Criterios de la tarjeta: 1 cumplido (§1-§4; separa reutilizable de inaplicable) · 2 cumplido (§5: canal local, reinicio, fallo repetido, recuperación) · 3 parcial: hay D1-D3 y 4 preguntas con referencias al atlas y a CE2/NFR5/NFR7, pero §3.1 presenta como función existente algo no respaldado por las fuentes (hallazgo 1) y §5 no advierte de un choque con un contrato vigente (hallazgo 2)
Checklist de lineamientos: ✓ 1 (parcial, ver arriba) · ✓ 2-3, 5, 7 (n/a o sin hallazgo) · 4: hallazgo en 3 y 4 (claridad) · 6: §Cambios completa · 8: atlas «ninguno» correcto (sin código)
Fuentes primarias: descargadas y contrastadas el 2026-10-03 (README, wiki de notificaciones, Watch.py y worker.py de master). Confirmados: checksum previo y salto (`checksumFromPreviousCheckWasTheSame`), `last_error`/`cleanup_error_artifacts` sin aviso de recuperación, umbral de fallos de filtro con reset a 0, aviso por cambio solo con `history_n >= 2`, `history.txt` y `history_trim`, fallo silencioso de Discord (2000 car.), Apprise (incl. `syslog://`, `json://`, Jinja2), cascada «watch → tag → global» (Watch.py:200), diff por palabra/línea/carácter, API REST/OpenAPI y RSS. Contrastado en el repo: `hash_archivo` (hashes de fila ordenados) y SHA-256 sobre JSON canónico en `nucleo/cambios.py`; R8/P11 (21 de 72); P10, P17, P18; CHANGE-MAP citados existen; B53/B54 consumen la nota coherentemente.
Hallazgos:
 1. (BLOQUEANTE) §3.1 atribuye a Apprise/changedetection.io «una notificación por cambio de estado, no una por ciclo» como lección reutilizable. Ninguna fuente lo dice, y el propio §1 lo contradice: el aviso de cambio es por evento de contenido y el de fallo de filtro se resetea a 0 y reavisa cada N ciclos; no hay noción de aviso abierto ni de transición. Es una propuesta propia (de B54) vestida de hecho, justo lo que el criterio 3 prohíbe. Reescribir §3.1 como propuesta propia, o retirarla de «ideas reutilizables» y dejarla solo en §5/D2.
 2. (menor) §5 ofrece como canal secundario «un webhook apuntado a localhost» y la notificación de escritorio sin decir que CONTRACT-sin-texto-claro-ni-telemetria (docs/atlas/CONTRATOS.md) prohíbe hoy módulos de red de la stdlib y httpx fuera de SUB-fuentes, y que P08 hace fallar cualquier conexión saliente (incluida local). Añadir esa consecuencia para NFR5/P08: el webhook exigiría cambiar el contrato (y probablemente un ADR); la notificación de escritorio, comprobar el inventario de dependencias (DEPENDENCIAS.md).
 3. (menor) §6 D1 es una frase rota («…el estado visible tras reiniciar (…). Vía SUB-nucleo…») y cita `PROGRAMACION`, que no existe como identificador en docs ni código (el campo es `programacion` del Origen; la interfaz, API-nucleo-programador, que el brief de B53 sí cita). Reescribir D1 y citar API-nucleo-programador. Nota para B53: `misfire_gracia_segundos` ya existe en `Configuracion`; el umbral de retraso es otra clave nueva y debe distinguirse.
 4. (menor) Imprecisiones de hecho en §1 frente al código: (a) «un snapshot por revisión» (dedup) contradice la propia nota y worker.py:537, que solo guarda si hay cambio o es la primera vez; (b) el aviso por fallo de filtro solo opera si el watch tiene `filter_failure_notification_send` activo (por defecto no), y con umbral 0 avisa en cada fallo; (c) «segunda revisión» es en rigor el segundo snapshot, es decir, el primer cambio tras la línea base.
 5. (menor) §2, fila «Reordenación de filas… diff espurio»: es una inferencia, no un hecho de las fuentes (el texto lo condiciona con «puede»). Marcarla como hipótesis, o reservar la columna de changedetection.io para hechos citados.
 Notas para B53/B54 (no bloquean B14): B54 debe fijar las categorías de aviso (pregunta 4) antes del puerto; el «reintento de entrega» del criterio 3 de B54 necesita decidir dónde vive la cola (¿migración propia o reutilizar la de avisos?), hoy solo se menciona en §5.
Veredicto: CAMBIOS
```

```text
Ronda 2 · Revisor: Validador · Claude Sonnet 5.5   Modo: ligera (tarjeta docs; solo el diff de d59b3a4 contra la ronda 1)   Commit/rama revisada: d59b3a4 · docs/B14-estudiar-changedetection
Verificación: make verificar no se pudo ejecutar en esta sesión (el sandbox pidió aprobación y no se concedió); el diff toca solo 2 ficheros .md (estudio y tarjeta), sin código, atlas ni ficheros del kit. Se confía en el portero de la ronda 1 y en el de la entrega; el PO puede relanzarlo.
Criterios de la tarjeta: 1, 2 y 3 cumplidos (el 3 ya no presenta hipótesis como función existente)
Hallazgos de la ronda 1:
 1. ATENDIDO. §3.1 retirada; la deduplicación por transición queda como propuesta propia (nota tras §3, §5 y D2); §3 renumerada 1-6 sin huecos.
 2. ATENDIDO. §5 «Consecuencia contractual» contrastada: CONTRATOS.md (CONTRACT-sin-texto-claro-ni-telemetria) veta cliente HTTP fuera de SUB-fuentes y módulos de red de stdlib; el cerco `CercoRed` de tests/integracion/test_seguridad.py (P08) parchea connect/send/DNS sin exención de loopback, así que «incluida localhost» se sostiene; DEPENDENCIAS.md existe y es el inventario contrastado.
 3. ATENDIDO. D1 reescrita y legible; cita `programacion` del Origen (definicion-tecnica.md §Modelo de datos, coincide), API-nucleo-programador (existe en INTERFACES.md) y `CLAVE_MISFIRE_GRACIA = "misfire_gracia_segundos"` en src/ingesta/config/limites.py:12; distingue la clave nueva de la existente. Nota para B53 incorporada.
 4. ATENDIDO. §1 corregido en (a) snapshot solo si hay cambio o primera toma, (b) `filter_failure_notification_send` y umbral 0, (c) «segundo snapshot». Coherente con lo que la ronda 1 contrastó en worker.py/Watch.py (no se vuelven a descargar las fuentes).
 5. ATENDIDO. Fila de reordenación de §2 marcada «Hipótesis propia».
Notas para B53/B54: ATENDIDAS como preguntas 5 (categorías de aviso antes del puerto) y 6 (dónde vive la cola de reintento), y enlazada la 6 desde §5.
Regresiones: ninguna. Referencia cruzada de §6 pregunta 3 actualizada de §3.6 a §3.5 (correcta tras renumerar); los demás «§5»/«§6» siguen válidos; no hay otros enlaces entrantes al estudio fuera de la tarjeta; referencias al atlas intactas. Nota de proceso (no bloquea): el commit d59b3a4 lo firma el asistente-po por limitación del sandbox del Desarrollador, declarado en su mensaje.
Veredicto: VISTO BUENO (decisión de aprobar y mover a Hecho: del PO)
```

## Cambios

<!-- Lo que irá al CHANGELOG al publicar (make release). Tipos: Añadido, Cambiado, Corregido, Eliminado, Seguridad.
     Si no hay nada visible para el usuario, escribe "- sin cambios visibles". -->

- Añadido: nota de estudio `docs/proyecto/estudio-changedetection.md` (hechos de changedetection.io contrastados con fuentes primarias; hash por página frente a hash por fila; ideas reutilizables e inaplicables; recomendación de canal local; decisiones D1-D3 y preguntas para B53/B54).
- Impacto en comportamiento: ninguno (tarjeta de estudio; no cambia código ni interfaces).
- Atlas actualizado: ninguno (no hay cambios de código; la nota se referencia desde esta tarjeta y desde B53/B54 al pasar a Listo)

## Notas

<!-- Diario breve con fecha: qué avancé · qué bloquea · qué sigue. -->

- 2026-10-03 · Brief completado para F02. Orden propuesto: antes de B53/B54; la prioridad final corresponde al PO.
- 2026-10-03 · Estudio realizado y contrastado con fuentes primarias (README, wiki de notificaciones, `Watch.py` y `worker.py` de changedetection.io). Lecciones reutilizables e inaplicables en `estudio-changedetection.md` §3-§4; hash por página frente a por fila en §2; recomendación de canal (aviso persistido + web por defecto, escritorio local opt-in) en §5; decisiones D1-D3 y 4 preguntas para el PO en §6. Fallo repetido: deduplicación por transición; recuperación: cierre único del aviso abierto. Sigue: revisión del Validador; B53/B54 citan la nota al pasar a Listo.
- 2026-10-11 · Ronda 1 con CAMBIOS atendidos en `estudio-changedetection.md` (solo docs, sin código): (1) retirada de §3 la falsa «notificación por cambio de estado» — la deduplicación por transición queda como propuesta propia en §5/D2, con nota aclaratoria; (2) §5 gana «Consecuencia contractual»: el webhook chocaría con CONTRACT-sin-texto-claro-ni-telemetria y el cerco de P08 (cambiar contrato y probablemente ADR); la notificación de escritorio exigiría revisar DEPENDENCIAS.md; (3) D1 reescrita: cita el campo `programacion` del Origen y API-nucleo-programador, y distingue el umbral de retraso (clave nueva) de `misfire_gracia_segundos` (ya existe); (4) §1 corregido: snapshot solo si hay cambio o primera toma, aviso de fallo de filtro solo con `filter_failure_notification_send` (por defecto no) y umbral 0 = avisa en cada fallo, «segunda revisión» = segundo snapshot (primer cambio tras la línea base); (5) fila de reordenación de §2 marcada como hipótesis propia. Preguntas 5 y 6 nuevas en §6 con las notas del Validador para B53/B54 (categorías de aviso antes del puerto; dónde vive la cola de reintento). Sigue: ronda 2 del Validador.
