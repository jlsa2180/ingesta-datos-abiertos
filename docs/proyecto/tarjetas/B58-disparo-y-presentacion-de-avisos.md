# B58 — Disparo y presentación de avisos

ESTADO: Backlog
TIPO: funcionalidad
FASE: F02
PRIORIDAD: 65
CUBRE: CE2, NFR5, NFR7, R1, R8
PRUEBAS: P18, P08, P10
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

- **Objetivo:** Disparar el núcleo de avisos de B54 desde las ingestas manuales y programadas, corregir la base del retraso y presentar pendientes e historial en la web local con evidencia saneada.
- **Contexto:** segunda mitad del corte de B54 aceptado por el PO el 2026-10-14; B54 ya está Hecha y fusionada. Adopta D3 de B14: el único canal de F02 es la entidad persistida más su web local, sin red ni dependencias nuevas. SUB-nucleo §CHANGE-MAP de ejecución y programación; SUB-web §CHANGE-MAP «Nueva ruta o cambio de una existente» y «Texto visible nuevo o cambiado»; SUB-catalogo §salud y saneado; SUB-config §CHANGE-MAP de i18n; API-nucleo-ejecutar-ingesta, API-nucleo-programador, INTF-nucleo-trabajos, INTF-catalogo-avisos, API-web-rutas-origenes, API-web-rutas-ejecuciones, CONTRACT-programacion-persistente, CONTRACT-error-estructura y CONTRACT-sin-texto-claro-ni-telemetria. Hoy el alta web llama a `Despachador.despachar()`, cuyo hilo resuelve el origen y llama a `ejecutar_ingesta`; el trabajo persistido llama a `ejecutar_ingesta_programada()`, que abre su conexión y delega también en `ejecutar_ingesta(..., tipo="programada")`. B53 calcula el retraso desde la última ejecución completada o `creado_en`, mientras `Programador.programar()` —también usado por `reactivar()`— crea o reemplaza el trabajo desde ahora; una pausa larga o un alta inicialmente pausada puede producir un retraso falso. `PuertoTrabajos` expone hoy `intervalo()` e `ids()`, pero no la próxima ejecución; `TrabajosApscheduler` sí puede leer `Job.next_run_time`, respaldado por `job_programado.proxima_ejecucion`. B57 ya sanea con `detalle_error_seguro` tanto el listado de orígenes como el historial y detalle de ejecuciones. B54 aporta `PuertoAvisos`, `AvisoConsulta`, `categoria_de_fallo()` y `entregar_pendientes()`; esta última absorbe el fallo del `Notificador`, no los fallos de lectura/escritura del propio puerto.
- **Ficheros:** `src/ingesta/nucleo/{ejecutor,despachador,programador,trabajos}.py`; `src/ingesta/catalogo/origenes.py` y el consumidor que derive la salud; `src/ingesta/almacenamiento/trabajos.py` solo si hace falta exponer la próxima ejecución ya persistida por `PuertoTrabajos`; consumo de `RepositorioAvisos` y ensamblado en `src/ingesta/composicion.py`; firma/rutas de `src/ingesta/web/app.py` y una plantilla de avisos nueva (el web actual tiene siete plantillas y rutas de orígenes, ejecuciones y carpetas, pero ninguna de avisos); textos en `src/ingesta/config/i18n/{es,en}.py`; `tests/unit/test_{catalogo_origenes,programador}.py`, `tests/integracion/test_{programador_persistente,puerto_avisos,web}.py` y `tests/e2e/test_{ingesta_tabla_html,historial}.py`; atlas afectado. No se prevé migración nueva: se reutiliza la columna `job_programado.proxima_ejecucion` de la migración 3 y se amplía la prueba de compatibilidad de la migración 4.
- **Criterios de aceptación:**
  1. Una regla común, ejecutada después de que `ejecutar_ingesta` haya fijado el estado final, traduce el resultado persistido a transiciones de B54 para ambos disparos reales: manual (`Despachador` → `ejecutar_ingesta`) y programado (`ejecutar_ingesta_programada` → `ejecutar_ingesta`). Registra `fallo` o `rotura_estructural` mediante `categoria_de_fallo(detalle_error)`, registra `retraso` desde la vigilancia de cadencia y cierra una sola vez las categorías abiertas al recuperarse, sin duplicar la regla entre caminos.
  2. El disparo y `entregar_pendientes()` se invocan fuera del `try`/camino que decide y persiste `ok_*` o `error`: una excepción de `PuertoAvisos`, incluida SQLite bloqueada al consultar pendientes o registrar el intento, no altera el resultado ya cerrado, no provoca un segundo cierre y no escapa como fallo de la ingesta manual o programada. Una prueba inyecta por separado fallos en `registrar_fallo`/`registrar_recuperacion`, `pendientes_de_entrega` y `registrar_intento_entrega`, y demuestra que una ingesta correcta conserva `ok_*` y una fallida conserva su `error` original.
  3. La sección web local, montada por `crear_app` mediante `PuertoAvisos` inyectado, muestra pendientes e historial persistido y enlaza cada `ejecucion_id` existente al detalle de `GET /origenes/{origen_id}/ejecuciones/{ejecucion_id}` sin revelar si una evidencia ausente pertenece a otro origen. Sobrevive al reinicio; todo texto visible nuevo usa los catálogos i18n es/en y todo detalle se vuelve a pasar por `detalle_error_seguro` al presentar. HTML, DTO de presentación y enlaces no exponen credenciales, URL con secretos ni filas de datos; pruebas de integración cubren ambos idiomas, 404 y ausencia de avisos.
  4. La base temporal de `calcular_salud` que alimenta `retrasado` y sus avisos nunca es anterior al último cambio efectivo de programación. `PuertoTrabajos` gana una consulta por id que devuelve `Job.next_run_time` como `datetime | None`; `TrabajosApscheduler` la obtiene sin SQL y la persistencia sigue siendo `job_programado.proxima_ejecucion`. Tras `Programador.programar()` o `reactivar()`, la referencia se deriva de esa próxima ejecución (por ejemplo, próxima menos cadencia), de modo que una reactivación tras una pausa superior a cadencia + umbral y la activación tardía de un origen creado en pausa no aparecen retrasadas antes de vencer la nueva ejecución esperada. Reiniciar sin cambiar el trabajo conserva la referencia. No se añade migración; si esa evidencia no basta respetando los puertos, el Desarrollador se detiene y consulta al PO.
  5. Se amplía `test_la_migracion_4_se_aplica_sobre_una_base_existente`: antes de aplicar la 4 siembra en la base v3 un destino, un origen y una ejecución cerrada; tras reabrir comprueba que los tres conservan ids y datos, y que `RepositorioAvisos.registrar_fallo(..., ejecucion_id=...)` puede abrir y consultar un aviso sobre ese origen sin modificar la ejecución.
  6. P18, con fixture HTML alterada y reloj controlado, prueba de extremo a extremo las tres categorías, deduplicación durante la misma transición, recuperación con cierre único, reactivación tras pausa larga, activación tardía, aislamiento ante persistencia de avisos bloqueada y persistencia tras reiniciar. P08 y P10 siguen en verde.
