# B58 — Disparo robusto de avisos

ESTADO: Hecho
TIPO: funcionalidad
FASE: F02
PRIORIDAD: 65
CUBRE: CE2, NFR5, R1
PRUEBAS: P08
RESPONSABLE: Desarrollador
MODELO: GLM 5.3
CREADA: 2026-10-14
INICIO: 2026-10-14
CIERRE: 2026-10-14
RAMA: feat/B58-disparo-avisos
BLOQUEO: —
APROBADO: PO · 2026-10-14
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

- **Objetivo:** Disparar de forma robusta las transiciones persistentes de avisos de B54 después de las ingestas manuales y programadas, sin alterar el resultado final de la ejecución.
- **Contexto:** primera mitad del corte de B58 aceptado por el PO el 2026-10-14; depende de B54, ya Hecha y fusionada. SUB-nucleo §CHANGE-MAP de ejecución y programación; SUB-almacenamiento §CHANGE-MAP de migraciones; API-nucleo-ejecutar-ingesta, INTF-catalogo-avisos, CONTRACT-esquema-versionado, CONTRACT-error-estructura y CONTRACT-sin-texto-claro-ni-telemetria. El alta web llama a `Despachador.despachar()`, cuyo hilo resuelve el origen y llama a `ejecutar_ingesta`; el trabajo persistido llama a `ejecutar_ingesta_programada()`, que abre su conexión y delega también en `ejecutar_ingesta(..., tipo="programada")`. B54 aporta `PuertoAvisos`, `categoria_de_fallo()` y `entregar_pendientes()`; esta última absorbe el fallo del `Notificador`, no los fallos de lectura/escritura del propio puerto. La categoría `retraso` queda en B60 porque su disparo depende de la vigilancia de cadencia y de una base temporal correcta; B58 conserva las transiciones por resultado de ingesta y B61 probará juntas las tres categorías.
- **Ficheros:** `src/ingesta/nucleo/{ejecutor,despachador,programador}.py`; consumo de `RepositorioAvisos` y ensamblado en `src/ingesta/composicion.py`; pruebas unitarias o de integración de ambos disparos, `tests/integracion/test_puerto_avisos.py` y la prueba existente de migraciones; atlas de núcleo, almacenamiento e interfaces/contratos afectados. No se prevé migración nueva: solo se amplía la prueba de compatibilidad de la migración 4.
- **Criterios de aceptación:**
  1. Una regla común, ejecutada después de que `ejecutar_ingesta` haya fijado el estado final, traduce el resultado persistido a transiciones de B54 para ambos disparos reales: manual (`Despachador` → `ejecutar_ingesta`) y programado (`ejecutar_ingesta_programada` → `ejecutar_ingesta`). Registra `fallo` o `rotura_estructural` mediante `categoria_de_fallo(detalle_error)` y cierra una sola vez esas categorías abiertas al recuperarse, sin duplicar la regla entre caminos. El disparo de `retraso` pertenece a B60.
  2. El disparo y `entregar_pendientes()` se invocan fuera del `try`/camino que decide y persiste `ok_*` o `error`: una excepción de `PuertoAvisos`, incluida SQLite bloqueada al consultar pendientes o registrar el intento, no altera el resultado ya cerrado, no provoca un segundo cierre y no escapa como fallo de la ingesta manual o programada. Una prueba inyecta por separado fallos en `registrar_fallo`/`registrar_recuperacion`, `pendientes_de_entrega` y `registrar_intento_entrega`, y demuestra que una ingesta correcta conserva `ok_*` y una fallida conserva su `error` original.
  5. Se amplía `test_la_migracion_4_se_aplica_sobre_una_base_existente`: antes de aplicar la 4 siembra en la base v3 un destino, un origen y una ejecución cerrada; tras reabrir comprueba que los tres conservan ids y datos, y que `RepositorioAvisos.registrar_fallo(..., ejecucion_id=...)` puede abrir y consultar un aviso sobre ese origen sin modificar la ejecución.
