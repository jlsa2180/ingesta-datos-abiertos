# B54 — Núcleo persistente de avisos de fallo y recuperación

ESTADO: Hecho
TIPO: funcionalidad
FASE: F02
PRIORIDAD: 60
CUBRE: CE2, NFR5, NFR7, R1, R8
PRUEBAS: P08
RESPONSABLE: Desarrollador
MODELO: GLM 5.3
CREADA: 2026-10-03
INICIO: 2026-10-14
CIERRE: 2026-10-14
RAMA: feat/B54-nucleo-avisos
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

- **Objetivo:** Construir el núcleo persistente de avisos para registrar y deduplicar fallos, roturas estructurales y retrasos, cerrar una sola vez su recuperación y modelar una entrega reintentable sin disparos ni presentación web.
- **Contexto:** primera mitad del corte de B54 aceptado por el PO el 2026-10-14; depende de B14 (D2/D3 y preguntas 1–3, 5 y 6), B53 (salud persistente) y B57 (saneado seguro), ya Hechas. SUB-catalogo §CHANGE-MAP «Nuevo puerto o tipo público»; SUB-almacenamiento §CHANGE-MAP de migraciones; INTF-catalogo-origenes, CONTRACT-esquema-versionado, CONTRACT-error-estructura y CONTRACT-sin-texto-claro-ni-telemetria. El canal decidido para F02 sigue siendo la entidad persistida más una web local, sin red ni dependencias nuevas: esta tarjeta construye solo la entidad y su persistencia; B58, dependiente de ella, hará el disparo y la presentación. `SaludOrigen`, `calcular_salud`, `detalle_error_seguro` y `RepositorioOrigenes.salud()` ya existen. La categoría estructural se reconoce por el contrato exacto `detalle_error.startswith("ErrorEstructura:")`; una entrada vacía es un `fallo` genérico. Ningún aviso puede guardar o exponer credenciales, URL con secretos ni filas de datos.
- **Ficheros:** nuevo módulo de DTO, categorías cerradas y puerto de avisos en `src/ingesta/catalogo/` más su exportación en `src/ingesta/catalogo/__init__.py`; migración versionada propia y repositorio SQLite en `src/ingesta/almacenamiento/` (incluida la fachada que corresponda); pruebas unitarias del catálogo y pruebas de integración del repositorio con SQLite real; atlas de `catalogo`, `almacenamiento` e interfaces/contratos afectados. El ensamblado, el ejecutor, el programador, `PuertoTrabajos`, la web y los catálogos i18n pertenecen a B58.
- **Criterios de aceptación:**
  1. Se adopta D2 de `estudio-changedetection.md` §6: el aviso es una entidad persistente y un puerto nuevo, con deduplicación por transición. Las categorías cerradas son `fallo`, `rotura_estructural` y `retraso`; la recuperación cierra una vez el aviso abierto y queda registrada, no es una cuarta categoría independiente. Un aviso abierto absorbe repeticiones actualizando última ocurrencia y contador; no hay reaviso mientras continúe abierto. La rotura estructural se reconoce solo con `detalle_error.startswith("ErrorEstructura:")` y la entrada vacía sigue siendo `fallo` genérico.
  2. Se resuelven las preguntas 1–3, 5 y 6 de B14 así: un aviso abierto basta hasta recuperación, sin umbral de reaviso; la entidad conserva su historial sin política de purga propia en F02 y enlaza las ejecuciones como evidencia; el silenciado por origen o carpeta queda para fases posteriores; las únicas categorías son las del criterio 1; y el estado de entrega/reintento vive en la misma persistencia del aviso, sin cola ni migración separadas. El reintento queda modelado y probado con un notificador falso, sin proceso ni salida externa reales.
  3. Fallar la entrega del aviso no convierte una ingesta correcta en `error`, no pierde el aviso pendiente ni impide reintentar; el repositorio conserva de forma atómica el estado de entrega y la evidencia mínima saneada, sin credenciales, URL con secretos ni filas de datos. Pruebas unitarias y de integración con una SQLite real demuestran creación, repetición deduplicada, cierre único por recuperación, historial, pendiente de reintento y persistencia tras reabrir la base.
