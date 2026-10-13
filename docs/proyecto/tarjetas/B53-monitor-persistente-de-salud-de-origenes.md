# B53 — Monitor persistente de salud de orígenes

ESTADO: Hecho
TIPO: funcionalidad
FASE: F02
PRIORIDAD: 50
CUBRE: CE2, NFR7, R1, R8
PRUEBAS: —
RESPONSABLE: Desarrollador
MODELO: GLM 5.3 Flash
CREADA: 2026-10-03
INICIO: 2026-10-13
CIERRE: 2026-10-13
RAMA: feat/B53-nucleo-salud
BLOQUEO: —
APROBADO: PO · 2026-10-13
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

- **Objetivo:** Proveer un núcleo de salud fiable y persistente por origen, capaz de distinguir fallos y ejecuciones programadas omitidas sin depender de la web, memoria ni logs.
- **Contexto:** depende de B14, B52 y B56, ya Hechas. SUB-catalogo §`calcular_estado_origen` y su CHANGE-MAP «Cambiar la derivación del estado de un origen»; SUB-almacenamiento §CHANGE-MAP de consultas (no de migraciones para este alcance); SUB-nucleo §programación; INTF-catalogo-origenes, API-almacenamiento-repositorio, API-nucleo-programador y CONTRACT-programacion-persistente. El código actual ya persiste `origen.creado_en`, `programacion_activa` y `frecuencia`; cada ejecución conserva inicio, fin, resultado y `detalle_error`; `job_programado` conserva la próxima ejecución. `RepositorioOrigenes` solo expone hoy el estado resumido de la última ejecución completada. Falta un DTO de salud y derivar/exponer última ejecución completada, cadencia y retraso. `definicion-tecnica.md` §Modelo de datos (`estado_salud`, `ultimo_error`) y R8 exigen distinguir un anfitrión dormido de una fuente sana. La presentación y el saneado del error quedan en B57, dependiente de esta tarjeta.
- **Ficheros:** `src/ingesta/catalogo/{origenes,__init__}.py`; `src/ingesta/almacenamiento/{puerto_origenes,repositorio}.py` solo para ampliar consultas sobre evidencia existente (**sin migración prevista**); `src/ingesta/config/{limites,__init__}.py`; `src/ingesta/composicion.py` solo si el puerto necesita reloj/configuración inyectados; pruebas `tests/unit/{test_catalogo_origenes,test_configuracion}.py` y la cobertura de integración de `RepositorioOrigenes` en `tests/integracion/test_web.py`; atlas afectado. `nucleo/programador.py` se inspecciona para respetar su contrato, pero no se modifica salvo que una prueba demuestre que la evidencia persistida es insuficiente; en ese caso, detener y consultar antes de añadir migración.
- **Criterios de aceptación:**
  1. Un DTO inmutable de salud expone la evidencia necesaria para presentar inicio y resultado de la última ejecución completada, último error, frecuencia configurada y cadencia esperada. El cálculo puro distingue `nunca_ejecutado`, `ok`, `ok_con_cambios`, `error`, `pausado` y `retrasado`; una ejecución abierta no sustituye ni completa la última evidencia y la ausencia de ejecuciones nunca equivale a éxito.
  2. Se adopta D1 de `estudio-changedetection.md` §6: para un origen activo, el retraso se deriva con reloj inyectable de la evidencia persistida (última ejecución completada; `creado_en` si nunca se ejecutó), la frecuencia del origen y una clave nueva `umbral_retraso_segundos` de `Configuracion`. Es distinta de `misfire_gracia_segundos`, que solo gobierna el margen del disparo de APScheduler. El estado se reproduce tras cerrar y reabrir la aplicación, sin memoria ni logs y sin migración nueva; si la evidencia actual no basta, la implementación se detiene y solicita al PO una tarjeta de migración.
  3. Se adopta como contrato de F02 el prefijo exacto `ErrorEstructura:` al inicio de `detalle_error`, generado por `_cerrar_en_error` a partir de `ErrorEstructura`; B53 y B54 lo consumen con `startswith("ErrorEstructura:")`, nunca por subcadenas. Renombrar la clase o cambiar ese formato exige actualizar el contrato y sus consumidores. Una tabla que conserva la cabecera y pierde todas las filas **no** cuenta como cambio de estructura: conserva el error genérico de entrada vacía y no recibe esa categoría.
