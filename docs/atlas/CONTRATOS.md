# Contratos e invariantes

> **Fecha:** 2026-09-23 · **Estado:** vivo · **Ámbito:** código del proyecto

Reglas que el código debe cumplir siempre: formatos de datos, idempotencia, orden, seguridad, compatibilidad de esquemas. Romper un contrato es un hallazgo **BLOQUEANTE** en revisión.

## Catálogo

| ID | Contrato | Dónde se hace cumplir | Probado por | Riesgo |
|---|---|---|---|---|
| CONTRACT-identificadores-sql | Todo identificador SQL derivado de texto libre pasa por `normalizar_identificador` | `src/ingesta/almacenamiento/identificadores.py:9` | tests/integracion/test_repositorio.py | alto |
| CONTRACT-publicacion-atomica | Una versión se publica completa o no se publica: destino + EstadoFila quedan como estaban ante fallo | `src/ingesta/almacenamiento/publicar.py:12` | tests/integracion/test_transaccion.py, test_destinos.py | alto |
| CONTRACT-esquema-versionado | El esquema del plano de control solo cambia con migraciones nuevas y ordenadas; una aplicada nunca se edita | `src/ingesta/almacenamiento/migraciones.py:93` | tests/integracion/test_repositorio.py | alto |
| CONTRACT-destinos-paridad | La exportación de lo vigente da las mismas columnas y filas sea cual sea el destino | `src/ingesta/almacenamiento/destino.py` (`_evolucionar_columnas` compartida) | tests/integracion/test_destinos.py | medio |
| CONTRACT-historial-rutas-atomico | La ruta vigente y su evento auditable se confirman o revierten juntos; los eventos son inmutables | `src/ingesta/almacenamiento/_catalogo.py:217` + migración 2 (`migraciones.py:99`) | tests/integracion/test_historial_rutas.py | alto |
| CONTRACT-cambios-por-hash | La clave de fila sale siempre de `Origen.clave` (o del hash de fila si no hay); el hash es determinista; la ejecución termina en un estado final exacto con conteos completos | `src/ingesta/nucleo/cambios.py`, `src/ingesta/nucleo/ejecutor.py` | tests/unit/test_hash.py (P12), tests/e2e/test_cambio_detectado.py (P01) | alto |
| CONTRACT-archivo-declarativa | La config declarativa de `archivo_csv`/`archivo_excel` se valida completa antes del primer HTTP; el límite `tamano_maximo_fuente` (inyectado) se aplica a Content-Length, a los bytes acumulados y al contenido XLSX descomprimido, abortando antes de parsear y limpiando el temporal; CSV y XLSX equivalentes dan los mismos registros (sin coercionar, vacío = nulo); el mapeo se resuelve contra la cabecera y llega al catálogo tras validar la estructura, con el plan previo de B09 | `src/ingesta/fuentes/archivo.py` (`validar_configuracion`, `_descargar`, `_limitar_xlsx`, `_seleccion_de`, `_entregar_campos`) | tests/integracion/test_archivo.py, tests/e2e/test_ingesta_archivo.py | alto |
| CONTRACT-json-api-declarativa | La config declarativa de `json_api` se valida completa antes del primer HTTP (URL sin query string); lo que entrega el conector es JSON estándar (NaN/±Infinity rechazados) sin coerger tipos ni nulos; el mapeo llega al catálogo tras validar la primera página, campo a campo y auditado | `src/ingesta/fuentes/_config.py` (`validar_configuracion`), `src/ingesta/fuentes/json_api.py` (`_normalizar`, `_entregar_campos`) | tests/integracion/test_json_api.py, tests/e2e/test_ingesta_json_api.py | alto |
| CONTRACT-programacion-persistente | Cada origen activo tiene exactamente un trabajo persistido con id estable `ingesta:<origen_id>`; el job store solo guarda función importable y argumentos primitivos; el arranque reconcilia contra el catálogo antes de aceptar disparos y conserva la próxima ejecución de lo que no cambió; programar/pausar validan los límites antes del catálogo y compensan si el store falla | `src/ingesta/nucleo/programador.py` (`Programador`, `ejecutar_ingesta_programada`), `src/ingesta/almacenamiento/trabajos.py` (`AlmacenTrabajosSQLite`), migración 3 | tests/unit/test_programador.py, tests/integracion/test_programador_persistente.py | alto |