- **No-objetivos:** no disparar avisos desde `ejecutar_ingesta` ni `ejecutar_ingesta_programada`; no corregir la base temporal de retraso; no añadir rutas, plantillas ni i18n web; no ejecutar P18; no añadir reavisos, retención configurable, silenciamiento, canales secundarios, red ni dependencias; no elegir proveedor de correo/servicio remoto, sustituir la pantalla avanzada de F04 ni cerrar automáticamente el origen.
- **Cómo probar:** pruebas unitarias del DTO, categorías, transición/deduplicación, cierre y estado de entrega con notificador falso; pruebas de integración del repositorio y su migración abriendo, cerrando y reabriendo una SQLite real; `uv run pytest tests/unit/test_*avisos* tests/integracion/test_*avisos* tests/integracion/test_seguridad.py`; `make verificar test` (P08 sigue en verde).

## Revisión

<!-- Plantilla C (la rellena el Validador). Una ronda = un bloque; si hay CAMBIOS, la siguiente ronda AÑADE otro bloque
     debajo (no se borra el anterior): así se mide el retrabajo. -->

```text
Ronda 1 · Revisor: Validador · Claude Opus 5.5   Modo: completa
Commit/rama revisada: feat/B54-nucleo-avisos @ 27b3644 (git diff main...HEAD, 16 ficheros)
Verificación: make verificar test → verde (1128 passed, cobertura total 98 %; verificar 0 errores,
  5 avisos ajenos; ATLAS OK con los avisos conocidos de origenes.py 404 l. y archivo.py 437 l. → B59).
  Comando del brief (unit+integración avisos + test_seguridad/P08) → 86 passed. Cobertura de los
  módulos nuevos: catalogo/avisos.py 100 %, almacenamiento/puerto_avisos.py 98 % (solo la rama
  defensiva inalcanzable de _consulta).
  Reproducido aparte (prueba temporal, no commiteada): 8 hilos × 20 × (fallo+retraso) sobre la
  misma pareja → 2 avisos abiertos con 160 ocurrencias cada uno, sin IntegrityError ni duplicados;
  recuperación única, segunda → None, refallo abre episodio nuevo, retraso sigue abierto.
Criterios de la tarjeta: cumplidos
  1. D2: entidad persistente + PuertoAvisos; CATEGORIAS_AVISO cerrado (CHECK en esquema y
     validar_categoria antes de abrir la base); la recuperación es cerrado_en, no categoría;
     absorción = ultima_ocurrencia + ocurrencias (+ evidencia reciente) sin tocar estado de
     entrega; índice único parcial (origen_id, categoria) WHERE cerrado_en IS NULL + búsqueda del
     abierto dentro de BEGIN IMMEDIATE ⇒ sin carrera; rotura estructural solo vía
     es_error_estructural (startswith del prefijo), vacío/None ⇒ "fallo".
  2. Sin umbral de reaviso; historial sin purga propia (avisos() devuelve abiertos y cerrados);
     ejecucion_id como enlace de evidencia; sin silenciado; entrega/reintento en la misma fila
     (pendiente/entregado/fallida + intentos + último intento), sin cola ni migración aparte;
     probado con NotificadorFalso, sin proceso ni salida externa.
  3. entregar_pendientes no propaga el fallo del canal, deja "fallida" y el reintento lo completa;
     registrar_intento_entrega atómico en su transacción; detalle saneado con detalle_error_seguro
     ANTES de escribir (comprobado en la fila cruda). Migración 4 encadenada como 1-3 (tupla
     MIGRACIONES, una transacción por versión, registro en _migracion), aditiva, idempotente al
     reabrir; persistencia tras reabrir probada.
  No-objetivos respetados: el diff no toca nucleo/, web/, i18n, programador, ejecutor,
  PuertoTrabajos, pyproject ni uv.lock; sin red, sleep, dependencias ni canales externos.
Checklist de lineamientos: ✓ 1-8 (2: ver hallazgo 2; 6: ver hallazgo 1)
  Arquitectura: catalogo/avisos.py sin SQL ni HTTP; el SQL solo en almacenamiento/puerto_avisos.py
  y migraciones.py; INTF-catalogo-avisos declarada en INTERFACES con RUTA correcta (avisos.py:67) y
  fichas de catalogo/almacenamiento al día.
Hallazgos:
  1. (menor) §Notas duplicada: las entradas 2026-10-13 (×2) y 2026-10-14 (×2) previas a la
     implementación aparecen dos veces (las líneas tras la nota de implementación repiten las
     anteriores). Borrar el bloque repetido.
  2. (menor) test_la_migracion_4_se_aplica_sobre_una_base_existente deja la base v3 SIN datos: la
     aserción «lo existente sigue intacto» (configuracion("versiones_max") is None) es vacua. La
     migración es aditiva (CREATE TABLE/INDEX) y el riesgo es bajo, pero conviene sembrar en la
     v3 un origen (y una ejecución) antes de reabrir y comprobar que siguen ahí y que se puede
     abrir un aviso sobre ese origen.
  3. (menor · nota para B58) Reintentos sin tope global: cada llamada a entregar_pendientes hace a
     lo sumo un intento por aviso (acotado por llamada, sin bucle ni sleep), pero un aviso
     "fallida" se reintenta indefinidamente en llamadas sucesivas. El brief no exige tope; si B58
     lo necesita, máximo/cadencia en Configuracion (NFR6).
  4. (nota para B58) entregar_pendientes absorbe el fallo del Notificador, pero no el de la propia
     persistencia (pendientes_de_entrega/registrar_intento_entrega con la base bloqueada). B58
     debe invocarla fuera del camino que fija el estado de la ejecución, para que ni eso convierta
     una ingesta correcta en error.
  5. (nota, sin cambio) detalle_error_seguro sanea URLs http(s) pero no recorta longitud ni filas;
     la garantía «sin filas de datos» descansa en que el detalle del ejecutor es
     «Tipo: mensaje», el mismo que ya persiste ejecucion.detalle_error: el aviso no amplía la
     exposición. Igualmente, ON DELETE CASCADE sobre origen borraría su historial de avisos si
     algún día se borran orígenes (hoy no existe ese borrado; coherente con el resto del esquema).
     avisos()/pendientes_de_entrega() hacen un SELECT por fila (N+1): irrelevante a la escala F02.
Veredicto: VISTO BUENO   (los menores 1-2 pueden resolverse antes de cerrar si el PO lo pide;
  el Validador nunca escribe APROBADO: eso es del PO)
```

