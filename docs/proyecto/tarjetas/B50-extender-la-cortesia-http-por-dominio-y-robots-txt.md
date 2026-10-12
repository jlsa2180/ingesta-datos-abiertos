# B50 — Extender la cortesía HTTP por dominio y robots.txt

ESTADO: Hecho
TIPO: funcionalidad
FASE: F02
PRIORIDAD: 20
CUBRE: NFR5, NFR6, R2
PRUEBAS: P14, P08, P09
RESPONSABLE: Desarrollador
MODELO: GLM 5.3 Flash
CREADA: 2026-10-03
INICIO: 2026-10-11
CIERRE: 2026-10-12
RAMA: feat/B50-cortesia-http-robots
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

- **Objetivo:** Aplicar una política de cortesía por dominio a todas las peticiones de ingesta HTTP y conservar la evaluación de `robots.txt` del origen `tabla_html`.
- **Contexto:** SUB-fuentes §CHANGE-MAP «Cambiar la evaluación de robots.txt» y «Cambiar los límites y la cortesía de tabla_html»; SUB-config §CHANGE-MAP «Clave de Configuracion nueva»; INTF-nucleo-fuente, CONTRACT-tabla-html-declarativa y CONTRACT-sin-texto-claro-ni-telemetria; `definicion-tecnica.md` §Modelo de datos (`Origen.cortesia`, `Configuracion`). B12 ya comprueba robots, User-Agent y límite por dominio solo para `tabla_html`: extender sin duplicar ni rebajar esa protección.
- **Ficheros:** `src/ingesta/fuentes/{json_api,archivo,ckan,tabla_html,_robots}.py`, nuevo módulo privado de cortesía en `src/ingesta/fuentes/` si procede, `src/ingesta/config/limites.py`, `src/ingesta/composicion.py`, `tests/integracion/test_{json_api,archivo,ckan,tabla_html}.py`, `tests/unit/test_configuracion.py`; atlas de subsistemas e interfaces afectados.
- **Criterios de aceptación:**
  1. JSON API, CKAN (resolución y descarga), archivo y tabla HTML respetan `cortesia.rate_limit` o la clave global `rate_limit_default_por_dominio` al compartir dominio, incluso con orígenes concurrentes; reloj y espera son inyectables para probarlo sin dormir.
  2. `tabla_html` sigue consultando y respetando `robots.txt` antes de la página, con User-Agent identificable; denegación no descarga la página y conserva la versión anterior. Las demás peticiones solo consultan robots cuando su tipo de acceso lo requiere; no se añaden solicitudes a dominios ajenos.
  3. Límites y valores heredados se validan desde `Configuracion`, sin constantes de política en duro; solicitudes bloqueadas o inválidas dejan un error identificable en la ejecución, sin exponer credenciales.
  4. P14 cubre dominios compartidos, concurrencia, robots permitido/denegado/ausente y cliente falso; P08/P09 siguen en verde.
- **No-objetivos:** no implementar reintentos/backoff (B51), no saltar `robots.txt`, no llamar a fuentes reales en pruebas.
- **Cómo probar:** `uv run pytest tests/integracion/test_json_api.py tests/integracion/test_archivo.py tests/integracion/test_ckan.py tests/integracion/test_tabla_html.py tests/unit/test_configuracion.py tests/integracion/test_seguridad.py`; `make verificar test`.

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
Ronda 1 · Revisor: Validador · Claude Opus 5.5   Modo: completa   Commit/rama revisada: db873cd (feat/B50-cortesia-http-robots; diff main...HEAD: e01c054 + db873cd)
Verificación: make verificar test → verde (0 errores, 5 avisos ajenos a B50: diarios sin fin-dia,
  rama B37 sin integrar, ramas integradas; ATLAS: OK; gitleaks sin secretos; 878 passed, cobertura
  total 98 %, _cortesia.py 100 %). Reproduce lo que afirma §Notas (878 pruebas, verde).