## CONTRACT-identificadores-sql

- ID: CONTRACT-identificadores-sql
- RUTA: src/ingesta/almacenamiento/identificadores.py:9
- ENUNCIADO: cualquier nombre de origen, columna de fuente o versión que acabe en un identificador SQL o en una ruta de destino se valida y normaliza con `normalizar_identificador` (salida `[a-z0-9_]+`, nunca vacía), y se usa entrecomillado.
- POR-QUE: seguridad (la PoC B02 interpolaba texto arbitrario, hallazgo 6 de su revisión); ADR-0005 (nombres de origen en tablas `datos_<origen>`).
- SE-HACE-CUMPLIR-EN: única función con validación (`identificadores.py`); punto de paso obligado en `Destino.columnas_de`, `tabla_datos`, `tabla_historico` y `DestinoCsv`.
- PROBADO-POR: tests/integracion/test_repositorio.py::test_normalizar_identificador_valida_y_convierte, ::test_nombre_de_origen_hostil_no_inyecta_sql, test_destinos.py::test_columnas_que_colisionan_al_normalizar_se_rechazan
- SI-SE-ROMPE: inyección SQL por nombre de origen o de columna de la fuente.
- VERIFICADO: 2026-09-23

## CONTRACT-publicacion-atomica

- ID: CONTRACT-publicacion-atomica
- RUTA: src/ingesta/almacenamiento/publicar.py:12
- ENUNCIADO: `publicar_version` solo hace visible una versión si el destino y el plano de control se confirmaron; ante fallo, SQLite revierte todo y el CSV elimina su temporal sin sustituir `vigente.csv`; un origen fallido no afecta a otros.
- POR-QUE: NFR4 (P07 y parte atómica de P13); ADR-0005 («el EstadoFila solo se confirma si el destino confirmó»).
- SE-HACE-CUMPLIR-EN: `publicar_version` (transacción compartida para `sqlite_interna`; temporal + renombrado atómico tras confirmar el plano de control para `csv`).
- PROBADO-POR: tests/integracion/test_transaccion.py (P07 completo), test_destinos.py::test_un_corte_a_mitad_no_rompe_la_equivalencia_de_destinos
- SI-SE-ROMPE: datos a medias visibles tras un corte; conteos de B20 divergen entre destinos.
- VERIFICADO: 2026-09-23

## CONTRACT-esquema-versionado

- ID: CONTRACT-esquema-versionado
- RUTA: src/ingesta/almacenamiento/migraciones.py:93
- ENUNCIADO: el esquema del plano de control se crea solo por migraciones de `MIGRACIONES` registradas en `_migracion`; abrir una BD existente aplica solo las pendientes y no reescribe ninguna aplicada.
- POR-QUE: NFR4 y fiabilidad del arranque; las BD locales del usuario deben seguir abriendo entre versiones.
- SE-HACE-CUMPLIR-EN: `aplicar_migraciones` (una transacción por migración, registro en `_migracion`).
- PROBADO-POR: tests/integracion/test_repositorio.py::test_migraciones_en_wal_son_idempotentes
- SI-SE-ROMPE: esquemas a medias o divergentes entre instalaciones; pérdida de datos del usuario.
- VERIFICADO: 2026-09-23

## CONTRACT-destinos-paridad

- ID: CONTRACT-destinos-paridad
- RUTA: src/ingesta/almacenamiento/destino.py:34
- ENUNCIADO: dada la misma historia de versiones, `sqlite_interna` y `csv` exportan lo vigente con las mismas columnas y filas; las columnas desaparecidas se conservan (NULL/vacío) en ambos.
- POR-QUE: P13 y CE2 (B20 debe obtener los mismos conteos sea cual sea el destino); ADR-0005.
- SE-HACE-CUMPLIR-EN: evolución de columnas compartida por ambos destinos; cabecera de `vigente.csv` que evoluciona como la tabla.
- PROBADO-POR: tests/integracion/test_destinos.py::test_exportacion_identica_con_cualquier_destino, ::test_columna_nueva_y_desaparecida_en_sqlite_con_historico, ::test_columna_desaparecida_se_conserva_vacia_en_csv
- SI-SE-ROMPE: los informes dependen del destino elegido; P13 deja de pasar.
- VERIFICADO: 2026-09-23

