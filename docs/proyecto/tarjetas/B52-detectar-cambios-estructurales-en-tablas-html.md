# B52 — Detectar cambios estructurales en tablas HTML

ESTADO: Hecho
TIPO: funcionalidad
FASE: F02
PRIORIDAD: 40
CUBRE: CE2, R1
PRUEBAS: P16, P01
RESPONSABLE: Desarrollador
MODELO: GLM 5.3 Flash
CREADA: 2026-10-03
INICIO: 2026-10-13
CIERRE: 2026-10-13
RAMA: feat/B52-cambios-estructurales-html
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

- **Objetivo:** Identificar un cambio de estructura de una tabla HTML como fallo de ingesta diagnosticable, sin publicar datos incompletos.
- **Contexto:** SUB-fuentes §CHANGE-MAP «Cambiar el parseo y la entrega de tabla_html»; SUB-nucleo §CHANGE-MAP «Cambiar estados finales o conteos»; INTF-nucleo-fuente, CONTRACT-tabla-html-declarativa y CONTRACT-cambios-por-hash. El parser actual rechaza tablas complejas y mapeos inválidos; esta tarjeta añade una señal estable y explicable para el monitor y las alertas de B53/B54.
- **Ficheros:** `src/ingesta/fuentes/{tabla_html,_tabla_sencilla,_config_tabla_html}.py`, `src/ingesta/nucleo/ejecutor.py` solo si hace falta conservar la categoría, `tests/integracion/test_tabla_html.py`, `tests/e2e/test_ingesta_tabla_html.py`, `tests/e2e/test_cambio_detectado.py`; atlas afectado.
- **Criterios de aceptación:**
  1. Si desaparece la tabla, el selector deja de ser único, cambian las cabeceras necesarias, aparecen celdas/filas incompatibles o el mapeo ya no se puede resolver, la ejecución termina en `error` con categoría estable `estructura` y detalle que identifica origen y causa sin copiar contenido sensible.
  2. El fallo no actualiza rutas de extracción ni publica una versión parcial; la versión vigente y los hashes anteriores siguen intactos. Una tabla válida con cambios normales de filas continúa produciendo `ok_con_cambios` cuando corresponda.
  3. P16 usa un HTML modificado en fixture para comprobar fallo, persistencia y recuperación tras restaurar la estructura; P01 sigue en verde.
- **No-objetivos:** no detectar cambios de valores como rotura de estructura, no soportar tablas complejas ni extenderlo a API/CSV en F02.
- **Cómo probar:** `uv run pytest tests/integracion/test_tabla_html.py tests/e2e/test_ingesta_tabla_html.py tests/e2e/test_cambio_detectado.py`; `make verificar test`.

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
Ronda 1 · Revisor: Validador · Claude Opus 5.5   Modo: completa   Commit/rama revisada: 558c740 (feat/B52-cambios-estructurales-html, git diff main...HEAD)
Verificación: make verificar test → verde (992 passed, cobertura 98 %, ATLAS OK, gitleaks sin fugas;
  avisos de seguimiento ajenos y archivo.py 437 líneas, ya conocido de B56). Pruebas de «Cómo probar»
  reproducidas: 84 passed. test_tabla_html: 71 casos (coincide con PROBADO-POR).
Criterios de la tarjeta: 2 y 3 cumplidos; 1 cumplido salvo el detalle de 4 causas (hallazgo 1).
  - C1: todas las causas listadas elevan ErrorEstructura (subtipo de ErrorRespuesta) y el ejecutor ya
    guarda «ErrorEstructura: …» en detalle_error (nucleo/ejecutor.py:123, sin tocar: confirmado). Sin
    contenido de celdas en ningún mensaje (solo selector, cabeceras, posiciones y recuentos).
  - C1/reintentos: el parseo ocurre en _recorrer DESPUÉS de _descargar_pagina, fuera del bucle de
    reintentos, y es_transitorio (B51) solo acepta ErrorRed y ErrorHttp 429/5xx: ErrorEstructura no se
    reintenta y la clasificación de B51/B56 no cambia.
  - C2: la validación completa (tabla_de → cabecera_de → celdas_de → seleccion_de) precede a
    _entregar_campos y al primer yield; P16 comprueba versión vigente, nº de versiones, hash_archivo,
    rutas, historial de rutas y estado de filas intactos, filas_nuevas None, y ok_con_cambios con una
    celda cambiada tras la recuperación.
  - C3: P16 (e2e, fixture con <th>País</th> renombrada) cubre fallo, persistencia y recuperación
    (ok_sin_cambios, misma versión); P01 en verde.
  - Contrato público: ErrorEstructura es aditivo en la fachada; quien capture ErrorRespuesta sigue
    funcionando; INTF-nucleo-fuente sin cambios. Arquitectura respetada (todo dentro de fuentes).
  - No-objetivos respetados: un cambio de valores sigue siendo ok_con_cambios (no rotura); spans y
    anidadas siguen rechazadas, no soportadas; json_api/archivo/ckan sin tocar.
  - Sin red (respx, robots 404 mockeado) ni sleep real.
