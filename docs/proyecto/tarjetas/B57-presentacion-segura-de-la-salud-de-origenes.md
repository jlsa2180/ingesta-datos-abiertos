# B57 — Presentación segura de la salud de orígenes

ESTADO: En revisión
TIPO: funcionalidad
FASE: F02
PRIORIDAD: 55
CUBRE: CE2, NFR2, NFR7, R1, R8
PRUEBAS: P17, P10
RESPONSABLE: Desarrollador
MODELO: GLM 5.3 Flash
CREADA: 2026-10-13
INICIO: 2026-10-13
CIERRE: —
RAMA: feat/B57-presentacion-salud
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

- **Objetivo:** Presentar de forma segura y bilingüe la salud persistente calculada por B53, con acceso al historial real y evidencia e2e reproducible tras reiniciar.
- **Contexto:** depende de B53, ya Hecha. SUB-catalogo §puertos de orígenes y ejecuciones; SUB-web §CHANGE-MAP «Nueva ruta o cambio de una existente», «Historial o detalle de ejecuciones» y «Texto visible nuevo o cambiado»; INTF-catalogo-origenes, INTF-catalogo-ejecuciones, API-web-rutas-origenes, API-web-rutas-ejecuciones, CONTRACT-programacion-persistente y CONTRACT-error-estructura. B53 entrega `SaludOrigen`, `calcular_salud`, `RepositorioOrigenes.salud()`, `umbral_retraso_segundos` y el prefijo contractual `ErrorEstructura:` desde evidencia persistida; esta tarjeta corrige su validación canónica, completa el puerto y sanea solo al presentar, sin alterar lo guardado. `definicion-tecnica.md` §Modelo de datos (`estado_salud`, `ultimo_error`), NFR2 y NFR7 exigen una explicación comprensible en es/en y una interfaz local utilizable. El historial de B24 ya proporciona la ruta real que debe enlazarse.
- **Ficheros:** `src/ingesta/catalogo/{origenes,ejecuciones,__init__}.py` o una ayuda de catálogo contigua para el saneado; `src/ingesta/almacenamiento/puerto_origenes.py` solo para mantener conforme la implementación del protocolo; `src/ingesta/web/{app.py,plantillas/origenes_lista.html}`; `src/ingesta/config/i18n/{es,en}.py`; `src/ingesta/composicion.py`; pruebas `tests/unit/{test_catalogo_origenes,test_i18n}.py`, `tests/integracion/{test_web,test_puerto_ejecuciones}.py` y `tests/e2e/test_historial.py`; atlas afectado, en particular `INTERFACES.md` §INTF-catalogo-origenes.
- **Criterios de aceptación:**
  1. La vista de orígenes consume el DTO de B53 e indica inicio y resultado de la última ejecución completada, último error seguro, frecuencia configurada y cadencia esperada. Presenta `nunca_ejecutado`, `ok`, `ok_con_cambios`, `error`, `pausado` y `retrasado`; una ejecución abierta no sustituye ni completa la última evidencia y la ausencia de ejecuciones nunca se muestra como éxito. Antes de presentar `detalle_error`, la capa de catálogo elimina usuario/contraseña y query/fragmento de toda URL, incluida una URL incrustada en el mensaje, sin modificar la evidencia persistida. Una prueba usa un error realista de `json_api` con `?token=secreto` y demuestra que ni `token` ni `secreto` aparecen en HTML, mientras se conserva una causa legible en español e inglés y el enlace al historial real de B24. Todos los textos visibles nuevos usan los catálogos i18n es/en; la composición inyecta las dependencias de B53 sin introducir SQL, HTTP ni estado de salud en memoria dentro de `web`.
  2. P17 cubre fallo HTTP, fallo estructural reconocido solo por `detalle_error.startswith("ErrorEstructura:")`, entrada vacía no estructural, retraso/misfire, recuperación, pausa y reinicio con reloj controlado; P10 sigue en verde.
  3. `cadencia_segundos` acepta únicamente la misma forma decimal canónica que el programador (`entero_positivo`/`_DECIMAL`): además de ausentes, no positivas y texto arbitrario, devuelve `None` para `+60`, ` 60`, `6_0` y dígitos Unicode como `٦٠`. Esos cuatro casos se añaden explícitamente al `parametrize` de `tests/unit/test_catalogo_origenes.py`, mientras `60` sigue derivando 60 segundos.
  4. `PuertoOrigenes` declara `salud()` con retorno de lista de `SaludOrigen`, que ya implementa `RepositorioOrigenes`; `docs/atlas/INTERFACES.md` §INTF-catalogo-origenes documenta la firma exacta como parte del protocolo y deja de describirla como externa a él. Una prueba estructural o de conformidad evita que la implementación y el protocolo vuelvan a divergir.
  5. En `tests/unit/test_catalogo_origenes.py`, `test_sin_cadencia_derivabla_no_hay_retraso_ni_estado_retrasado` se renombra con «derivable» y `test_paused_gana_al_retraso_y_no_deriva_retraso` usa «pausado», conforme al vocabulario del glosario; no quedan esos nombres antiguos.