## CONTRACT-historial-rutas-atomico

- ID: CONTRACT-historial-rutas-atomico
- RUTA: src/ingesta/almacenamiento/_catalogo.py:218
- ENUNCIADO: toda alta o cambio de `Campo.ruta_extraccion` anexa exactamente un evento inmutable en la misma transacción; un fallo no puede dejar ruta sin evento ni evento sin ruta. Ningún `INSERT OR REPLACE`/`REPLACE`, `UPDATE` ni `DELETE` reescribe o borra un evento; las fechas se persisten normalizadas a UTC y la consulta ordena por fecha y secuencia explícita (nunca rowid); cambiar a la ruta ya vigente es un no-op sin evento.
- POR-QUE: B09 modificará mapeos declarativos y el catálogo debe explicar quién cambió cada ruta, por qué y desde qué canal.
- SE-HACE-CUMPLIR-EN: la migración 2 (`campo_ruta_evento` con triggers que abortan UPDATE y DELETE, y un trigger BEFORE INSERT que rechaza un id repetido o la colisión de UNIQUE (campo_id, secuencia), que es por donde escapaba un REPLACE) y `crear_campo`/`cambiar_ruta_extraccion` en `_catalogo.py`, que validan el contexto antes de escribir, leen la ruta vigente dentro del `BEGIN IMMEDIATE` y comparten la única `transaccion()`, detrás de INTF-catalogo-rutas-extraccion.
- PROBADO-POR: tests/integracion/test_historial_rutas.py (rollback con fallo inyectado tras actualizar el campo y tras anexar el evento, rollback ante un CHECK real de la base, rechazo de metadatos incompletos, inmutabilidad ante UPDATE, DELETE e INSERT OR REPLACE, fechas con huso no UTC normalizadas y orden determinista por fecha+secuencia, no-op al repetir la ruta vigente, y reapertura de una BD de la migración 1).
- SI-SE-ROMPE: el mapeo vigente deja de ser auditable o el historial declara un cambio que nunca ocurrió.
- NOTA-PARA-B09: las operaciones auditadas se invocan por separado — `transaccion()` abre BEGIN IMMEDIATE y no anida; B09 no debe envolver `crear_campo`/`cambiar_ruta_extraccion` en otra transacción propia.
- VERIFICADO: 2026-09-24

## CONTRACT-cambios-por-hash

- ID: CONTRACT-cambios-por-hash
- RUTA: src/ingesta/nucleo/cambios.py
- ENUNCIADO: la clave de fila se forma siempre con los campos de `Origen.clave` (sin clave declarada, el hash de fila hace de clave y no existe «cambiada»); el hash de fila y de archivo son deterministas (mismo contenido → mismo hash; el orden de columnas y de filas no cuenta); una ejecución termina exactamente en `ok_sin_cambios`, `ok_con_cambios` o `error`, con totales completos — en `error` sin conteos parciales y con la versión anterior intacta; la entrada vacía termina en `error` (política explícita, no elimina) y las claves duplicadas se rechazan listándolas.
- POR-QUE: CE2 y D5 (cambios por hash archivo → fila); hallazgos 4 y 5 de la revisión de B02 (clave global y colapso silencioso de duplicados); NFR4 (nada parcial visible).
- SE-HACE-CUMPLIR-EN: `cambios.py` (hash y detección), `ejecutor.py` (estados finales, políticas y registro de la ejecución).
- PROBADO-POR: tests/unit/test_hash.py (P12, Hypothesis), tests/e2e/test_cambio_detectado.py (P01 y conteos de P13)
- SI-SE-ROMPE: cambios fantasma o silenciados, conteos que divergen entre destinos (P13), filas duplicadas colapsadas sin aviso, borrado total por una extracción vacía accidental.
- VERIFICADO: 2026-09-23

## CONTRACT-archivo-declarativa