- **Decisión sobre reintentos (hallazgo 3 de B54):** límite aceptado de F02. El único canal real de esta fase es consultar la entidad persistida en la web local; `NotificadorFalso` no representa una salida operativa. `entregar_pendientes()` conserva como máximo un intento por aviso y por invocación, pero un estado `fallida` puede volver a intentarse en invocaciones sucesivas sin tope global. B58 no añade claves de `Configuracion`, cadencia ni tope sin un canal real que les dé semántica; la tarjeta que introduzca escritorio, webhook, correo u otro canal deberá definir y validar esa política bajo NFR6.
- **No-objetivos:** no cambiar la entidad, migración ni semántica de deduplicación/entrega de B54 salvo los criterios 2 y 5; no añadir notificación de escritorio, webhook, correo, cola, proceso externo, red, dependencia, reaviso, purga o silenciamiento; no añadir ahora un tope/cadencia de entrega configurable; no crear una migración para la corrección temporal sin detenerse y consultar al PO; no sustituir el panel avanzado de F04 ni cerrar automáticamente un origen.
- **Cómo probar:** `uv run pytest tests/unit/test_catalogo_origenes.py tests/unit/test_programador.py tests/integracion/test_programador_persistente.py tests/integracion/test_puerto_avisos.py tests/integracion/test_web.py tests/e2e/test_ingesta_tabla_html.py tests/e2e/test_historial.py tests/integracion/test_seguridad.py tests/unit/test_i18n.py`; ejecutar P18 con fixture alterada, reloj, SQLite real/reinicio y dobles del puerto que fallen en lectura y escritura; comprobar ambos idiomas, enlaces/404 y `detalle_error_seguro`; `make verificar test` y confirmar P08/P10 en verde.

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