- **No-objetivos:** no presentar la salud ni sanear `detalle_error` (B57); no publicar ni enviar alertas (B54); no resolver D2/D3 ni las preguntas 1-3 y 5-6 de B14, que pertenecen al modelo/canal de avisos de B54; no reprogramar automáticamente un origen fallido; no guardar una columna de categoría ni modificar el detalle histórico persistido.
- **Cómo probar:** `uv run pytest tests/unit/test_catalogo_origenes.py tests/unit/test_configuracion.py tests/integracion/test_web.py`; `make verificar test`.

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
Ronda 1 · Revisor: Validador · Claude Opus 5.5   Modo: completa   Commit/rama revisada: ac339d5 (feat/B53-nucleo-salud, diff main...HEAD)
Verificación: make verificar test → verde (1046 passed, cobertura 98 %, ATLAS OK; solo avisos
  ajenos: diarios sin fin-dia, ramas integradas, archivo.py 437 líneas = nota 4 de B56)
Criterios de la tarjeta: cumplidos (1, 2 y 3)
  1. SaludOrigen frozen; calcular_salud pura distingue los 6 estados; sin completada todo es
     None y el estado es nunca_ejecutado (o retrasado), nunca ok; una evidencia sin resultado
     se descarta entera (iniciada/terminada/detalle) y salud() usa ultima_ejecucion_completada
     (resultado IS NOT NULL), así que una abierta no sustituye ni completa la última.
  2. Reloj inyectado (repo.ahora / ahora=), base = iniciada de la última completada o
     creado_en, cadencia de origen.frecuencia, clave propia umbral_retraso_segundos (≠
     misfire_gracia_segundos, probado). Sin migración ni estado en memoria; la prueba de
     reapertura reproduce el mismo DTO.
  3. es_error_estructural = startswith(PREFIJO_ERROR_ESTRUCTURA); pruebas de subcadena
     interior, prefijo pegado, minúsculas, entrada vacía y None. CONTRACT-error-estructura
     añadido con rutas/líneas correctas (origenes.py:32/157/211, ejecutor.py:116,
     _config_tabla_html.py:31).
  No-objetivos respetados: sin cambios en web/, i18n, nucleo/ (programador intacto),
  catalogo/ejecuciones.py ni migraciones; sin columna de categoría; detalle histórico intacto.
Checklist de lineamientos: ✓ 1-8 (catálogo sin SQL ni HTTP, solo stdlib; SQL solo en
  almacenamiento; NFR6: leer_umbral_retraso con entero_positivo, sin valor por defecto, siembra
  en _CONFIGURACION_INICIAL como B51/B56 y error que nombra la clave; pruebas sin red ni sleep,
  con reloj falso; atlas, INTERFACES y glosario coherentes)
Valoración del umbral sembrado (3600 s): razonable como valor inicial —absorbe un misfire, un
  reinicio corto o una ejecución larga sin falsos positivos— y está en Configuracion, no en
  código. Es absoluto: con la frecuencia mínima (60 s) tolera 60 cadencias; con la máxima
  (86400 s), un 4 %. Si el PO quiere un umbral proporcional, es otra tarjeta.
Decisiones del Desarrollador que debe ratificar el PO (las doy por técnicamente correctas y
  probadas): (a) retrasado precede al resultado obsoleto y conserva resultado/detalle íntegros
  en el DTO; (b) límite estricto: retraso > cadencia + umbral (igualar no es retraso; probado
  en el borde); (c) pausado gana y no deriva retraso (retraso_segundos=None); (d) frecuencia no
  derivable = sin cadencia, sin excepción (ver hallazgo 2); (e) calcular_estado_origen intacto
  para B23.