Criterios de la tarjeta: cumplidos
  1. CortesiaPorDominio (src/ingesta/fuentes/_cortesia.py) única por proceso desde la composición
     (despachador y programador comparten la misma instancia); json_api por página, archivo por
     descarga, ckan en resolución (package_show), descarga delegada (misma instancia pasada a la
     FuenteArchivo interna, la vista lleva origen.cortesia → mismo rate_limit) y descubrimiento
     (global), tabla_html en robots y página. Turno reservado bajo cerrojo antes de dormir; la espera
     ocurre fuera del cerrojo. Reloj y espera inyectables; prueba con dos hilos reales y reloj falso.
  2. tabla_html conserva _respetar_robots antes de la página (pruebas B12 de denegación, 404 y otros
     estados intactas y en verde); json_api y archivo prueban que no piden robots.txt; ningún
     conector añade peticiones a dominios ajenos.
  3. Global leído con leer_rate_limit_por_dominio/numero_positivo desde Configuracion, sembrado solo
     si falta (instalaciones existentes también lo reciben); declarado validado antes del primer
     HTTP, ahora rechaza NaN/infinito; mensajes con clave y valor, sin credenciales. Sin constantes
     de política en duro en el diff (solo 1.0/vigente y comparaciones con 0).
  4. P14 en los cuatro test de integración (dominios compartidos, otro dominio, concurrencia,
     herencia y precedencia, robots permitido/denegado/ausente, cliente y reloj falsos); P08 y P09
     en verde (P09 añade cambio del global con reinicio).
  No-objetivos: sin reintentos ni backoff (B51), sin saltar robots, sin red real (respx/espías).
  hoja_de → _celdas_archivo: cuerpo idéntico (mismo texto de error una vez concatenado), sin
  import circular (_config_archivo no importa _celdas_archivo); pruebas XLSX en verde.
Checklist de lineamientos: ✓ 1-8 (2 y 4 con hallazgos menores)
Hallazgos:
  1. (menor) dominio_de usa urlsplit(url).netloc en bruto: "DATOS.ejemplo.es", "datos.ejemplo.es:443"
     y "user@datos.ejemplo.es" cuentan como dominios distintos de "datos.ejemplo.es" y no comparten
     turno (json_api, archivo y ckan no rechazan userinfo en la URL; una URL de recurso CKAN puede
     venir con otra capitalización o puerto explícito). Heredado de B12 (no es regresión) y sin
     exposición: la clave solo vive en memoria. Recomendado: normalizar a hostname en minúsculas +
     puerto efectivo (sin userinfo) y una prueba. No verificado con script: el sandbox denegó
     `uv run python` ad hoc; deducido del código.
  2. (menor) FuenteTablaHtml acepta a la vez `cortesia` y `reloj`/`espera`; con cortesía inyectada
     el par se ignora en silencio (tabla_html.py:111). Documentar en el docstring o rechazar la
     combinación.
  3. (menor) docs/proyecto/plan-pruebas.md sigue con P14 en «pendiente»; si el cambio de estado no
     corresponde a la revisión de fase (F02), actualizarlo aquí. Nota para el Coordinador.
  4. (menor, nota para el Coordinador/B51) Con el global sembrado a "1", cada ingesta de tabla_html
     espera ~1 s entre robots y página y cada página de json_api ~1 s: comportamiento correcto y
     documentado en §Cambios, pero conviene que el PO lo conozca antes de publicar.
Veredicto: VISTO BUENO
```

```text
Ronda 2 · Revisor: Validador · Claude Sonnet 5.5   Modo: ligera   Commit/rama revisada: 93c811f (feat/B50-cortesia-http-robots; diff 1e98d45..HEAD: 8321042 + 93c811f)
Verificación: make verificar test → verde (0 errores, mismos 5 avisos ajenos a B50; ATLAS: OK, con
  atlas generado cuadrado; gitleaks sin secretos; 886 passed, cobertura total 98 %, _cortesia.py 100 %).