- **Decisión sobre reintentos (hallazgo 3 de B54):** límite aceptado de F02. El único canal real de esta fase es consultar la entidad persistida en la web local; `NotificadorFalso` no representa una salida operativa. `entregar_pendientes()` conserva como máximo un intento por aviso y por invocación, pero un estado `fallida` puede volver a intentarse en invocaciones sucesivas sin tope global. B58 no añade claves de `Configuracion`, cadencia ni tope sin un canal real que les dé semántica; la tarjeta que introduzca escritorio, webhook, correo u otro canal deberá definir y validar esa política bajo NFR6.
- **No-objetivos:** no disparar `retraso` ni cambiar la base temporal de salud (B60); no crear rutas, plantillas ni textos web ni ejecutar P18 completo (B61); no cambiar la entidad, migración ni semántica de deduplicación/entrega de B54 salvo los criterios 2 y 5; no añadir notificación de escritorio, webhook, correo, cola, proceso externo, red, dependencia, reaviso, purga o silenciamiento; no añadir ahora un tope/cadencia de entrega configurable; no sustituir el panel avanzado de F04 ni cerrar automáticamente un origen.
- **Cómo probar:** pruebas de ambos disparos con ejecuciones correctas y fallidas; dobles de `PuertoAvisos` que fallen por separado en `registrar_fallo`, `registrar_recuperacion`, `pendientes_de_entrega` y `registrar_intento_entrega`; SQLite real para la ampliación de la migración 4; `make verificar test` y P08 en verde. B61 completa P18.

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
Ronda 1 · Revisor: Validador · Claude Opus 5.5   Modo: completa   Commit/rama revisada: 297457b (feat/B58-disparo-avisos, diff main...HEAD)
Verificación: make verificar test → verde (1160 passed, cobertura 98 %, ejecutor 100 %, ATLAS: OK,
  0 errores de seguimiento; 5 avisos ajenos a B58: diarios sin fin-dia, rama B37, ramas integradas).
  P08 (test_seguridad) incluido y en verde. No pude ejecutar una prueba de mutación (re-lanzar en
  disparar_avisos) porque el sandbox denegó crear la copia; los puntos 6-7 se apoyan en lectura del código.
Criterios de la tarjeta: cumplidos (1, 2 y 5).
  1 · Regla ÚNICA `disparar_avisos` (ejecutor.py) invocada desde Despachador._ejecutar (rama `else`,
      solo si ejecutar_ingesta devolvió) y desde ejecutar_ingesta_programada (tras el `finally` que
      cierra la conexión; si ejecutar_ingesta o repositorio.origen lanzan, no hay disparo y el error
      sube como antes). `error` → registrar_fallo(categoria_de_fallo(detalle), ejecucion_id); todo ok_*
      (RESULTADOS_EJECUCION = ok, ok_sin_cambios, ok_con_cambios, error) → registrar_recuperacion de
      fallo y rotura_estructural, idempotente en B54 (None sin abierto). `retraso` no aparece.
      Deduplicación sin reaviso: la absorción no toca estado_entrega y pendientes excluye `entregado`.
  2 · Aislamiento: TODO el trabajo del puerto (transición, categoria_de_fallo, _consulta/DTO,
      pendientes_de_entrega, registrar_intento_entrega) está dentro de un único `except Exception`
      con REGISTRO.exception (traza y ejecución id/resultado; sin detalle ni URL). No captura
      BaseException/KeyboardInterrupt. No hay segundo cierre posible: disparar_avisos no recibe el
      Repositorio de la ejecución. El error original de la ingesta ya está persistido antes y nunca se
      sustituye. Hilo del Despachador y del scheduler: no muere (no lanza). Probado en unitarias (4
      métodos × ok/error, llamada directa: si lanzara, la prueba fallaría), en el Despachador (4
      métodos, un único cierre, error original) y en el programador con RepositorioAvisos real
      (4 métodos × ok/error, una sola ejecución con su resultado).
  5 · test_la_migracion_4_se_aplica_sobre_una_base_existente siembra en v3 destino, origen y una
      ejecución cerrada `error`; tras migrar comprueba ids y datos, abre y consulta un aviso con
      ejecucion_id y verifica que la ejecución no cambia. ✓
Checklist de lineamientos: ✓ 1-8 (2, 6 y 8 con observaciones menores abajo).
  3 · evidencia saneada por detalle_error_seguro dentro de RepositorioAvisos.registrar_fallo (B54);
      el log del disparo no incluye el detalle. 4 · nucleo sin SQL/HTTP (solo importa catalogo y
      almacenamiento como antes); ensamblado en composicion.py con el MISMO RepositorioAvisos y
      NotificadorSilencioso para ambos caminos (comprobado por prueba). 5 · sin dependencias nuevas
      (pyproject/uv.lock intactos); sin red ni canal de escritorio/webhook/correo. 7 · sin valores en
      duro nuevos. Pruebas sin Internet ni sleep real (reloj falso; servidor local en composición).
