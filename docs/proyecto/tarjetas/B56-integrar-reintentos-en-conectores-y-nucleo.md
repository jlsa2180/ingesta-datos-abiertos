# B56 — Integrar reintentos en conectores y núcleo

ESTADO: Hecho
TIPO: funcionalidad
FASE: F02
PRIORIDAD: 45
CUBRE: CE2, NFR4, R2
PRUEBAS: P15, P07
RESPONSABLE: Desarrollador
MODELO: GLM 5.3
CREADA: 2026-10-12
INICIO: 2026-10-12
CIERRE: 2026-10-12
RAMA: feat/B56-integrar-reintentos
BLOQUEO: —
APROBADO: PO · 2026-10-12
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

- **Objetivo:** Integrar la política común de B51 en los cuatro conectores HTTP y conservar en el núcleo un único resultado seguro tanto al recuperarse como al agotarse los intentos.
- **Contexto:** depende de B51, ya Hecha. Segunda mitad del corte decidido por el PO el 2026-10-12; SUB-fuentes §CHANGE-MAP de peticiones JSON API, archivo, CKAN y tabla HTML; SUB-nucleo §CHANGE-MAP de estados finales; INTF-nucleo-fuente, API-nucleo-ejecutar-ingesta, CONTRACT-cambios-por-hash y CONTRACT-publicacion-atomica. Cada petición, incluidas CKAN y la descarga delegada a archivo, debe usar la misma `CortesiaPorDominio`; el núcleo no ejecuta reintentos ni conoce HTTP. El presupuesto de B51 acota solo la suma de esperas de reintento (backoff o `Retry-After`), no las esperas de cortesía de B50.
- **Ficheros:** `src/ingesta/fuentes/{_reintentos,json_api,archivo,ckan,tabla_html}.py`, `src/ingesta/composicion.py`, `tests/integracion/test_{json_api,archivo,ckan,tabla_html}.py`, `tests/e2e/test_cambio_detectado.py`, `tests/integracion/test_transaccion.py`; `src/ingesta/nucleo/ejecutor.py` solo si es imprescindible para conservar una categoría segura en `detalle_error`; atlas afectado.
- **Criterios de aceptación:**
  1. Un intento finalmente correcto produce una sola ejecución y publicación; si se agotan los intentos, queda una ejecución `error` con categoría y último motivo seguros, sin conteos parciales ni alteración de la versión vigente. Fallar un origen no detiene otros.
  2. P15 cubre recuperación, agotamiento y no reintento en los cuatro conectores, incluida la cadena CKAN → archivo; P07 sigue en verde.
  3. La composición siembra y lee las cuatro claves `reintentos_default`, `reintento_base_segundos`, `reintento_tope_segundos` y `reintento_presupuesto_segundos`, y construye una única `PoliticaReintentos` compartida. Cada `raise ErrorHttp` de los cuatro conectores rellena `estado` y `retry_after` desde la respuesta (ausente si no hay cabecera), de modo que la política pueda clasificar el fallo y respetar un `Retry-After` válido; una prueba de composición verifica que ninguna clave falta al arrancar.
  4. `_espera_de` evita calcular sin cota `self._base * (2**intento)`: acota el exponente antes de exponenciar (o aplica un cálculo equivalente seguro) para que cualquier recuento válido de reintentos, incluidos valores superiores a 1023, no lance `OverflowError` y siga devolviendo una espera limitada por el tope y el presupuesto. Una prueba cubre ese recuento extremo sin esperas reales.
  5. Las pruebas distinguen el presupuesto de reintentos de la cortesía: agotarlo deja en cero las esperas de reintento restantes, pero no elimina los turnos de cortesía. Por tanto, el presupuesto no es un límite del tiempo total de la ejecución, que además incluye cortesía, duración de cada petición y procesamiento; se verifica con reloj/espera falsos.
- **No-objetivos:** no reintentar escrituras de destino ni duplicar ejecuciones programadas; no redefinir la clasificación, la configuración ni el cálculo de esperas de B51; no probar contra Internet.
- **Cómo probar:** `uv run pytest tests/integracion/test_json_api.py tests/integracion/test_archivo.py tests/integracion/test_ckan.py tests/integracion/test_tabla_html.py tests/e2e/test_cambio_detectado.py tests/integracion/test_transaccion.py`; `make verificar test`.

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
Ronda 1 · Revisor: Validador · Claude Opus 5.5   Modo: completa   Commit/rama revisada: be4a723 (feat/B56-integrar-reintentos)
Verificación: make verificar test → verde (982 passed; ATLAS OK con 1 aviso: archivo.py 437 líneas;
  lint OK; 0 errores de seguimiento). Repetido con --durations: ninguna prueba nueva duerme de verdad
  (las dos más lentas, 1,0 s y 0,5 s, son cortesía real de B50 en pruebas previas, no de B56).
