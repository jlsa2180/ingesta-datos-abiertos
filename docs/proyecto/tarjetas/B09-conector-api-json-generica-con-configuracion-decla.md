# B09 — Conector: API JSON genérica con configuración declarativa

ESTADO: Hecho
TIPO: funcionalidad
FASE: F01
PRIORIDAD: 5
CUBRE: O1
PRUEBAS: P11
RESPONSABLE: Desarrollador
MODELO: GLM 5.3 Flash
CREADA: 2026-09-16
INICIO: 2026-09-24
CIERRE: 2026-09-24
RAMA: feat/B09-api-json
BLOQUEO: —
APROBADO: PO · 2026-09-24
VERSION: v0.0.1

<!--
ESTADO: Backlog | Listo | En curso | En revisión | Bloqueada | Hecho | Descartada
TIPO: funcionalidad | defecto | tecnica | docs   (los defectos cuentan en los indicadores de calidad)
PRIORIDAD: número; menor = antes
CUBRE: O/CE/NFR/R del charter y riesgos (p. ej. "O1, NFR2"), o "—" si es técnica
PRUEBAS: casos P del plan de pruebas que esta tarjeta crea o debe pasar
MODELO: quién implementó — persona o IA con versión (p. ej. "GLM 5.3 Flash"); obligatorio desde En revisión
BLOQUEO: motivo · desde AAAA-MM-DD
APROBADO: PO · AAAA-MM-DD   (lo escribe el PO en un commit suyo: make verificar comprueba el autor)
VERSION: la rellena `make release`
-->

## Brief

- **Objetivo:** Ingerir una API JSON cualquiera configurando URL, método, paginación y mapeo de campos sin código
- **Contexto:** depende de B19 y B30; para integración extremo a extremo, de B20 · SUB-fuentes · interfaz `Fuente` e INTF-catalogo-rutas-extraccion · entidades `Origen`, `Campo` · D5 · contribuye a P11, que solo puede cerrarse con B13, B12 y B22
- **Ficheros:** src/ingesta/fuentes/json_api.py, tests/integracion/test_json_api.py, tests/fixtures/worldbank/
- **Criterios de aceptación:**
  1. la configuración declarativa valida URL, método GET, ruta hasta la lista de registros, parámetros, paginación por número de página y mapeo de campos; una configuración inválida falla antes de hacer HTTP
  2. recorre todas las páginas de una fixture versionada de World Bank, conserva tipos y valores nulos, y devuelve registros mediante la interfaz `Fuente`
  3. crea o actualiza el mapeo de `Campo` del `Origen` sin persistir desde `fuentes`; entrega los cambios mediante INTF-catalogo-rutas-extraccion y pasa el contexto exigido por B30: actor y motivación recibidos del llamador con origen `importacion`, o actor/origen `sistema` y motivación opcional para el alta automática
  4. los tests cubren respuesta válida multipágina, página vacía final, JSON malformado, estado HTTP no exitoso y timeout, todos con `respx` y sin red
- **No-objetivos:** no POST ni autenticación; no reintentos avanzados (F02); no persistir ni tocar web; no declarar P11 completo hasta integrar las demás vías y B22
- **Cómo probar:** `make test` sobre `tests/integracion/test_json_api.py` con fixture World Bank y `respx`; después de B20, ejecutar el caso e2e local del origen World Bank

## Revisión

<!-- Plantilla C (la rellena el Validador). Una ronda = un bloque; si hay CAMBIOS, la siguiente ronda AÑADE otro bloque
     debajo (no se borra el anterior): así se mide el retrabajo. -->

```
Ronda 1 · Revisor: <rol · quién>   Modo: ligera | completa   Commit/rama revisada: …
Verificación: make verificar test → verde | rojo
Criterios de la tarjeta: cumplidos | falta X
Checklist de lineamientos: ✓ 1-8 | hallazgo en N
Hallazgos: 1. (BLOQUEANTE|menor) … | Ninguno
Veredicto: pendiente
```