Hallazgos:
  1. (menor) La prueba programada no demuestra "no escapa al scheduler": TrabajosFalsos.disparar
     traga cualquier Exception con un warning, así que la prueba seguiría verde si el disparo lanzara.
     Igual en test_despachador: el comentario "si el disparo lanzara, ya habría fallado" no se
     sostiene — una excepción en el worker queda en el Future y ThreadPoolExecutor.shutdown no la
     re-lanza. La propiedad SÍ está demostrada por test_disparo_avisos (llamada directa); basta con
     afirmar en esas dos pruebas que no hubo warning/registro de fallo del trabajo, o corregir el
     comentario.
  2. (menor) Combinaciones vacías en las pruebas parametrizadas de los disparos reales:
     en el Despachador la ingesta siempre va a `error` y el doble devuelve pendientes vacíos, así que
     `registrar_recuperacion` y `registrar_intento_entrega` nunca se alcanzan (2 de 4 casos); en el
     programador, `registrar_recuperacion`×error y `registrar_intento_entrega`×ok tampoco. La regla
     única está cubierta en la unitaria con pendientes sembrados; conviene afirmar que el método roto
     fue efectivamente invocado para que el caso no pase en vacío.
  3. (menor) Orden de transiciones frente al orden de cierre: no hay exclusión entre el Despachador
     y el trabajo programado del MISMO origen (preexistente; max_instances=1 solo serializa el
     programado). Si una ejecución `error` cierra antes que una `ok` pero su disparo corre después,
     queda un aviso abierto pese a que la última ejecución fue correcta (se corrige en la siguiente ok).
     Ventana muy estrecha y no viola los criterios; nota para B60 (que ya toca la base temporal):
     decidir con la última ejecución persistida o ignorar transiciones de ejecuciones más antiguas.
  4. (menor) entregar_pendientes concurrente desde dos hilos puede intentar dos veces el mismo
     aviso (dos `entregar` + intentos_entrega=2). Inocuo con NotificadorSilencioso; nota para la
     tarjeta que añada un canal real (sería un reaviso).
  5. (menor) Atlas INTERFACES API-nucleo-disparar-avisos: PROBADO-POR dice que test_despachador usa
     "RepositorioAvisos real" (usa un doble; el real está en test_programador); ESTADO "produccion"
     en la ficha frente a "experimental" en el índice; CONCURRENCIA "monousuario" omite que el hilo
     del Despachador y el del scheduler pueden disparar a la vez (hallazgos 3-4).
  6. (menor) Cabecera de la tarjeta: PRUEBAS lista P18 y CUBRE NFR7/R8, pero el brief asigna P18 a
     B61; ajustar para que la métrica de casos P no cuente P18 aquí.
  Observación para el PO (no es hallazgo): NotificadorSilencioso marca `entregado` sin salida alguna;
  es coherente con la decisión de reintentos de la tarjeta (el canal de F02 es la entidad persistida),
  pero B61 no podrá usar estado_entrega como "visto por el usuario".
