# Subsistema: fuentes

ID: SUB-fuentes
RUTA: src/ingesta/fuentes/
ESTADO: produccion
RESPONSABILIDAD: leer los registros de cada tipo de origen con conectores declarativos y entregarlos por el protocolo `Fuente`, sin persistir nada
DEPENDE-DE: DEP-httpx (cliente HTTP de json_api, ckan y archivo), DEP-openpyxl (lector XLSX de archivo); el catálogo lo toca solo por su puerto público `PuertoRutasExtraccion` (INTF-catalogo-rutas-extraccion), que el ensamblado le inyecta
USADO-POR: nucleo (`ejecutar_ingesta` consume sus filas vía INTF-nucleo-fuente), web (B23 instanciará el conector según `Origen.tipo`)
PROBADO-POR: tests/integracion/test_json_api.py, tests/e2e/test_ingesta_json_api.py, tests/integracion/test_archivo.py, tests/e2e/test_ingesta_archivo.py, tests/integracion/test_ckan.py, tests/e2e/test_ingesta_ckan.py
DOCS: definicion-tecnica.md §Arquitectura, inventario-fuentes.md, D5, plan-pruebas.md (P11)
RIESGO: alto
VERIFICADO: 2026-09-24

## Objetivo y límites

Convertir la configuración declarativa de un origen (la de `Origen.configuracion_extraccion`)
en filas JSON-estándar: json_api valida URL, método GET, ruta de registros, parámetros,
paginación por página y mapeo antes del primer HTTP, recorre las páginas hasta una vacía y
entrega cada registro conservando tipos y nulos; archivo valida URL, formato (derivado del
tipo `archivo_csv`/`archivo_excel`), opciones del formato y mapeo antes del primer HTTP,
descarga por streaming con el límite `tamano_maximo_fuente` (que en XLSX cubre también el
contenido descomprimido del ZIP) y entrega las filas de la cabecera declarada, también
conservando tipos y nulos; ckan valida ids estables de dataset y recurso y la sección
`archivo` antes del primer HTTP, descubre datasets y recursos con `package_search` (hasta el
límite explícito, con indicador de compatibilidad CSV/XLSX) y, en cada `leer`, resuelve la
URL vigente del recurso con `package_show` para delegar TODA la descarga y el parseo en
`FuenteArchivo` (mismo cliente, catálogo, contexto, timeout y límite), sin duplicar nada de B13.

**No hace:** ninguna persistencia ni SQL (escribe `almacenamiento`); el mapeo se entrega al
catálogo por el puerto `PuertoRutasExtraccion` inyectado — crear lo que falta y actualizar
solo `ruta_extraccion` de lo existente, con el contexto de auditoría que aporta el
llamador—; programación (B22); reintentos, POST ni autenticación (no-objetivos de B09/B13/B10,
F02); el límite de tamaño no se consulta aquí: llega inyectado al construir el conector;
conectores socrata y tabla_html (tarjetas B11-B12).

## Ficheros por papel

Detalle completo: `awk -F '\t' '$2=="fuentes"' docs/atlas/generado/ARCHIVOS.tsv`

| Papel | Ficheros |
|---|---|
| Fachada (`__all__`) | `__init__.py` |
| Conector json_api | `json_api.py` (`FuenteJsonApi`, normalización de valores, entrega del mapeo) |
| Conector archivo | `archivo.py` (`FuenteArchivo`, límites de descarga y del XLSX descomprimido, parsers CSV/XLSX, resolución y entrega del mapeo) |
| Conector ckan | `ckan.py` (`FuenteCkan`, descubrimiento `package_search`, resolución `package_show` por ids estables, delegación en FuenteArchivo) |
| Config declarativa (privado) | `_config.py` (errores comunes, `validar_configuracion` de json_api, protocolo `OrigenJsonApi`), `_config_archivo.py` (`ErrorTamano`, `validar_configuracion` de archivo, protocolo `OrigenArchivo`), `_config_ckan.py` (`ErrorRecurso`, validación de origen ckan y de descubrimiento, protocolo `OrigenCkan`), `_sobre_ckan.py` (sobre CKAN, datasets y recursos descubiertos, compatibilidad de formatos) |
| Helpers de celdas (privado) | `_celdas_archivo.py` (`valor_csv`, `valor_xlsx`, `temporal`, `sin_relleno`) |

