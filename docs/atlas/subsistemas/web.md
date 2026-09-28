# Subsistema: web

ID: SUB-web
RUTA: src/ingesta/web/
ESTADO: produccion
RESPONSABILIDAD: interfaz web local mínima (B23): registrar orígenes manualmente, lanzar su primera ingesta sin bloquear la interfaz, listar los orígenes con destino y estado y, desde B24, consultar el historial de ejecuciones de cada origen (listado con filtro y detalle), en español e inglés
DEPENDE-DE: catalogo (INTF-catalogo-origenes: `PuertoOrigenes`, DTO y constantes; INTF-catalogo-ejecuciones: `PuertoEjecuciones`, DTO y filtro cerrado), nucleo (INTF-nucleo-despacho: `PuertoDespacho`), config (API-config-i18n), DEP-fastapi, DEP-jinja2
USADO-POR: ingesta.composicion (raíz de composición fuera de este subsistema: monta `RepositorioOrigenes`/`RepositorioEjecuciones`/`Despachador`/`Programador` reales y llama a `crear_app`)
PROBADO-POR: tests/integracion/test_web.py, tests/integracion/test_puerto_ejecuciones.py, tests/e2e/test_web_origenes.py, tests/e2e/test_historial.py (P10), tests/unit/test_i18n.py (P05), tests/unit/test_importacion_web.py (sonda de importación)
DOCS: definicion-tecnica.md §Arquitectura e Interfaz MVP, D4, D11, NFR2, NFR3, NFR7, tarjetas B23 y B24
RIESGO: medio
VERIFICADO: 2026-09-28

## Objetivo y límites

FastAPI + Jinja2, sin JavaScript ni build de frontend (D4). Expone exactamente cinco rutas:

- `GET /origenes`: lista todos los orígenes (orden estable por nombre, vía `PuertoOrigenes`),
  con su tipo, destino, estado derivado (`nunca_ejecutado` / `ok` / `ok_con_cambios` /
  `error` / `pausado`) y enlace a su historial; un catálogo vacío no es un error.
- `GET /origenes/nuevo`: formulario de alta manual.
- `POST /origenes`: valida y da de alta el origen por `PuertoOrigenes.dar_de_alta`; ante un
  error de validación (tipo desconocido, JSON inválido, destino csv sin carpeta, campos
  obligatorios vacíos) vuelve a mostrar el formulario con los valores tecleados, sin crear
  nada; ante un alta válida, despacha la primera ingesta (`PuertoDespacho.despachar`) y
  redirige sin esperar a que termine.
- `GET /origenes/{origen_id}/ejecuciones` (B24): el historial del origen —todas sus
  ejecuciones, en curso incluidas, de más reciente a más antigua— con filtro cerrado
  opcional (`filtro=ok|ok_sin_cambios|ok_con_cambios|error|en_curso`); un filtro
  desconocido es un 400 legible y un origen inexistente un 404, sin revelar datos ajenos.
- `GET /origenes/{origen_id}/ejecuciones/{ejecucion_id}` (B24): el detalle de una ejecución
  del origen de la URL (inicio, fin, duración, tipo, resultado, conteos y `detalle_error`,
  tal como los escribió B20); ejecución inexistente o de otro origen, mismo 404 legible.

**No hace:** SQL ni HTTP saliente (eso es `almacenamiento`/`fuentes`, inalcanzables desde
aquí: `atlas.config.json` §dependencias_prohibidas lo vigila); elegir qué conector real usa
cada tipo (esa factoría vive en `ingesta.composicion`); wizard, descubrimiento guiado ni
mapeo visual (F04); carpetas/subcarpetas (B16); paginación, búsqueda, exportación o borrado
del historial (fuera de B24); edición o borrado de orígenes; credenciales (B25),
autenticación, usuarios ni permisos; JavaScript, SPA ni build de frontend; medir umbrales
de carga (P06/B33); cambiar conectores, scheduler, esquema de configuración exportable ni
contratos de publicación.

## Ficheros por papel

Detalle completo: `awk -F '\t' '$2=="web"' docs/atlas/generado/ARCHIVOS.tsv`

| Papel | Ficheros |
|---|---|
| Fachada (`__all__`) | `__init__.py` (reexporta `crear_app`; importarlo no abre nada) |
| Factoría de la aplicación y rutas | `app.py` (`crear_app`) |
| Traducción formulario → solicitud | `formularios.py` (`ValoresFormularioOrigen`, `construir_solicitud`) |
| Plantillas Jinja2 | `plantillas/layout.html`, `plantillas/origenes_lista.html`, `plantillas/origenes_nuevo.html`, `plantillas/ejecuciones_lista.html` y `plantillas/ejecucion_detalle.html` (B24), `plantillas/error.html` (400/404 legibles de B24) |

## Interfaces que expone

| ID | Nombre | Ficha |
|---|---|---|
| API-web-crear-app | `crear_app` (factoría FastAPI inyectable) | [INTERFACES.md](../INTERFACES.md) |
| API-web-rutas-origenes | `GET/POST /origenes`, `GET /origenes/nuevo` | [INTERFACES.md](../INTERFACES.md) |
| API-web-rutas-ejecuciones | `GET /origenes/{id}/ejecuciones`, `GET /origenes/{id}/ejecuciones/{ejecucion_id}` (B24) | [INTERFACES.md](../INTERFACES.md) |

## CHANGE-MAP

| Tipo de cambio | Ficheros a inspeccionar | Pruebas mínimas | Contratos / flujos afectados | Riesgos |
|---|---|---|---|---|
| Nueva ruta o cambio de una existente | `app.py` | test_web (integración) + test_web_origenes / test_historial (e2e) | FLOW-web-alta-origen | romper la regla de imports, bloquear la respuesta HTTP |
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
  `PuertoOrigenes.listar()`, que lee el catálogo persistido; dos instancias del puerto
  sobre el mismo fichero ven lo mismo. CONFIRMADO POR PRUEBA
  (`test_web.py::test_el_listado_lee_siempre_el_catalogo_persistido_no_un_estado_en_memoria`).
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
  aplica» en fin, duración, conteos y error (nada inventado); una en `error` muestra su
  `detalle_error` tal cual y sus conteos vacíos; el resultado se etiqueta con el literal
  persistido (`ok_sin_cambios` nunca se presenta como `ok`). CONFIRMADO POR PRUEBA
  (`test_web.py::test_el_detalle_de_una_ejecucion_en_curso_no_inventa_fin_ni_conteos`,
  `::test_el_detalle_muestra_los_conteos_persistidos_y_el_error_en_el_idioma`).

## Limitaciones conocidas

Ninguna propia; ver LIMIT-web-alta-csv-destino-huerfano (ficha `almacenamiento.md`) y
LIMIT-nucleo-programador-hilo-unico (ficha `nucleo.md`) en [LIMITACIONES.md](../LIMITACIONES.md).