Hallazgos:
  1. (menor · decisión del PO / nota para B54) Falso «retrasado» tras reactivar o reprogramar.
     programar()/reactivar() sustituyen el trabajo y recalculan la próxima ejecución desde
     ahora (programador.py:200), pero calcular_salud sigue midiendo desde la iniciada de la
     última completada. Un origen pausado más de cadencia+umbral que se reactiva aparece
     retrasado nada más reactivarse y sigue así hasta su primera ejecución, que puede tardar
     una cadencia entera (hasta 86400 s). Lo mismo ocurre con un origen creado en pausa y
     activado después, porque la base es creado_en. Cumple D1 y el criterio 2 tal como están
     escritos, así que no bloquea B53, pero B54 abriría un aviso falso. Opciones para el PO:
     aceptarlo y documentarlo, o pedir en B54 (o en una tarjeta propia) una base que no sea
     anterior al último cambio de programación (job_programado/próxima ejecución), sin migrar
     si basta la evidencia existente.
  2. (menor) cadencia_segundos usa int() a pelo, que acepta «+60», « 60», «6_0» y dígitos
     Unicode («٦٠»). El programador los rechaza con entero_positivo/_DECIMAL y los descarta en
     la reconciliación, así que la salud derivaría una cadencia de un origen que no se
     programa, en contra del docstring («no canónica → None») y de la decisión (d). Solo se
     llega ahí escribiendo la BD a mano, porque programar() canoniza. Arreglo: aplicar la
     misma regla canónica (p. ej. _DECIMAL.fullmatch, o capturar ErrorConfiguracion de
     entero_positivo) y añadir esos casos al parametrize. Comprobado leyendo
     limites.py:34-50: el sandbox no me dejó ejecutar `uv run python`.
  3. (menor · nota para B57) salud() existe en RepositorioOrigenes pero no en el Protocol
     PuertoOrigenes (origenes.py:111-113; INTF-catalogo-origenes solo lista listar y
     dar_de_alta). La web solo habla con catalogo, así que B57 tendrá que añadir
     `salud() -> list[SaludOrigen]` al Protocol e INTERFACES; también puede hacerse aquí.
  4. (menor, cosmético) Nombres de prueba: «derivabla» por «derivable»
     (test_sin_cadencia_derivabla_…) y «test_paused_gana_…» mezcla inglés en el vocabulario
     del glosario.
Veredicto: VISTO BUENO   (los hallazgos 1-4 son menores; el 1 es decisión del PO, 2-4 se
  pueden corregir aquí o en B57/B54. El Validador nunca escribe APROBADO: eso es del PO)