- ID: CONTRACT-archivo-declarativa
- RUTA: src/ingesta/fuentes/_config_archivo.py:57
- ENUNCIADO: la configuración declarativa de un origen `archivo_csv`/`archivo_excel` se valida de una pasada y por completo antes del primer HTTP (URL http(s); formato derivado del tipo del origen, con las opciones exclusivas del otro formato rechazadas por su nombre; fila de cabecera entera ≥ 0; en CSV, separador de un carácter y codec existente, sin autodetección: un CSV con BOM exige declarar `codificacion: utf-8-sig`, si no el BOM queda dentro de la primera clave; en XLSX, hoja por nombre no vacío o índice ≥ 0; mapeo con nombres técnicos sin colisión hacia columnas de texto). El límite positivo `tamano_maximo_fuente` llega inyectado al construir el conector —de `Configuracion`, sin que `fuentes` consulte persistencia— y se aplica tres veces: contra `Content-Length` al empezar, sobre los bytes acumulados de la descarga por streaming (cabeceras ausentes o falsas) y, en XLSX, sobre el contenido descomprimido del ZIP antes de que openpyxl lo expanda sin tope (se suma el tamaño descomprimido de sus entradas), abortando con `ErrorTamano` antes de parsear; el fichero temporal que necesita el parser se limpia siempre, también ante error. CSV y XLSX con el mismo contenido producen los mismos registros: claves de texto, celda vacía como nulo, tipos sin coaccionar (el número 1 y el texto "1" son distintos) y nada que JSON no permita (NaN, ±Infinity, fechas); se rechazan cabeceras vacías o duplicadas y filas con más celdas que la cabecera, las filas cortas se completan con nulos y las filas en blanco se saltan. Las posiciones del mapeo se resuelven contra la cabecera y el mapeo se entrega al catálogo por INTF-catalogo-rutas-extraccion solo después de descargar y validar la estructura del fichero (cabecera y columnas del mapeo): un mapeo hacia una columna inexistente no deja altas ni cambios a medias. Ese momento es tras la estructura, no tras leer el fichero entero: errores en filas de datos posteriores (una fila irregular, una celda no serializable) pueden llegar con el mapeo ya dado de alta, igual que en json_api con las páginas siguientes; se acepta por diseño de streaming y no se materializa el fichero completo para evitarlo (si el PO lo quiere distinto, queda para valorar en B22). La entrega sigue el plan previo de B09: altas y cambios planificados y contexto de auditoría validado antes de escribir, `nombre_visible`/`incluido` preservados, campos retirados sin borrar, colisiones normalizadas rechazadas y motivación automática en el flujo `sistema`; cada operación se invoca por separado, sin transacción externa.
- POR-QUE: O1 (ingesta declarativa de ficheros sin código); un fichero gigante no debe descargarse entero para descubrir que no cabía, una descarga diminuta de contenido muy compresible no debe expandirse a gigas en memoria al descomprimir el XLSX, y un fallo no debe dejar temporales ni campos dados de alta; INTF-nucleo-fuente promete JSON estándar y el hash canónico de D5 exige que CSV y XLSX equivalentes no diverjan por coerciones.
- SE-HACE-CUMPLIR-EN: `validar_configuracion` (`_config_archivo.py:57`, una pasada al entrar en `leer`), `FuenteArchivo.__init__` (`archivo.py:34`, límite positivo obligatorio y contexto estricto), `_descargar` (`archivo.py`, streaming con los dos primeros controles del límite), `_limitar_xlsx` (`archivo.py`, suma del contenido descomprimido del ZIP antes de openpyxl), `_recorrer` (`archivo.py`, orden: resolver el mapeo antes de entregarlo, limpieza del temporal en `finally`), `_seleccion_de`/`_cabecera_de`/`_datos` (`archivo.py`, posiciones del mapeo contra la cabecera, cabeceras, excesos y nulos), `valor_csv`/`valor_xlsx` (`_celdas_archivo.py`, sin coercionar y rechazo de no serializables), `_entregar_campos`/`_validar_plan` (`archivo.py`, entrega planificada tras validar la estructura).
- PROBADO-POR: tests/integracion/test_archivo.py (config inválida antes de HTTP sin llamadas, límite obligatorio positivo, Content-Length excesivo, chunks sin cabecera y con cabecera falsa, límite justo aceptado, limpieza de temporales en éxito y error, estados HTTP y timeout, contenido corrupto CSV/XLSX, codificación que no cuadra, cabeceras vacías/duplicadas/no textuales, fila larga rechazada y corta completada, tipos XLSX sin coaccionar, no finitos y fechas rechazados, mapeo selecciona/renombra, mapeo con columna fuera de la cabecera sin tocar el catálogo (0 consultas/altas/cambios), entrega al catálogo con colisiones y contexto, XLSX muy compresible que expande por encima del límite (temporal limpio), BOM leído declarando utf-8-sig, equivalencia CSV/XLSX con las fixtures owid), tests/e2e/test_ingesta_archivo.py (OWID con `ejecutar_ingesta`, tipos `typeof` en el destino, edición del usuario preservada, relectura sin duplicar mapeo, cambio detectado).
- SI-SE-ROMPE: descargas incontroladas o temporales huérfanos, un XLSX muy compresible que agota memoria del proceso local al descomprimirse pese a cumplir el límite, ficheros parseados con la cabecera equivocada, tipos colapsados o JSON no estándar en el destino, hash no calculable entre formatos, campos dados de alta por un fichero roto o con la ruta desfasada, altas a medias (mapeo hacia columnas inexistentes o contexto que no sirve).
- VERIFICADO: 2026-09-24