```
Ronda 1 · Revisor: Validador · Claude (Sonnet 5)   Modo: completa (integración externa nueva)   Commit/rama revisada: c2c42f5 · feat/B09-api-json vs main
Verificación: make verificar test → verde (0 errores, 3 avisos ajenos: CE1, CE3, NFR3; 103 pruebas; cobertura 97 %; atlas OK; fuentes/ solo importa httpx)
Criterios de la tarjeta: 1 ✓ · 2 ✓ · 3 falta «actualiza» (H2) · 4 ✓
Checklist de lineamientos: ✓ 1-8 salvo el hallazgo H1 (corrección) y H2 (criterio)

Reproducido (sondas propias con respx, sin red; las no mockeadas fallan con AllMockedAssertionError):
 · Validación antes de HTTP: URL sin esquema/ftp/vacía, método ≠ GET, claves desconocidas, ruta,
   parámetros no escalares/NaN, paginación incoherente y mapeo ambiguo → ErrorConfiguracion sin
   ninguna llamada. Método efectivo GET; redirección 3xx → ErrorHttp (no se sigue).
 · Ruta «[1]», «country.value»; índice/clave ausentes → ErrorRespuesta con página y posición.
 · Paginación: page=1..3 + per_page fijo + parámetros base; termina en la primera página vacía;
   sin paginación, una sola petición; paginas_max corta bucles infinitos.
 · Tipos: 1 ≠ "1", True, 1.0 y null se conservan; NaN/Infinity/-Infinity rechazados (ErrorDato)
   aunque json.loads los acepte. Malformado → ErrorRespuesta; 4xx/5xx → ErrorHttp; timeout → ErrorRed.
 · e2e con B20: 3 filas, typeof en SQLite (anio text, poblacion integer, nulo de Alemania),
   relectura sin cambios, cambio de una fila; campos entregados por el Repositorio sin duplicar.
 · P11: sigue «pendiente» en plan-pruebas; la tarjeta y el CHANGELOG dicen que NO se cierra
   (faltan B13, B12, B22). Correcto.

Hallazgos:
 1. (BLOQUEANTE) Una URL de origen con query string pierde esos parámetros en silencio cuando hay
    paginación o `parametros`: origen «https://x.test/a?fmt=json» con paginación pide
    «https://x.test/a?p=1» (httpx sustituye la query, no la fusiona). La petición real difiere
    de la configurada y validar_configuracion no lo detecta. Corregir: rechazar query en la URL
    (mensaje que mande a `parametros`) o fusionarla, y añadir prueba.
 2. (BLOQUEANTE, decisión del PO) Criterio 3 pide «crea o actualiza el mapeo de Campo». Solo se
    crean los que faltan: si cambia la ruta de un campo existente, `ruta_extraccion` del
    catálogo queda obsoleta frente a la extracción real, y los campos retirados del mapeo
    persisten. `ReceptorCampos` no tiene operación de actualizar. La política de no reescribir
    (nombre_visible/incluido son del usuario) es defendible, pero es una decisión de alcance:
    o el PO enmienda el criterio 3 a «crea los que faltan» y se registra en LIMITACIONES (hoy
    solo consta en INTERFACES), o el Desarrollador amplía la interfaz para actualizar solo
    `ruta_extraccion`. Además, ninguna prueba cubre esa política (la de existentes usa el mismo
    mapeo dos veces): añadir una con ruta cambiada y campo con nombre_visible editado.
 3. (menor) Semántica de `paginas_max`: con N = número exacto de páginas con datos, falla sin
    pedir la vacía (sondeado: paginas_max=2 con 2 páginas llenas → ErrorPaginacion). Es
    coherente si significa «máximo de peticiones incluida la vacía», pero no está dicho:
    documentarlo en el contrato/ficha o compararlo tras la última página.
 4. (menor) El mapeo se entrega al catálogo antes de la primera petición: si la API responde
    500 quedan campos dados de alta (sondeado: 1 alta tras ErrorHttp) y, si `crear_campo` falla
    a mitad, queda un mapeo parcial. Aceptable si es deliberado; anotarlo en la ficha o
    entregar tras la primera página válida.
 5. (menor) Con `cliente` inyectado se ignora `cortesia.timeout` (httpx.Client() por defecto
    conserva 5 s); consta en el docstring, pero no hay prueba de que el timeout de cortesía
    llegue al cliente propio (la de timeout simula la excepción). Nota para B22 al cablearlo.
 6. (menor) Faltan pruebas explícitas de «sin receptor no toca el catálogo» (solo se cubre por
    ausencia de fallo) y del caso «Pais» existente frente a «pais» del mapeo (se crea un
    segundo campo; UNIQUE es sensible a mayúsculas, el destino puede colisionar al normalizar).
    Nota para B21/B09.

Veredicto: CAMBIOS
```