```

## Cambios

<!-- Lo que irá al CHANGELOG al publicar (make release). Tipos: Añadido, Cambiado, Corregido, Eliminado, Seguridad.
     Si no hay nada visible para el usuario, escribe "- sin cambios visibles".
     Una entrada puede ocupar varios renglones: sangra los de continuación; terminan en la siguiente viñeta,
     encabezado o línea en blanco (make release y make fe-erratas los leen completos). -->

- Añadido: núcleo de salud persistente de orígenes (B53): en `catalogo.origenes`, el DTO
  congelado `SaludOrigen` y el cálculo puro `calcular_salud` con reloj y umbral inyectados
  (D1 del estudio), los estados `ESTADOS_SALUD` (los cinco del listado más `retrasado`) y
  los auxiliares `cadencia_segundos`, `es_error_estructural` y `PREFIJO_ERROR_ESTRUCTURA`;
  en `almacenamiento`, `RepositorioOrigenes.salud()` lo deriva para todos los orígenes
  solo de evidencia persistida (última ejecución completada, `creado_en`, programación y
  frecuencia), sin migración.
- Añadido: clave de `Configuracion` `umbral_retraso_segundos` (`config.leer_umbral_retraso`,
  `entero_positivo`), distinta de `misfire_gracia_segundos`, sembrada por la composición
  (3600 s) como las claves de B51/B56.
- Impacto en comportamiento: ninguno visible aún: `listar()` y la web no cambian (la
  presentación y el saneado de `detalle_error` son B57); no se toca `nucleo/programador.py`.
  El reconocimiento de la rotura estructural por el prefijo exacto `ErrorEstructura:` —
  con la entrada vacía fuera de la categoría — queda documentado como contrato de F02
  (CONTRACT-error-estructura) para B53 y B54.
- Atlas actualizado: generado · subsistemas/catalogo.md, subsistemas/almacenamiento.md,
  subsistemas/config.md · INTERFACES INTF-catalogo-origenes · CONTRATOS
  CONTRACT-error-estructura · glosario (estado `retrasado`)

## Notas

<!-- Diario breve con fecha: qué avancé · qué bloquea · qué sigue. -->

- 2026-10-03 · En Backlog hasta cerrar B14 y concretar su decisión sobre monitor. Prioridad propuesta, pendiente del PO.
- 2026-10-12 · El corte de B51 añade B56 como dependencia para disponer de categorías seguras de error antes de construir la salud persistente.
- 2026-10-13 · Contraste con `main`: no se prevé migración. Ya existen la programación y fecha de alta del origen, el historial de ejecuciones con error y el trabajo con próxima ejecución; falta el DTO/cálculo de salud, el umbral, el saneado y la presentación. Decisiones incorporadas: D1 se adopta con clave propia; `ErrorEstructura:` es señal contractual por prefijo exacto; una tabla sin filas no es rotura estructural; la URL/query se sanea al presentar, con prueba de token. D2/D3 y las preguntas de avisos quedan para B54.
- 2026-10-13 · **Estimación:** el alcance cruza catálogo, almacenamiento, configuración, web/i18n, composición, atlas y P17; no cabe con margen en una sesión de Desarrollador GLM 5.3 Flash de 45 min. Se deja en Backlog para que el PO decida este corte: (1) conservar B53 para el núcleo de salud —DTO y cálculo puro, clave `umbral_retraso_segundos`, ampliación de `RepositorioOrigenes` sobre datos existentes, reloj/configuración inyectados y pruebas unitarias/integración, sin web—; (2) crear con el siguiente ID de `make ids` una tarjeta dependiente de B53 para presentación segura —saneado de URL/query, web, i18n es/en, composición y P17 e2e/reinicio—. La primera tocaría `catalogo/origenes.py`, `almacenamiento/puerto_origenes.py`, `config/{limites,__init__}.py`, composición solo para inyección y sus pruebas; la segunda, `catalogo/ejecuciones.py` si aloja el saneado, `web/{app.py,plantillas/origenes_lista.html}`, i18n, composición y pruebas web/e2e. Ambas actualizan atlas; la segunda depende de la primera y B54 depende de ambas.
- 2026-10-13 · El PO acepta el corte propuesto: B53 queda como núcleo de salud sin web, pasa a Listo y B57 recoge la presentación segura.
- 2026-10-13 · Implementado el núcleo de salud sin web. La evidencia persistida BASTÓ (no
  hay migración): la prueba de cierre y reapertura de la SQLite reproduce el mismo
  `SaludOrigen` (criterio 2). Decisiones propias del Desarrollador que el Validador/PO
  deben revisar: (1) `retrasado` precede al resultado obsoleto — lo más fresco de un
  origen activo vencido es que la cadencia no se cumple —, y el último resultado y
  detalle quedan íntegros en el DTO para B57; (2) el límite es estricto: igualar
  `cadencia + umbral` no es retraso, un segundo más sí; (3) `pausado` conserva su
  precedencia y no deriva retraso (D1 dice «para un origen activo»); (4) una frecuencia
  no canónica no explota: `cadencia_segundos` la trata como sin cadencia (la
  reconciliación del programador ya la descarta); (5) `calcular_estado_origen` queda
  intacto con sus cinco estados para el listado de B23 — así la web no cambia hasta B57.
  Sigue: B57 (presentación segura) y B54 (avisos, consumirá `es_error_estructural`).
  Fricción: el sandbox bloqueó `make tablero` y `ruff format` directos; el tablero
  quedó regenerado vía `make atlas` y el formato se aplicó a mano según lo que pide el
  formateador.