## CONTRACT-json-api-declarativa

- ID: CONTRACT-json-api-declarativa
- RUTA: src/ingesta/fuentes/_config.py:97
- ENUNCIADO: la configuración declarativa de un origen `json_api` se valida de una pasada y por completo antes del primer HTTP (URL http(s) sin query string —esos valores van declarados en `parametros`—, método GET, `ruta_registros`, parámetros escalares, paginación coherente y mapeo con nombres técnicos sin colisión); lo que el conector entrega es siempre JSON estándar — NaN, ±Infinity y valores no serializables se rechazan con `ErrorDato`, nunca se convierten — y no se coercen tipos ni nulos: el número 1 y el texto "1" son distintos y `null` llega como nulo. El mapeo se entrega al catálogo por INTF-catalogo-rutas-extraccion solo después de recibir y validar la primera página: planifica todas las altas y cambios, y nada se escribe hasta revisarlas todas —que ningún nombre del mapeo colisione normalizado con un campo existente (`Pais` frente a `pais`) y que el contexto de auditoría —actor, motivación y origen del cambio, aportado por el llamador— valga para cada tipo de operación—; entonces da de alta los campos que faltan y actualiza únicamente `ruta_extraccion` de los existentes (nombre_visible e incluido quedan como estén); en el flujo automático (`origen_cambio="sistema"`) la motivación sin declarar se sustituye por `MOTIVACION_AUTOMATICA`, porque el cambio de ruta del catálogo la exige siempre; un contexto que no valga se rechaza con `ErrorConfiguracion` sin dejar altas parciales; cada operación se invoca por separado y es atómica individualmente, nunca como lote. `paginas_max` limita el total de peticiones del recorrido, incluida la página vacía final.
- POR-QUE: INTF-nucleo-fuente promete valores JSON-serializables (el hash canónico y el destino los exigen); una configuración rota no debe gastar peticiones a la fuente de terceros (cortesía); una API caída no debe dejar campos dados de alta; el historial de rutas (B30) exige saber quién y por qué en cada alta y cambio, también en la ingesta automática de B22 frente a campos preexistentes; D5 (ingesta declarativa sin código).
- SE-HACE-CUMPLIR-EN: `validar_configuracion` (`_config.py`, una pasada al entrar en `leer`), `_normalizar` (`json_api.py`, cada valor entregado), `FuenteJsonApi.__init__` (`json_api.py`, motivación automática de `sistema` y validación estricta del contexto), `_entregar_campos`/`_validar_plan` (`json_api.py`, plan de altas y cambios con colisiones y contexto validados antes de escribir; entrega tras la primera página validada), `_pagina` (`json_api.py`, `cortesia.timeout` por petición, también con cliente inyectado).
- PROBADO-POR: tests/integracion/test_json_api.py (config inválida antes de HTTP con `respx` sin llamadas, query string rechazada, NaN/Infinity, tipos y nulos, paginación con el límite de `paginas_max` incluida la vacía final, entrega tras la primera página, colisiones normalizadas, contexto de importacion, contexto por defecto actualiza un campo preexistente con la motivación automática, contexto inválido al entregar sin altas parciales, timeout con cliente inyectado), tests/e2e/test_ingesta_json_api.py (`typeof` en el destino SQLite, edición del usuario preservada, historial sin eventos espurios, contexto automático actualiza campos preexistentes sin altas parciales).
- SI-SE-ROMPE: JSON no estándar o tipos colapsados en el destino, hash no calculable en nucleo, peticiones inútiles a APIs de terceros, páginas perdidas o recorridos infinitos, campos dados de alta por una API caída, columnas duplicadas al normalizar, altas y cambios sin contexto auditable, altas a medias si el contexto no sirve para el cambio de ruta.
- VERIFICADO: 2026-09-24