## Interfaces que expone

| ID | Nombre | Ficha |
|---|---|---|
| INTF-nucleo-fuente | `FuenteJsonApi`, `FuenteArchivo` y `FuenteCkan` (implementan el protocolo `Fuente`) | [INTERFACES.md](../INTERFACES.md) |

Consume del catálogo: INTF-catalogo-rutas-extraccion (`PuertoRutasExtraccion`,
[INTERFACES.md](../INTERFACES.md)), inyectado por quien ensambla la ingesta.

## CHANGE-MAP

| Tipo de cambio | Ficheros a inspeccionar | Pruebas mínimas | Contratos / flujos afectados | Riesgos |
|---|---|---|---|---|
| Cambiar la validación declarativa de json_api | `_config.py` (`validar_configuracion`) | test_json_api (config inválida antes de HTTP) | CONTRACT-json-api-declarativa | HTTP inútil a fuentes de terceros; config rota aceptada |
| Cambiar la normalización de valores de json_api | `json_api.py` (`_normalizar`) | test_json_api (tipos, nulos, NaN) | CONTRACT-json-api-declarativa, CONTRACT-cambios-por-hash | JSON no estándar aguas abajo; hash no calculable |
| Cambiar la paginación | `json_api.py` (`_recorrer`, `_pagina`) | test_json_api (multipágina, vacía final, paginas_max) | CONTRACT-json-api-declarativa | recorridos infinitos o páginas perdidas |
| Cambiar la entrega de campos de json_api | `json_api.py` (`_entregar_campos`) | test_json_api (alta sin duplicar, actualización solo de ruta, colisiones, entrega tras primera página), e2e test_ingesta_json_api | INTF-catalogo-rutas-extraccion, CONTRACT-json-api-declarativa | campos duplicados o mapeo desfasado en el catálogo |
| Cambiar la validación declarativa de archivo | `archivo.py` (`validar_configuracion`) | test_archivo (config inválida antes de HTTP) | CONTRACT-archivo-declarativa | descargas inútiles; config rota aceptada |
| Cambiar los límites de descarga | `archivo.py` (`_descargar`, `_limitar_xlsx`, `FuenteArchivo.__init__`) | test_archivo (Content-Length excesivo, chunks sin cabecera o falsos, límite justo, XLSX que expande por encima del límite, temporales limpios) | CONTRACT-archivo-declarativa | descargas incontroladas, XLSX expansivo que agota memoria o temporales huérfanos |
| Cambiar los parsers CSV/XLSX | `archivo.py` (`_abrir`, `_cabecera_de`, `_datos`), `_celdas_archivo.py` (`valor_csv`, `valor_xlsx`, `sin_relleno`) | test_archivo (equivalencia CSV/XLSX, cabeceras inválidas, fila larga/corta/en blanco, BOM con utf-8-sig, tipos y no serializables) | CONTRACT-archivo-declarativa, CONTRACT-cambios-por-hash | registros distintos entre formatos equivalentes; tipos colapsados |
| Cambiar la entrega de campos de archivo | `archivo.py` (`_seleccion_de`, `_entregar_campos`, `_validar_plan`) | test_archivo (altas con la columna como ruta, no duplicar, colisiones, entrega tras validar estructura, mapeo huérfano con catálogo espía sin altas), e2e test_ingesta_archivo | INTF-catalogo-rutas-extraccion, CONTRACT-archivo-declarativa | campos duplicados, altas a medias o mapeo desfasado en el catálogo |
| Cambiar el descubrimiento de ckan | `ckan.py` (`descubrir`, `_datasets_de`, `_recurso_descubierto_de`, `_tipo_archivo_de`), `_config_ckan.py` (`validar_descubrimiento`) | test_ckan (base sin endpoint y sin query, q/rows en la petición, sobre completo count/results, compatibles y no compatibles, registros inmutables, config inválida sin HTTP) | CONTRACT-ckan-declarativa | seleccionar por posición o URL volátil; sobre CKAN incompleto aceptado |
| Cambiar la resolución del recurso de ckan | `ckan.py` (`leer`, `_resolver`, `_recurso_resuelto_de`, `_vista_de`), `_config_ckan.py` (`validar_configuracion`) | test_ckan (show por id, ausente/duplicado, sin URL absoluta, formato no soportado antes de descargar, URL cambiada usada sin reconfigurar, configuración completa antes de HTTP) | CONTRACT-ckan-declarativa, INTF-nucleo-fuente | ingesta de un recurso equivocado o descargas inútiles |
| Cambiar la delegación de ckan en archivo | `ckan.py` (`FuenteCkan.__init__`, `_entregar`, `_vista_de`) | test_ckan (equivalencia con FuenteArchivo directa, límite de tamaño que viaja, XLSX delegado, timeout en resolución y descarga, mapeo al catálogo con el contexto) | CONTRACT-ckan-declarativa, CONTRACT-archivo-declarativa | duplicar parser o límites; contexto de auditoría perdido |
| Añadir un conector (socrata, tabla_html…) | nuevo fichero + `__init__.py` | test propio con su fixture, sin red | INTF-nucleo-fuente | duplicar validación o persistir desde fuentes |

