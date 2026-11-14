# B61 — Sección web de avisos y P18

ESTADO: Hecho
TIPO: funcionalidad
FASE: F02
PRIORIDAD: 67
CUBRE: CE2, NFR2, NFR5, NFR7, R1, R8
PRUEBAS: P18, P08, P10
RESPONSABLE: Desarrollador
MODELO: GLM 5.3
CREADA: 2026-10-14
INICIO: 2026-11-08
CIERRE: 2026-11-14
RAMA: feat/B61-seccion-web-avisos
BLOQUEO: —
APROBADO: PO · 2026-11-14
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

- **Objetivo:** Presentar los avisos persistidos de forma segura en la web local y acreditar P18 completo de extremo a extremo.
- **Contexto:** depende de B58 y B60, ya Hechas en `main`. Recoge los criterios 3 y 6 del B58 original. Adopta D3 de B14: el canal de F02 es la entidad persistida más su web local, sin red ni dependencias nuevas. SUB-web §CHANGE-MAP «Nueva ruta o cambio de una existente» y «Texto visible nuevo o cambiado»; SUB-catalogo §salud y saneado; SUB-config §CHANGE-MAP de i18n; INTF-catalogo-avisos, API-web-crear-app, API-web-rutas-origenes, API-web-rutas-ejecuciones, CONTRACT-error-estructura y CONTRACT-sin-texto-claro-ni-telemetria. La firma real de `crear_app` recibe hoy `origenes`, `ejecuciones`, `carpetas` y `despachador`, más los ganchos opcionales; B61 añade `avisos: PuertoAvisos` y la composición le pasa el mismo `RepositorioAvisos` ya compartido por el `Despachador`, el `Programador` y la vigilancia de `RepositorioOrigenes.salud()`. B57 ya aplica `detalle_error_seguro` al listado de orígenes y al historial/detalle de ejecuciones. B58 aporta las transiciones por resultado e aislamiento de fallos; B60 aporta la base temporal y las transiciones de `retraso`.
- **Ficheros:** `src/ingesta/web/app.py` (firma de `crear_app` y `GET /avisos`); `src/ingesta/web/plantillas/{layout,avisos}.html`; `src/ingesta/composicion.py` (inyección del `RepositorioAvisos` existente); `src/ingesta/config/i18n/{es,en}.py`; `tests/integracion/test_web.py`, `tests/unit/test_i18n.py`, `tests/e2e/test_avisos.py` y la fixture sintética ya versionada `tests/fixtures/wikipedia_tabla/tabla.html` (la alteración se deriva en memoria como en P16); refuerzo de las pruebas parametrizadas de aislamiento en `tests/unit/test_{disparo_avisos,programador,despachador}.py`; corrección cosmética en `tests/unit/test_catalogo_origenes.py`; atlas web, catálogo, config e interfaces/contratos afectados. `tests/integracion/test_seguridad.py` y `tests/e2e/test_historial.py` son regresiones, no requieren cambio salvo que una prueba lo justifique.
- **Criterios de aceptación:**
  1. `crear_app` recibe `avisos: PuertoAvisos` y la composición inyecta el mismo `RepositorioAvisos` que ya usan los disparos y la vigilancia. Una única ruta `GET /avisos`, enlazada desde `layout.html`, presenta por separado avisos abiertos e historial (incluidos los estados vacíos) y conserva el resultado al cerrar y reabrir la SQLite. No llama «visto por el usuario» ni usa como señal de lectura `estado_entrega`: `NotificadorSilencioso` puede dejarlo en `entregado` sin salida visible.
  2. Cada aviso identifica su origen y, solo cuando tiene `ejecucion_id`, enlaza al detalle existente `GET /origenes/{origen_id}/ejecuciones/{ejecucion_id}`. La ruta de detalle mantiene el mismo 404 para evidencia inexistente o perteneciente a otro origen, sin revelar la pertenencia; `retraso`, cuya evidencia no tiene ejecución, no inventa enlace.
  3. Todo texto visible nuevo usa claves de los catálogos i18n es/en y todo `detalle` se vuelve a pasar por `detalle_error_seguro` al construir la vista, aunque el puerto ya lo entregue saneado. HTML, DTO y enlaces no exponen credenciales, URL con secretos ni filas de datos; P08 y P10 siguen en verde.
  4. P18 usa SQLite real, reloj controlado y la fixture sintética de tabla HTML alterada para recorrer `fallo`, `rotura_estructural` y `retraso`; acredita un aviso abierto por episodio, repetición absorbida, recuperación con cierre único y persistencia tras reinicio. Para `retraso`, procesa cada vencimiento del scheduler hasta el instante en que mide la salud, pide primero `salud()` mediante `GET /origenes` y solo entonces comprueba `GET /avisos`: deja explícito que el aviso se abre al MIRAR el panel, no exactamente al cruzar el umbral. Las regresiones de aislamiento de B58 parametrizadas por método y resultado afirman con un contador/espía que el método configurado como roto fue efectivamente invocado; no aceptan combinaciones que pasen en vacío. Las pruebas de reactivación tardía, alta en pausa, reinicio y base temporal de B60 permanecen en verde sin duplicarlas dentro del recorrido P18.
