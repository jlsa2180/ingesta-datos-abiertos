# B23 — Web local mínima: registrar y listar orígenes

ESTADO: Hecho
TIPO: funcionalidad
FASE: F01
PRIORIDAD: 10
CUBRE: O2, NFR2
PRUEBAS: P05
RESPONSABLE: Desarrollador
MODELO: GLM 5.3 Flash
CREADA: 2026-09-21
INICIO: 2026-09-27
CIERRE: 2026-09-27
RAMA: feat/B23-web-local
BLOQUEO: —
APROBADO: PO · 2026-09-27
VERSION: v0.2.0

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

- **Objetivo:** Ofrecer la primera web local operativa para dar de alta manualmente un origen,
  lanzar su primera ingesta sin bloquear la interfaz y listar los orígenes con su destino y estado,
  en español e inglés.
- **Contexto:** depende de B19, B20, B21, B22, B29 y de los conectores B09/B10/B12/B13,
  todos terminados · SUB-web (crear su ficha) y SUB-config · fila CHANGE-MAP «nuevo puerto o tipo
  público» de SUB-catalogo y «alta/consulta de catálogo» de SUB-almacenamiento · D4 y D11 ·
  API-nucleo-ejecutar-ingesta, API-almacenamiento-repositorio como implementación interna,
  INTF-nucleo-fuente y los contratos declarativos de los conectores · regla de arquitectura:
  `web` importa únicamente de `nucleo` y `catalogo`; la composición puede conectar esos puertos
  con `almacenamiento` y `fuentes`, pero no introduce SQL ni HTTP en `web`.
- **Ficheros:** `src/ingesta/web/` (factoría de aplicación, rutas, formularios y plantillas),
  `src/ingesta/config/i18n/` (catálogos `es`/`en` y cargador), `src/ingesta/catalogo/`
  (DTO/puerto de alta y listado), `src/ingesta/nucleo/` (puerto/servicio de despacho no
  bloqueante), implementación del nuevo puerto en `src/ingesta/almacenamiento/`, raíz de
  composición de la aplicación si hace falta, `tests/unit/test_i18n.py`,
  `tests/integracion/test_web.py`, `tests/e2e/test_web_origenes.py`, atlas y contratos afectados.
- **Criterios de aceptación:**
  1. `GET /origenes` devuelve HTML y lista todos los orígenes ordenados de forma estable con
     nombre, tipo, destino y estado derivado de su última ejecución: `nunca_ejecutado`,
     `ok`, `ok_con_cambios`, `error` o `pausado`; un catálogo vacío se representa sin error.
  2. `GET /origenes/nuevo` y `POST /origenes` permiten el alta manual básica de nombre,
     descripción opcional, tipo, URL, configuración de extracción como JSON, clave de fila como
     lista de nombres y política de versiones. Los errores de formulario conservan los valores,
     no crean registros parciales y se muestran en el mismo idioma.
  3. El destino por defecto es el `sqlite_interna` ya registrado. Como alternativa, el usuario
     puede elegir `csv` e indicar una carpeta local; la composición crea/reutiliza un destino CSV
     válido sin exponer rutas SQL ni objetos de almacenamiento a la web. `bd_externa` no aparece.
  4. El alta usa un puerto público de `catalogo`, con DTO inmutable y resultados aptos para la
     presentación; `almacenamiento` lo implementa sobre `Repositorio`. Ningún módulo bajo
     `src/ingesta/web/` importa `almacenamiento`, `fuentes`, `sqlite3` ni `httpx`; el ensamblado de
     conectores y persistencia queda en una raíz de composición separada.
  5. Tras un alta válida, la primera ingesta se entrega a un despachador de `nucleo` y la respuesta
     HTTP redirige sin esperar a que la extracción termine. El despachador limita a una ejecución
     simultánea por origen, captura el fallo dentro de la ejecución auditable y ofrece cierre
     ordenado al apagar la aplicación; no crea una cola distribuida ni cambia B22.
  6. El tipo de origen selecciona exclusivamente uno de los conectores existentes y entrega su
     configuración declarativa intacta después de validarla; un tipo desconocido o JSON inválido
     falla antes del alta y antes de cualquier HTTP. Las pruebas usan dobles/fixtures, nunca red.
  7. La elección de clave se persiste en `Origen.clave` y admite lista vacía (hash de fila). El
     listado vuelve a leer el catálogo persistido: no depende de estado en memoria de la sesión.
  8. Todos los textos visibles —títulos, etiquetas, opciones, botones, vacíos, validaciones y
     mensajes— son claves de catálogos `es` y `en`; ambos tienen exactamente las mismas claves y
     las plantillas no contienen textos visibles en duro (P05). El idioma se elige por parámetro o
     configuración con una regla determinista y fallback documentado.
  9. La factoría de FastAPI recibe los puertos/servicios inyectados; importar el módulo no abre la
     base, no arranca hilos ni hace HTTP. `make run` crea la composición local y el cierre libera
     despachador, programador y repositorio.
  10. El atlas documenta SUB-web, el nuevo puerto de catálogo, el despacho no bloqueante y el flujo
      `formulario → catálogo → despacho → listado`; `make atlas-check` conserva la dirección de
      dependencias acordada.