## Reglas locales

- El catálogo se toca solo por su puerto público: `fuentes` importa
  `PuertoRutasExtraccion` y `validar_contexto_cambio` de `ingesta.catalogo` (nunca
  `almacenamiento` ni `sqlite3`), y el ensamblado inyecta el `Repositorio` —
  CONFIRMADO EN CÓDIGO (`json_api.py`, `archivo.py`), CONFIRMADO POR PRUEBA (los e2e
  pasan el `Repositorio` como puerto y el doble satisface el protocolo real).
- La entrega del mapeo crea los campos que faltan y actualiza solo `ruta_extraccion`
  de los existentes; `nombre_visible` e `incluido` son del usuario y los campos
  retirados del mapeo no se borran. Cada operación auditada va por separado, sin
  transacción externa: atómica por campo, no como lote. json_api la ejecuta tras
  recibir y validar la primera página; archivo, tras descargar y validar la
  estructura del fichero (cabecera y columnas del mapeo): las posiciones del mapeo
  se resuelven contra la cabecera ANTES de la entrega, de modo que un mapeo hacia
  una columna inexistente no deja altas ni cambios a medias. Ambos rechazan antes
  colisiones normalizadas (`Pais`/`pais`) — CONFIRMADO POR PRUEBA (test_json_api,
  test_archivo, e2e). Ese momento es tras la estructura, no tras leer el fichero
  entero: errores en filas de datos posteriores (fila irregular, celda no
  serializable) pueden llegar con el mapeo ya dado de alta; se acepta por diseño
  de streaming (no se materializa el fichero para evitarlo) y queda para valorar
  en B22 si el PO lo quiere distinto — DECLARADO EN DOCUMENTACIÓN
  (CONTRACT-archivo-declarativa).
- El llamador aporta actor, motivación y origen del cambio; con `manual` o
  `importacion` el catálogo exige actor y motivación no vacíos (el conector lo
  valida al construirse); en el flujo automático (`sistema`) la motivación sin
  declarar se sustituye por `MOTIVACION_AUTOMATICA` —el cambio de ruta del
  catálogo la exige siempre— y la entrega planifica y valida todas las altas y
  cambios antes de escribir nada: un contexto inválido se rechaza con
  `ErrorConfiguracion` sin dejar altas parciales — CONFIRMADO POR PRUEBA
  (test_json_api, test_archivo, e2e).