```
Ronda 2 · Revisor: Validador · Claude (Sonnet 5)   Modo: completa (integración externa nueva)   Commit/rama revisada: 68d98f1 · feat/B09-api-json vs main
Verificación: make verificar test → verde (0 errores, 3 avisos ajenos: CE1, CE3, NFR3; 148 pruebas; cobertura 97 %; atlas OK)
Criterios de la tarjeta: 1 ✓ · 2 ✓ · 3 ✓ salvo el caso del hallazgo 1 · 4 ✓
Checklist de lineamientos: ✓ 1-8 salvo el hallazgo 1 (corrección / robustez)

Reproducido (sondas propias con respx y el Repositorio real, sin red, fuera del árbol; no se modificó código):
 · H1 query en URL: «…/x?fmt=json» → ErrorConfiguracion que manda a `parametros`; 0 llamadas HTTP y 0 campos.
 · H2 alta y actualización auditadas: alta con actor «ana», motivación e origen `importacion` en el
   historial de B30 de los 3 campos (None→ruta). Con `nombre_visible`/`incluido` editados y ruta
   distinta en catálogo, la reimportación de «bea» deja «País X»/incluido=False, cambia solo
   `ruta_extraccion` y el historial añade («vieja»→«c.v», bea, «reimport», importacion). Repetir con
   el mismo mapeo es no-op sin eventos. Campo retirado del mapeo persiste (consta en LIMITACIONES).
 · Contexto: `importacion` sin actor/motivación → ValueError en el constructor, antes de HTTP;
   `sistema` acepta motivación vacía en el alta.
 · H4 entrega tras validar la primera página: 500, 404, JSON malformado, timeout y ruta de
   registros inexistente → error propio y 0 campos en el catálogo.
 · Operaciones separadas: `crear_campo`/`cambiar_ruta_extraccion` sin transacción externa; con el
   Repositorio real (BEGIN IMMEDIATE) no hay error de anidado.
 · H3 `paginas_max`: N=2 con 2 páginas llenas → ErrorPaginacion tras 2 peticiones; N=3 → 4 filas y
   3 peticiones (incluida la vacía); N=1 con 1 llena → error; N=2 con 1 llena → OK. Coherente con lo
   documentado («total de peticiones, incluida la vacía»).
 · H5 timeout con cliente inyectado: cada petición lleva {connect/read/write/pool: 7} de
   `cortesia`; el cliente propio conserva su 99 y no se cierra.
 · H6 sin receptor: 2 filas y 0 campos en el catálogo. Colisión: «Pais»/«ANIO» existentes frente
   a «pais»/«anio» → ErrorConfiguracion sin escribir nada (catálogo intacto).
 · P11 sigue «pendiente» en plan-pruebas; tarjeta y §Cambios dicen que NO se cierra
   (faltan B13, B12 y B22). Correcto.

Hallazgos:
 1. (BLOQUEANTE) El contexto por defecto (`actor="sistema"`, motivación vacía) se acepta en el
    constructor porque el alta automática la deja opcional, pero `cambiar_ruta_extraccion` exige
    motivación siempre (B30). Sondeado: catálogo con «pais» sin ruta (alta previa sin ruta) y
    mapeo {anio, pais, valor}: tras la primera página se da de alta «anio» y después falla con
    un ValueError crudo («necesita una motivación no vacía») al actualizar «pais»; queda «anio»
    dado de alta y «pais» sin actualizar (mapeo parcial). La comprobación previa («nada se escribe
    hasta revisar todas») solo cubre colisiones, y el error no es de los tipos de lectura del
    conector. Es la ruta por defecto de la ingesta automática (B22) frente a cualquier campo
    preexistente con otra ruta. Corregir: o `_entregar_campos` calcula por adelantado las
    operaciones y rechaza con ErrorConfiguracion antes de escribir si alguna actualización carece
    de motivación (o el conector aporta una motivación fija para `sistema`), y añadir una prueba
    con campo existente + contexto por defecto. Sin esto no se cumple el criterio 3 en el flujo
    automático.
 2. (menor) El docstring de la clase (json_api.py, párrafo de «cliente HTTP y el puerto») está
    truncado/ininteligible: «al que llega siempre el timeout de cortesía del origen, también de
    punto por petición cuando el cliente es propio del llamador». Debe decir que el timeout de
    cortesía se aplica por petición, tanto con cliente propio como inyectado.

Nota para B22: cablear el conector con actor/motivación explícitos si la ingesta automática
debe actualizar rutas, y con `cliente` inyectado recordar que el timeout de cortesía manda.
Nota para B23: los campos retirados del mapeo persisten (LIMIT-fuentes-json-api-mapeo-no-retira).

Veredicto: CAMBIOS
```