Criterios de la tarjeta: cumplidos, sin regresión. El diff de src solo toca dominio_de y el
  constructor de FuenteTablaHtml; la composición no pasa nunca cortesía y reloj/espera a la vez
  (composicion.py solo inyecta cortesia). Pruebas de robots (criterio 2), P08/P09 y P14 siguen en verde.
Checklist de lineamientos: ✓ 1-8
Seguimiento de la ronda 1:
  1. RESUELTO. dominio_de = urlsplit(url).hostname or "": minúsculas, sin userinfo, sin puerto;
     sin autoridad (file://) sigue agrupando en "" como antes. tests/unit/test_cortesia.py cubre las
     cinco variantes (mayúsculas, :443, usuario@, combinación con :8443), el caso file:// y que dos
     grafías del mismo dominio comparten turno (una única espera de 0,5 s, reloj falso). Matiz
     aceptable: puertos distintos del mismo host comparten turno (se debe cortesía al servidor).
  2. RESUELTO. FuenteTablaHtml lanza ErrorConfiguracion al construir si cortesia va junto a
     reloj o espera (mensaje "excluyentes", sin datos sensibles); docstring actualizado; prueba
     test_la_cortesia_inyectada_excluye_el_par_reloj_espera_propio cubre ambos parámetros.
  3-4. Sin cambios: siguen siendo notas para el Coordinador/B51 (plan-pruebas P14; global a 1 s).
Hallazgos nuevos: Ninguno
Veredicto: VISTO BUENO   (la aprobación es decisión del PO)
```

## Cambios

<!-- Lo que irá al CHANGELOG al publicar (make release). Tipos: Añadido, Cambiado, Corregido, Eliminado, Seguridad.
     Si no hay nada visible para el usuario, escribe "- sin cambios visibles".
     Una entrada puede ocupar varios renglones: sangra los de continuación; terminan en la siguiente viñeta,
     encabezado o línea en blanco (make release y make fe-erratas los leen completos). -->

- Añadido: cortesía HTTP por dominio compartida (B50): los cuatro conectores
  (json_api, archivo, ckan —resolución, descarga y descubrimiento— y tabla_html)
  esperan su turno por dominio antes de cada petición, con la `CortesiaPorDominio`
  (`src/ingesta/fuentes/_cortesia.py`) que la composición comparte entre todo el
  proceso: turnos reservados bajo cerrojo, seguros para orígenes concurrentes, con
  reloj y espera inyectables.
- Añadido: clave global `rate_limit_default_por_dominio` en `Configuracion`
  (NFR6), validada con el nuevo `numero_positivo` (admite decimales: "0.5");
  la composición la siembra a "1" en instalaciones nuevas y la inyecta al arrancar.
- Impacto en comportamiento: un origen sin `cortesia.rate_limit` propio hereda el
  global (antes no esperaba); dos orígenes del mismo dominio ya no pueden hacer
  racha aunque corran en hilos distintos; el rate limit declarado manda sobre el
  global; un rate limit no válido (incluido NaN/infinito, que se colaba) se
  rechaza antes del primer HTTP; `tabla_html` sigue consultando el robots.txt del
  origen antes de la página (denegación: `ErrorRobots` sin descargar, la versión
  anterior queda intacta) y los demás conectores no añaden solicitudes a dominios
  ajenos (ninguno consulta robots.txt: probado); sin rate limit declarado ni
  global no hay espera artificial; sin reintentos ni backoff (B51).
- Atlas actualizado: subsistemas/fuentes y subsistemas/config · INTERFACES
  API-config-limites e INTF-nucleo-fuente · CONTRATOS json-api/archivo/ckan/
  tabla-html-declarativa · LIMITACIONES (ancla de línea) · `generado/`
  regenerado con `make atlas`.
- Corregido (ronda 2): la clave de cortesía por dominio se normaliza —host en
  minúsculas, sin credenciales y SIN puerto, porque la cortesía es por dominio
  y no por endpoint—: `HTTPS://User@DATOS.ejemplo.es:443/` comparte turno con
  `https://datos.ejemplo.es/` en vez de contar como dominio distinto.
- Cambiado (ronda 2): `FuenteTablaHtml` rechaza al construir la combinación de
  `cortesia` inyectada con `reloj`/`espera` propios (`ErrorConfiguracion`);
  antes el par se ignoraba sin aviso. El reloj y la espera de la cortesía
  compartida se inyectan en la propia `CortesiaPorDominio`.

## Notas

<!-- Diario breve con fecha: qué avancé · qué bloquea · qué sigue. -->

- 2026-10-03 · Tarjeta preparada para F02. Prioridad propuesta, pendiente de decisión del PO.
- 2026-10-12 · Implementada en feat/B50-cortesia-http-robots. Decisiones: (1) el
  global heredado viaja DENTRO de la `CortesiaPorDominio` (un solo objeto inyectado
  por conector; ckan se lo pasa a su `FuenteArchivo` interna: resolución y descarga
  comparten turnos, cada URL por su dominio); (2) el turno se RESERVA bajo cerrojo
  antes de dormir (antes se marcaba tras dormir): el comportamiento secuencial no
  cambia (las pruebas de B12 siguen en verde) y los hilos concurrentes obtienen
  turnos separados; (3) `numero_positivo` en `limites.py` para límites con
  decimales, con la unidad en el mensaje. Pruebas: 878 en verde, incluidas 27
  nuevas (P14 en los cuatro test de integración + P09 + cableado de composición).
  ⚠️ Bloqueos de sandbox: no puedo ejecutar `make` (tablero lo regeneró el gancho
  del kit, pero `make atlas`/`make verificar`/`make lint` quedan sin correr) ni
  `uv run ruff`/`uv run python`: `docs/atlas/generado/` está DESFASADO hasta que
  alguien haga `make atlas`, y el lint/format debe pasarlo el portero. Sigue: 1)
  `make atlas` y subirlo a esta rama; 2) `make verificar test` en verde; 3) Validador.
