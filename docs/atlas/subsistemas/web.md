# Subsistema: web

ID: SUB-web
RUTA: src/ingesta/web/
ESTADO: produccion
RESPONSABILIDAD: interfaz web local mínima (B23): registrar orígenes manualmente, lanzar su primera ingesta sin bloquear la interfaz, listar los orígenes con destino, estado y — desde B57 — su salud persistida de B53 (última ejecución, resultado, último error saneado, frecuencia y cadencia), consultar desde B24 el historial de ejecuciones de cada origen (listado con filtro y detalle), organizar desde B16 los orígenes en carpetas y subcarpetas y presentar desde B61 los avisos persistidos de B54 (abiertos e historial), en español e inglés
DEPENDE-DE: catalogo (INTF-catalogo-origenes: `PuertoOrigenes`; INTF-catalogo-ejecuciones: `PuertoEjecuciones`; INTF-catalogo-carpetas: `PuertoCarpetas`, B16; INTF-catalogo-avisos: `PuertoAvisos`, B61), nucleo (INTF-nucleo-despacho: `PuertoDespacho`), config (API-config-i18n), DEP-fastapi, DEP-jinja2
USADO-POR: ingesta.composicion (raíz de composición fuera de este subsistema: monta `RepositorioOrigenes`/`RepositorioEjecuciones`/`RepositorioCarpetas`/`Despachador`/`Programador` reales y llama a `crear_app`, que desde B61 recibe también el `RepositorioAvisos` compartido)
PROBADO-POR: tests/integracion/test_web.py, tests/integracion/test_web_carpetas.py, tests/integracion/test_puerto_ejecuciones.py, tests/e2e/test_web_origenes.py, tests/e2e/test_historial.py (P10), tests/e2e/test_carpetas.py (B16), tests/e2e/test_avisos.py (P18, B61), tests/unit/test_i18n.py (P05), tests/unit/test_importacion_web.py (sonda de importación)
DOCS: definicion-tecnica.md §Arquitectura e Interfaz MVP, D4, D7, D11, NFR2, NFR3, NFR7, tarjetas B23, B24, B16 y B61
RIESGO: medio
VERIFICADO: 2026-11-08

## Objetivo y límites

FastAPI + Jinja2, sin JavaScript ni build de frontend (D4). Expone las rutas siguientes:

- `GET /avisos` (B61): la sección de avisos —abiertos e historial por separado, con sus
  estados vacíos— de la entidad persistida por B54, enlazada desde la navegación del
  `layout`. Cada aviso identifica su origen por nombre, presenta su categoría traducida
  (`categoria_*`), las ocurrencias del episodio y el `detalle` re-saneado
  (`catalogo.detalle_error_seguro` al construir la vista), y solo enlaza al detalle de
  ejecución existente cuando tiene `ejecucion_id`: el retraso, sin ejecución, no inventa
  enlace. El estado de entrega no se presenta: no es señal de lectura del usuario.
- `GET /origenes`: la vista de orígenes (B16; salud desde B57): la raíz y el árbol de
  carpetas navegable siempre visibles, camino de navegación (breadcrumb), y en la
  carpeta pedida (`?carpeta=`; la raíz si falta) sus subcarpetas y sus orígenes directos
  con tipo, destino, el estado de salud (`nunca_ejecutado` / `ok` / `ok_con_cambios` /
  `error` / `pausado` / `retrasado`, B53), inicio y resultado de la última ejecución
  completada, último error saneado (`catalogo.detalle_error_seguro`), frecuencia y
  cadencia esperada, y enlace a su historial; un catálogo vacío no es un error.
  Formularios para crear subcarpeta aquí, renombrar, mover (a cualquier carpeta o a la
  raíz) y enlazar a la confirmación de eliminación de cada subcarpeta, y para mover
  cada origen.
- `GET /origenes/nuevo`: formulario de alta manual.
- `POST /origenes`: valida y da de alta el origen por `PuertoOrigenes.dar_de_alta`; ante un
  error de validación (tipo desconocido, JSON inválido, destino csv sin carpeta, campos
  obligatorios vacíos) vuelve a mostrar el formulario con los valores tecleados, sin crear
  nada; ante un alta válida, despacha la primera ingesta (`PuertoDespacho.despachar`) y
  redirige sin esperar a que termine.