Criterios de la tarjeta:
  1. cumplido en código: con política, el reintento ocurre DENTRO de leer() y el núcleo ve una
     lectura (una ejecución, una versión); agotado, la política eleva el último error tal cual y
     ejecutor.py (intacto) deja `error` con "Tipo: mensaje", sin conteos ni cambio de vigente; otro
     origen sigue. P15 e2e lo prueba con fuentes falsas sobre la política real (ver hallazgo 5).
  2. cumplido: recuperación/agotamiento/404 en los cuatro conectores, robots transitorio, Retry-After,
     ErrorTamano sin reintento, cadena CKAN → archivo (resolución y descarga delegada). P07 verde.
  3. cumplido: siembra (solo claves ausentes: instalaciones existentes también arrancan), lectura con
     validación de config/limites.py, UNA PoliticaReintentos para despachador y programador; los 5
     `raise ErrorHttp` de fuentes rellenan estado y retry_after (rg). Prueba de claves sembradas OK.
  4. cumplido para todo valor que la composición admite: serie precalculada e índice acotado; prueba
     con 2000 reintentos sin OverflowError ni esperas reales (ver hallazgo 3 para base ≤ 0).
  5. cumplido: test_agotar_el_presupuesto_no_elimina_los_turnos_de_cortesia ([2.0, 1.0, 0.5]).
  Sin doble espera: con política el conector NO llama a esperar_turno; la política reserva turno en
  cada intento con la cortesía que lleva dentro. Robots: _robots.py y la regla 404→permite / 200 con
  Disallow→ErrorRobots no cambian; un robots 5xx agotado sigue abortando con ErrorHttp; ErrorRobots no
  es transitorio. No encuentro relajación alguna de robots.txt (no localicé en el diff el "robots
  permisivo corregido al vuelo" que cita el relevo: no hay cambio en esa lógica).
  No-objetivos respetados: no se tocan destinos, programación ni la clasificación/cálculo de B51
  (salvo la guarda del criterio 4); sin red en pruebas.
Checklist de lineamientos: ✓ 1, 3, 5, 6, 7 | hallazgo en 2 (h1), 4 (h4), 8 (h2)
Hallazgos:
  1. (BLOQUEANTE) tests/integracion/test_tabla_html.py: el bloque nuevo de B56 se insertó DENTRO de
     test_el_limite_por_content_length_y_por_chunks_cubre_robots_y_pagina. Su cola (chunks sin
     Content-Length fiable con ClienteFalso y "el límite justo se acepta") quedó pegada al final de
     test_un_retry_after_valido_del_429_en_la_pagina_se_respeta. Las aserciones aún se ejecutan, pero
     la prueba del límite ya no prueba los chunks que nombra y la de Retry-After mezcla otro caso: un
     fallo en una oculta la otra y el CHANGE-MAP de tabla_html apunta a una prueba que ya no cubre lo
     que dice. Devolver esas líneas a su prueba original (comparar con main) sin tocar las de B56.
  2. (menor) Atlas desfasado: docs/atlas/subsistemas/fuentes.md §CHANGE-MAP, filas "Cambiar los
     límites y la cortesía de tabla_html" y "Cambiar la cortesía por dominio compartida (B50)", siguen
     citando `tabla_html.py (_esperar_turno)`, que B56 eliminó (ahora `_pedir`).
  3. (menor) _reintentos.py __init__: el bucle `while esperas[-1] < self._tope` no termina si
     base_segundos ≤ 0 (0·2 = 0 y un negativo se aleja hacia −inf): bucle infinito con memoria sin
     límite en vez de un error. La composición no lo alcanza (numero_positivo rechaza 0, negativos y
     no finitos), pero PoliticaReintentos es pública en la fachada de `fuentes`. Basta validar base y
     tope > 0 y finitos en el constructor con ErrorConfiguracion (como ya hace con reintentos_defecto)
     o cortar la serie por longitud. Análisis de código; no pude ejecutar la sonda (sin permiso para
     scripts sueltos).
  4. (menor) `_pedir` está copiado idéntico en json_api, archivo y tabla_html (y en línea en ckan) y
     los tres conectores leen el atributo privado `reintentos._cortesia`; si llegan `cortesia` y
     `reintentos` distintos, la cortesía inyectada se ignora en silencio. Un helper común en
     `_reintentos.py` (p. ej. `PoliticaReintentos.cortesia` pública + `pedir_con(...)`) quitaría la
     duplicación y bajaría archivo.py de 400 líneas. Sobre el aviso de 437 líneas: NO exige partirlo
     en esta tarjeta (es aviso, ATLAS OK, y el crecimiento es de B56 por el cierre de la descarga);
     queda como nota para una tarjeta técnica, idealmente junto a este helper.
  5. (menor) "Motivo seguro": P15 e2e solo lo comprueba con un mensaje falso de FuenteAgotada; los
     mensajes reales de los conectores incluyen la URL (json_api usa `respuesta.request.url`, con la
     query). No es regresión de B56 (mensajes previos, sin autenticación en F02 y tabla_html rechaza
     userinfo), pero si un origen pusiera un token en `parametros` acabaría en detalle_error. Nota
     para B53 (monitor de salud) o una tarjeta de seguridad: sanear URL/query en el detalle.
  6. (menor) test_composicion no prueba que construir_app arme la política CON los valores de
     Configuracion (la prueba de "compartida" construye la política a mano y llama a construir_fuente).
     Lo confirma la lectura del código; una prueba que cambie p. ej. reintentos_default en la BD y lo
     observe en el conector cerraría el hueco.
Veredicto: CAMBIOS (solo por el hallazgo 1; 2 y 3 conviene resolverlos en la misma ronda por ser de
  minutos; 4-6 pueden quedar como notas a decisión del PO)
```

```text
Ronda 2 · Revisor: Validador · Claude Sonnet 5.5   Modo: ligera   Commit/rama revisada: 51c9c7f (sobre 43203df)
Verificación: make verificar test → verde (990 passed; ATLAS OK con el mismo aviso de archivo.py 437 líneas,
  ya señalado en la ronda 1; seguimiento 0 errores; gitleaks sin secretos).
Hallazgos de la ronda 1 revisados:
  1. RESUELTO. `git diff main...HEAD` sobre tests/integracion/test_tabla_html.py son solo adiciones
     (import de PoliticaReintentos + bloque B56). La cola (chunks sin Content-Length fiable y "límite justo")
     vuelve a test_el_limite_por_content_length_y_por_chunks_cubre_robots_y_pagina; el bloque B56 queda
     íntegro y la prueba de Retry-After termina en su propia aserción.
  2. RESUELTO. `rg _esperar_turno docs/atlas` → sin resultados.
  3. RESUELTO. `_segundos_validado` rechaza bool, no numéricos, ≤ 0, inf y nan con ErrorConfiguracion que
     nombra la clave, y se ejecuta antes de calcular la serie (el bucle ya no puede ser infinito). 7 casos
     unitarios (base 0/-0.5/inf/nan; tope 0/-1/inf) con match en el nombre de la clave.
  6. RESUELTO. test_construir_app_arma_la_politica_con_los_valores_guardados siembra con un primer
     construir_app, sube reintentos_default a 3 en la BD, reconstruye la app y da de alta contra un servidor
     real que falla 3 veces con 503: exige 4 peticiones y ejecución ok_con_cambios. Con el valor sembrado (2)
     acabaría en error, así que la prueba solo pasa si la política sale de Configuracion. Sin esperas
     largas (base 0,01 y cortesía sin espera).
  4 y 5: quedan como notas por decisión del PO (4 → tarjeta técnica con helper común en _reintentos.py,
  junto al aviso de tamaño de archivo.py; 5 → B53 o tarjeta de seguridad).
Criterios 1-5 de B56: sin regresión. El fix solo añade validación en el constructor de la política y pruebas;
  los valores válidos de la composición se comportan igual y no se toca ejecutor.py ni la lógica de robots.
Checklist de lineamientos: ✓ 1-8 en lo revisado (los puntos de la ronda 1 que motivaron hallazgo, 2/4/8, quedan
  cerrados para h1 y h2; h4 sigue como nota).
Hallazgos nuevos: Ninguno
Veredicto: VISTO BUENO   (el Validador nunca escribe APROBADO: eso es del PO)
```

## Cambios

<!-- Lo que irá al CHANGELOG al publicar (make release). Tipos: Añadido, Cambiado, Corregido, Eliminado, Seguridad.
     Si no hay nada visible para el usuario, escribe "- sin cambios visibles".
     Una entrada puede ocupar varios renglones: sangra los de continuación; terminan en la siguiente viñeta,
     encabezado o línea en blanco (make release y make fe-erratas los leen completos). -->

- Añadido: los cuatro conectores HTTP (json_api, archivo, ckan —incluida la descarga delegada—
  y tabla_html, robots y página) reintentan sus fallos transitorios (timeout, conexión y
  HTTP 429/5xx) con backoff exponencial acotado por tope y presupuesto, respetando un
  `Retry-After` válido en 429/503; los reintentos se configuran por origen con
  `cortesia.reintentos` (sobre el global `reintentos_default`, cero válido) y una
  instalación nueva arranca con las claves `reintentos_default=2`,
  `reintento_base_segundos=0.5`, `reintento_tope_segundos=10` y
  `reintento_presupuesto_segundos=60` ya sembradas.
- Corregido: el backoff de reintento ya no puede desbordar (`OverflowError`) con recuentos
  de reintentos configurados por encima de 1023: el exponente se acota antes de calcular.
- Impacto en comportamiento: una ingesta que antes fallaba al primer fallo transitorio ahora
  recupera y publica una sola versión; al agotarse los intentos la ejecución queda en `error`
  con la categoría y el último motivo seguros, sin conteos parciales ni cambio de la versión
  vigente, y sin detener a los demás orígenes. Sin política inyectada, el comportamiento de
  B50 (turno de cortesía y una petición) no cambia.
- Atlas actualizado: generado · subsistemas/fuentes.md · subsistemas/config.md · INTERFACES.md

## Notas

<!-- Diario breve con fecha: qué avancé · qué bloquea · qué sigue. -->

- 2026-10-12 · Creada por decisión del PO como segunda mitad de B51. Permanece en Backlog hasta que B51 esté Hecha; entonces podrá pasar a Listo.
- 2026-10-12 · B51 está Hecha y los hallazgos de su revisión se incorporan como criterios verificables; DoR completo y pasa a Listo. Alcance ajustado para una sesión de 45 min: reutilizar la política común y parametrizar los casos de los cuatro conectores; si la integración CKAN → archivo exige rediseño, detener y consultar al PO antes de partirla.
- 2026-10-12 · En curso (GLM 5.3). La cadena CKAN → archivo NO exigió rediseño: la política se
  inyecta igual que la cortesía de B50 y viaja de `FuenteCkan` a su `FuenteArchivo` interna.
  Diseño: método `_pedir` en cada conector (turno de cortesía y, con política inyectada,
  `PoliticaReintentos.ejecutar`); con política, el conector ADOPTA la cortesía que viaja
  dentro de ella (una sola verdad: sin ella, un conector inyectado solo con política
  tendría dos cortesías vivas). Guarda del exponente (criterio 4) por serie precalculada
  de duplicaciones float indexada con el exponente acotado: cálculo equivalente seguro,
  sin `2**intento` sin cota. `nucleo/ejecutor.py` INTACTO: el criterio 1 ya lo cumple
  (`detalle_error = "Tipo: mensaje"` con la política elevando el último error tal cual).
- 2026-10-12 · Pruebas: +2 unit (recuento extremo 2000 sin desbordar; presupuesto agotado
  no elimina turnos de cortesía), +19 de integración parametrizadas en los cuatro
  conectores (recuperación/agotamiento/no-reintento, Retry-After, reintentos del origen,
  ErrorTamano y robots no reintentados, cadena CKAN → archivo), +2 de composición (claves
  sembradas, política compartida), +2 e2e P15. Suite completa: 982 en verde.
- 2026-10-12 · Pendiente para el Asistente del PO (sandbox): `make atlas` (cambian símbolos:
  `_pedir` ×4, parámetros `reintentos`), `ruff format`/`ruff check`, `make verificar test`,
  `make lint` y el commit/push (dejo TODO con `git add`). backlog.md se regeneró solo al
  editar la tarjeta (gancho), pero el generado del atlas no puedo regenerarlo aquí.
- 2026-10-12 · Ronda 2 (GLM 5.3 Flash): solo hallazgos 1, 2, 3 y 6; 4 y 5 quedan como notas.
  h1: la cola (chunks sin Content-Length fiable y límite justo) vuelve a su prueba original;
  vs main el fichero queda en solo adiciones. h2: `_esperar_turno` → `_pedir` en fuentes.md
  §CHANGE-MAP (2 filas) y CONTRATOS.md (2 citas). h3: base y tope validados > 0 y finitos en
  el constructor (`_segundos_validado`, `ErrorConfiguracion`) + 7 casos unitarios (base
  0/negativa/inf/nan, tope 0/negativa/inf). h6: `construir_app` arma la política con lo
  guardado, observado en el conector del alta: `reintentos_default` = 3 en la BD recupera
  tres 503 en el 4.º intento (el sembrado, 2, quedaría en error). Atlas regenerado aquí;
  `make verificar test` (990) y `make lint` en verde. Sin tocar §Revisión.