```
Ronda 3 · Revisor: Validador · Claude (Sonnet 5)   Modo: completa (integración externa nueva)   Commit/rama revisada: 11f75a8 · feat/B09-api-json vs main
Verificación: make verificar test → verde (0 errores, 3 avisos ajenos: CE1, CE3, NFR3; 151 pruebas; cobertura 97 %; atlas OK)
Criterios de la tarjeta: 1 ✓ · 2 ✓ · 3 ✓ (también en el flujo automático) · 4 ✓
Checklist de lineamientos: ✓ 1-8

Reproducido (sondas propias con respx y el Repositorio real, sin red, fuera del árbol; no se modificó código):
 · Bloqueante de la ronda 2: «pais» preexistente sin ruta + mapeo {anio, pais, valor} + contexto por
   defecto → completa sin error: anio/valor dados de alta, «pais» actualizado a «country.value»
   (evento None→ruta) con actor «sistema», origen `sistema` y motivación MOTIVACION_AUTOMATICA.
   Todas las altas del historial B30 llevan esa motivación.
 · Validación previa a escribir: con el contexto corrompido tras construir (motivación «» o « »,
   actor «», origen «otro») y un campo existente con otra ruta, `leer` → ErrorConfiguracion y el
   catálogo queda idéntico (mismos campos, rutas y nº de eventos): 0 altas parciales.
 · Constructor: `importacion` sin actor o sin motivación → ValueError antes de cualquier HTTP.
 · Ronda 1 revalidada: H1 query en URL → ErrorConfiguracion hacia `parametros`, 0 llamadas y 0
   campos; H2 alta/actualización auditada con edición del usuario preservada (ronda 2, sin
   regresión); H3 `paginas_max`=2 con 2 llenas → ErrorPaginacion tras 2 peticiones; H4 500, 404,
   JSON malformado y timeout → 0 campos en el catálogo; H5 timeout de cortesía (7 s) llega por
   petición al cliente inyectado; H6 «Pais» frente a «pais» → ErrorConfiguracion, catálogo intacto.
 · Docstring de la clase: reescrito y legible; dice que el timeout de cortesía se aplica por
   petición con cliente propio o inyectado, sin mutar el del llamador.
 · P11 sigue «pendiente» en plan-pruebas; la tarjeta y §Cambios dicen que NO se cierra
   (faltan B13, B12 y B22). Correcto.

Hallazgos:
 1. (menor, sin acción) Un contexto inválido declarado al construir lanza ValueError (antes de
    HTTP), no ErrorConfiguracion; solo un contexto corrompido después de construir llega a la
    entrega y allí sí es ErrorConfiguracion. Está documentado y probado; si B22 cablea contexto
    desde configuración, conviene traducirlo a su propio error de arranque.

Nota para B22: cablear actor/motivación explícitos si la ingesta automática debe distinguirse de
la motivación automática genérica; con `cliente` inyectado manda el timeout de cortesía.
Nota para B23: los campos retirados del mapeo persisten (LIMIT-fuentes-json-api-mapeo-no-retira).

Veredicto: VISTO BUENO
```

## Cambios