- `POST /carpetas`, `POST /carpetas/{id}/renombrar`, `POST /carpetas/{id}/mover`
  (B16): crear, renombrar y mover carpetas por `PuertoCarpetas`; toda operación válida
  responde `303` y el estado persistido se ve al recargar.
- `GET /carpetas/{id}/eliminar` + `POST /carpetas/{id}/eliminar` (B16): la confirmación
  informa cuántos orígenes directos y subcarpetas se verán afectados; sin
  `confirmar=si` el POST es un `400` y nada cambia; con confirmación, la carpeta se
  elimina reubicando su contenido en el padre (o la raíz) sin borrar ningún origen.
- `POST /origenes/{origen_id}/mover` (B16): mueve un origen a cualquier carpeta o a la
  raíz.
- `GET /origenes/{origen_id}/ejecuciones` (B24): el historial del origen —todas sus
  ejecuciones, en curso incluidas, de más reciente a más antigua— con filtro cerrado
  opcional (`filtro=ok|ok_sin_cambios|ok_con_cambios|error|en_curso`); un filtro
  desconocido es un 400 legible y un origen inexistente un 404, sin revelar datos ajenos.
- `GET /origenes/{origen_id}/ejecuciones/{ejecucion_id}` (B24): el detalle de una ejecución
  del origen de la URL (inicio, fin, duración, tipo, resultado y conteos tal como los
  escribió B20, y el `detalle_error` saneado con `catalogo.detalle_error_seguro`, B57);
  ejecución inexistente o de otro origen, mismo 404 legible.

**No hace:** SQL ni HTTP saliente (eso es `almacenamiento`/`fuentes`, inalcanzables desde
aquí: `atlas.config.json` §dependencias_prohibidas lo vigila); elegir qué conector real usa
cada tipo (esa factoría vive en `ingesta.composicion`); wizard, descubrimiento guiado ni
mapeo visual (F04); exportar/importar bundles (B15), permisos por carpeta (F06),
arrastrar y soltar, edición o borrado de orígenes, búsqueda, paginación, orden manual ni
contadores agregados; paginación, búsqueda, exportación o borrado del historial (fuera de
B24); credenciales (B25), autenticación, usuarios ni permisos; JavaScript, SPA ni build de
frontend; medir umbrales de carga (P06/B33); cambiar conectores, scheduler, esquema de
configuración exportable ni contratos de publicación.

## Ficheros por papel

Detalle completo: `awk -F '\t' '$2=="web"' docs/atlas/generado/ARCHIVOS.tsv`

| Papel | Ficheros |
|---|---|
| Fachada (`__all__`) | `__init__.py` (reexporta `crear_app`; importarlo no abre nada) |
| Factoría de la aplicación y rutas | `app.py` (`crear_app`; listado de orígenes, alta y ejecuciones) |
| Rutas de carpetas (B16) | `rutas_carpetas.py` (`registrar_rutas_carpetas`: crear, renombrar, mover, eliminar con confirmación y mover origen) |
| Ayudas compartidas de rutas | `ayudas.py` (contexto de idioma, páginas de error 400/404, mensajes por código i18n, URLs de retorno) |
| Traducción formulario → solicitud | `formularios.py` (`ValoresFormularioOrigen`, `construir_solicitud`) |
| Plantillas Jinja2 | `plantillas/layout.html`, `plantillas/origenes_lista.html` (árbol y carpetas desde B16), `plantillas/origenes_nuevo.html`, `plantillas/carpeta_eliminar.html` (B16), `plantillas/ejecuciones_lista.html` y `plantillas/ejecucion_detalle.html` (B24), `plantillas/avisos.html` (B61), `plantillas/error.html` (400/404 legibles) |

## Interfaces que expone