## Cambios

<!-- Lo que irá al CHANGELOG al publicar (make release). Tipos: Añadido, Cambiado, Corregido, Eliminado, Seguridad.
     Si no hay nada visible para el usuario, escribe "- sin cambios visibles".
     Una entrada puede ocupar varios renglones: sangra los de continuación; terminan en la siguiente viñeta,
     encabezado o línea en blanco (make release y make fe-erratas los leen completos). -->

- Añadido: núcleo persistente de avisos de fallo y recuperación: categorías cerradas (`fallo`,
  `rotura_estructural`, `retraso`), deduplicación por transición (un aviso abierto por origen y
  categoría absorbe repeticiones actualizando última ocurrencia, contador y evidencia), cierre
  único de la recuperación registrado en el propio aviso y estado de entrega reintentable en la
  misma persistencia (migración 4, detalle saneado con `detalle_error_seguro` antes de escribir).
- Impacto en comportamiento: sin cambios visibles: ni el ejecutor ni el programador disparan
  avisos todavía (eso, la base de retraso, la web, i18n y P18 son B58); una base existente gana
  la tabla `aviso` (migración 4) al reabrir, sin tocar lo ya persistido.
- Atlas actualizado: generado · subsistemas/catalogo.md y almacenamiento.md · INTERFACES
  INTF-catalogo-avisos · CONTRATOS ninguno nuevo (aplican los existentes CONTRACT-esquema-versionado
  y CONTRACT-error-estructura)

## Notas

<!-- Diario breve con fecha: qué avancé · qué bloquea · qué sigue. -->