Checklist de lineamientos: ✓ 1-8, salvo hallazgo 1 (contrato del atlas afirma algo que el código no cumple)
Hallazgos:
  1. (BLOQUEANTE) El detalle NO identifica el origen en 4 de las causas de estructura, contra C1 tal
     como lo interpreta la propia entrega. En _tabla_sencilla.py:38 (selector resuelve varios nodos
     — la causa «selector no único» del criterio), :44 (resuelve algo que no es <table>), :46 (tablas
     anidadas) y :56 (rowspan/colspan, rechazar_spans no recibe la url) el mensaje no lleva la URL,
     aunque tabla_de ya la recibe. Las Notas («para que TODO detalle identifique origen y causa»),
     §Cambios y el atlas (CONTRACT-tabla-html-declarativa: «su detalle nombra la URL del origen y la
     causa»; fuentes.md: «CONFIRMADO POR PRUEBA») lo dan por hecho, y no se sostiene. Arreglo:
     añadir «de {url}» a esos 4 mensajes (pasar url a rechazar_spans) y fijarlo con una prueba
     parametrizada que compruebe la URL en el mensaje de TODAS las causas (p. ej. ampliar
     test_un_selector_sin_tabla_unica_da_error_de_estructura y
     test_estructuras_html_fuera_del_alcance_dan_error_de_estructura con `URL in str(info.value)`).
  2. (menor) No hay prueba que fije que ErrorEstructura no se reintenta: hoy se cumple por
     construcción (parseo fuera de _pedir y es_transitorio excluye ErrorRespuesta), pero el atlas lo
     afirma como garantía. Basta con `assert es_transitorio(ErrorEstructura("x")) is False` en
     test_cortesia o `ruta.call_count == 1` en una prueba de estructura rota.
  3. (menor · nota para B53/B54) La categoría estable viaja como prefijo de texto
     «ErrorEstructura:» en detalle_error, derivado de type(error).__name__: renombrar la clase o el
     formato de _cerrar_en_error rompería en silencio el monitor y las alertas. Vale para F02, pero
     conviene que el CONTRACT diga explícitamente que ese prefijo es la señal estable (o que B53
     decida si guarda una columna `categoria`), y que B53/B54 lo consuman por ese prefijo y no por
     subcadenas del mensaje.
  4. (menor · nota para B53) Una tabla que conserva la cabecera pero pierde todas las filas de
     datos termina en `error` por la política de «entrada vacía» del ejecutor, sin el prefijo
     ErrorEstructura. No es un incumplimiento de B52 (no está en la lista del criterio), pero el
     monitor de B53 debería tratar ambos casos o decidir si la tabla vacía es cambio de estructura.
Veredicto: CAMBIOS

Ronda 2 · Revisor: Validador · Claude Sonnet 5.5   Modo: ligera   Commit revisado: 68f765e (solo ese commit, contra los hallazgos 1 y 2 de la ronda 1)
Verificación: make verificar test → verde (993 passed, ATLAS OK, gitleaks sin fugas; avisos ajenos: archivo.py 437 líneas, conocido de B56).
Hallazgos de la ronda 1:
  1. RESUELTO. Las 4 causas (selector no único, nodo que no es <table>, tablas anidadas, rowspan/colspan;
     rechazar_spans recibe ya la url) llevan «en/de {url}» en _tabla_sencilla.py:38-58. Revisadas también
     las demás causas (cabecera, filas, mapeo): todas nombran la URL, y ninguna copia contenido de celdas
     (solo selector, etiqueta, recuentos y cabeceras). Las dos pruebas parametrizadas de estructura
     (3 casos de selector + 11 de estructura HTML) comprueban `URL in str(info.value)`, lo que cubre
     todas las causas del criterio 1.
  2. RESUELTO. test_cortesia.py incluye ErrorEstructura entre los no transitorios de es_transitorio, y
     test_una_tabla_invalida_no_toca_el_catalogo comprueba `ruta.call_count == 1` (la página no se
     vuelve a pedir).
  3 y 4. Siguen como notas para B53/B54 por decisión del PO; no bloquean B52.