- 2026-10-12 · Para el Coordinador: `archivo.py` queda en 409 líneas (> 400 del
  atlas; aviso no bloqueante). Propongo tarjeta para partir la entrega al catálogo
  (`_entregar_campos`/`_validar_plan`/`_validar_contexto`/`_rechazar_colision`,
  hoy duplicada en json_api, archivo y tabla_html) en un módulo privado común.
  Para B51: el hueco dejado a propósito es reintento/backoff; la cortesía ya
  queda lista para espaciar también los reintentos.
- 2026-10-12 · Cierre (relevo de la implementación): `make atlas` regenerado y
  `archivo.py` recortado a 392 líneas moviendo el resolutor de hoja a
  `_celdas_archivo.hoja_de` (sin cambio de comportamiento); resueltos 4 hallazgos
  de lint/format que la sesión previa no pudo correr (imports, 3 líneas largas).
  `make verificar test` en verde: 0 errores y 878 pruebas.
- 2026-10-12 · Ronda 2: solo los hallazgos menores 1 y 2 (el 3 es de
  plan-pruebas.md, del Coordinador; el 4, nota para el Coordinador/B51).
  (1) `dominio_de` ahora devuelve `urlsplit(url).hostname` —minúsculas, sin
  userinfo, sin puerto: la cortesía es por dominio, no por endpoint, así que el
  puerto NO forma parte de la clave—, con clave vacía si no hay autoridad (como
  el `netloc` vacío de antes). (2) `FuenteTablaHtml` rechaza al construir
  `cortesia` junto a `reloj`/`espera` (`ErrorConfiguracion`, la opción que la
  revisión prefería): es lo coherente, los otros tres conectores ni aceptan el
  par. Pruebas: 7 nuevas en `tests/unit/test_cortesia.py` (variantes
  mayúsculas/puerto/usuario@ parametrizadas, clave vacía y turno compartido
  entre grafías) + 1 de rechazo en `test_tabla_html.py`. `make atlas`
  regenerado (líneas de `_cortesia` y la prueba nueva); `make verificar test`
  en verde. En esta sesión el sandbox SÍ permitió `make`/`uv`.