- **No-objetivos:** no wizard, descubrimiento guiado ni mapeo visual (F04); no carpetas ni
  subcarpetas (B16); no historial/detalle de ejecuciones (B24); no edición o borrado de orígenes;
  no credenciales (B25), autenticación, usuarios ni permisos; no JavaScript, SPA ni build de
  frontend; no medir todavía los umbrales de carga de P06/B33; no cambiar conectores, scheduler,
  esquema de configuración exportable ni contratos de publicación.
- **Cómo probar:** `make verificar test`; `tests/unit/test_i18n.py` compara claves `es/en` y
  referencias de las plantillas (P05); `tests/integracion/test_web.py` usa `TestClient`, SQLite y
  despachador/conectores falsos para altas válidas e inválidas, ambos destinos, idioma y regla de
  imports; `tests/e2e/test_web_origenes.py` registra un origen con fixture local, comprueba que la
  petición no espera al doble bloqueado, libera la ejecución y verifica el estado persistido en el
  listado. Sonda adicional: importar `ingesta.web` no crea ficheros, hilos ni tráfico.

## Revisión

<!-- Plantilla C (la rellena el Validador). Una ronda = un bloque; si hay CAMBIOS, la siguiente ronda AÑADE otro bloque
     debajo (no se borra el anterior): así se mide el retrabajo. -->