- **No-objetivos:** no redefinir las reglas de disparo ni el aislamiento de B58; no redefinir la referencia temporal o vigilancia de B60; no cambiar la entidad, migración o semántica de B54; no añadir notificación de escritorio, webhook, correo, cola, proceso externo, red, dependencia, reaviso, purga, silenciamiento ni tope/cadencia de entrega; no sustituir el panel avanzado de F04 ni cerrar automáticamente un origen.
- **Cómo probar:** integración web en es/en para abiertos, historial, ausencia, navegación, enlaces válidos y 404 cruzado; regresiones de saneado y reinicio; P18 e2e con la fixture HTML alterada, reloj controlado y SQLite real; aislamiento con espías que prueben la invocación de cada método roto; `uv run pytest tests/integracion/test_web.py tests/unit/test_i18n.py tests/unit/test_disparo_avisos.py tests/unit/test_programador.py tests/unit/test_despachador.py tests/e2e/test_avisos.py tests/e2e/test_ingesta_tabla_html.py tests/e2e/test_historial.py tests/integracion/test_seguridad.py tests/integracion/test_programador_persistente.py`; `make verificar test`, con P08 y P10 en verde.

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
Ronda 1 · Revisor: Validador · Claude Opus 5.5   Modo: completa   Commit/rama revisada: cdf9e09 (feat/B61-seccion-web-avisos, diff contra main)
Verificación: make verificar test → verde (1201 passed, cobertura 98 %, app.py 100 %, ATLAS OK,
  gitleaks sin secretos; avisos conocidos origenes.py 430 y archivo.py 437 líneas, de B59);
  make lint → verde (ruff check y format). P18 ejecutada 4 veces sola y una junto a tests/e2e y
  test_programador_persistente.py: verde siempre, ~0,2 s, sin sleep (la espera es un
  threading.Event con timeout de 5 s como red de seguridad). El sandbox no me dejó lanzar un
  bucle de repeticiones. Sonda propia fuera del repo (scratchpad, no versionada): (a) nombre
  de origen `<script>…`, detalle con `<b>` y un `ejecucion_id` con `"><img onerror>` salen
  escapados (autoescape de Jinja2Templates, también dentro del href); (b) mutante: si
  `_vista_de_aviso` no re-saneara, el secreto aparecería en el HTML; por tanto
  test_el_detalle_del_aviso_se_sanea_al_construir_la_vista no pasa en vacío.
Criterios de la tarjeta:
  1 cumplido: `crear_app(..., avisos: PuertoAvisos)` obligatorio; composicion.py pasa la
    MISMA variable `avisos` que ya reciben Despachador, Programador y RepositorioOrigenes;
    una sola ruta GET /avisos enlazada desde layout.html; abiertos (`cerrado_en` nulo) e
    historial separados, con estados vacíos es/en; `_VistaAviso` no lleva `estado_entrega`
    y la prueba comprueba que no aparecen «entregado/pendiente/visto/delivered/pending»;
    web solo importa de catalogo (AvisoConsulta, PuertoAvisos) y atlas-check pasa.
  2 cumplido: el enlace solo existe con `ejecucion_id` (retraso muestra «—»); reutiliza la
    ruta de detalle de B24, y el 404 cruzado sin revelar el error ni el id está probado.
  3 cumplido: 20 claves nuevas por idioma (test_i18n acepta el prefijo dinámico
    `categoria_` y sigue exigiendo las mismas claves en es/en); `detalle` siempre pasa por
    `detalle_error_seguro` al construir la vista (mutante detectado); P08/P10
    (test_seguridad.py, test_historial.py) en verde.
  4 cumplido: P18 recorre fallo → repetición (ocurrencias 2) → recuperación → rotura
    estructural (fixture alterada en memoria, prefijo ErrorEstructura:) → recuperación →
    retraso, con scheduler APScheduler real, SQLite real y reloj anclado. Procesa cada
    vencimiento (los vencidos fuera de la gracia de misfire, en bucle hasta que
    next_run_time supera el reloj, comprobando que no se ejecutó nada), afirma que
    /avisos NO muestra el retraso antes de pedir /origenes y sí después, sin enlace;
    cierra el retraso con la siguiente ejecución a tiempo y reinicia sobre la misma SQLite
    (sin abiertos, una fila por categoría en el historial, ocurrencias [1, 1, 2]). Las
    combinaciones de aislamiento quedan con espía `>= 1` sobre el método roto.
