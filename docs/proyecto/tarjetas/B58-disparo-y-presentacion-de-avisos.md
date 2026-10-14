# B58 — Disparo robusto de avisos

ESTADO: Listo
TIPO: funcionalidad
FASE: F02
PRIORIDAD: 65
CUBRE: CE2, NFR5, NFR7, R1, R8
PRUEBAS: P18, P08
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
