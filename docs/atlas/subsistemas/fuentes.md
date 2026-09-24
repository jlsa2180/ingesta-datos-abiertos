# Subsistema: fuentes

ID: SUB-fuentes
RUTA: src/ingesta/fuentes/
ESTADO: produccion
RESPONSABILIDAD: leer los registros de cada tipo de origen con conectores declarativos y entregarlos por el protocolo `Fuente`, sin persistir nada
DEPENDE-DE: DEP-httpx (cliente HTTP de json_api y archivo), DEP-openpyxl (lector XLSX de archivo); el catálogo lo toca solo por su puerto público `PuertoRutasExtraccion` (INTF-catalogo-rutas-extraccion), que el ensamblado le inyecta
USADO-POR: nucleo (`ejecutar_ingesta` consume sus filas vía INTF-nucleo-fuente), web (B23 instanciará el conector según `Origen.tipo`)
PROBADO-POR: tests/integracion/test_json_api.py, tests/e2e/test_ingesta_json_api.py, tests/integracion/test_archivo.py, tests/e2e/test_ingesta_archivo.py
DOCS: definicion-tecnica.md §Arquitectura, inventario-fuentes.md, D5, plan-pruebas.md (P11)
RIESGO: alto
VERIFICADO: 2026-09-24

## Objetivo y límites

Convertir la configuración declarativa de un origen (la de `Origen.configuracion_extraccion`)
en filas JSON-estándar: json_api valida URL, método GET, ruta de registros, parámetros,
paginación por página y mapeo antes del primer HTTP, recorre las páginas hasta una vacía y
entrega cada registro conservando tipos y nulos; archivo valida URL, formato (derivado del
tipo `archivo_csv`/`archivo_excel`), opciones del formato y mapeo antes del primer HTTP,
descarga por streaming con el límite `tamano_maximo_fuente` y entrega las filas de la
cabecera declarada, también conservando tipos y nulos.

**No hace:** ninguna persistencia ni SQL (escribe `almacenamiento`); el mapeo se entrega al
catálogo por el puerto `PuertoRutasExtraccion` inyectado — crear lo que falta y actualizar
solo `ruta_extraccion` de lo existente, con el contexto de auditoría que aporta el
llamador—; programación (B22); reintentos, POST ni autenticación (no-objetivos de B09/B13,
F02); el límite de tamaño no se consulta aquí: llega inyectado al construir el conector;
conectores ckan, socrata y tabla_html (tarjetas B10-B12).

## Ficheros por papel

Detalle completo: `awk -F '\t' '$2=="fuentes"' docs/atlas/generado/ARCHIVOS.tsv`

| Papel | Ficheros |
|---|---|
| Fachada (`__all__`) | `__init__.py` |
| Conector json_api | `json_api.py` (`FuenteJsonApi`, normalización de valores, entrega del mapeo) |
| Conector archivo | `archivo.py` (`FuenteArchivo`, límites de descarga, parsers CSV/XLSX, entrega del mapeo) |
| Config declarativa (privado) | `_config.py` (errores comunes, `validar_configuracion` de json_api, protocolo `OrigenJsonApi`), `_config_archivo.py` (`ErrorTamano`, `validar_configuracion` de archivo, protocolo `OrigenArchivo`) |

## Interfaces que expone

| ID | Nombre | Ficha |
|---|---|---|
| INTF-nucleo-fuente | `FuenteJsonApi` y `FuenteArchivo` (implementan el protocolo `Fuente`) | [INTERFACES.md](../INTERFACES.md) |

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
| Cambiar los límites de descarga | `archivo.py` (`_descargar`, `FuenteArchivo.__init__`) | test_archivo (Content-Length excesivo, chunks sin cabecera o falsos, límite justo, temporales limpios) | CONTRACT-archivo-declarativa | descargas incontroladas o temporales huérfanos |
| Cambiar los parsers CSV/XLSX | `archivo.py` (`_abrir`, `_cabecera_de`, `_datos`, `_valor_csv`, `_valor_xlsx`) | test_archivo (equivalencia CSV/XLSX, cabeceras inválidas, fila larga/corta/en blanco, tipos y no serializables) | CONTRACT-archivo-declarativa, CONTRACT-cambios-por-hash | registros distintos entre formatos equivalentes; tipos colapsados |
| Cambiar la entrega de campos de archivo | `archivo.py` (`_entregar_campos`, `_validar_plan`) | test_archivo (altas con la columna como ruta, no duplicar, colisiones, entrega tras validar estructura), e2e test_ingesta_archivo | INTF-catalogo-rutas-extraccion, CONTRACT-archivo-declarativa | campos duplicados o mapeo desfasado en el catálogo |
| Añadir un conector (ckan, socrata…) | nuevo fichero + `__init__.py` | test propio con su fixture, sin red | INTF-nucleo-fuente | duplicar validación o persistir desde fuentes |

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
  estructura del fichero (cabecera y columnas del mapeo). Ambos rechazan antes
  colisiones normalizadas (`Pais`/`pais`) — CONFIRMADO POR PRUEBA (test_json_api,
  test_archivo, e2e).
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
  equivalentes den los mismos registros — CONFIRMADO POR PRUEBA (test_json_api, e2e
  comprueba `typeof` en el destino; test_archivo compara las fixtures owid).
- `paginas_max` limita el total de peticiones del recorrido, incluida la página
  vacía final; `cortesia.timeout` se aplica también a un cliente HTTP inyectado (en
  archivo, a la petición de descarga) — CONFIRMADO POR PRUEBA (test_json_api,
  test_archivo).
- En archivo, `tamano_maximo_fuente` llega inyectado al construir el conector (entero
  positivo obligatorio: B22 lo tomará de `Configuracion`) y se aplica dos veces:
  contra `Content-Length` al empezar y sobre los bytes acumulados del streaming
  (cabeceras ausentes o falsas); se aborta antes de parsear y el temporal se limpia
  siempre, también ante error — CONFIRMADO POR PRUEBA (test_archivo).
- Pruebas sin red: `respx` sirve las fixtures versionadas de `tests/fixtures/` (en
  archivo, un cliente de streaming falso cubre los caminos que respx no puede
  reproducir, como la cabecera Content-Length ausente); regrabar una fixture real
  exige permiso del PO — DECLARADO EN DOCUMENTACIÓN
  (AGENTS.proyecto.md, tests/fixtures/README.md).

## Limitaciones conocidas

LIMIT-fuentes-json-api-rutas, LIMIT-fuentes-json-api-get-sin-auth (detalle en
[LIMITACIONES.md](../LIMITACIONES.md)).