Checklist de lineamientos: ✓ 1-8 (sin red, dependencias, canales ni sleep reales; textos en
  i18n; reglas de arquitectura respetadas; atlas e INTERFACES actualizados).
Aislamiento (pregunta 5): la restricción a combinaciones «alcanzables» es correcta según
  `disparar_avisos` (ejecutor.py:168-178): con `error` solo se llama a `registrar_fallo` y
  con `ok_*` solo a `registrar_recuperacion`, y después siempre a `entregar_pendientes`. Las
  parejas eliminadas (recuperación+error, fallo+ok) nunca invocaban el método roto: pasaban
  en vacío, así que no se pierde cobertura legítima. Las 6 restantes de test_disparo_avisos y
  test_programador cubren los 4 métodos, y la siembra de un pendiente hace alcanzables
  `pendientes_de_entrega` y `registrar_intento_entrega`. Ninguna pasa en vacío: el espía lo
  impide. Solo el camino manual (test_despachador) no prueba `registrar_recuperacion` roto
  con ok (antes tampoco: pasaba en vacío); usa la misma función que ya cubren las otras
  dos pruebas (ver menor 4).
Hallazgos:
  1. (menor) Texto del historial vacío engañoso: «Todavía no hay avisos registrados.» / «No
     alerts have been recorded yet.» sale bajo «Historial de avisos» también cuando HAY
     avisos abiertos en la misma página (el historial solo lista los cerrados). Mejor «No hay
     avisos cerrados.» / «There are no closed alerts.» (cambiar es/en, test_web.py y
     test_avisos.py).
  2. (menor) test_los_avisos_conservan_tras_cerrar_y_reabrir_la_sqlite es débil: la
     aserción sobre `fila_cerrada` es tautológica (filtra por «Rotura estructural» y
     vuelve a comprobarlo); no afirma que la rotura quede después de «Historial de avisos»
     ni que el fallo siga entre los abiertos, como dice su comentario; y el `with
     Repositorio(...): pass` no cierra nada que estuviera abierto. P18 cubre la
     persistencia tras reiniciar, así que no bloquea. Basta con comparar posiciones por
     encabezado, como en test_avisos_abiertos_e_historial_se_presentan_por_separado.
  3. (menor) P18 afirma el cierre único del fallo solo al cerrarlo (`cerrado_en ==
     cierre_fallo`). Las ejecuciones correctas posteriores (recuperación de la rotura y del
     retraso) y el reinicio no vuelven a comprobar que su `cerrado_en` y el de la rotura no
     cambian; al final solo se comprueba `ocurrencias`. La idempotencia ya la prueba B54
     (test_puerto_avisos.py), pero conviene un `assert` final de los `cerrado_en`
     guardados.
  4. (menor, opcional) test_despachador.py: falta una variante con ingesta correcta y
     `registrar_recuperacion` roto para el camino manual. Lo cubre la misma
     `disparar_avisos` en test_disparo_avisos (recuperacion-ok) y en test_programador; si
     no se añade, conviene un comentario más preciso en METODOS_ALCANZABLES.
  5. (menor, atlas) API-web-crear-app sigue con `RUTA: src/ingesta/web/app.py:59` (ya era
     incorrecta en main, 120; ahora la función está en la línea 166). B61 tocó esa ficha
     (FIRMA y COMPATIBILIDAD) sin corregirla. Las otras RUTA de app.py (153, 238) también
     están desfasadas; la nueva API-web-rutas-avisos (344) es correcta.
  Observación (no es hallazgo): P18 usa `scheduler._process_jobs()`, una API privada de
  APScheduler, y el hilo del BackgroundScheduler está vivo a la vez. Es el mismo método ya
  aceptado en test_programador_persistente.py, protegido por el lock de jobstores de
  APScheduler y por la señal; no he visto inestabilidad. Si se actualiza APScheduler, es el
  primer sitio que hay que mirar.
Veredicto: VISTO BUENO (técnico; los menores 1-3 pueden ir en esta rama o en una tarjeta
  aparte, a decisión del PO; el 4 y el 5 son opcionales). Aprobar, fusionar y cerrar F02
  corresponde al PO.