Regresión: sin cambios en el comportamiento salvo el texto de 4 mensajes y la firma interna de
  rechazar_spans (solo la usa _tabla_sencilla); criterios 1-3 intactos; P16 y P01 siguen en verde dentro
  de las 993 pruebas. Atlas (ARCHIVOS/SIMBOLOS) regenerado y cuadra con la nueva firma.
Veredicto: VISTO BUENO
```

## Cambios

<!-- Lo que irá al CHANGELOG al publicar (make release). Tipos: Añadido, Cambiado, Corregido, Eliminado, Seguridad.
     Si no hay nada visible para el usuario, escribe "- sin cambios visibles".
     Una entrada puede ocupar varios renglones: sangra los de continuación; terminan en la siguiente viñeta,
     encabezado o línea en blanco (make release y make fe-erratas los leen completos). -->

- Añadido: los cambios de estructura de una tabla HTML —tabla ausente, selector no único,
  cabeceras necesarias cambiadas, celdas o filas incompatibles, mapeo no resoluble— terminan
  la ejecución en `error` con la categoría estable `ErrorEstructura` (subtipo de
  `ErrorRespuesta`, no transitoria: la política de reintentos no la reintenta) y un detalle
  que identifica origen (URL) y causa sin copiar contenido de celdas.
- Impacto en comportamiento: las ingestas `tabla_html` con la estructura alterada siguen
  terminando en `error` como antes, pero el detalle de la ejecución encabeza ahora con
  `ErrorEstructura:` en vez de `ErrorRespuesta:`, señal que el monitor y las alertas de
  B53/B54 pueden distinguir. La versión vigente, el mapeo y el estado de filas quedan
  intactos y, restaurada la estructura, la ingesta recupera (P16); una tabla válida con
  cambios normales de filas sigue dando `ok_con_cambios`. Los demás conectores no cambian;
  `nucleo/ejecutor.py` ni se toca: ya guardaba «Tipo: mensaje» y conserva la categoría.
- Atlas actualizado: generado (`make atlas`) · subsistemas/fuentes.md · CONTRATOS
  CONTRACT-tabla-html-declarativa · INTERFACES INTF-nucleo-fuente sin cambios · ninguno más

## Notas

<!-- Diario breve con fecha: qué avancé · qué bloquea · qué sigue. -->

- 2026-10-03 · Puede avanzar en paralelo con B50 antes de B53/B54. Prioridad propuesta, pendiente del PO.
- 2026-10-13 · Contraste brief (2026-10-03) ↔ código con B50/B51/B56 ya en main: los fallos
  de estructura ya se elevaban en `_tabla_sencilla.py` ANTES de entregar el mapeo al
  catálogo y `es_transitorio` (B51) ya los excluía del reintento, así que la categoría
  estable no exigió tocar `nucleo/ejecutor.py` (guarda `type(error).__name__: mensaje`) ni
  el esquema. Implementación: `ErrorEstructura` en `_config_tabla_html.py`, elevada por
  `_tabla_sencilla.py` en todos los fallos de estructura; el HTML no UTF-8 sigue siendo
  `ErrorRespuesta` (cambió la codificación, no la tabla; prueba de frontera añadida). Para
  que TODO detalle identifique origen y causa, `cabecera_de`/`celdas_de`/`seleccion_de`
  reciben ahora la URL del origen (solo las usa `tabla_html.py`). P16 en e2e con fixture
  alterada (fallo con categoría, versión/mapeo/estado intactos, recuperación y
  `ok_con_cambios` con cambios normales); P01 en verde. ⚠️ El sandbox impidió `make
  tablero` y `git commit`: quedan para el Asistente del PO (patrón de B56).
- 2026-10-13 · Ronda 2: corregidos solo los hallazgos 1 y 2 de §Revisión. (1) Las 4
  causas que no nombraban el origen (`_tabla_sencilla.py`: selector no único, no
  `<table>`, anidadas y rowspan/colspan — `rechazar_spans` recibe ahora la url) llevan
  «en/de {url}» como las demás, sin contenido de celdas; fijado con `URL in
  str(info.value)` en las dos pruebas parametrizadas de estructura. (2) `ErrorEstructura`
  en la lista de no transitorios de `test_cortesia.py` y `ruta.call_count == 1` en la
  prueba de tabla inválida. Los hallazgos 3 y 4 quedan como notas para B53/B54.
  `make verificar test` (993 passed, cobertura 98 %) y `make lint` en verde; `make atlas`
  regenerado (firma de `rechazar_spans`).