```
Ronda 1 · Revisor: Validador (Claude Sonnet 5)   Modo: completa   Commit/rama revisada: 198f00b (feat/B23-web-local, base main)
Verificación: make verificar test secretos → verde (509 pruebas, cobertura 96 %; src/ingesta/composicion.py al 0 %)
Criterios de la tarjeta: cumplidos 1,2,3,4,6,7,9,10 · parcial 5 (ver hallazgo 3) · incumplido 8 (ver hallazgo 1)
Checklist de lineamientos: ✓ 1-7 | hallazgo en 8 (seguridad/i18n, ver hallazgo 1)
Hallazgos:
1. (BLOQUEANTE) Criterio 8 no se cumple para los mensajes de validación del alta: las
   excepciones `ErrorAltaOrigen` están siempre en español a pesar de que la etiqueta que las
   envuelve sí se traduce. Reproducido con `idioma=en`:
   `POST /origenes` con `nombre=""` → 400, `role="alert"` muestra
   "The source could not be registered: nombre: obligatorio" (mensaje de datos en español
   dentro de una página en inglés). Mismo patrón en `catalogo/origenes.py`
   (`"configuracion_extraccion: JSON inválido (...)"`, `"debe ser un objeto JSON..."`) y en
   `almacenamiento/puerto_origenes.py` (`"tipo: conector desconocido..."`,
   `"destino: tipo no soportado..."`, `"el destino csv necesita una carpeta"`). Ninguno de
   estos textos es clave de `config.i18n`, y `test_i18n.py`/`test_web.py` no cubren el
   contenido de `error`, solo la plantilla y la etiqueta que lo rodea. Corrección concreta:
   que `ErrorAltaOrigen` lleve una clave i18n (o un código estructurado) en vez de un
   `str` ya formateado en español, y que `app.py` resuelva el texto con `t(...)` antes de
   renderizarlo; añadir una prueba que compruebe `idioma=en` sobre cada camino de error
   (nombre/tipo/url vacíos, tipo desconocido, JSON inválido, csv sin carpeta).
2. (menor) `src/ingesta/composicion.py` tiene 0 % de cobertura automatizada (40 sentencias)
   pese a ser el único camino que ensambla repositorio real, `Despachador`, `Programador`
   y el cierre ordenado que usa `make run`; el propio diario de la tarjeta reconoce que solo
   se "comprobó a mano". Repetí esa comprobación de forma independiente: arrancar
   `uvicorn ingesta.composicion:app` en un directorio temporal, `GET /origenes` (200),
   `POST /origenes` con alta válida (303, aparece en el listado) y `CTRL-C` para el cierre
   ordenado funcionan correctamente sin `--workers`. Al apagar aparece en el log
   `Error getting due jobs from job store 'default': Cannot operate on a closed database.`
   — una carrera pre-existente entre el hilo en segundo plano de APScheduler
   (`BackgroundScheduler.shutdown(wait=False)`, código de B22, no tocado por B23) y el
   cierre del job store; no aparece en `tests/integracion/test_programador_persistente.py`
   porque esas pruebas no dejan correr el scheduler el tiempo suficiente para que compita
   con el cierre. No bloquea B23 (comportamiento heredado de B22, no cambia el resultado
   observable: la app cierra igual) pero conviene una tarjeta de mantenimiento para (a)
   dar a `composicion.py` una prueba real bajo `TestClient` que ejercite alta+cierre sin el
   `Programador` (ya que con él reproduce `LIMIT-nucleo-programador-hilo-unico`, documentado
   y confirmado) y (b) investigar el orden de cierre del scheduler para que no loguee ese
   error de carrera. Nota para BXX (nueva tarjeta de mantenimiento; no B23).
3. (menor) LIMIT-web-alta-csv-destino-huerfano y LIMIT-nucleo-programador-hilo-unico están
   documentadas con honestidad en el atlas y explican por qué la composición completa con
   `Programador` no se prueba bajo `TestClient`; las reproduje de forma independiente
   (`sqlite3.ProgrammingError: SQLite objects created in a thread can only be used in that
   same thread` al montar `construir_app` + `TestClient` con el `Programador` real) y
   confirman lo declarado. Sin corrección exigida en esta ronda; ya está registrado como
   deuda de riesgo medio.
4. (menor) La advertencia `StarletteDeprecationWarning: Using httpx with starlette.testclient
   is deprecated; install httpx2` solo aparece por `fastapi.testclient`/`starlette.testclient`
   (herramienta de pruebas), nunca por código bajo `src/ingesta/web/` — el propio
   `test_web.py::test_ningun_modulo_de_web_importa_almacenamiento_fuentes_sqlite3_ni_httpx`
   lo confirma por AST. Es deuda aceptable de la cadena de pruebas, no una incompatibilidad
   real de producción; no bloquea B23.

Sondas propias adicionales (independientes de las del Desarrollador), todas en verde salvo
lo anotado en el hallazgo 1:
- Dos `POST /origenes` concurrentes (5 hilos) con el mismo nombre sobre `RepositorioOrigenes`
  real (SQLite WAL): 1 alta 303, 4 rechazadas 400, un solo origen persistido — sin duplicados
  ni bloqueo.
- HTML malicioso en `nombre`/`descripcion` y en el propio mensaje de error (`tipo` con
  `<script>...</script>`): escapado correctamente en listado y en la página de error
  (Jinja2 autoescape activo).
- `ingesta.composicion` real bajo `uvicorn` (sin `--workers`) en directorio temporal: arranque,
  alta válida, listado y cierre ordenado con `CTRL-C`, sin red — ver hallazgo 2 para el único
  matiz encontrado.
- Repetidas las trazas de importación de `ingesta.web` (`test_importacion_web.py`) de forma
  manual: sin hilos, ficheros ni sockets.
- Confirmado el orden estable del listado (`ORDER BY nombre` en `_catalogo.py`) y que
  `TIPOS_ORIGEN_DISPONIBLES`/`TIPOS_DESTINO_DISPONIBLES` excluyen `socrata` y `bd_externa`
  respectivamente, coherente con criterios 3 y 6.
- No repetí P03/P06 (fuera de alcance de B23, la tarjeta no los declara; solo P05, cubierto
  salvo el hallazgo 1).

Veredicto: CAMBIOS
```