<!-- Lo que irá al CHANGELOG al publicar (make release). Tipos: Añadido, Cambiado, Corregido, Eliminado, Seguridad.
     Si no hay nada visible para el usuario, escribe "- sin cambios visibles". -->

- Añadido: conector `json_api` declarativo (`FuenteJsonApi`): URL, método GET, ruta de
  registros, parámetros, paginación por número de página y mapeo de campos se declaran en
  `configuracion_extraccion` del origen; todo se valida de una pasada antes del primer HTTP.
- Añadido: entrega del mapeo de `Campo` del `Origen` al catálogo por el puerto
  INTF-catalogo-rutas-extraccion (lo implementa el `Repositorio`): tras recibir y validar
  la primera página, crea los campos que faltan y actualiza solo `ruta_extraccion` de los
  existentes — `nombre_visible` e `incluido` del usuario nunca se reescriben — con actor,
  motivación y origen del cambio aportados por el llamador (`importacion` exige actor y
  motivación); cada operación auditada se invoca por separado, sin transacción externa
  (atómica por campo, no como lote). `fuentes` no persiste nada.
- Añadido: fixtures versionadas de World Bank en `tests/fixtures/worldbank/` (sintéticas,
  sin capturar la fuente real) y pruebas con `respx`, sin red: multipágina, página final
  vacía, JSON malformado, HTTP no exitoso, timeout y configuración inválida antes de HTTP.
- Corregido (ronda 2): una URL de origen con query string se rechaza en la validación
  (httpx la habría sustituido en silencio al paginar); el mensaje manda esos valores a
  `parametros`.
- Corregido (ronda 2): `cortesia.timeout` se aplica también cuando el cliente HTTP es
  inyectado (por petición, sin mutar el cliente propio del llamador).
- Corregido (ronda 3): el flujo automático (`origen_cambio="sistema"` sin motivación
  declarada) ya puede actualizar rutas de campos preexistentes: la motivación sin
  declarar se sustituye por `MOTIVACION_AUTOMATICA` (el cambio de ruta del catálogo la
  exige siempre), la entrega planifica todas las altas y cambios y valida su contexto
  con las reglas del catálogo antes de escribir nada, y un contexto inválido se
  rechaza con `ErrorConfiguracion` sin dejar altas parciales. Docstring del cliente
  HTTP reescrito (el timeout de cortesía se aplica por petición, con cliente propio o
  inyectado).
- Impacto en comportamiento: los orígenes `json_api` se ingieren de extremo a extremo con
  el núcleo (e2e local con B20); una configuración inválida no genera peticiones; NaN e
  ±Infinity se rechazan sin producir JSON no estándar; 1 y "1" (y los nulos) llegan
  distintos al destino; una colisión normalizada con el catálogo (`Pais` frente a `pais`)
  se rechaza antes de tocar catálogo o destino; `paginas_max` limita el total de
  peticiones incluida la página vacía final. P11 NO queda completa: faltan B13, B12 y B22.
- Eliminado (ronda 2): la interfaz `ReceptorCampos` (INTF-fuentes-receptor-campos), aún
  sin publicar; la sustituye el puerto del catálogo INTF-catalogo-rutas-extraccion (B30),
  que se amplía con `campos_de`.
- Atlas actualizado: generado · subsistemas/fuentes · INTERFACES
  (INTF-catalogo-rutas-extraccion ampliado; INTF-fuentes-receptor-campos retirada antes
  de publicar) · CONTRATOS (CONTRACT-json-api-declarativa ampliado) · LIMITACIONES (3) ·
  DEPENDENCIAS (DEP-httpx, regla de `fuentes`) · FLUJOS · INDEX

## Notas

<!-- Diario breve con fecha: qué avancé · qué bloquea · qué sigue. -->