Veredicto: VISTO BUENO
```

## Cambios

<!-- Lo que irá al CHANGELOG al publicar (make release). Tipos: Añadido, Cambiado, Corregido, Eliminado, Seguridad.
     Si no hay nada visible para el usuario, escribe "- sin cambios visibles".
     Una entrada puede ocupar varios renglones: sangra los de continuación; terminan en la siguiente viñeta,
     encabezado o línea en blanco (make release y make fe-erratas los leen completos). -->

- Añadido: disparo robusto de avisos tras cada ingesta real (manual y programada) con una
  regla única: el fallo abre o deduplica un aviso `fallo`/`rotura_estructural` según el
  detalle del error (prefijo `ErrorEstructura:`) y enlaza la ejecución como evidencia; una
  ejecución correcta cierra una sola vez los avisos abiertos; la entrega de pendientes
  corre tras la transición y ningún fallo del puerto de avisos —incluida SQLite bloqueada
  al consultar pendientes o registrar el intento— altera el resultado ya cerrado.
- Impacto en comportamiento: las ingestas manuales y programadas dejan rastro de avisos
  persistido (tabla `aviso`, migración 4 de B54; su presentación web es B61); el resultado,
  conteos y detalle de cada ejecución no cambian.
- Atlas actualizado: generado · subsistemas/nucleo.md y catalogo.md · INTERFACES
  API-nucleo-disparar-avisos · CONTRATOS ninguno nuevo (aplican los existentes
  CONTRACT-error-estructura y CONTRACT-sin-texto-claro-ni-telemetria)

## Notas

<!-- Diario breve con fecha: qué avancé · qué bloquea · qué sigue. -->

- 2026-10-26 · Decisión del PO: la carrera Despachador/programado del hallazgo 3 de la
  ronda 1 es un límite aceptado de F02 por falta de holgura de calendario. La ventana es
  muy estrecha y solo aparece si dos ejecuciones del mismo origen cierran casi a la vez y
  el disparo de la `error` corre después que el de la `ok`; puede quedar un aviso abierto
  que se corrige solo en la siguiente `ok`. B62 la corregirá en F03, fuera de la cadena de
  F02 y sin bloquear B61 ni B55.

- 2026-10-14 · Creada por decisión del PO al aceptar el corte de B54. Depende de B54 y
  permanece en Backlog; pasará a Listo cuando B54 esté Hecha.
- 2026-10-14 · B54 ya está Hecha y fusionada; brief contrastado con firmas, disparos,
  composición, rutas/plantillas e i18n actuales. Incorporados los hallazgos 2–4 de su ronda 1.
  El alcance resultante no cabe con margen en una sesión de Desarrollador GLM 5.3 grande de
  45 min: cruza la regla común y dos disparos concurrentes, aislamiento de fallos SQLite,
  referencia temporal/puerto del scheduler, web+i18n, compatibilidad de migración y P18. Se
  mantiene en Backlog hasta decisión del PO sobre el corte propuesto en el relevo; siguiente
  id confirmado por `make ids`: B60.
- 2026-10-14 · El PO acepta el corte propuesto y el límite de reintentos. B58 conserva el
  disparo robusto (criterios originales 1, 2 y 5), pasa a Listo y depende solo de B54; la
  vigilancia que genera `retraso` pasa a B60 y la web con P18 completo, a B61.
- 2026-10-14 · Implementado el corte de disparo. Regla común `disparar_avisos` en
  `ejecutor.py`, llamada DESPUÉS de cerrar la ejecución y fuera del camino que decide
  `ok_*`/`error`: el `Despachador` la invoca en el `else` de su red de seguridad y
  `ejecutar_ingesta_programada` tras cerrar la conexión de la ejecución (el puerto de
  avisos abre las suyas). Traga cualquier excepción del `PuertoAvisos` con log: resultado
  intacto, sin segundo cierre, sin escapar al scheduler. `retraso` queda fuera (B60).
  Ensamblado en `composicion.py`: el mismo `RepositorioAvisos` para ambos disparos y un
  `NotificadorSilencioso` — decisión dentro del brief: el canal real de F02 es la entidad
  persistida que la web local consulta (B61), así que «entregar» declara esa disponibilidad
  y deja el estado de entrega registrado, sin push, red ni dependencias; la tarjeta que
  añada un canal real sustituye el notificador y define su política (NFR6). Pruebas: 15
  unitarias de la regla (`test_disparo_avisos.py`), disparo manual con SQLite bloqueada
  inyectada por método (test_despachador.py), disparo programado con `RepositorioAvisos`
  real e inyección por método × resultado ok/error (test_programador.py), ensamblado real
  con alta fallida → aviso abierto, enlazado y entregado (test_composicion.py) y migración
  4 sembrada: destino, origen y ejecución cerrada conservan ids y datos y
  `registrar_fallo` abre/consulta sin tocar la ejecución (test_puerto_avisos.py, criterio
  5). `make verificar test` → 1160 en verde (98 % de cobertura; ejecutor 100 %) y
  `make lint` ok. Fricción del sandbox: `make tablero`, `git commit`, `make format` y
  `uv run ruff` directos denegados — el tablero se regeneró vía `make atlas`, el formato
  se corrigió a mano según el diff de ruff y TODO queda en el índice sin commit: lo cierra
  el Asistente del PO.