## CONTRACT-programacion-persistente

- ID: CONTRACT-programacion-persistente
- RUTA: src/ingesta/nucleo/programador.py:242
- ENUNCIADO: cada origen con `programacion_activa` tiene exactamente un trabajo persistido cuyo id deriva exclusivamente de `origen_id` (`ingesta:<id>`) y cuyo contenido serializado es una función por ruta de importación (`ingesta.nucleo.programador:ejecutar_ingesta_programada`) y argumentos primitivos (`clave_dependencias`, `origen_id`) — nunca un `Repositorio`, conexión, cliente HTTP, conector o cierre. Al arrancar, el programador registra sus dependencias, arranca sin aceptar disparos, reconcilia el job store contra el catálogo (crea ausentes, reprograma frecuencias distintas, retira huérfanos e inactivos; los activos no reconciliables quedan descartados con motivo) y solo entonces reanuda; un reinicio sobre la misma SQLite no reemplaza los trabajos cuya definición no cambió, así se conserva su próxima ejecución y no se ejecutan dos veces por el mero reinicio. `programar`/`reactivar`/`pausar` validan el intervalo contra `frecuencia_minima`/`frecuencia_maxima` (inclusivos, de `Configuracion`) antes de escribir el catálogo y, si el job store falla después, compensan restaurando la programación previa: el catálogo nunca anuncia una programación que no pueda reconciliarse. Al vencer un trabajo se resuelve el origen vigente, su conector (factoría inyectada) y su destino, y se invoca exactamente una vez `ejecutar_ingesta(..., tipo="programada")` con `max_instances=1` y coalescencia de vencimientos; un fallo —de la ingesta o al resolver el origen— no elimina su trabajo ni afecta a los demás: queda como `Ejecucion` en `error` si pudo abrirse, o en el log/eventos del scheduler sin secretos si ni siquiera había origen.
- POR-QUE: O1 y CE2 (ingesta periódica sin intervención); NFR6 (límites y `misfire_gracia_segundos` de `Configuracion`, nada en duro); D2 (APScheduler 3.x persistido en la SQLite interna); el catálogo como fuente de verdad única evita dos historias sobre qué está programado; la serialización primitiva evita pickle-ar conexiones abiertas que quedarían muertas al reabrir la BD.
- SE-HACE-CUMPLIR-EN: `Programador` (`programador.py:242` `iniciar`, `:257` `sincronizar`, `:303` `programar` con compensación; `ejecutar_ingesta_programada` en `programador.py:85`) y `AlmacenTrabajosSQLite` (`trabajos.py:19`, tabla `job_programado` de la migración 3: id, próxima ejecución UTC y estado serializado; un trabajo irrecuperable se registra y se elimina en vez de bloquear el scheduler).
- PROBADO-POR: tests/unit/test_programador.py (un trabajo por activo e id estable, idempotencia con próxima ejecución conservada, huérfanos y frecuencias distintas, descartadas sin bloquear, validación antes del catálogo, compensación del job store caído, disparo único `programada`, fallo de la factoría registrado y aislado, origen eliminado), tests/integracion/test_programador_persistente.py (persistencia/unicidad y próxima ejecución conservada al reabrir la SQLite real, reconciliación al reiniciar, política coalesce/max_instances/misfire, despacho del trabajo persistido, aislamiento con el store real, pausa/reactivación, fuera de límites no escribe).
- SI-SE-ROMPE: trabajos duplicados o perdidos tras un reinicio, ejecuciones solapadas del mismo origen, conexiones muertas serializadas en la BD, un catálogo que anuncia programaciones que el store no tiene (o al revés), un origen fallido que arrastra al resto, frecuencias fuera de límites ejecutándose.
- VERIFICADO: 2026-09-24