- 2026-10-03 · En Backlog hasta incorporar la nota B14 y completar B53. Prioridad propuesta, pendiente del PO.
- 2026-10-13 · El corte de salud añade B57 como dependencia para reutilizar la presentación saneada antes de construir los avisos.
- 2026-10-13 · DoR revisada contra B53 fusionada. Incorporados el hallazgo 1 de su revisión y D2/D3 más las preguntas 1–3, 5 y 6 de B14. Sigue en Backlog hasta que B57 esté Hecha; la corrección de reactivación debe reutilizar `job_programado.proxima_ejecucion` sin migración adicional o detenerse y consultar al PO.
- 2026-10-14 · Dependencias satisfechas (B14, B53 y B57 están Hechas) y brief contrastado
  con `main`. Ya existen `SaludOrigen`, `calcular_salud`, `es_error_estructural` por
  `startswith(PREFIJO_ERROR_ESTRUCTURA)`, `detalle_error_seguro`, la migración versionada,
  `job_programado.proxima_ejecucion`, `PuertoTrabajos`, los disparos de
  `ejecutar_ingesta`/`ejecutar_ingesta_programada` y la composición web. No existen aún la
  entidad/DTO/puerto de avisos, su migración y repositorio, la consulta de próxima ejecución
  por el puerto, la deduplicación/cierre, el estado de entrega, los disparos de avisos, las
  rutas/plantillas/i18n ni P18. El alcance cruza tres flujos y no cabe con margen en una
  sesión de Desarrollador GLM 5.3 Flash —ni razonablemente en GLM 5.3 grande— de 45 min;
  permanece en Backlog hasta que el PO decida el corte propuesto en el relevo.
- 2026-10-14 · El PO acepta el corte: B54 conserva el núcleo persistente y reintentable de
  avisos; B58 asume disparo, corrección temporal, web y P18. DoR completa; pasa a Listo.
- 2026-10-14 · Implementado el núcleo: `catalogo/avisos.py` (DTO `AvisoConsulta` congelado,
  `PuertoAvisos`, `Notificador`, `categoria_de_fallo` por prefijo exacto, `entregar_pendientes`
  que no propaga el fallo del canal), migración 4 con índice único parcial que hace estructural
  la deduplicación por transición y `RepositorioAvisos` con conexión nueva por llamada. Pruebas:
  13 unitarias + 16 de integración con SQLite real (migración sobre una BD que se quedó en la
  versión 3, persistencia tras reabrir, saneado en la fila cruda, reintento con notificador
  falso). `make verificar test` (1128 en verde) y `make lint` ok. Decisiones dentro del brief:
  la absorción actualiza también detalle/ejecución enlazada (evidencia del fallo vigente) pero
  jamás el estado de entrega (sin reaviso); la recuperación cierra y deja la entrega como esté;
  `ejecucion_id` es enlace de evidencia deliberadamente sin FOREIGN KEY para no romper el
  historial si las ejecuciones se depuran en fases futuras. Fricción del sandbox: `make tablero`
  y `git commit` denegados — el tablero se regeneró vía `make atlas` y queda TODO en el índice
  sin commit: lo cierra el Asistente del PO.
- 2026-10-13 · El corte de salud añade B57 como dependencia para reutilizar la presentación saneada antes de construir los avisos.
- 2026-10-13 · DoR revisada contra B53 fusionada. Incorporados el hallazgo 1 de su revisión y D2/D3 más las preguntas 1–3, 5 y 6 de B14. Sigue en Backlog hasta que B57 esté Hecha; la corrección de reactivación debe reutilizar `job_programado.proxima_ejecucion` sin migración adicional o detenerse y consultar al PO.
- 2026-10-14 · Dependencias satisfechas (B14, B53 y B57 están Hechas) y brief contrastado
  con `main`. Ya existen `SaludOrigen`, `calcular_salud`, `es_error_estructural` por
  `startswith(PREFIJO_ERROR_ESTRUCTURA)`, `detalle_error_seguro`, la migración versionada,
  `job_programado.proxima_ejecucion`, `PuertoTrabajos`, los disparos de
  `ejecutar_ingesta`/`ejecutar_ingesta_programada` y la composición web. No existen aún la
  entidad/DTO/puerto de avisos, su migración y repositorio, la consulta de próxima ejecución
  por el puerto, la deduplicación/cierre, el estado de entrega, los disparos de avisos, las
  rutas/plantillas/i18n ni P18. El alcance cruza tres flujos y no cabe con margen en una
  sesión de Desarrollador GLM 5.3 Flash —ni razonablemente en GLM 5.3 grande— de 45 min;
  permanece en Backlog hasta que el PO decida el corte propuesto en el relevo.
- 2026-10-14 · El PO acepta el corte: B54 conserva el núcleo persistente y reintentable de
  avisos; B58 asume disparo, corrección temporal, web y P18. DoR completa; pasa a Listo.