- **No-objetivos:** no recalcular ni persistir la salud fuera del núcleo de B53; no guardar una columna de categoría ni modificar el detalle histórico persistido; no publicar ni enviar alertas (B54); no resolver D2/D3 ni las preguntas 1-3 y 5-6 de B14; no reprogramar automáticamente un origen fallido; no convertir la web básica en el panel avanzado de F04.
- **Cómo probar:** `uv run pytest tests/unit/test_catalogo_origenes.py tests/unit/test_i18n.py tests/integracion/test_web.py tests/integracion/test_puerto_ejecuciones.py tests/e2e/test_historial.py`; comprobar en P17 el reinicio y reloj controlado, el token realista de `json_api`, ambos idiomas y el enlace al historial; `make verificar test`.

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
Ronda 1 · Revisor: Validador · Claude Opus 5.5   Modo: completa (seguridad: saneado NFR5/NFR2/NFR7/R1/R8)
Commit/rama revisada: d43bd7d · feat/B57-presentacion-salud (git diff main...HEAD)
Verificación: make verificar test → verde (1072 passed, cobertura 98 %, Seguimiento 0 errores /
  5 avisos ajenos, ATLAS OK con el aviso conocido de archivo.py 437 líneas, nota 4 de B56).
  Reproducido además con una sonda pytest desechable (fuera del repo) sobre
  detalle_error_seguro y cadencia_segundos.
Criterios de la tarjeta:
  1. falta: el saneado no elimina la query de toda URL (hallazgo 1). Resto cumplido: la vista
     consume SaludOrigen, seis estados es/en, una abierta no sustituye la completada, «Nunca
     ejecutado» sin inicio ni resultado, evidencia persistida intacta (probado), enlace al
     historial real de B24, textos nuevos solo en es.py/en.py, web solo importa catalogo/config.
  2. cumplido: P17 e2e con reloj controlado y reinicio (app nueva sobre la misma SQLite): fallo
     HTTP con token, estructural por prefijo, entrada vacía no estructural, retraso, recuperación,
     pausa; P10 en verde. Sin red ni sleep en el diff.
  3. cumplido: _DECIMAL=[0-9]+ con fullmatch; «+60», « 60», «6_0», «٦٠» → None en el parametrize
     (y en otro parametrize propio); «60» → 60. Sonda: «60\n», «1e3», «-1», «0» → None.
  4. cumplido: PuertoOrigenes.salud() -> list[SaludOrigen]; INTERFACES §INTF-catalogo-origenes
     la documenta como parte del protocolo; prueba de superficie dir() + isinstance real.
  5. cumplido: «derivabla» y «test_paused» ya no aparecen (rg en tests/src/atlas).
Checklist de lineamientos: ✓ 1-8 salvo seguridad (hallazgo 1). Plantilla con autoescape de
  Starlette (select_autoescape → .html), sin |safe: el detalle no abre XSS.