- Toda la configuración se valida antes del primer HTTP (en json_api la URL va sin
  query string: los valores van en `parametros`; en archivo la URL admite query,
  porque no hay parámetros que la pisen); los fallos de lectura son `ErrorLectura` y
  nucleo cierra la ejecución en `error` sin datos parciales — CONFIRMADO POR PRUEBA
  (test_json_api, test_archivo).
- La normalización no coerciona: 1 ≠ "1", `None` se conserva, NaN/±Infinity y tipos no
  serializables se rechazan con `ErrorDato` (JSON RFC 8259). En archivo la celda vacía
  es un nulo en ambos formatos y las filas en blanco se saltan, para que CSV y XLSX
  equivalentes den los mismos registros; sin autodetección de codec: un CSV con BOM
  exige declarar `codificacion: utf-8-sig` (con `utf-8` a secas el BOM queda dentro
  de la primera clave) — CONFIRMADO POR PRUEBA (test_json_api, e2e
  comprueba `typeof` en el destino; test_archivo compara las fixtures owid y lee un
  CSV con BOM).
- `paginas_max` limita el total de peticiones del recorrido, incluida la página
  vacía final; `cortesia.timeout` se aplica también a un cliente HTTP inyectado (en
  archivo, a la petición de descarga) — CONFIRMADO POR PRUEBA (test_json_api,
  test_archivo).
- En archivo, `tamano_maximo_fuente` llega inyectado al construir el conector (entero
  positivo obligatorio: B22 lo tomará de `Configuracion`) y se aplica tres veces:
  contra `Content-Length` al empezar, sobre los bytes acumulados del streaming
  (cabeceras ausentes o falsas) y, en XLSX, sobre el contenido descomprimido del ZIP
  antes de que openpyxl lo expanda sin tope propio (un origen muy compresible puede
  descargar pocos MB y ocupar gigas en memoria); se aborta antes de parsear y el
  temporal se limpia siempre, también ante error — CONFIRMADO POR PRUEBA
  (test_archivo).
- En ckan, el dataset y el recurso se identifican solo por `dataset_id` y
  `resource_id` (nunca por posición, título ni URL); la configuración completa
  (ids + sección `archivo` con las reglas de B13 independientes del formato) se
  valida antes del primer HTTP; cada `leer` consulta `package_show?id=` y exige el
  dataset pedido y exactamente un recurso con el id: ausente, duplicado, sin URL
  absoluta o con formato ajeno a CSV/XLSX es `ErrorRecurso` ANTES de descargar
  nada; la URL que CKAN devuelva es la que se usa en esa ejecución (un cambio de
  ubicación del recurso no obliga a reconfigurar el origen); la delegación en
  `FuenteArchivo` comparte cliente, catálogo, actor/motivación/origen del cambio,
  timeout de cortesía del origen y `tamano_maximo_fuente`, y entrega exactamente
  los registros canónicos de B13 — CONFIRMADO POR PRUEBA (test_ckan,
  test_ingesta_ckan).
- Las claves exclusivas de formato en la sección `archivo` de un origen ckan
  (p. ej. `separador` en CSV frente a `hoja` en XLSX) no se pueden validar del todo
  antes de HTTP porque el formato vive en CKAN: se valida antes todo lo
  independiente del formato (con los propios validadores de B13) y la exclusividad
  la rechaza el conector archivo al construir su vista, aún antes de descargar —
  DECLARADO EN DOCUMENTACIÓN (CONTRACT-ckan-declarativa).
- Pruebas sin red: `respx` sirve las fixtures versionadas de `tests/fixtures/` (en
  archivo, un cliente de streaming falso cubre los caminos que respx no puede
  reproducir, como la cabecera Content-Length ausente); regrabar una fixture real
  exige permiso del PO — DECLARADO EN DOCUMENTACIÓN
  (AGENTS.proyecto.md, tests/fixtures/README.md).

## Limitaciones conocidas

LIMIT-fuentes-json-api-rutas, LIMIT-fuentes-json-api-get-sin-auth,
LIMIT-fuentes-ckan-alcance (detalle en [LIMITACIONES.md](../LIMITACIONES.md)).