| ID | Nombre | Ficha |
|---|---|---|
| API-web-crear-app | `crear_app` (factoría FastAPI inyectable) | [INTERFACES.md](../INTERFACES.md) |
| API-web-rutas-origenes | `GET/POST /origenes`, `GET /origenes/nuevo` | [INTERFACES.md](../INTERFACES.md) |
| API-web-rutas-ejecuciones | `GET /origenes/{id}/ejecuciones`, `GET /origenes/{id}/ejecuciones/{ejecucion_id}` (B24) | [INTERFACES.md](../INTERFACES.md) |
| API-web-rutas-carpetas | rutas de carpetas y mover origen (B16) | [INTERFACES.md](../INTERFACES.md) |
| API-web-rutas-avisos | `GET /avisos` (B61) | [INTERFACES.md](../INTERFACES.md) |

## CHANGE-MAP

| Tipo de cambio | Ficheros a inspeccionar | Pruebas mínimas | Contratos / flujos afectados | Riesgos |
|---|---|---|---|---|
| Nueva ruta o cambio de una existente | `app.py` | test_web / test_web_carpetas (integración) + test_web_origenes / test_historial / test_carpetas (e2e) | FLOW-web-alta-origen, API-web-rutas-carpetas | romper la regla de imports, bloquear la respuesta HTTP |
| Carpetas: árbol o eliminación (B16) | `app.py` (rutas de carpetas) + `plantillas/origenes_lista.html`, `plantillas/carpeta_eliminar.html` + puerto en `catalogo/carpetas.py` | test_web_carpetas + test_carpetas (e2e) | INTF-catalogo-carpetas, CONTRACT-carpetas-eliminacion-conserva | eliminar orígenes, eliminación sin confirmación, 400/404 que revelen o callen mal, texto en duro |
| Nuevo campo del formulario de alta | `app.py` + `formularios.py` + `plantillas/origenes_nuevo.html` + puerto en `catalogo/origenes.py` | test_web + test_i18n | FLOW-web-alta-origen, P05 | perder el valor tecleado ante un error, texto en duro |
| Historial o detalle de ejecuciones (B24) | `app.py` (rutas 400/404) + `plantillas/ejecuciones_*.html` + puerto en `catalogo/ejecuciones.py` | test_puerto_ejecuciones + test_web + test_historial (P10) | API-web-rutas-ejecuciones, INTF-catalogo-ejecuciones | filtro que llegue a SQL, 404 que revele ejecuciones ajenas, datos recalculados de B20, texto en duro |
| Texto visible nuevo o cambiado | `plantillas/*.html` (solo vía `t("clave")`) + `config/i18n/es.py` + `en.py` | test_i18n (P05) | P05 | clave sin traducir en algún idioma |
| Cambiar cómo se despacha la primera ingesta | `app.py` (llamada a `despachador.despachar`) | test_web_origenes (e2e) | FLOW-web-alta-origen | bloquear la petición HTTP esperando la extracción |

## Reglas locales

- **Regla de dependencias (D4/B23):** ningún módulo bajo `src/ingesta/web/` importa
  `almacenamiento`, `fuentes`, `sqlite3` ni `httpx`; solo `catalogo`, `nucleo`, `config` y
  la librería estándar/terceros de presentación (`fastapi`, `jinja2`). `atlas.config.json`
  §dependencias_prohibidas y `make atlas-check` lo vigilan; `test_web.py` además lo
  comprueba leyendo el AST de cada fichero del subsistema. CONFIRMADO EN CÓDIGO
  (imports de `app.py`, `formularios.py`, `__init__.py`), CONFIRMADO POR PRUEBA
  (`test_web.py::test_ningun_modulo_de_web_importa_almacenamiento_fuentes_sqlite3_ni_httpx`).
- **Importar es inerte (criterio 9 de B23):** `crear_app` recibe los puertos ya construidos
  (`PuertoOrigenes`, `PuertoDespacho`) y, opcionalmente, ganchos de ciclo de vida ASGI
  (`al_iniciar`/`al_apagar`); nada se ejecuta hasta que arranca la aplicación (uvicorn o
  `TestClient`). Quien construye esos puertos reales y esos ganchos es
  `ingesta.composicion`, fuera de este subsistema. CONFIRMADO POR PRUEBA
  (`test_importacion_web.py`: ni hilos, ni ficheros, ni sockets al importar).