```

## Cambios

<!-- Lo que irá al CHANGELOG al publicar (make release). Tipos: Añadido, Cambiado, Corregido, Eliminado, Seguridad.
     Si no hay nada visible para el usuario, escribe "- sin cambios visibles".
     Una entrada puede ocupar varios renglones: sangra los de continuación; terminan en la siguiente viñeta,
     encabezado o línea en blanco (make release y make fe-erratas los leen completos). -->

- Añadido: sección «Avisos» en la web local (`GET /avisos`, enlazada desde el menú, es/en):
  avisos abiertos e historial por separado, con su categoría (fallo, rotura estructural,
  retraso), origen, ocurrencias y fechas, y estados vacíos. Cada aviso con ejecución
  enlaza a su detalle; el retraso, que no tiene ejecución, no enlaza. No se muestra el
  estado de entrega, porque el canal silencioso de F02 no equivale a «visto».
- Añadido: P18 de extremo a extremo con el scheduler real, SQLite real y reloj controlado:
  un aviso por episodio de fallo, rotura estructural y retraso, recuperación con cierre
  único y persistencia tras reiniciar. El aviso de retraso se abre al mirar el panel
  (al pedir la salud), no exactamente al cruzar el umbral.
- Cambiado: las pruebas de aislamiento de avisos de B58 afirman ahora que el método roto
  fue invocado y solo recorren combinaciones alcanzables.
- Impacto en comportamiento: `crear_app` recibe `avisos` (obligatorio); la composición le
  pasa el mismo repositorio de avisos que ya usan los disparos.
- Atlas actualizado: subsistemas/web.md · subsistemas/catalogo.md · INTERFACES · generado

## Notas

<!-- Diario breve con fecha: qué avancé · qué bloquea · qué sigue. -->

- 2026-10-14 · Creada por decisión del PO al aceptar el corte de B58. Depende de B58 y B60,
  conserva la presentación segura y P18 completo, y queda en Backlog con prioridad 67.
- 2026-10-26 · Observaciones trasladadas de la ronda 1 de B58, sin cambiar los criterios:
  `NotificadorSilencioso` marca el aviso como `entregado` sin producir salida alguna, por
  lo que la web NO puede presentar `estado_entrega` como «visto por el usuario». Además,
  los hallazgos 1 y 2 detectaron combinaciones parametrizadas que podían pasar en vacío
  porque el hilo o el doble absorbían la excepción o el método roto no era alcanzado;
  B61/P18 debe afirmar explícitamente que cada método que se rompe fue invocado.
- 2026-10-26 · Nota trasladada del hallazgo 4 de la ronda 1 de B60, sin cambiar los
  criterios: la vigilancia solo corre al pedir `salud()`; por tanto, el aviso `retraso`
  se abre al mirar el panel y no exactamente al cruzar el umbral. B61/P18 debe presentar
  y acreditar esta semántica de la vista local.
- 2026-11-07 · Contrastada tras fusionar B60 y puesta en Listo. Estimación para GLM 5.3
  en modo grande: cabe, con margen ajustado, en una sesión de hasta 45 min al conservar
  una sola ruta/plantilla de avisos y reutilizar la ruta de detalle, la fixture de P16 y
  las reglas ya implementadas por B58/B60. P18 prueba el recorrido conjunto mínimo; no
  repite todas las variantes temporales ya cubiertas por B60. El siguiente ID libre es
  B63 (`make ids`), pero no hace falta corte. Se incorporan al criterio 4 el procesamiento
  de todos los vencimientos y la prueba de invocación efectiva de cada método roto.
- 2026-11-07 · Menores de la ronda 2 de B60: se completa ahora el PROBADO-POR de
  CONTRACT-programacion-persistente y se ajusta el renglón largo del atlas de catálogo.
  La errata «se rechaza aquí misma» queda incluida en Ficheros para que la corrija el
  Desarrollador: el Coordinador no edita pruebas. Ninguno de esos ficheros está gestionado
  por el kit.
- 2026-11-08 · Implementación por GLM 5.3 (sesión cortada por límite de uso de Z.AI, 429,
  con casi todo hecho y sin commitear): ruta, plantilla, i18n, P18 en
  `tests/e2e/test_avisos.py`, espías de aislamiento y errata de
  `test_catalogo_origenes.py`. La suite completa pasaba (1201).
- 2026-11-11 · Remate por el Asistente del PO (no es trabajo de GLM): `ruff format` (3
  ficheros), `make atlas`, `§Cambios` y `§Notas`, tarjeta a En revisión y commit. El
  Validador debe revisar el diff completo contra los 4 criterios; en particular que
  P18 no pase en vacío y que ningún texto o detalle salte `detalle_error_seguro`.
