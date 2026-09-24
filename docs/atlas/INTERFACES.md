# Interfaces y APIs

> **Fecha:** 2026-09-23 · **Estado:** vivo · **Ámbito:** código del proyecto

Qué expone cada subsistema a los demás o al exterior. Solo se registra lo **confirmado en código** con consumidores reales. Los símbolos sueltos ya están en `generado/SIMBOLOS.tsv`; aquí van los **contratos de uso**.

- `API-…`: se **llama o consume** (función pública, endpoint HTTP, comando CLI, evento publicado, esquema de mensaje o tabla compartida).
- `INTF-…`: se **implementa** (interfaz, clase abstracta, trait o plugin).

Si este fichero supera ~250 líneas, se parte por subsistema en `interfaces/<subsistema>.md` y aquí queda solo el catálogo.

## Catálogo

| ID | Nombre | Tipo | Subsistema | Estabilidad | Ficha |
|---|---|---|---|---|---|
| API-almacenamiento-repositorio | `Repositorio` | clase (fachada del plano de control) | almacenamiento | experimental | [↓](#api-almacenamiento-repositorio) |
| INTF-catalogo-rutas-extraccion | puerto de cambios e historial de rutas | protocolo | catalogo | experimental | [↓](#intf-catalogo-rutas-extraccion) |
| API-almacenamiento-publicar-version | `publicar_version` | funcion | almacenamiento | experimental | [↓](#api-almacenamiento-publicar-version) |
| API-nucleo-ejecutar-ingesta | `ejecutar_ingesta` | funcion | nucleo | experimental | [↓](#api-nucleo-ejecutar-ingesta) |
| INTF-almacenamiento-destino | `Destino` / `EscrituraDestino` | interfaz (implementable) | almacenamiento | experimental | [↓](#intf-almacenamiento-destino) |
| INTF-fuentes-receptor-campos | `ReceptorCampos` | interfaz (implementable) | fuentes | experimental | [↓](#intf-fuentes-receptor-campos) |
| INTF-nucleo-fuente | `Fuente` | interfaz (implementable) | nucleo | experimental | [↓](#intf-nucleo-fuente) |

## Fichas

### API-almacenamiento-repositorio

- ID: API-almacenamiento-repositorio
- RUTA: src/ingesta/almacenamiento/repositorio.py:16
- ESTADO: produccion
- FIRMA: `Repositorio(ruta, *, reloj=None)` · métodos de catálogo (`crear_destino`, `crear_carpeta`, `crear_origen`, `crear_campo` con contexto del evento inicial, `cambiar_ruta_extraccion`, `historial_rutas_extraccion`), ejecuciones (`iniciar_ejecucion`, `cerrar_ejecucion`), versiones y estado (`registrar_version`, `reemplazar_estado_fila`, `estado_fila`, `versiones`, `version_vigente`), configuración (`poner_configuracion`, `configuracion`, `versiones_max_de`) y `transaccion()`
- PROPOSITO: única puerta al plano de control SQLite (WAL): catálogo, ejecuciones, versiones, EstadoFila y Configuracion. Internamente la clase se compone de los módulos privados `_catalogo.py` (destinos, carpetas, orígenes, campos e historial de rutas) y `_versiones.py` (`VersionDatos`/`EstadoFila`); esa partición no es API y puede cambiar sin aviso.
- ENTRADAS / SALIDAS: ruta de fichero SQLite y reloj inyectable; registros de `modelos.py` como salida (nunca filas crudas).
- PRECONDICIONES: una instancia por proceso (edición monousuario); llamar `transaccion()` para escrituras coordinadas con el destino `sqlite_interna`.
- ERRORES: `ValueError` en valores fuera de catálogo (p. ej. política de versiones) o límite sin configurar; `KeyError` si no existe la entidad.
- EFECTOS: crea el fichero y aplica migraciones al instanciarse; escribe en SQLite en modo WAL.
- CONCURRENCIA: no segura entre procesos (monousuario); una conexión por instancia.
- USADO-POR: nucleo (el ejecutor, vía `publicar_version` y consultas de estado), web/B23; implementa INTF-catalogo-rutas-extraccion.
- PROBADO-POR: tests/integracion/test_repositorio.py, test_transaccion.py, test_destinos.py, test_historial_rutas.py; tests/unit/test_fachada_repositorio.py fija la superficie pública
- CONTRATOS: CONTRACT-esquema-versionado, CONTRACT-identificadores-sql
- COMPATIBILIDAD: el esquema solo evoluciona con migraciones; los registros de `modelos.py` son públicos pero añadiremos, no cambiaremos, campos.
- NO-DEBE: exponerse SQL crudo fuera de `almacenamiento`; `nucleo` y `web` no importan `sqlite3`.
- RIESGO: alto
- VERIFICADO: 2026-09-24

### INTF-catalogo-rutas-extraccion

- ID: INTF-catalogo-rutas-extraccion
- RUTA: src/ingesta/catalogo/rutas.py:75
- ESTADO: experimental
- FIRMA: `PuertoRutasExtraccion` (Protocol, runtime-checkable): `crear_campo(origen_id, nombre_tecnico, nombre_visible, *, descripcion="", tipo_dato=None, ruta_extraccion=None, incluido=True, actor="sistema", motivacion="", origen_cambio="sistema")`, `cambiar_ruta_extraccion(campo_id, ruta_nueva, *, actor, motivacion, origen_cambio)`, `historial_rutas_extraccion(campo_id) -> list[EventoRutaExtraccion]`; tipos en `ingesta.catalogo` (`EventoRutaExtraccion` congelado, `ORIGENES_CAMBIO = ("manual","importacion","sistema")`, `validar_contexto_cambio`)
- PROPOSITO: permitir que `fuentes` entregue cambios de mapeo al catálogo sin importar SQL ni `almacenamiento`.
- IMPLEMENTACION: `Repositorio` (almacenamiento) sobre el plano de control; la consulta y los eventos usan los tipos de este puerto.
- EFECTOS: cada alta o cambio confirma la ruta vigente y su evento en una sola transacción; el historial queda append-only (rechaza UPDATE y DELETE, y también INSERT OR REPLACE/REPLACE: un trigger BEFORE INSERT corta cualquier insert que repita un id o la secuencia del campo); las fechas se persisten normalizadas a UTC y la consulta ordena por fecha + secuencia explícita; cambiar a la ruta ya vigente es un no-op sin evento.
- USADO-POR: B09 y futuros importadores/editores de mapeos (B09 debe invocar las operaciones auditadas por separado: `transaccion()` usa BEGIN IMMEDIATE y no anida, así que no envolver `crear_campo`/`cambiar_ruta_extraccion` en otra transacción propia); implementado por almacenamiento (`_catalogo.py`).
- PROBADO-POR: tests/integracion/test_historial_rutas.py (incluye la conformidad estructural del `Repositorio` con el protocolo).
- CONTRATOS: CONTRACT-historial-rutas-atomico, CONTRACT-esquema-versionado
- NO-DEBE: exponer conexiones, sentencias o filas SQL; permitir reescribir o borrar eventos.
- RIESGO: alto
- VERIFICADO: 2026-09-24

### API-almacenamiento-publicar-version

- ID: API-almacenamiento-publicar-version
- RUTA: src/ingesta/almacenamiento/publicar.py:12
- ESTADO: produccion
- FIRMA: `publicar_version(repositorio, destino, escritura: VersionAEscribir) -> list[str]`
- PROPOSITO: escribir una versión en el destino y confirmar destino + plano de control de forma atómica (con retención `versiones_max`).
- ENTRADAS / SALIDAS: `VersionAEscribir` (id de versión único global, columnas técnicas, filas con clave y hash ya calculadas por B20); devuelve los avisos de evolución de columnas para la ejecución.
- PRECONDICIONES: destino construido con `abrir_destino`; retención definida (origen o global); claves de fila únicas en la entrada (lo rechaza B20 antes).
- ERRORES: `NotImplementedError` para `bd_externa`; cualquier excepción del bloque deja el sistema como estaba (no hay publicación parcial).
- EFECTOS: inserta `VersionDatos` (vigente; anterior deja de serlo), reemplaza `EstadoFila`, escribe el destino y aplica retención.
- CONCURRENCIA: una publicación cada vez por origen (monousuario).
- USADO-POR: nucleo (`ejecutar_ingesta`, fin de una ingesta con cambios).
- PROBADO-POR: tests/integracion/test_transaccion.py (P07), test_destinos.py
- CONTRATOS: CONTRACT-publicacion-atomica, CONTRACT-destinos-paridad
- COMPATIBILIDAD: los avisos son texto para humanos y para la ejecución; su formato puede cambiar.
- NO-DEBE: llamarse con conteos de cambios ya calculados: el orden correcto es detectar (B20) → publicar → registrar conteos.
- RIESGO: alto
- VERIFICADO: 2026-09-23

### INTF-almacenamiento-destino

- ID: INTF-almacenamiento-destino
- RUTA: src/ingesta/almacenamiento/destino.py
- ESTADO: produccion
- FIRMA: `Destino` (abstracta): `abrir_escritura(VersionAEscribir, origen_nombre) -> EscrituraDestino`, `exportar(origen_nombre, ruta_csv) -> int`, `eliminar_version(origen_nombre, version_id)`, `ubicacion_vigente(origen_nombre)` · `EscrituraDestino` es un contexto: `aplicar()` dentro del `with`; confirma solo al salir sin error.
- PROPOSITO: plano de datos por origen (ADR-0005); cada implementación decide dónde viven las filas vigentes y las históricas.
- IMPLEMENTACIONES: `DestinoSqliteInterna` (`datos_<origen>` con `_clave`/`_hash`/`_version` + `datos_<origen>__historico`), `DestinoCsv` (`<carpeta>/<origen>/vigente.csv` + `versiones/<id>.csv` si `historico`).
- METODOS: ver FIRMA; las escrituras emiten avisos (columnas nuevas/desaparecidas) en `EscrituraDestino.avisos`.
- COMO-EXTENDER: implementar `Destino` + `EscrituraDestino` (p. ej. `bd_externa` en B27/F03), respetando CONTRACT-destinos-paridad y CONTRACT-publicacion-atomica, y añadir la rama que corresponda en `abrir_destino` y `publicar_version`.
- ENTRADAS / SALIDAS: columnas técnicas normalizables; filas `FilaDatos`; exportación CSV UTF-8.
- ERRORES: `ValueError` en columnas que colisionan al normalizar o configuración incompleta; `FileNotFoundError` si se exporta sin datos publicados.
- CONCURRENCIA: no segura entre procesos.
- USADO-POR: `publicar_version`; B20/B23 solo a través de `abrir_destino`.
- PROBADO-POR: test_destinos.py, test_transaccion.py
- CONTRATOS: CONTRACT-destinos-paridad, CONTRACT-identificadores-sql, CONTRACT-publicacion-atomica
- COMPATIBILIDAD: la interfaz se amplía con métodos nuevos con valores por defecto razonables; no se retiran métodos sin ADR.
- NO-DEBE: una implementación escribir fuera de su ubicación derivada del nombre normalizado del origen.
- RIESGO: alto
- VERIFICADO: 2026-09-23

### INTF-fuentes-receptor-campos

- ID: INTF-fuentes-receptor-campos
- RUTA: src/ingesta/fuentes/_config.py:92
- ESTADO: produccion
- FIRMA: `ReceptorCampos` (Protocol): `campos_de(origen_id) -> Iterable` · `crear_campo(origen_id, nombre_tecnico, nombre_visible, *, descripcion="", tipo_dato=None, ruta_extraccion=None, incluido=True)`
- PROPOSITO: la parte del catálogo que un conector necesita para entregar el mapeo de `Campo` del `Origen`, sin que `fuentes` importe `almacenamiento` (regla de dependencia); quien ensambla la ingesta inyecta el receptor.
- IMPLEMENTACIONES: `Repositorio` (estructural: sus `campos_de`/`crear_campo` cumplen la firma); `ReceptorFalso` en las pruebas.
- COMO-EXTENDER: mantener la forma exacta de las dos llamadas; el conector solo crea los campos que faltan y nunca reescribe los existentes (nombre_visible/incluido son del usuario).
- ENTRADAS / SALIDAS: id del origen y nombre técnico; alta con `ruta_extraccion` (la ruta declarativa del mapeo).
- ERRORES: los del catálogo (`KeyError`, `ValueError`).
- CONCURRENCIA: monousuario.
- USADO-POR: `FuenteJsonApi` (`_entregar_campos`); B23 lo cableará al instanciar conectores.
- PROBADO-POR: tests/integracion/test_json_api.py (alta sin duplicar), tests/e2e/test_ingesta_json_api.py (con el `Repositorio` real)
- CONTRATOS: CONTRACT-json-api-declarativa
- COMPATIBILIDAD: protocolo estructural; ampliarlo exigirá tocar los receptores y los conectores que lo usan.
- NO-DEBE: usarse para escribir datos (solo metadatos de campos); `fuentes` no importa `almacenamiento` para satisfacerlo.
- RIESGO: medio
- VERIFICADO: 2026-09-24

### API-nucleo-ejecutar-ingesta

- ID: API-nucleo-ejecutar-ingesta
- RUTA: src/ingesta/nucleo/ejecutor.py:45
- ESTADO: produccion
- FIRMA: `ejecutar_ingesta(repositorio, origen, fuente, *, destino=None, tipo="manual") -> ResumenIngesta`
- PROPOSITO: ejecutar la ingesta de un origen: extrae las filas con la `Fuente`, detecta cambios por hash contra el estado de filas y, si los hay, publica la versión nueva de forma atómica (vía `publicar_version`); deja la `Ejecucion` cerrada en un estado final con conteos.
- ENTRADAS / SALIDAS: `Repositorio` y `OrigenRegistro` del plano de control; `Fuente` (protocolo); destino inyectable (por defecto, el del origen con `abrir_destino`); devuelve `ResumenIngesta` (ejecución cerrada + avisos de publicación).
- PRECONDICIONES: origen registrado con destino existente y retención definida (origen o global); la `Fuente` entrega filas con valores JSON-serializables y con los campos declarados en `Origen.clave`.
- ERRORES: no lanza por fallos de la ingesta: los registra cerrando la ejecución en `error` (`detalle_error` con tipo y mensaje, sin conteos parciales). Estados finales exactos: `ok_sin_cambios`, `ok_con_cambios`, `error`.
- EFECTOS: inserta y cierra `Ejecucion`; si hay cambios publica `VersionDatos` + `EstadoFila` y escribe el destino; si no, o si falla, la versión anterior sigue vigente.
- CONCURRENCIA: monousuario; una ejecución cada vez por origen.
- USADO-POR: web/B23 (ejecución manual), config/B22 (tipo `programada`); hoy, las pruebas e2e.
- PROBADO-POR: tests/e2e/test_cambio_detectado.py (P01 y conteos de P13)
- CONTRATOS: CONTRACT-cambios-por-hash, CONTRACT-publicacion-atomica, CONTRACT-destinos-paridad
- COMPATIBILIDAD: `ResumenIngesta` es un registro congelado; se ampliará añadiendo campos, no cambiándolos.
- NO-DEBE: tocar SQL ni HTTP directo; implementar retención (delega en B21); calcular la clave con algo que no sea `Origen.clave`.
- RIESGO: alto
- VERIFICADO: 2026-09-23

### INTF-nucleo-fuente

- ID: INTF-nucleo-fuente
- RUTA: src/ingesta/nucleo/ejecutor.py:22
- ESTADO: produccion
- FIRMA: `Fuente` (Protocol): `leer(origen: OrigenRegistro) -> Iterable[Mapping[str, object]]`
- PROPOSITO: lo que nucleo le pide a un conector: recorrer las filas crudas de un origen, sin persistir nada.
- IMPLEMENTACIONES: `FuenteJsonApi` (B09, CONFIRMADO EN CÓDIGO, `src/ingesta/fuentes/json_api.py:27`); ckan, socrata, archivo_csv, archivo_excel, tabla_html (FUTURO, NO IMPLEMENTADO); en pruebas, `FuenteFalsa` y `FuenteQueFalla`.
- COMO-EXTENDER: implementar `leer` con la firma dada; al ser un protocolo estructural, los conectores no importan nucleo para satisfacerlo.
- ENTRADAS / SALIDAS: el origen registrado; mapeos columna→valor JSON-serializables (nulos y tipos conservados por el conector).
- ERRORES: cualquier excepción de la extracción la registra `ejecutar_ingesta` cerrando la ejecución en `error`; la fila que falte un campo de `Origen.clave` o traiga valores no serializables provoca ese camino.
- CONCURRENCIA: una lectura cada vez por origen (monousuario).
- USADO-POR: API-nucleo-ejecutar-ingesta; implementado por B09 y las fuentes falsas de las pruebas.
- PROBADO-POR: tests/integracion/test_json_api.py, tests/e2e/test_ingesta_json_api.py (json_api); tests/e2e/test_cambio_detectado.py (`FuenteFalsa`, `FuenteQueFalla`)
- CONTRATOS: CONTRACT-cambios-por-hash, CONTRACT-json-api-declarativa
- COMPATIBILIDAD: un solo método (`leer`); ampliarlo exigirá tocar todos los conectores.
- NO-DEBE: persistir (regla de `fuentes`) ni llamar a la red en las pruebas (fixtures).
- RIESGO: medio
- VERIFICADO: 2026-09-24