- **Formularios inválidos no crean registros parciales:** `dar_de_alta` valida (tipo,
  JSON, destino) antes de escribir nada; cualquier `ValueError` que suba (incluido
  `ErrorAltaOrigen` de `catalogo`) vuelve a renderizar `origenes_nuevo.html` con los
  valores tal como se tecleraron y estado HTTP 400. CONFIRMADO POR PRUEBA
  (`test_web.py`: altas inválidas por tipo, JSON, destino csv sin carpeta y nombre vacío).
- **`bd_externa` nunca es una opción** del selector de destino (D11, F03).
  CONFIRMADO POR PRUEBA (`test_web.py::test_bd_externa_no_es_una_opcion_del_formulario`).
- **Idioma por parámetro, regla determinista:** `?idioma=es|en` en cualquier ruta; ausente
  o desconocido cae a `config.i18n.IDIOMA_POR_DEFECTO` (`"es"`). CONFIRMADO POR PRUEBA
  (`test_web.py::test_idioma_por_defecto_es_espanol_y_se_puede_pedir_ingles`,
  `::test_idioma_desconocido_cae_al_por_defecto`).
- **El listado no guarda estado en memoria:** cada `GET /origenes` vuelve a llamar a
  `PuertoOrigenes.listar()` y, desde B57, a `PuertoOrigenes.salud()` (INTF-catalogo-origenes),
  que leen el catálogo persistido; dos instancias del puerto
  sobre el mismo fichero ven lo mismo. CONFIRMADO POR PRUEBA
  (`test_web.py::test_el_listado_lee_siempre_el_catalogo_persistido_no_un_estado_en_memoria`).
- **El último error solo se presenta saneado (B57):** el `detalle_error` pasa por
  `catalogo.detalle_error_seguro` antes de renderizar, en el listado Y en la página de
  detalle de una ejecución (decisión del PO en la ronda 2: el secreto que el listado
  oculta no queda a un clic por el enlace al historial) — ninguna URL http(s) con
  esquema del mensaje conserva usuario/contraseña ni nada de lo que siga del primer
  `?` o `#` (la URL abarca del esquema al siguiente blanco, que es Unicode: comillas,
  ángulos y signos de la ruta o de las credenciales no la cortan, ronda 3 de B57; un
  token de `json_api` no aparece en el HTML de ningún idioma) — y la evidencia
  persistida queda intacta; la categoría estructural la trae
  el DTO solo por el prefijo exacto del CONTRACT-error-estructura. CONFIRMADO POR
  PRUEBA (`test_web.py::test_el_listado_sanea_el_ultimo_error_y_consulta_el_historial_real`,
  `::test_el_error_estructural_se_presenta_por_el_prefijo_exacto`,
  `::test_el_detalle_de_ejecucion_tambien_presenta_el_error_saneado`,
  `::test_el_detalle_error_con_html_llega_escapado_al_listado`,
  `tests/e2e/test_historial.py` P17).
- **Un origen sin fila de salud no tumba el listado (B57, ronda 2):** si un alta se
  confirma entre `listar()` y `salud()` (dos lecturas del catálogo), esa fila sale con
  el estado del `ResumenOrigen` y sin evidencia (`—`), nunca un 500 ni un éxito
  inventado. CONFIRMADO POR PRUEBA
  (`test_web.py::test_un_origen_sin_fila_de_salud_se_presenta_sin_evidencia_y_sin_500`).
- **El historial solo consulta por el puerto (B24):** las rutas de ejecuciones no tocan
  `almacenamiento` ni SQL; consumen `PuertoEjecuciones` (INYECTADO en `crear_app`), cuyos
  DTO congelados traen exactamente lo que B20 escribió. El filtro se valida contra el
  conjunto cerrado de `catalogo` **antes** de abrir la base: un valor desconocido responde
  `400` con el texto del código i18n (`ejecuciones_error_filtro`) y jamás llega a la
  consulta. CONFIRMADO EN CÓDIGO (`app.py` `historial_ejecuciones`), CONFIRMADO POR PRUEBA
  (`test_web.py::test_filtro_desconocido_responde_400_legible_en_el_idioma`,
  `test_puerto_ejecuciones.py::test_un_filtro_fuera_del_conjunto_cerrado_no_llega_a_sql`).