```
Ronda 2 · Revisor: Validador (Claude Sonnet 5)   Modo: ligera (mecánica: solo la corrección del hallazgo 1)   Commit/rama revisada: 331fe19 (feat/B23-web-local, base de la corrección 8aeef8e; funcional 8dfb4c6)
Verificación: make verificar test secretos → verde (seguimiento 0 errores/0 avisos, atlas OK, gitleaks sin secretos, 534 pruebas, cobertura 96 %; src/ingesta/composicion.py sigue al 0 %, nota para BXX de la ronda 1, no repetida aquí)
Criterios de la tarjeta: cumplidos 1-10, incluido el 8 (cierre del hallazgo 1)
Checklist de lineamientos: ✓ 1-8

Cierre del hallazgo 1 (BLOQUEANTE, ronda 1):
- `ErrorAltaOrigen` (`src/ingesta/catalogo/origenes.py`) ya no compone texto: solo transporta
  `codigo` (clave estable de `config.i18n`) y `parametros` (str). Repasado en código: ningún
  `raise ErrorAltaOrigen("...")` con frase formateada queda en `catalogo/origenes.py`,
  `almacenamiento/puerto_origenes.py` ni `web/formularios.py` — todos usan códigos
  `alta_error_*`.
- `web/app.py::_mensaje_de_error` resuelve `texto(idioma, error.codigo).format(**error.parametros)`
  antes de renderizar; cualquier `ValueError` no previsto cae a `alta_error_interno` traducido
  (no filtra excepciones internas). El escapado de `{nombre}`/`{existente}`/`{tipo}` etc. lo sigue
  haciendo el autoescape de Jinja2 sobre el HTML ya interpolado, no el `.format`.
- `es.TEXTOS`/`en.TEXTOS` tienen exactamente las mismas claves
  (`test_es_y_en_tienen_exactamente_las_mismas_claves`, y repetido a mano:
  `set(es.TEXTOS) == set(en.TEXTOS)` → True, 10 claves `alta_error_*` nuevas en ambos).
  `test_todos_los_codigos_de_error_del_alta_existen_en_ambos_catalogos` extrae por AST todos los
  `ErrorAltaOrigen("código")` de `catalogo/origenes.py`, `almacenamiento/puerto_origenes.py` y
  `web/formularios.py` y confirma que cada uno está en `es` y en `en`; repetido a mano contando
  los `raise ErrorAltaOrigen(` del código fuente (9 códigos distintos) contra ambos catálogos:
  los 9 están en los dos.
- Nuevo `ErrorNombreColisiona` (`almacenamiento/modelos.py`, subclase de `ValueError`) queda
  interno a `almacenamiento`: `_catalogo.py` la lanza con `nombre`/`existente` como atributos
  (no como texto), `puerto_origenes.py` la captura y la reconvierte a
  `ErrorAltaOrigen("alta_error_nombre_colisiona", ...)` — `web` sigue sin ver ningún tipo de
  `almacenamiento` (confirmado por `test_ningun_modulo_de_web_importa_almacenamiento_...`, AST,
  sigue en verde) y el contrato público de `PuertoOrigenes.dar_de_alta` no cambia de forma
  (sigue devolviendo `ResumenOrigen` o lanzando `ErrorAltaOrigen`).
- Nombre no normalizable: `RepositorioOrigenes.dar_de_alta` llama a
  `normalizar_identificador(solicitud.nombre)` en un `try` **antes** de `self._resolver_destino`,
  o sea antes de crear cualquier destino csv nuevo — reduce la ventana de
  LIMIT-web-alta-csv-destino-huerfano, tal como describe la nota de la ronda de corrección.

Reproducciones independientes con TestClient (script ad-hoc, descartado tras usarlo), todas
conformes:
- Los 8 caminos de `CAMINOS_DE_ERROR` de `test_web.py` repetidos a mano en `en` y `es`: en cada
  uno el texto del idioma pedido aparece y el texto del otro idioma NO aparece en absoluto (nombre
  vacío, tipo vacío, url vacía, tipo desconocido, JSON inválido, JSON no-objeto, destino no
  soportado, csv sin carpeta). Añadidos también nombre duplicado y nombre no normalizable en
  ambos idiomas: mismo resultado, sin mezcla.
- `nombre="<script>alert(1)</script>"` con `tipo` desconocido (para forzar el 400 después de que
  el nombre llegue a la plantilla): la respuesta contiene `&lt;script&gt;alert(1)&lt;/script&gt;`
  y en ningún punto el fragmento sin escapar `<script>alert(1)</script>`; ningún origen se creó.
- Tras cada fallo (incluidos csv sin carpeta y nombre no normalizable con carpeta csv válida)
  comprobé `Repositorio.destinos()` antes y después: mismo número de destinos en los dos casos
  (no queda un destino csv huérfano) — confirma la reducción de ventana del hallazgo. También
  `origenes.listar()` vacío y `despachador.despachos == []` tras cada fallo.
- Página de error con `nombre="ConValor"` e `idioma=en`: `value="ConValor"` y
  `name="idioma" value="en"` presentes en el HTML devuelto — valores e idioma se conservan.
- No encontré ningún camino nuevo (respecto a la ronda 1) que filtre texto del idioma contrario.

Hallazgos: ninguno nuevo. Los hallazgos 2-4 de la ronda 1 (cobertura de `ingesta.composicion`,
carrera heredada de APScheduler al cerrar, advertencia Starlette/httpx) siguen abiertos tal cual
se registraron, explícitamente fuera de esta ronda de corrección (según la nota del diario del
27-09-2026) y sin agravarse: no bloquean B23; siguen siendo nota para BXX (mantenimiento).

Veredicto: VISTO BUENO
```

## Cambios

<!-- Lo que irá al CHANGELOG al publicar (make release). Tipos: Añadido, Cambiado, Corregido, Eliminado, Seguridad.
     Si no hay nada visible para el usuario, escribe "- sin cambios visibles". -->

- Añadido: primera web local (`GET/POST /origenes`, `GET /origenes/nuevo`) para registrar un
  origen a mano, elegir su destino (`sqlite_interna` por defecto o `csv`), lanzar su primera
  ingesta sin bloquear la respuesta y listar los orígenes con tipo, destino y estado
  (`nunca_ejecutado`/`ok`/`ok_con_cambios`/`error`/`pausado`); interfaz completa en español e
  inglés (`?idioma=es|en`, `es` por defecto).
- Añadido: `ingesta.composicion` (raíz de composición) para `make run`, y `Despachador`
  (`ingesta.nucleo`) para el despacho no bloqueante de ingestas.
- Corregido (ronda 1): los mensajes de validación del alta se muestran siempre en el
  idioma de la sesión: `ErrorAltaOrigen` transporta un código estable y parámetros
  (ningún texto por idioma en `catalogo` ni `almacenamiento`) y la web resuelve el texto
  con los catálogos `es`/`en`; se cubren también nombre duplicado y nombre sin
  identificador derivable. El escape HTML de los parámetros se conserva.
- Impacto en comportamiento: nueva dependencia `python-multipart` (formularios HTML);
  `make run` ahora arranca `ingesta.composicion:app` en vez de `ingesta.web.app:app`.
- Atlas actualizado: generado · subsistemas/web.md (nueva) · subsistemas/catalogo.md ·
  subsistemas/almacenamiento.md · subsistemas/nucleo.md · subsistemas/config.md ·
  INTERFACES INTF-catalogo-origenes, INTF-nucleo-despacho, API-config-i18n, API-web-crear-app,
  API-web-rutas-origenes · FLUJOS FLOW-web-alta-origen · DEPENDENCIAS DEP-python-multipart y
  regla `web` · LIMITACIONES LIMIT-web-alta-csv-destino-huerfano,
  LIMIT-nucleo-programador-hilo-unico, LIMIT-config-i18n-sin-negociacion-http
  (en la corrección de la ronda 1: contrato de errores en INTF-catalogo-origenes y
  API-web-rutas-origenes, y fila 3 de FLOW-web-alta-origen)

## Notas

<!-- Diario breve con fecha: qué avancé · qué bloquea · qué sigue. -->

- 2026-09-21 · Nueva en la migración.
- 2026-09-27 · DoR completado. Dependencias terminadas; la brecha de acceso se resuelve con un
  puerto nuevo en `catalogo` implementado por `almacenamiento`, sin romper `web → nucleo/catalogo`.
  Pasa a Listo con prioridad 10 propuesta. Orden recomendado por el Coordinador: B28 primero por
  el hueco activo de seguridad y B23 después; queda pendiente la ratificación del PO.
  ⏱ proceso: 18 min · 📖 leídos: ESTADO, B23, roadmap F01/F04, charter, P05/P06, D4/D11,
  SUB-nucleo/catalogo/almacenamiento/config, interfaces, contratos y APIs actuales · ⚠️ fricción:
  el modelo de catálogo vive aún en almacenamiento y exigía explicitar un puerto para que la web
  no incumpla su regla de dependencias
- 2026-09-27 · Implementados los diez criterios: puerto `catalogo.PuertoOrigenes` (DTO
  inmutables, `calcular_estado_origen`, `validar_configuracion_extraccion`) implementado por
  `almacenamiento.RepositorioOrigenes`; despacho no bloqueante con `nucleo.Despachador`
  (`ThreadPoolExecutor` local, una conexión SQLite por tarea); `web.crear_app` inyectable
  (`PuertoOrigenes`, `PuertoDespacho`, ganchos de ciclo de vida ASGI opcionales) sin efectos al
  importar; catálogos i18n es/en completos (`config.i18n`); raíz de composición
  `ingesta.composicion` para `make run`. Decisión de diseño clave: tanto `RepositorioOrigenes`
  como `Despachador` abren una conexión SQLite **nueva por llamada/tarea** en vez de compartir
  una: sqlite3 exige que cada conexión se use desde el hilo que la creó, y ni `TestClient` ni
  un `ThreadPoolExecutor` garantizan que sea el mismo hilo que montó la composición (mismo
  patrón que ya usaba `AlmacenTrabajosSQLite` en B22). `Programador` no se tocó (sigue con una
  única conexión persistente, patrón de B22): por eso la composición real completa
  (`ingesta.composicion`) no se prueba bajo `TestClient` con el programador incluido —
  documentado como LIMIT-nucleo-programador-hilo-unico— pero sí se comprobó a mano que
  funciona en un único hilo (equivalente a uvicorn real, sin `--workers`). Pruebas nuevas:
  `tests/unit/test_i18n.py`, `test_catalogo_origenes.py`, `test_despachador.py`,
  `test_importacion_web.py`; `tests/integracion/test_web.py` (altas válidas/inválidas, ambos
  destinos, idioma, catálogo persistente, regla de imports por AST); `tests/e2e/test_web_origenes.py`
  (alta real con `Despachador` real y una `Fuente` bloqueada por `threading.Event` hasta que la
  prueba la libera). `make verificar test secretos` en verde (509 pruebas, cobertura 96 %).
  ⏱ proceso: 210 min · 📖 leídos: tarjeta B23 completa, ADR-0005, definicion-tecnica.md
  (§Modelo de datos, §Arquitectura), código de nucleo/almacenamiento/catalogo/config/fuentes y
  sus pruebas de integración/e2e existentes, atlas.config.json · ⚠️ fricción: FastAPI/Starlette
  recientes ya no soportan `@app.on_event`, hubo que usar `lifespan` inyectable; `TestClient`
  ejecuta todo el ciclo ASGI en un hilo propio, lo que obligó a rediseñar `RepositorioOrigenes`
  y `Despachador` para abrir su propia conexión por operación en vez de compartir una; el atlas
  resuelve dependencias por nombre de fichero sin extensión, así que una plantilla llamada
  `base.html` colisionaba con imports de terceros como `apscheduler.jobstores.base` (se
  renombró a `layout.html`).
- 2026-09-27 · Corregida la ronda 1 (hallazgo 1, BLOQUEANTE): `ErrorAltaOrigen` ya no
  transporta texto en español; lleva `codigo` (clave estable de los catálogos i18n) y
  `parametros`, y `app.py` resuelve el mensaje final con el catálogo del idioma de la
  petición antes de renderizar (el escape HTML de los parámetros lo mantiene el
  autoescape de Jinja2, sin cambios). Además de los caminos enumerados por el Validador,
  se cerraron otros dos que también filtraban español a la página de error desde
  `almacenamiento` vía el `except ValueError`: nombre duplicado (colisión de formas
  normalizadas — nueva `ErrorNombreColisiona` en `almacenamiento.modelos`, con los
  nombres como atributos, reconvertida por el puerto al código
  `alta_error_nombre_colisiona`) y nombre del que no deriva identificador
  (`alta_error_nombre_no_normalizable`, que el puerto comprueba antes de resolver el
  destino, con lo que además estrecha la ventana de LIMIT-web-alta-csv-destino-huerfano).
  Pruebas nuevas: los 8 caminos de validación × ambos idiomas en `test_web.py` (cada uno
  comprueba también que no queda origen, destino ni despacho a medias), colisión y
  nombre no normalizable en ambos idiomas, conservación de valores e idioma en la página
  de error, y en `test_i18n.py` un antivaho que exige que todo código lanzado por
  `ErrorAltaOrigen` exista en `es` y `en` (mismo conjunto de claves ya estaba cubierto).
  Fuera de alcance y sin tocar: cobertura de `ingesta.composicion`, `Programador` y su
  carrera de APScheduler, advertencia Starlette/httpx, B35. `make verificar test
  secretos` en verde (534 pruebas, cobertura 96 %).
  ⏱ proceso: 95 min · 📖 leídos: tarjeta B23 (brief y ronda 1), ESTADO, ficha
  desarrollador, catalogo/origenes.py, almacenamiento (puerto_origenes, _catalogo,
  modelos, identificadores), web (app, formularios, plantillas), config/i18n,
  test_i18n/test_catalogo_origenes/test_web, INTERFACES y FLUJOS · ⚠️ fricción: el aviso
  del atlas por fichero de >400 líneas obligó a ubicar `ErrorNombreColisiona` en
  `modelos.py` en lugar de `_catalogo.py`