Hallazgos:
  1. (BLOQUEANTE) El saneado deja escapar la query cuando la URL contiene un carácter que
     _URL_EN_TEXTO usa como fin (' " < >) o un espacio dentro de la query. La comilla simple
     es legal en una query (sub-delim RFC 3986) y httpx no la codifica, así que el mensaje
     real de json_api («…para {respuesta.request.url}») puede traerla: p. ej. una API con
     filtro OData. Reproducido:
       "https://h.es/a?x='y'&token=secreto"  → "https://h.es/a'y'&token=secreto"
       "https://h.es/a?q=a b&token=secreto"  → "https://h.es/a b&token=secreto"
       "https://h.es/a?token=<x>…"           → "https://h.es/a<x>…"
     Incumple «elimina … query/fragmento de toda URL» (criterio 1). Propuesta: al detectar
     ? o # en la URL encontrada, descartar hasta el siguiente blanco ASCII sin parar en las
     comillas (o sea, sanear por la regla «desde ? o # hasta el fin del token»). Añadir esos
     casos al unitario.
  2. (menor) El alcance de «toda URL» queda en http(s) con esquema: no se sanean «ftp://u:p@…»,
     «//h.es/a?token=…», «datos.ejemplo.es/api?token=…» ni un «token=secreto» fuera de URL.
     Hoy los conectores solo piden http(s) con config.url completa, así que no es explotable
     con los mensajes actuales; conviene declarar el alcance en el docstring y en
     INTF-catalogo-origenes, o ampliarlo si se considera barato.
  3. (menor · decisión del PO / nota para B54) La página de detalle de B24
     (ejecucion_detalle.html) sigue mostrando detalle_error tal cual: el token que el listado
     oculta queda a un clic, por el propio enlace al historial. Está documentado como regla de
     B24 en web.md y la tarjeta solo exige el listado, pero B54 dice enlazar «la evidencia
     saneada de B57»: decidir si el detalle debe sanearse también (tarjeta propia o B54).
  4. (menor) Puntuación pegada a una URL con query se pierde: «(https://h.es/a?token=s).» →
     «(https://h.es/a»; «…?token=s, otra» → «…/a otra». Seguro pero menos legible.
  5. (menor) URLs límite: IPv6 pierde corchetes («https://[::1]:8080» → «https://::1:8080»);
     una contraseña con «/» sin codificar (URL ya inválida) deja ver parte de ella
     («https://user:pa/ss@h.es/a» → «https://user/ss@h.es/a»).
  6. (menor) app.py listar_origenes: salud_por_origen[origen.id] lanza KeyError (500) si un
     alta se confirma entre listar() y salud() (dos lecturas separadas). Usar .get y una fila
     sin salud, o una sola lectura.
  7. (menor · pruebas) «la ausencia de ejecuciones nunca se muestra como éxito» se comprueba
     con count("<td>—</td>") >= 2 en todo el HTML, sin atarlo a la fila «Nunca»; y ningún test
     comprueba que el detalle con «<table>» llegue escapado (&lt;table&gt;) al listado.
Veredicto: CAMBIOS (por el hallazgo 1; los menores 2, 4-7 se pueden resolver en la misma
  ronda; el 3 lo decide el PO)
```

## Cambios

<!-- Lo que irá al CHANGELOG al publicar (make release). Tipos: Añadido, Cambiado, Corregido, Eliminado, Seguridad.
     Si no hay nada visible para el usuario, escribe "- sin cambios visibles".
     Una entrada puede ocupar varios renglones: sangra los de continuación; terminan en la siguiente viñeta,
     encabezado o línea en blanco (make release y make fe-erratas los leen completos). -->

- Añadido: la vista de orígenes (`GET /origenes`) presenta la salud persistida de B53:
  estado con los seis de `ESTADOS_SALUD` (`retrasado` incluido), inicio y resultado de
  la última ejecución completada — una abierta no sustituye la evidencia y la ausencia
  de ejecuciones nunca se muestra como éxito —, último error, frecuencia configurada,
  cadencia esperada y el enlace al historial real de B24; columnas y `estado_retrasado`
  en los catálogos i18n es/en (`Overdue` en inglés), sin texto en duro (NFR2).
- Añadido: `catalogo.detalle_error_seguro` (criterio 1): saneado de presentación de
  toda URL http(s) con esquema incrustada en `detalle_error` (p. ej. un error realista
  de `json_api` con `?token=secreto`) sin modificar la evidencia persistida; elimina
  usuario/contraseña y descarta query/fragmento desde el primer `?` o `#` hasta el
  siguiente blanco ASCII — comillas, ángulos y signos incluidos, y una query partida
  por un blanco sin codificar se arrastra (ronda 2) —; la prueba demuestra que ni
  `token` ni `secreto` aparecen en el HTML de ningún idioma, la causa sigue legible y
  el enlace al historial permanece.
- Cambiado: la página de detalle de una ejecución (B24) presenta el `detalle_error`
  por el mismo saneador del catálogo que el listado (decisión del PO, ronda 2 de B57):
  el secreto que la vista oculta ya no queda a un clic por el enlace al historial; lo
  persistido sigue intacto.
- Corregido: `cadencia_segundos` acepta solo la forma decimal canónica del programador
  (`entero_positivo`/`_DECIMAL`): `+60`, `" 60"`, `6_0` y dígitos Unicode (`٦٠`)
  devuelven `None` (añadidos al `parametrize`) y `60` sigue derivando 60 segundos
  (hallazgo 2 de la revisión de B53).
- Cambiado: `PuertoOrigenes` declara `salud() -> list[SaludOrigen]`, que
  `RepositorioOrigenes` ya implementaba; INTERFACES §INTF-catalogo-origenes la
  documenta como parte del protocolo y una prueba de conformidad estructural (más el
  `isinstance` con la implementación real) evita que vuelvan a divergir (hallazgo 3 de
  la revisión de B53). Nombres de prueba alineados con el glosario: «derivable» y
  «pausado»; no quedan los antiguos (hallazgo 4).
- Impacto en comportamiento: el estado del listado pasa a ser el de salud (un origen
  activo vencido se ve `Retrasado`); las BD necesitan `umbral_retraso_segundos`
  sembrado — la composición lo siembra al arrancar (NFR6) — y sin él la vista falla
  nombrando la clave, como `salud()`. P17 (e2e, reloj controlado y reinicio) cubre
  fallo HTTP, fallo estructural solo por el prefijo exacto, entrada vacía no
  estructural, retraso/misfire, recuperación, pausa y reinicio; P10 sigue en verde.
- Atlas actualizado: generado · subsistemas/catalogo.md, subsistemas/web.md ·
  INTERFACES INTF-catalogo-origenes, API-web-rutas-origenes y API-web-rutas-ejecuciones
  · CONTRATOS ninguno

## Notas

<!-- Diario breve con fecha: qué avancé · qué bloquea · qué sigue. -->

- 2026-10-13 · Creada por decisión del PO al aceptar el corte de B53. Permanece en Backlog y pasará a Listo cuando B53 esté Hecha.
- 2026-10-13 · DoR revisada contra B53 fusionada: dependencia satisfecha y código, pruebas e interfaces localizados. Incorporados los hallazgos 2–4 de la revisión de B53. El alcance sigue cabiendo, con margen ajustado, en una sesión de GLM 5.3 Flash de hasta 45 min: las tres correcciones son locales (`origenes.py`, protocolo/atlas y nombres/parametrize) y se ejecutan junto a la presentación ya acotada. Pasa a Listo; B54 permanece en Backlog.
- 2026-10-13 · Implementado en `feat/B57-presentacion-salud` (`make verificar test` en
  verde: 1072 pruebas). Decisiones propias del Desarrollador a revisar: (1) el estado
  del listado pasa a ser el de salud (`SaludOrigen.estado`, seis estados) porque el
  criterio 1 exige presentar `retrasado`, que `ResumenOrigen.estado` no puede dar;
  `calcular_estado_origen` queda intacto en catálogo. (2) El saneado vive en
  `catalogo.detalle_error_seguro` y no en `web`: así ningún consumidor presenta un
  secreto; el detalle de la página de ejecución de B24 sigue mostrándose tal cual
  (regla local de B24, no-objetivo de esta tarjeta). (3) El listado llama a `salud()`
  en cada petición y la BD sin la clave falla nombrándola (NFR6): los fixtures que
  renderizan `/origenes` siembran `umbral_retraso_segundos` como hace la composición,
  y `test_salud_sin_la_clave_umbral_falla_nominandola` monta ahora su propia BD sin
  sembrar. (4) `SaludOrigen` se movió encima del Protocol para poder anotar el retorno
  de `salud()` sin `from __future__`. (5) Traducción elegida para `retrasado`:
  «Overdue» (el glosario no fijaba una en inglés). Fricción: el sandbox bloqueó
  `make tablero` y `ruff format` directos; el formato se aplicó a mano según lo que
  pide el formateador y el tablero queda para el Asistente del PO.
- 2026-10-13 · Ronda 2 (CAMBIOS de la ronda 1): corregidos los hallazgos 1, 2, 3, 6 y
  7; el 4 y el 5 quedan como notas, sin tocar. (1) El saneado descarta query/fragmento
  desde el primer `?` o `#` hasta el siguiente blanco ASCII — sin parar en comillas,
  ángulos ni signos — y arrastra una query partida por un blanco sin codificar; los
  tres casos reproducidos y sus variantes (varias URLs, esquema en mayúsculas, puerto)
  están en el parametrize del unitario y en ninguno sobreviven `token` ni `secreto`.
  (2) Alcance declarado («toda URL http(s) con esquema») en el docstring y en
  INTF-catalogo-origenes. (3) La página de detalle de B24 usa el MISMO saneador vía
  catálogo, con prueba de integración (evidencia persistida intacta) y las reglas
  actualizadas en web.md e INTERFACES. (6) `listar_origenes` usa `.get`: un origen sin
  fila de salud sale con el estado del resumen y sin evidencia, no un 500 (prueba con
  un puerto cuyo `salud()` omite al recién dado de alta). (7) La ausencia de
  ejecuciones se comprueba en la FILA de «Nunca» (es/en: cinco `—`, sin éxito) y hay
  prueba del detalle con `<table>` escapado al listado. `make verificar test` en verde
  (1081 pruebas, cobertura 98 %) y `make lint` limpio; `make atlas` regenerado.
  Fricción: el sandbox volvió a bloquear `ruff format` directo y `make format` (el
  formato se aplicó a mano según lo que pedía el formateador) y `git log`; si también
  me impide commitear, lo deja hecho el Asistente del PO.