- **404 uniforme del historial, sin revelar ajenas (B24):** origen inexistente, ejecución
  inexistente o ejecución de otro origen reciben la misma página 404 legible
  (`error_no_encontrado`), compuesta aquí a partir del `KeyError` del puerto: la web no
  distingue los tres casos y no muestra ni el id ni los datos de ninguna ejecución ajena.
  CONFIRMADO POR PRUEBA
  (`test_web.py::test_ejecucion_inexistente_y_de_otro_origen_responden_404_sin_revelar_datos`,
  `tests/e2e/test_historial.py`).
- **El detalle no maquilla lo persistido (B24):** una ejecución en curso muestra «no
  aplica» en fin, duración, conteos y error (nada inventado); una en `error` muestra
  sus conteos vacíos y su `detalle_error` saneado al presentar (B57, ronda 2 — única
  excepción, que no altera lo guardado); el resultado se etiqueta con el literal
  persistido (`ok_sin_cambios` nunca se presenta como `ok`). CONFIRMADO POR PRUEBA
  (`test_web.py::test_el_detalle_de_una_ejecucion_en_curso_no_inventa_fin_ni_conteos`,
  `::test_el_detalle_muestra_los_conteos_persistidos_y_el_error_en_el_idioma`,
  `::test_el_detalle_de_ejecucion_tambien_presenta_el_error_saneado`).
- **Las carpetas solo se tocan por el puerto (B16):** las rutas de carpetas consumen
  `PuertoCarpetas` inyectado; el árbol, el camino y los afectados directos salen de sus
  DTO congelados (`arbol`, `camino_hasta`, `buscar_nodo`, `contenido`). Cada operación
  válida responde `303` hacia la carpeta resultante y el estado se relee del catálogo
  persistido al recargar (nada en memoria entre peticiones). CONFIRMADO EN CÓDIGO
  (`app.py` rutas de carpetas), CONFIRMADO POR PRUEBA (test_web_carpetas.py,
  test_carpetas.py).
- **Eliminar exige confirmación y jamás borra orígenes (B16):** la página
  `GET /carpetas/{id}/eliminar` muestra los afectados directos ANTES; el POST sin
  `confirmar=si` es `400` (`carpetas_error_confirmacion`) y no cambia nada; el recurso
  ausente es `404` aunque no se confirme. La reubicación (nunca borrado de orígenes) la
  garantiza el puerto (CONTRACT-carpetas-eliminacion-conserva). CONFIRMADO POR PRUEBA
  (test_web_carpetas.py::test_eliminar_sin_confirmacion…, ::test_eliminar_con_confirmacion…).
- **La sección de avisos solo lee el puerto compartido (B61):** `GET /avisos` consume
  `PuertoAvisos.avisos()` —el MISMO `RepositorioAvisos` del disparo y la vigilancia que
  inyecta la composición— y separa abiertos (`cerrado_en` nulo) de historial, con estados
  vacíos en ambos idiomas; NO llama a `salud()`: el aviso de `retraso` se abre al MIRAR
  el panel de orígenes (ahí vive la vigilancia), no exactamente al cruzar el umbral. El
  `estado_entrega` no se presenta en ninguna forma (`NotificadorSilencioso` puede dejar
  `entregado` sin salida visible: no es señal de lectura), el enlace al detalle existe
  SOLO con `ejecucion_id` (el retraso no lo tiene) y mantiene el 404 uniforme de B24
  para evidencia ajena, y el `detalle` vuelve a pasar por `detalle_error_seguro` al
  construir la vista aunque el puerto ya lo entregue saneado. CONFIRMADO EN CÓDIGO
  (`app.py` `avisos_abiertos_y_historial`, `_vista_de_aviso`), CONFIRMADO POR PRUEBA
  (test_web.py sección avisos; P18 en tests/e2e/test_avisos.py).

## Limitaciones conocidas

Ninguna propia; ver LIMIT-web-alta-csv-destino-huerfano (ficha `almacenamiento.md`) y
LIMIT-nucleo-programador-hilo-unico (ficha `nucleo.md`) en [LIMITACIONES.md](../LIMITACIONES.md).