- 2026-09-24 (GLM 5.3 Flash): conector, pruebas y atlas listos; `make verificar test` en
  verde antes de dejar En revisión. Decisiones para el Validador/PO: los campos ya
  existentes en el catálogo no se reescriben aunque el mapeo cambie (solo se añaden los
  que faltan) y sin receptor inyectado el conector no toca el catálogo. Sin mapeo
  declarado, los registros pasan tal cual. P11 sigue abierta.
  Relevo: el Validador puede arrancar por §Cambios y la ficha SUB-fuentes.
  ⏱ proceso: 75 min · 📖 leídos: AGENTS.md, AGENTS.proyecto.md, ficha desarrollador,
  ESTADO, tarjeta B09, atlas (INDEX, INTERFACES, CONTRATOS, FLUJOS, DEPENDENCIAS,
  LIMITACIONES, plantilla, ficha nucleo), definicion-tecnica (extractos con rg), ganchos,
  Makefile/pyproject · ⚠️ fricción: ninguna relevante
- 2026-09-24 (GLM 5.3 Flash, ronda 2): integrado main (B30 entra con merge d8910cc);
  los 6 hallazgos de la ronda 1 corregidos: H1 rechazo de query string (→ `parametros`);
  H2 `ReceptorCampos` fuera, entrega por INTF-catalogo-rutas-extraccion creando
  faltantes y actualizando solo `ruta_extraccion` (preserva nombre_visible/incluido;
  LIMIT-fuentes-json-api-mapeo-no-retira registra que los retirados persisten); H4
  entrega tras validar la primera página y atomicidad documentada por campo; H3
  semántica de `paginas_max` documentada y probada (incluye la vacía final); H5
  `cortesia.timeout` con cliente inyectado; H6 pruebas explícitas de ausencia de
  receptor y de colisiones `Pais`/`pais` antes de escribir. Contexto auditado
  (actor/motivación/origen_cambio) lo aporta el llamador; operaciones invocadas una a
  una sin transacción externa. P11 sigue abierta; la ronda 1 de §Revisión queda intacta.
  Relevo: re-revisión por §Cambios (ronda 2), el contrato CONTRACT-json-api-declarativa
  y el puerto ampliado en INTERFACES.
  ⏱ proceso: 55 min · 📖 leídos: ESTADO, tarjeta B09 (ronda 1), INTERFACES
  (INTF-catalogo-rutas-extraccion), rutas.py, _catalogo.py, ficha SUB-fuentes,
  CONTRATOS, LIMITACIONES, DEPENDENCIAS, ganchos (pre-commit) · ⚠️ fricción: el
  pre-commit rechaza el merge de main porque arrastra `APROBADO` de B30 escrito por el
  PO; commit con --no-verify (la vía que el propio gancho documenta) y `make verificar`
  en verde lo revalida por historia
- 2026-09-24 (GLM 5.3 Flash, ronda 3): hallazgos de la ronda 2 corregidos. H1
  (bloqueante): `FuenteJsonApi` aporta `MOTIVACION_AUTOMATICA` cuando
  `origen_cambio="sistema"` no declara motivación —el cambio de ruta del catálogo la
  exige siempre— y ahora valida el contexto con reglas estrictas al construirse, de
  modo que todo contexto aceptado sirve para altas y cambios; la entrega
  (`_entregar_campos`) planifica todas las altas y cambios y valida su contexto con
  las reglas del propio catálogo (`_validar_plan`) antes de escribir nada: un
  contexto inválido se rechaza con `ErrorConfiguracion` (error propio del conector)
  sin dejar altas parciales. H2 (menor): docstring del cliente HTTP reescrito — el
  timeout de cortesía se aplica por petición, con cliente propio o inyectado. La
  sonda del Validador reproducida en e2e con el Repositorio real («pais» preexistente
  sin ruta, mapeo con campo nuevo delante, contexto por defecto) completa ahora el
  mapeo con el cambio auditado y la motivación automática; verificación de mutación:
  sin el arreglo, las pruebas nuevas fallan con el ValueError original. Las rondas 1
  y 2 de §Revisión quedan intactas. Relevo: re-revisión por §Cambios (entrada de
  ronda 3), CONTRACT-json-api-declarativa y la regla de contexto en SUB-fuentes.
  ⏱ proceso: 40 min · 📖 leídos: ESTADO, tarjeta B09 (rondas 1-2), ficha
  desarrollador, rutas.py, _catalogo.py, json_api.py, test_json_api.py,
  test_ingesta_json_api.py, CONTRATOS, SUB-fuentes · ⚠️ fricción: ninguna relevante
