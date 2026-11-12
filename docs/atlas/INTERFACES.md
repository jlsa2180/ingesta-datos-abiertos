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
| API-nucleo-disparar-avisos | `disparar_avisos` (B58) | funcion | nucleo | experimental | [↓](#api-nucleo-disparar-avisos) |
| API-nucleo-programador | `Programador` | clase (programación por origen) | nucleo | experimental | [↓](#api-nucleo-programador) |
| API-config-limites | lectura y validación de límites | funcion (módulo) | config | experimental | [↓](#api-config-limites) |
| INTF-almacenamiento-destino | `Destino` / `EscrituraDestino` | interfaz (implementable) | almacenamiento | experimental | [↓](#intf-almacenamiento-destino) |
| INTF-nucleo-fuente | `Fuente` | interfaz (implementable) | nucleo | experimental | [↓](#intf-nucleo-fuente) |
| INTF-nucleo-trabajos | `PuertoTrabajos` | interfaz (implementable) | nucleo | experimental | [↓](#intf-nucleo-trabajos) |
| INTF-catalogo-origenes | `PuertoOrigenes` | protocolo | catalogo | experimental | [↓](#intf-catalogo-origenes) |
| INTF-nucleo-despacho | `PuertoDespacho` | protocolo | nucleo | experimental | [↓](#intf-nucleo-despacho) |
| API-config-i18n | `texto`/`catalogo`/`resolver_idioma` | funcion (módulo) | config | experimental | [↓](#api-config-i18n) |
| API-config-secretos | credenciales cifradas locales (B25) | funcion (módulo) | config | experimental | [↓](#api-config-secretos) |
| API-web-crear-app | `crear_app` | funcion | web | experimental | [↓](#api-web-crear-app) |
| API-web-rutas-origenes | `GET/POST /origenes`, `GET /origenes/nuevo` | endpoints | web | experimental | [↓](#api-web-rutas-origenes) |
| INTF-catalogo-ejecuciones | `PuertoEjecuciones` | protocolo | catalogo | experimental | [↓](#intf-catalogo-ejecuciones) |
| API-web-rutas-ejecuciones | `GET /origenes/{id}/ejecuciones…` | endpoints | web | experimental | [↓](#api-web-rutas-ejecuciones) |
| API-web-rutas-avisos | `GET /avisos` (B61) | endpoints | web | experimental | [↓](#api-web-rutas-avisos) |
| INTF-catalogo-carpetas | `PuertoCarpetas` | protocolo | catalogo | experimental | [↓](#intf-catalogo-carpetas) |
| API-web-rutas-carpetas | `POST /carpetas…`, `GET/POST /carpetas/{id}/eliminar`, `POST /origenes/{id}/mover` (B16) | endpoints | web | experimental | [↓](#api-web-rutas-carpetas) |
| INTF-catalogo-bundle | `PuertoBundle` (B15) | protocolo | catalogo | experimental | [↓](#intf-catalogo-bundle) |
| INTF-catalogo-avisos | `PuertoAvisos` / `Notificador` (B54) | protocolo | catalogo | experimental | [↓](#intf-catalogo-avisos) |

## Fichas

### API-almacenamiento-repositorio

- ID: API-almacenamiento-repositorio
- RUTA: src/ingesta/almacenamiento/repositorio.py:16
- ESTADO: produccion
- FIRMA: `Repositorio(ruta, *, reloj=None)` · métodos de catálogo (`crear_destino`, `crear_carpeta`, `crear_origen`, `crear_campo` con contexto del evento inicial, `cambiar_ruta_extraccion`, `historial_rutas_extraccion`, `origenes`, `cambiar_programacion`), ejecuciones (`iniciar_ejecucion`, `cerrar_ejecucion`, `ejecuciones_de` de B24), versiones y estado (`registrar_version`, `reemplazar_estado_fila`, `estado_fila`, `versiones`, `version_vigente`), configuración (`poner_configuracion`, `configuracion`, `versiones_max_de`), credenciales (`guardar_credenciales`, `leer_credenciales` de B25) y `transaccion()`
- PROPOSITO: única puerta al plano de control SQLite (WAL): catálogo, ejecuciones, versiones, EstadoFila, Configuracion y credenciales cifradas de cada origen. Internamente la clase se compone de los módulos privados `_catalogo.py` (destinos, carpetas, orígenes, campos e historial de rutas) y `_versiones.py` (`VersionDatos`/`EstadoFila`); esa partición no es API y puede cambiar sin aviso.
- ENTRADAS / SALIDAS: ruta de fichero SQLite y reloj inyectable; registros de `modelos.py` como salida (nunca filas crudas).
- PRECONDICIONES: una instancia por proceso (edición monousuario); llamar `transaccion()` para escrituras coordinadas con el destino `sqlite_interna`.
- ERRORES: `ValueError` en valores fuera de catálogo (p. ej. política de versiones) o límite sin configurar; `KeyError` si no existe la entidad; `ErrorClaveCifrados`/`ErrorCredencial` (config.secretos, códigos estables sin material secreto) al guardar o leer credenciales con una clave ausente, mal formada o distinta —exigida y validada en TODAS las operaciones: también al eliminar y al leer un origen sin credenciales (con clave válida, esa lectura sigue devolviendo `None`)—, con un valor de tipo no admitido (solo `None` o un mapeo vacío eliminan; los falsy de otro tipo se rechazan sin alterar lo guardado) o con un valor opaco alterado.
- EFECTOS: crea el fichero y aplica migraciones al instanciarse; escribe en SQLite en modo WAL; guardar credenciales cifra ANTES de escribir y persiste solo el valor opaco en `origen.credenciales_ref` (CONTRACT-credenciales-locales).
- CONCURRENCIA: no segura entre procesos (monousuario); una conexión por instancia.
- USADO-POR: nucleo (el ejecutor, vía `publicar_version` y consultas de estado; el programador B22 con `origenes`, `cambiar_programacion` y `configuracion`), web/B23; implementa INTF-catalogo-rutas-extraccion; B25 añade credenciales consumidas por quien las use (la composición aporta la clave de `INGESTA_CLAVE_CIFRADO`).
- PROBADO-POR: tests/integracion/test_repositorio.py, test_transaccion.py, test_destinos.py, test_historial_rutas.py, test_programador_persistente.py, test_seguridad.py (credenciales, P08); tests/unit/test_fachada_repositorio.py fija la superficie pública
- CONTRATOS: CONTRACT-esquema-versionado, CONTRACT-identificadores-sql, CONTRACT-credenciales-locales
- COMPATIBILIDAD: el esquema solo evoluciona con migraciones; los registros de `modelos.py` son públicos pero añadiremos, no cambiaremos, campos.
- NO-DEBE: exponerse SQL crudo fuera de `almacenamiento`; `nucleo` y `web` no importan `sqlite3`.
- RIESGO: alto
- VERIFICADO: 2026-09-29

### INTF-catalogo-rutas-extraccion

- ID: INTF-catalogo-rutas-extraccion
- RUTA: src/ingesta/catalogo/rutas.py:75
- ESTADO: experimental
- FIRMA: `PuertoRutasExtraccion` (Protocol, runtime-checkable): `campos_de(origen_id) -> list[CampoRegistro]`, `crear_campo(origen_id, nombre_tecnico, nombre_visible, *, descripcion="", tipo_dato=None, ruta_extraccion=None, incluido=True, actor="sistema", motivacion="", origen_cambio="sistema")`, `cambiar_ruta_extraccion(campo_id, ruta_nueva, *, actor, motivacion, origen_cambio)`, `historial_rutas_extraccion(campo_id) -> list[EventoRutaExtraccion]`; tipos en `ingesta.catalogo` (`EventoRutaExtraccion` congelado, `ORIGENES_CAMBIO = ("manual","importacion","sistema")`, `validar_contexto_cambio`)
- PROPOSITO: permitir que `fuentes` entregue y cuadre su mapeo con el catálogo —consulta lo existente, alta de lo que falta y actualización de rutas— sin importar SQL ni `almacenamiento`.
- IMPLEMENTACION: `Repositorio` (almacenamiento) sobre el plano de control; la consulta y los eventos usan los tipos de este puerto.
- EFECTOS: cada alta o cambio confirma la ruta vigente y su evento en una sola transacción; el historial queda append-only (rechaza UPDATE y DELETE, y también INSERT OR REPLACE/REPLACE: un trigger BEFORE INSERT corta cualquier insert que repita un id o la secuencia del campo); las fechas se persisten normalizadas a UTC y la consulta ordena por fecha + secuencia explícita; cambiar a la ruta ya vigente es un no-op sin evento.
- USADO-POR: B09 (`FuenteJsonApi` entrega el mapeo tras validar la primera página: crea los campos que faltan, actualiza solo `ruta_extraccion` de los existentes —nunca `nombre_visible` ni `incluido`— y rechaza colisiones normalizadas antes de escribir; invoca las operaciones auditadas por separado: `transaccion()` usa BEGIN IMMEDIATE y no anida, así que no envolver `crear_campo`/`cambiar_ruta_extraccion` en otra transacción propia) y futuros importadores/editores de mapeos (B23); implementado por almacenamiento (`_catalogo.py`).
- PROBADO-POR: tests/integracion/test_historial_rutas.py (incluye la conformidad estructural del `Repositorio` con el protocolo); tests/integracion/test_json_api.py (el doble del conector satisface el puerto) y tests/e2e/test_ingesta_json_api.py (con el `Repositorio` real).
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
- USADO-POR: web/B23 (ejecución manual), nucleo/programador B22 (tipo `programada`); hoy, las pruebas e2e.
- PROBADO-POR: tests/e2e/test_cambio_detectado.py (P01 y conteos de P13), tests/unit/test_programador.py y tests/integracion/test_programador_persistente.py (despacho programado)
- CONTRATOS: CONTRACT-cambios-por-hash, CONTRACT-publicacion-atomica, CONTRACT-destinos-paridad
- COMPATIBILIDAD: `ResumenIngesta` es un registro congelado; se ampliará añadiendo campos, no cambiándolos.
- NO-DEBE: tocar SQL ni HTTP directo; implementar retención (delega en B21); calcular la clave con algo que no sea `Origen.clave`.
- RIESGO: alto
- VERIFICADO: 2026-09-24

### API-nucleo-disparar-avisos

- ID: API-nucleo-disparar-avisos
- RUTA: src/ingesta/nucleo/ejecutor.py:138
- ESTADO: experimental
- FIRMA: `disparar_avisos(resumen, puerto_avisos, notificador) -> None`
- PROPOSITO: la regla común de B58 — traducir a transiciones del `PuertoAvisos` de B54 (INTF-catalogo-avisos) el resultado YA fijado y persistido por `ejecutar_ingesta`: con `error` registra `fallo` o `rotura_estructural` según `categoria_de_fallo(detalle_error)`; con `ok_*` cierra una sola vez las categorías abiertas — `fallo`, `rotura_estructural` y, desde B60, `retraso` (la ejecución a tiempo ES la renovación de la cadencia que cierra el episodio); la APERTURA de `retraso` no ocurre aquí: entre ejecuciones no hay resultado que traducir, la vigila la salud (`vigilar_retrasos`, INTF-catalogo-avisos, B60). Después entrega los pendientes con `entregar_pendientes`.
- ENTRADAS / SALIDAS: el `ResumenIngesta` de una ejecución cerrada, el `PuertoAvisos` y su `Notificador` inyectados (la composición pasa `RepositorioAvisos` y el `NotificadorSilencioso` de F02); sin retorno.
- PRECONDICIONES: la ejecución del resumen ya está cerrada y persistida; se invoca DESPUÉS de `ejecutar_ingesta` y fuera del camino que decide el resultado (criterio 2 de B58). Sin puerto o sin notificador (None) es un no-op para composiciones mínimas y pruebas.
- ERRORES: NUNCA lanza: cualquier fallo del `PuertoAvisos` —SQLite bloqueada al consultar pendientes o registrar el intento incluido— queda en el log sin alterar el resultado cerrado, sin segundo cierre y sin escapar como fallo de la ingesta.
- EFECTOS: transiciones de avisos en el plano de control (por el puerto, con sus conexiones propias); ninguna escritura sobre la `Ejecucion` ni su repositorio.
- CONCURRENCIA: el hilo del `Despachador` y el executor del scheduler pueden llamarla a la vez, incluso para el mismo origen; cada llamada parte de su resumen local. Ordenar las transiciones por la última ejecución completada persistida queda en B62 (límite aceptado de F02, notas de B60): la carrera estrecha del hallazgo 3 de B58 se autocorrige en la próxima ejecución `ok`.
- USADO-POR: nucleo/despachador (disparo manual) y nucleo/programador `ejecutar_ingesta_programada` (disparo programado) — la regla no se duplica entre caminos.
- PROBADO-POR: tests/unit/test_disparo_avisos.py (regla y aislamiento por método), tests/unit/test_despachador.py (doble de `PuertoAvisos` con fallos inyectados), tests/unit/test_programador.py (`RepositorioAvisos` real con SQLite bloqueada inyectada), tests/integracion/test_composicion.py (ensamblado real)
- CONTRATOS: CONTRACT-error-estructura (vía `categoria_de_fallo`), CONTRACT-sin-texto-claro-ni-telemetria (el detalle ya saneado lo persiste B54)
- COMPATIBILIDAD: la firma crecerá añadiendo parámetros opcionales, nunca quitando los actuales.
- NO-DEBE: ABRIR `retraso` (eso lo hace la vigilancia de la salud, `vigilar_retrasos`, B60); escribir la `Ejecucion`; llamar a `entregar_pendientes` con un fallo del puerto sin registrar; correr dentro del `try` que decide `ok_*`/`error`.
- RIESGO: alto
- VERIFICADO: 2026-10-26

### API-nucleo-programador

- ID: API-nucleo-programador
- RUTA: src/ingesta/nucleo/programador.py:134
- ESTADO: experimental
- FIRMA: `Programador(*, repositorio_fabrica, factoria_fuentes, trabajos: PuertoTrabajos, clave_dependencias)` · `iniciar() -> ResumenSincronizacion`, `cerrar()` (idempotente), `sincronizar() -> ResumenSincronizacion`, `programar(origen_id, frecuencia) -> OrigenRegistro`, `pausar(origen_id)`, `reactivar(origen_id)` · tipos: `ResumenSincronizacion` (altas/reprogramadas/retiradas/descartadas), `DependenciasEjecucion` (repositorio_fabrica + factoria_fuentes) + `registrar_dependencias`/`dependencias_registradas`, `ejecutar_ingesta_programada(clave, origen_id)`, `id_trabajo(origen_id) -> "ingesta:<id>"` · `PuertoTrabajos` y `TrabajosApscheduler(scheduler, clave, *, misfire_gracia)` viven en `src/ingesta/nucleo/trabajos.py` (INTF-nucleo-trabajos; relevo de B36 para respetar el límite de tamaño)
- PROPOSITO: mantener exactamente un trabajo persistido por origen activo, con id estable `ingesta:<origen_id>`, reconciliando el job store contra el catálogo (fuente de verdad) en cada arranque; disparar la ingesta con `tipo="programada"` respetando los límites de `Configuracion`.
- ENTRADAS / SALIDAS: fábrica de conexiones al plano de control y factoría de `Fuente` por origen y conexión (los conectores concretos de B09/B13 los aporta la composición), puerto de trabajos inyectado y clave de dependencias; resúmenes de sincronización y registros de origen como salida.
- PRECONDICIONES: `frecuencia_minima`, `frecuencia_maxima` y `misfire_gracia_segundos` presentes en `Configuracion`; `iniciar()` llamado antes de `programar`/`pausar`/`reactivar` (composición real: arranque de la app y luego acciones del usuario); el job store persistente lo monta la composición (`AlmacenTrabajosSQLite` sobre la misma SQLite interna).
- ERRORES: `ErrorConfiguracion` (config) con la clave en el mensaje si un intervalo no es canónico o queda fuera de los límites — antes de escribir nada; `KeyError` si el origen no existe; si el job store falla tras el alta, se compensa restaurando el estado previo del origen y se relanza.
- EFECTOS: crea/reemplaza/repara/retira trabajos de forma idempotente; `iniciar` registra dependencias, arranca sin aceptar disparos, reconcilia y reanuda; los vencimientos invocan `ejecutar_ingesta_programada`, que abre la conexión dedicada de la ejecución, resuelve origen vigente y factoría en el proceso vivo e invoca exactamente una vez `ejecutar_ingesta(..., tipo="programada")`.
- CONCURRENCIA: monousuario; `max_instances=1` por origen y coalescencia de vencimientos acumulados; conexiones propias por operación y por ejecución (nunca compartidas entre hilos, B36).
- USADO-POR: web/B23 (programar/pausar/reactivar desde la UI); la composición del proceso monta `TrabajosApscheduler` + `AlmacenTrabajosSQLite` y registra las dependencias.
- PROBADO-POR: tests/unit/test_programador.py (scheduler y reloj falsos, sin sleep), tests/integracion/test_programador_persistente.py (job store SQLite real: abrir/cerrar/reabrir; sonda determinista de la carrera de cierre), tests/integracion/test_composicion.py (composición real bajo `TestClient` y reinicio reconciliado, B36)
- CONTRATOS: CONTRACT-programacion-persistente
- COMPATIBILIDAD: `ResumenSincronizacion` es un registro congelado (tuplas); se ampliará añadiendo campos. B36 cambió el constructor (`repositorio=` → `repositorio_fabrica=`, factoría con conexión por operación) y `DependenciasEjecucion` (repositorio_fabrica): es la adaptación de propiedad de conexiones de LIMIT-nucleo-programador-hilo-unico.
- NO-DEBE: serializar en el job store nada que no sea función importable + primitivos; fijar frecuencias ni umbrales en duro (NFR6); eliminar el trabajo de un origen por un fallo de su ingesta; cerrar el job store antes de que su scheduler haya terminado.
- RIESGO: alto
- VERIFICADO: 2026-09-28

### API-config-limites

- ID: API-config-limites
- RUTA: src/ingesta/config/limites.py:29
- ESTADO: experimental
- FIRMA: `entero_positivo(clave, valor) -> int`, `entero_no_negativo(clave, valor) -> int` (B51), `numero_positivo(clave, valor) -> float`, `frecuencia_canonica(clave, valor) -> str`, `leer_limites_frecuencia(leer_clave) -> LimitesFrecuencia`, `validar_intervalo_frecuencia(intervalo, limites)`, `leer_tamano_maximo_fuente(leer_clave) -> int`, `leer_misfire_gracia(leer_clave) -> int`, `leer_rate_limit_por_dominio(leer_clave) -> float`, `leer_reintentos_defecto(leer_clave) -> int`, `leer_reintento_base(leer_clave) -> float`, `leer_reintento_tope(leer_clave) -> float`, `leer_reintento_presupuesto(leer_clave) -> float` (B51); tipos: `ErrorConfiguracion(ValueError)`, `LimitesFrecuencia` (congelado); claves: `CLAVE_FRECUENCIA_MINIMA`, `CLAVE_FRECUENCIA_MAXIMA`, `CLAVE_TAMANO_MAXIMO_FUENTE`, `CLAVE_MISFIRE_GRACIA`, `CLAVE_RATE_LIMIT_POR_DOMINIO`, `CLAVE_REINTENTOS_DEFECTO`, `CLAVE_REINTENTO_BASE`, `CLAVE_REINTENTO_TOPE`, `CLAVE_REINTENTO_PRESUPUESTO`
- PROPOSITO: convertir los valores de la entidad `Configuracion` en tipos de dominio validados (NFR6: nada en duro), rechazando lo no válido con errores que nombran la clave.
- ENTRADAS / SALIDAS: un lector de claves inyectable (p. ej. `Repositorio.configuracion`) y valores crudos; enteros y números de dominio y errores `ErrorConfiguracion`.
- PRECONDICIONES: las claves leídas existen y están en forma canónica (entero positivo en texto decimal para segundos; entero ≥ 0 para `reintentos_default`, B51; número positivo para `rate_limit_default_por_dominio`, en peticiones/segundo, y para las duraciones del backoff de B51, en segundos; `tamano_maximo_fuente` en bytes).
- ERRORES: `ErrorConfiguracion` nombrando la clave para ausentes, booleanos, cero (salvo `reintentos_default`, donde es válido), negativos, texto no canónico, no finitos y `frecuencia_minima > frecuencia_maxima`.
- EFECTOS: ninguno (funciones puras sobre el lector inyectado).
- USADO-POR: nucleo/programador (límites de programación y gracia de vencidos); el `tamano_maximo_fuente` llega inyectado a `FuenteArchivo` (B13) compuesto desde aquí; las claves de reintentos (B51) arman la política común de `fuentes/_reintentos.py`, que la composición construye e inyecta a los cuatro conectores desde B56.
- PROBADO-POR: tests/unit/test_configuracion.py (P09: cambiar un valor cambia la aceptación y el límite inyectado sin tocar código)
- CONTRATOS: CONTRACT-programacion-persistente (extremos inclusivos)
- COMPATIBILIDAD: los nombres de clave son estables (están en la BD del usuario); añadir claves no rompe, cambiar su semántica sí exigiría migración de valores.
- NO-DEBE: tocar SQL, fijar valores por defecto ni aceptar valores fuera de forma canónica.
- RIESGO: medio
- VERIFICADO: 2026-09-24

### INTF-nucleo-fuente

- ID: INTF-nucleo-fuente
- RUTA: src/ingesta/nucleo/ejecutor.py:22
- ESTADO: produccion
- FIRMA: `Fuente` (Protocol): `leer(origen: OrigenRegistro) -> Iterable[Mapping[str, object]]`
- PROPOSITO: lo que nucleo le pide a un conector: recorrer las filas crudas de un origen, sin persistir nada.
- IMPLEMENTACIONES: `FuenteJsonApi` (B09, CONFIRMADO EN CÓDIGO, `src/ingesta/fuentes/json_api.py:37`), `FuenteArchivo` (B13, CONFIRMADO EN CÓDIGO, `src/ingesta/fuentes/archivo.py:34`), `FuenteCkan` (B10, CONFIRMADO EN CÓDIGO, `src/ingesta/fuentes/ckan.py:46`, delega en `FuenteArchivo` tras resolver el recurso en CKAN), `FuenteTablaHtml` (B12, CONFIRMADO EN CÓDIGO, `src/ingesta/fuentes/tabla_html.py:33`, consulta el robots.txt del origen y aplica la cortesía antes de pedir el HTML); desde B50 los cuatro comparten la cortesía por dominio (`CortesiaPorDominio` inyectada por la composición, `src/ingesta/fuentes/_cortesia.py`); socrata (FUTURO, NO IMPLEMENTADO); en pruebas, `FuenteFalsa` y `FuenteQueFalla`.
- COMO-EXTENDER: implementar `leer` con la firma dada; al ser un protocolo estructural, los conectores no importan nucleo para satisfacerlo.
- ENTRADAS / SALIDAS: el origen registrado; mapeos columna→valor JSON-serializables (nulos y tipos conservados por el conector).
- ERRORES: cualquier excepción de la extracción la registra `ejecutar_ingesta` cerrando la ejecución en `error`; la fila que falte un campo de `Origen.clave` o traiga valores no serializables provoca ese camino.
- CONCURRENCIA: una lectura cada vez por origen (monousuario).
- USADO-POR: API-nucleo-ejecutar-ingesta; implementado por B09, B10, B12 y B13 y las fuentes falsas de las pruebas.
- PROBADO-POR: tests/integracion/test_json_api.py, tests/e2e/test_ingesta_json_api.py (json_api); tests/integracion/test_archivo.py, tests/e2e/test_ingesta_archivo.py (archivo); tests/integracion/test_ckan.py, tests/e2e/test_ingesta_ckan.py (ckan); tests/integracion/test_tabla_html.py, tests/e2e/test_ingesta_tabla_html.py (tabla_html); tests/e2e/test_cambio_detectado.py (`FuenteFalsa`, `FuenteQueFalla`)
- CONTRATOS: CONTRACT-cambios-por-hash, CONTRACT-json-api-declarativa, CONTRACT-archivo-declarativa, CONTRACT-ckan-declarativa, CONTRACT-tabla-html-declarativa
- COMPATIBILIDAD: un solo método (`leer`); ampliarlo exigirá tocar todos los conectores.
- NO-DEBE: persistir (regla de `fuentes`) ni llamar a la red en las pruebas (fixtures).
- RIESGO: medio
- VERIFICADO: 2026-09-24

### INTF-nucleo-trabajos

- ID: INTF-nucleo-trabajos
- RUTA: src/ingesta/nucleo/trabajos.py:21
- ESTADO: experimental
- FIRMA: `PuertoTrabajos` (Protocol): `start()`, `reanudar()`, `close()` (idempotente), `añadir(id_trabajo, intervalo_segundos)`, `quitar(id_trabajo)` (idempotente), `intervalo(id_trabajo) -> int | None`, `inicio_programacion(id_trabajo) -> datetime | None` (B60), `ids() -> set[str]`
- PROPOSITO: aislar la lógica de sincronización y disparo del programador de APScheduler: `start` arranca sin aceptar disparos y `reanudar` los acepta (la reconciliación ocurre entre ambos); `añadir` crea o reemplaza el trabajo periódico del origen; `close` detiene el puerto ESPERANDO a que su bucle termine (B36) y solo después puede cerrarse el job store persistente. Desde B60 (ronda 2), `inicio_programacion` expone el inicio de la programación vigente como fecha consciente —`start_date - intervalo` del `IntervalTrigger` persistido— sin SQL nuevo ni migración: `next_run_time` avanza en cada vencimiento aunque nadie ejecute (regresión de la ronda 1), pero el trigger no, así que esta evidencia estable detecta los disparos sin ejecución completada; el reemplazo de `añadir` la renueva y el reinicio la conserva. `None` si el trabajo no existe o no tiene trigger de intervalo; la pausa del trabajo ni la inventa ni la adelanta.
- IMPLEMENTACIONES: `TrabajosApscheduler` (nucleo, sobre un scheduler APScheduler 3.x montado con `AlmacenTrabajosSQLite` por la composición; política `max_instances=1`, `coalesce=True`, `misfire_grace_time` de `Configuracion`; `close` respeta el ciclo de APScheduler 3.x y deja el job store marcado, no cerrado); en pruebas, dobles con reloj falso que disparan bajo demanda sin sleep y el `AlmacenEspiado` de test_programador_persistente.
- ENTRADAS / SALIDAS: ids `ingesta:<origen_id>` e intervalos en segundos; el trabajo siempre apunta a `ejecutar_ingesta_programada` con primitivos.
- ERRORES: `TypeError` si un trabajo del store no es de intervalo (defensiva); `quitar` tolera ids ausentes; `close` repetido es no-op.
- CONCURRENCIA: la implementación real se usa desde el hilo del proceso que la compuso; `close` puede llamarse desde el hilo del ciclo de vida ASGI (bloquea hasta que el hilo del scheduler termina).
- USADO-POR: API-nucleo-programador (único consumidor; el programador no conoce APScheduler por este puerto).
- PROBADO-POR: tests/unit/test_programador.py (doble, con el inicio del alta y su renovación), tests/integracion/test_programador_persistente.py (adaptador real sobre job store SQLite, incluida la sonda de cierre y, desde B60, `inicio_programacion` ausente/activo/pausado/sin trigger de intervalo/reinicio con la referencia de salud conservada, y el disparo real sin ejecución completada que acaba `retrasado` tras cadencia + umbral), tests/integracion/test_composicion.py (cierre completo del ciclo de vida)
- CONTRATOS: CONTRACT-programacion-persistente
- NO-DEBE: crecer hacia operaciones del catálogo (eso es del `Repositorio`) ni exponer el scheduler concreto.
- RIESGO: medio
- VERIFICADO: 2026-10-26

### INTF-catalogo-origenes

- ID: INTF-catalogo-origenes
- RUTA: src/ingesta/catalogo/origenes.py:162
- ESTADO: experimental
- FIRMA: `PuertoOrigenes` (Protocol, runtime-checkable): `listar() -> list[ResumenOrigen]`, `dar_de_alta(solicitud: SolicitudAltaOrigen) -> ResumenOrigen` y, desde B57, `salud() -> list[SaludOrigen]`; DTO congelados `SolicitudAltaOrigen`, `SolicitudDestino`, `ResumenOrigen` y, desde B53, `SaludOrigen`; `ErrorAltaOrigen(ValueError)` con `codigo` (clave estable de los catálogos es/en) y `parametros` para interpolar — sin texto visible por idioma; funciones puras `validar_configuracion_extraccion(texto) -> dict`, `calcular_estado_origen(*, programacion_activa, frecuencia, resultado_ultima_ejecucion) -> str` y, desde B53, `calcular_salud(*, origen_id, programacion_activa, frecuencia, creado_en, ahora, umbral_retraso, iniciada=None, terminada=None, resultado=None, detalle_error=None) -> SaludOrigen` (reloj y umbral inyectados; desde B60 recibe además `inicio_programacion: datetime | None = None`, fecha consciente del inicio de la programación vigente del trabajo — una ingenua se rechaza con `ValueError` —, que participa como evidencia de la base del retraso), `es_error_estructural(detalle_error) -> bool`, `cadencia_segundos(frecuencia) -> int | None` (solo la forma decimal canónica del programador, B57) y, desde B57, `detalle_error_seguro(detalle_error) -> str | None` (saneado de presentación de toda URL http(s) CON ESQUEMA incrustada: la URL abarca del esquema al siguiente blanco — Unicode: ningún carácter de la ruta o de las credenciales la corta, ronda 3 de B57 — y se quitan el userinfo hasta el último `@` de la autoridad y todo lo que siga del primer `?` o `#` — si la autoridad no se puede parsear, no se emite nunca la cruda: sobre su forma NFKC, userinfo hasta el último `@` y sin puerto (ronda 4) —, sin tocar la evidencia; fuera de alcance las URLs sin esquema o de otro esquema y un parámetro suelto fuera de URL); constantes `TIPOS_ORIGEN_DISPONIBLES`, `TIPOS_DESTINO_DISPONIBLES`, `ESTADOS_ORIGEN` y, desde B53, `ESTADOS_SALUD` (los cinco más `retrasado`) y `PREFIJO_ERROR_ESTRUCTURA`.
- PROPOSITO: permitir que `web` liste, dé de alta y mida la salud de orígenes sin conocer SQL ni los tipos de `almacenamiento` (regla de dependencias de B23: `web` solo importa `nucleo` y `catalogo`).
- IMPLEMENTACION: `RepositorioOrigenes` (almacenamiento) sobre `Repositorio`; abre una conexión nueva por llamada (`repositorio_fabrica` inyectada) para no compartir la conexión del hilo que atiende la petición ASGI. `salud() -> list[SaludOrigen]` (parte del protocolo desde B57, criterio 4): la salud de todos los orígenes derivada SOLO de evidencia persistida — `origen` (`creado_en`, `programacion_activa`, `frecuencia`), la última ejecución COMPLETADA de cada uno y `umbral_retraso_segundos` de `Configuracion` — con el reloj del `Repositorio` de la llamada (inyectable en pruebas); sin la clave, el error la nombra (NFR6). Desde B60 recibe además un callable `inicio_programacion(origen_id)` — la composición lo cablea con `PuertoTrabajos.inicio_programacion` e `id_trabajo`, sin SQL nuevo; si la consulta falla, se registra y se degrada a la base de B53 — y, cerrada ya la conexión del cálculo, dispara la vigilancia de retrasos (`vigilar_retrasos`) con el mismo `PuertoAvisos` y `Notificador` de B58: por contrato jamás lanza ni impide devolver la salud.
- ENTRADAS / SALIDAS: `SolicitudAltaOrigen` (nombre, tipo, url, configuración de extracción como texto JSON, clave, política de versiones, destino); `ResumenOrigen` (id, nombre, tipo, tipo de destino, estado y, desde B16, `carpeta_id`: la carpeta que lo organiza o `None` si está en la raíz) apto para presentación. `SaludOrigen` (B53, congelado): `origen_id`, `estado` (uno de `ESTADOS_SALUD`), `frecuencia` configurada y `cadencia_segundos` derivada, `referencia` (base del retraso: desde B60, la evidencia más reciente entre la `iniciada` de la última completada y el inicio de la programación vigente (`inicio_programacion`); solo sin ninguna de las dos, `creado_en` — así una reactivación tras pausa larga o una activación tardía no heredan una referencia anterior al intervalo vigente), `iniciada`/`terminada`/`resultado`/`detalle_error` de esa última completada, `error_estructural` (prefijo exacto del CONTRACT-error-estructura) y `retraso_segundos` (solo con programación activa y cadencia derivable; `estado == "retrasado"` cuando `retraso_segundos > cadencia + umbral_retraso_segundos`, precediendo a `pausado` el estado de pausa y quedando el último resultado íntegro en el DTO).
- ERRORES: `ErrorAltaOrigen` (subclase de `ValueError`) con código estructurado antes de escribir nada: campos obligatorios, tipo de conector desconocido, JSON de configuración inválido o no-objeto, destino no soportado, csv sin carpeta, nombre que no deriva identificador y nombre en colisión (`ErrorNombreColisiona` de `almacenamiento.modelos`, reconvertida por `RepositorioOrigenes`); la plantilla del texto vive en `config.i18n` (códigos `alta_error_*`), no en este módulo.
- EFECTOS: el alta válida registra el origen (y, si hace falta, un destino csv nuevo o reutilizado) en una operación del catálogo; `listar` siempre relee el catálogo persistido, nunca un estado en memoria.
- USADO-POR: web (B23, único consumidor del protocolo; desde B57 también consume `salud()` en la vista de orígenes y sanea con `detalle_error_seguro` — el listado y, desde su ronda 2, el detalle de ejecuciones de B24); implementado por almacenamiento (`puerto_origenes.py`).
- PROBADO-POR: tests/unit/test_catalogo_origenes.py (reglas puras, incluida la salud de B53, la base temporal de B60 y el saneado de B57), tests/unit/test_fachada_repositorio.py (conformidad estructural protocolo ↔ implementación, B57), tests/integracion/test_web.py (con `RepositorioOrigenes` real y SQLite: alta, listado, salud de B53 y su presentación saneada de B57), tests/integracion/test_puerto_avisos.py (vigilancia de retrasos de B60 con SQLite real), tests/e2e/test_web_origenes.py, tests/e2e/test_historial.py (P17).
- CONTRATOS: FLOW-web-alta-origen, CONTRACT-error-estructura (B53)
- COMPATIBILIDAD: los DTO son nuevos en B23; añadir campos opcionales no rompe, quitar uno sí. `SaludOrigen` es nuevo en B53; `calcular_estado_origen` conserva su firma y sus cinco estados para quien quiera el estado sin retraso. Añadir `salud()` al protocolo (B57) es un cambio de la misma rama que actualizó a su única implementación y a todos los llamadores. `inicio_programacion` en `calcular_salud` (B60) es opcional: sin ella la base es la de B53.
- NO-DEBE: aceptar ni devolver tipos de `almacenamiento` (`OrigenRegistro`, `DestinoRegistro`); exponer `bd_externa`; dejar un registro parcial de origen ante un fallo de validación; en la salud, inventar evidencia que no esté persistida ni modificar el `detalle_error` guardado — el saneado es solo de presentación (`detalle_error_seguro`) y quien presenta es `web` —; admitir un `inicio_programacion` ingenuo (debe salir del trabajo, consciente).
- RIESGO: medio
- VERIFICADO: 2026-10-26

### INTF-nucleo-despacho

- ID: INTF-nucleo-despacho
- RUTA: src/ingesta/nucleo/despachador.py:21
- ESTADO: experimental
- FIRMA: `PuertoDespacho` (Protocol): `despachar(origen_id: str, *, tipo: str = "manual") -> bool`, `cerrar() -> None`
- PROPOSITO: lanzar la primera ingesta de un alta manual en segundo plano, sin que la respuesta HTTP espere a que termine (criterio 5 de B23).
- IMPLEMENTACION: `Despachador` (nucleo): `ThreadPoolExecutor` local (nunca una cola distribuida); cada tarea abre su propia conexión (`repositorio_fabrica()`) y su propia `Fuente` (`factoria_fuentes(origen, repositorio)` recibe esa misma conexión, para que un conector que hable con `catalogo` no cruce de hilo).
- ENTRADAS / SALIDAS: el id del origen (nunca un `OrigenRegistro`: así ninguna capa por encima de `nucleo` necesita ese tipo de `almacenamiento`); `despachar` devuelve `True` si aceptó la tarea y `False` si el origen ya tenía una ejecución en curso (no se encola una segunda).
- ERRORES: un fallo al abrir el repositorio o al construir la fuente se registra por logging y libera el origen; un fallo de la extracción lo captura y audita `ejecutar_ingesta` (cierra la `Ejecucion` en `error`).
- CONCURRENCIA: como máximo una ejecución en curso por origen; distintos orígenes pueden ejecutarse a la vez (hasta `max_trabajadores`, por defecto 4).
- USADO-POR: web (B23, a través de la composición, que inyecta un `Despachador` real o un doble en pruebas).
- PROBADO-POR: tests/unit/test_despachador.py, tests/e2e/test_web_origenes.py (con `Despachador` real y una `Fuente` que bloquea hasta que la prueba la libera).
- CONTRATOS: FLOW-web-alta-origen
- NO-DEBE: bloquear a quien llama a `despachar`; compartir una conexión SQLite entre hilos; crear más de una ejecución simultánea del mismo origen.
- RIESGO: medio
- VERIFICADO: 2026-09-27

### API-config-i18n

- ID: API-config-i18n
- RUTA: src/ingesta/config/i18n/__init__.py:1
- ESTADO: experimental
- FIRMA: `texto(idioma, clave) -> str`, `catalogo(idioma) -> Mapping[str, str]`, `resolver_idioma(solicitado: str | None) -> str`; `ErrorTextoNoTraducido(KeyError)`; `IDIOMA_POR_DEFECTO = "es"`, `IDIOMAS_DISPONIBLES = ("es", "en")`; catálogos `i18n.es.TEXTOS`, `i18n.en.TEXTOS`.
- PROPOSITO: única fuente de textos visibles de la UI (NFR2): ninguna plantilla de `web` escribe un texto en duro.
- ENTRADAS / SALIDAS: un idioma y una clave; el texto correspondiente o `ErrorTextoNoTraducido` si el idioma o la clave no existen.
- PRECONDICIONES: `es.TEXTOS` y `en.TEXTOS` tienen exactamente las mismas claves (lo vigila test_i18n.py, no el código en tiempo de ejecución).
- ERRORES: `ErrorTextoNoTraducido` (nunca silenciosamente vacío) para idioma o clave desconocidos; `resolver_idioma` en cambio nunca lanza (cae al por defecto).
- EFECTOS: ninguno (funciones puras sobre diccionarios en memoria).
- USADO-POR: web (`crear_app` resuelve el idioma por petición y expone `t(clave)` a las plantillas).
- PROBADO-POR: tests/unit/test_i18n.py (P05: igualdad de claves, resolución determinista, ausencia de texto en duro en las plantillas).
- CONTRATOS: P05 (plan-pruebas.md)
- COMPATIBILIDAD: añadir una clave nueva exige tocar los dos catálogos a la vez (si no, test_i18n.py falla).
- NO-DEBE: negociar por cabecera HTTP; tocar SQL; dejar una clave sin traducir en algún idioma.
- RIESGO: bajo
- VERIFICADO: 2026-09-27

### API-web-crear-app

- ID: API-web-crear-app
- RUTA: src/ingesta/web/app.py:59
- ESTADO: experimental
- FIRMA: `crear_app(*, origenes: PuertoOrigenes, ejecuciones: PuertoEjecuciones, carpetas: PuertoCarpetas, despachador: PuertoDespacho, avisos: PuertoAvisos, al_iniciar: Callable[[], None] | None = None, al_apagar: Callable[[], None] | None = None) -> FastAPI` (B24 añadió `ejecuciones`, B16 `carpetas` y B61 `avisos`, todos requeridos)
- PROPOSITO: montar la aplicación FastAPI de B23/B24/B16 con inyección de dependencias total: ni la factoría ni importar el módulo abren la base, arrancan hilos o hacen HTTP (criterio 9 de B23).
- ENTRADAS / SALIDAS: los puertos ya construidos y, opcionalmente, ganchos de ciclo de vida ASGI; devuelve la `FastAPI` lista para montar con uvicorn o `TestClient`.
- ERRORES: ninguno propio; los de las rutas se documentan en API-web-rutas-origenes, API-web-rutas-ejecuciones y API-web-rutas-carpetas.
- EFECTOS: ninguno al llamarla (solo registra rutas y plantillas); los ganchos `al_iniciar`/`al_apagar` se ejecutan cuando el ASGI arranca/para (lifespan), nunca al construir la app.
- USADO-POR: `ingesta.composicion` (real: inyecta `RepositorioOrigenes`, `RepositorioEjecuciones`, `RepositorioCarpetas`, `Despachador` y los ganchos de `Programador`/cierre); tests (dobles de los puertos).
- PROBADO-POR: tests/integracion/test_web.py, tests/integracion/test_web_carpetas.py, tests/integracion/test_puerto_ejecuciones.py, tests/e2e/test_web_origenes.py, tests/e2e/test_historial.py, tests/e2e/test_carpetas.py, tests/unit/test_importacion_web.py (sonda de importación).
- CONTRATOS: FLOW-web-alta-origen
- COMPATIBILIDAD: parámetros con nombre y valor por defecto; añadir uno nuevo opcional no rompe a quien ya la llama. B24 añadió `ejecuciones`, B16 `carpetas` y B61 `avisos` requeridos: cambios de firma deliberados de la misma rama que actualizó a todos los llamadores (estabilidad experimental). La composición inyecta por `avisos` el MISMO `RepositorioAvisos` que ya comparten el disparo manual, el programado y la vigilancia de `salud()` (B58/B60).
- NO-DEBE: construir sus propias dependencias reales; importar `almacenamiento`, `fuentes`, `sqlite3` ni `httpx`.
- RIESGO: medio
- VERIFICADO: 2026-09-28

### API-web-rutas-origenes

- ID: API-web-rutas-origenes
- RUTA: src/ingesta/web/app.py:153
- ESTADO: experimental
- FIRMA: `GET /origenes?idioma=` → HTML (listado con la salud de cada origen); `GET /origenes/nuevo?idioma=` → HTML (formulario vacío); `POST /origenes` (form: `nombre`, `descripcion`, `tipo`, `url`, `configuracion_extraccion`, `clave`, `politica_versiones`, `destino_tipo`, `destino_carpeta`, `idioma`) → `303 See Other` a `/origenes` en alta válida, `400` con el formulario repoblado en alta inválida.
- PROPOSITO: las tres rutas de B23 (criterios 1 y 2): listar, mostrar el formulario y procesar el alta. Desde B57 el listado presenta además la salud de B53: estado (los seis de `ESTADOS_SALUD`), inicio y resultado de la última ejecución completada, último error saneado, frecuencia y cadencia esperada.
- ENTRADAS / SALIDAS: ver FIRMA; el listado usa `PuertoOrigenes.listar()` y, desde B57, `PuertoOrigenes.salud()` — el `detalle_error` se pasa por `catalogo.detalle_error_seguro` antes de renderizar —, el alta `PuertoOrigenes.dar_de_alta()` + `PuertoDespacho.despachar()`.
- ERRORES: cualquier `ValueError` de `dar_de_alta` (incluido `ErrorAltaOrigen`) vuelve a renderizar el formulario con los valores tecleados, el idioma elegido y `400`; el texto del alert se resuelve aquí con `t()` a partir del código y los parámetros del error (criterio 8), y un `ValueError` no previsto sale como mensaje genérico traducido (`alta_error_interno`); nunca deja un origen a medias.
- EFECTOS: una alta válida crea el origen (y, si hace falta, un destino csv) y despacha su primera ingesta antes de redirigir. Desde B24, cada fila del listado enlaza a su historial (`GET /origenes/{id}/ejecuciones`, API-web-rutas-ejecuciones). Desde B57, cada `GET /origenes` vuelve a derivar la salud desde el catálogo persistido: una ejecución abierta no sustituye la última evidencia y la ausencia de ejecuciones nunca se muestra como éxito.
- USADO-POR: navegador o cualquier cliente HTTP local (uso previsto: uso personal, sin autenticación — F01 no la exige).
- PROBADO-POR: tests/integracion/test_web.py (presentación de la salud y saneado con token, B57), tests/e2e/test_web_origenes.py, tests/e2e/test_historial.py (P17).
- CONTRATOS: FLOW-web-alta-origen
- COMPATIBILIDAD: es la primera versión; cambiar los nombres de campo del formulario rompe a cualquier cliente ya integrado. La vista de orígenes gana columnas (B57) sin cambiar rutas ni campos.
- NO-DEBE: bloquear la respuesta esperando la extracción; mostrar `bd_externa` como destino; dejar texto en duro (usa `config.i18n`); renderizar un `detalle_error` que no haya pasado por `detalle_error_seguro` (criterio 1 de B57).
- RIESGO: medio
- VERIFICADO: 2026-10-13

### INTF-catalogo-ejecuciones

- ID: INTF-catalogo-ejecuciones
- RUTA: src/ingesta/catalogo/ejecuciones.py:59
- ESTADO: experimental
- FIRMA: `PuertoEjecuciones` (Protocol, runtime-checkable): `listar(origen_id, filtro=None) -> list[EjecucionConsulta]`, `detalle(origen_id, ejecucion_id) -> EjecucionConsulta`; DTO congelado `EjecucionConsulta` (id, tipo, iniciada, terminada, duracion_ms, resultado, detalle_error, filas_nuevas/cambiadas/eliminadas); `ErrorFiltroEjecucion(ValueError)` con `codigo` (clave estable i18n) y `parametros`; función pura `validar_filtro_ejecucion(filtro) -> str | None`; constantes `FILTROS_EJECUCION = ("ok","ok_sin_cambios","ok_con_cambios","error","en_curso")`, `FILTRO_EN_CURSO`, `RESULTADOS_FILTRO`
- PROPOSITO: permitir que `web` consulte el historial de ejecuciones de un origen (B24) sin conocer SQL ni los tipos de `almacenamiento` (misma regla de dependencias que INTF-catalogo-origenes).
- IMPLEMENTACION: `RepositorioEjecuciones` (almacenamiento, `puerto_ejecuciones.py`) sobre `Repositorio.ejecuciones_de`; conexión nueva por llamada (`repositorio_fabrica` inyectada), igual que `RepositorioOrigenes`.
- ENTRADAS / SALIDAS: el id del origen (y el de la ejecución en el detalle) y un filtro opcional; salen DTO congelados con exactamente lo que el ejecutor (B20) escribió en `Ejecucion` — sin recalcular conteos ni resultados, y sin inventar fin, duración ni conteos para una ejecución abierta (`resultado` nulo).
- ERRORES: `ErrorFiltroEjecucion` para un filtro fuera del conjunto cerrado (la web responde 400); `KeyError` uniforme para origen inexistente, ejecución inexistente o ejecución de otro origen (la web responde 404 y no puede distinguir los tres casos: la consulta no revela ejecuciones ajenas).
- EFECTOS: ninguno: el puerto es de solo lectura y el historial no se puede modificar a través de él.
- USADO-POR: web (B24, único consumidor); implementado por almacenamiento (`puerto_ejecuciones.py`).
- PROBADO-POR: tests/integracion/test_puerto_ejecuciones.py (conservación exacta, orden y desempate, filtros cerrados, filtro hostil sin llegar a SQL, aislamiento con KeyError uniforme, inmutabilidad), tests/integracion/test_web.py, tests/e2e/test_historial.py (P10).
- CONTRATOS: CONTRACT-cambios-por-hash (consume sus estados finales exactos)
- COMPATIBILIDAD: DTO nuevos en B24; añadir campos opcionales no rompe, quitar uno sí.
- NO-DEBE: aceptar ni devolver tipos de `almacenamiento` (`EjecucionRegistro`); convertir el filtro en SQL libre; recalcular o maquillar resultados y conteos; permitir distinguir (o ver) ejecuciones de otro origen.
- RIESGO: medio
- VERIFICADO: 2026-09-28

### API-web-rutas-ejecuciones

- ID: API-web-rutas-ejecuciones
- RUTA: src/ingesta/web/app.py:238
- ESTADO: experimental
- FIRMA: `GET /origenes/{origen_id}/ejecuciones?filtro=&idioma=` → HTML (historial); `GET /origenes/{origen_id}/ejecuciones/{ejecucion_id}?idioma=` → HTML (detalle)
- PROPOSITO: las dos rutas de B24 (criterios 1-3): el listado completo del origen —en curso incluido, de más reciente a más antigua, con tipo, inicio, fin o «en curso», duración y resultado— y el detalle con inicio, fin, duración, tipo, resultado, conteos y `detalle_error`, saneado al presentar con `catalogo.detalle_error_seguro` (B57 ronda 2, decisión del PO: el mismo saneador que el listado; la evidencia persistida queda intacta).
- ENTRADAS / SALIDAS: ver FIRMA; el historial consume `PuertoEjecuciones.listar()` y el detalle `PuertoEjecuciones.detalle()` (su `detalle_error` se pasa por `detalle_error_seguro` antes de renderizar); el nombre visible del origen sale de `PuertoOrigenes.listar()`.
- ERRORES: filtro fuera del conjunto cerrado → `400` legible (`ejecuciones_error_filtro` interpolado en el idioma de la sesión); origen inexistente, ejecución inexistente o de otro origen → el mismo `404` legible (`error_no_encontrado`), sin revelar datos de ningún otro origen.
- EFECTOS: ninguno: solo lectura, sin estado en memoria entre peticiones.
- USADO-POR: navegador o cualquier cliente HTTP local (uso personal, sin autenticación — F01 no la exige).
- PROBADO-POR: tests/integracion/test_web.py (vacío, en curso, orden, filtro, 400/404, detalle con conteos, detalle con el error saneado de B57), tests/e2e/test_historial.py (P10 completo, es/en).
- CONTRATOS: FLOW-web-alta-origen (navegación desde su listado)
- COMPATIBILIDAD: primera versión (B24); los valores del filtro son los literales de `resultado` de la tabla `ejecucion` más `en_curso`.
- NO-DEBE: importar `almacenamiento`, `sqlite3` ni `httpx`; paginar, buscar, exportar o borrar; mostrar textos en duro (usa `config.i18n`); maquillar lo que B20 persistió (una abierta no tiene fin ni conteos; la única excepción es presentar el `detalle_error` por `detalle_error_seguro`, que no altera lo guardado).
- RIESGO: medio
- VERIFICADO: 2026-09-28

### API-web-rutas-avisos

- ID: API-web-rutas-avisos
- RUTA: src/ingesta/web/app.py:344
- ESTADO: experimental
- FIRMA: `GET /avisos?idioma=` → HTML (avisos abiertos e historial por separado, con sus estados vacíos)
- PROPOSITO: la sección de avisos de B61 (criterios 1-2): presentar los avisos persistidos por el `PuertoAvisos` de B54 —abiertos (episodio en curso) e historial (cerrados, con su cierre registrado)— enlazada desde la navegación de `layout.html`. Cada aviso identifica su origen por nombre y SOLO enlaza al detalle existente `GET /origenes/{origen_id}/ejecuciones/{ejecucion_id}` cuando tiene `ejecucion_id`: el retraso, sin ejecución, no inventa enlace (la columna de evidencia muestra «—»). El aviso de `retraso` se abre al MIRAR el panel (`GET /origenes` mide la salud y vigila la cadencia), no exactamente al cruzar el umbral.
- ENTRADAS / SALIDAS: ver FIRMA; consume `PuertoAvisos.avisos()` (inyectado en `crear_app`: el mismo `RepositorioAvisos` del disparo y la vigilancia) y `PuertoOrigenes.listar()` para los nombres; el `detalle` de cada aviso vuelve a pasar por `catalogo.detalle_error_seguro` AL CONSTRUIR LA VISTA, aunque el puerto ya lo entregue saneado (criterio 3 de B61).
- ERRORES: ninguno propio; el enlace del aviso lleva al detalle de ejecución existente, que mantiene su 404 uniforme para evidencia inexistente o de otro origen (API-web-rutas-ejecuciones), sin revelar la pertenencia.
- EFECTOS: ninguno: solo lectura; la ruta NO llama a `salud()`, así que no dispara la vigilancia (eso lo hace `GET /origenes`).
- USADO-POR: navegador o cualquier cliente HTTP local (uso personal, sin autenticación — F01 no la exige); es el canal de F02 decidido en B58: consultar la entidad persistida en la web local.
- PROBADO-POR: tests/integracion/test_web.py (vacío es/en, separación abiertos/historial, navegación, enlace válido y 404 cruzado, retraso sin enlace, persistencia tras reabrir y re-saneado del detalle), tests/e2e/test_avisos.py (P18 completo: fallo, rotura estructural y retraso con la fixture HTML alterada).
- CONTRATOS: CONTRACT-error-estructura (la categoría `rotura_estructural` solo por el prefijo exacto, ya persistido por B54), CONTRACT-sin-texto-claro-ni-telemetria
- COMPATIBILIDAD: primera versión (B61); las categorías presentadas son las cerradas de `CATEGORIAS_AVISO` con claves i18n `categoria_*`.
- NO-DEBE: presentar `estado_entrega` ni nada como «visto por el usuario» (`NotificadorSilencioso` deja `entregado` sin salida visible: no es señal de lectura); enlazar evidencia inexistente; purgar, silenciar, reavisar o cerrar avisos desde la web; añadir red, canales o dependencias; mostrar textos en duro (usa `config.i18n`).
- RIESGO: medio
- VERIFICADO: 2026-11-08

### INTF-catalogo-carpetas

- ID: INTF-catalogo-carpetas
- RUTA: src/ingesta/catalogo/carpetas.py:70
- ESTADO: experimental
- FIRMA: `PuertoCarpetas` (Protocol, runtime-checkable): `arbol() -> tuple[NodoCarpeta, ...]`, `carpeta(id) -> CarpetaConsulta`, `contenido(id) -> ContenidoCarpeta`, `crear(nombre, carpeta_padre_id=None)`, `renombrar(id, nombre_nuevo)`, `mover(id, nuevo_padre_id)`, `eliminar(id) -> ResumenEliminacion`, `mover_origen(origen_id, carpeta_id)`; DTO congelados `CarpetaConsulta`, `NodoCarpeta` (subárbol anidado), `ContenidoCarpeta`, `ResumenEliminacion`; `ErrorCarpeta(ValueError)` con `codigo` i18n estable y `parametros`; funciones puras `forma_canonica_carpeta`, `validar_nombre_carpeta`, `forma_ciclo`, `construir_arbol`, `buscar_nodo`, `camino_hasta`.
- PROPOSITO: que `web` organice orígenes en carpetas y subcarpetas (B16) sin conocer SQL ni tipos de `almacenamiento`, y que B15 serialice después esta jerarquía en el bundle con un contrato estable (B16 NO implementa exportación/importación).
- IMPLEMENTACION: `RepositorioCarpetas` (almacenamiento, `puerto_carpetas.py`) sobre `Repositorio`; conexión nueva por llamada (`repositorio_fabrica`), igual que los puertos de B23/B24.
- ENTRADAS / SALIDAS: ids de carpeta/origen y nombres de texto libre; salen DTO congelados. El árbol es completo y determinista: hermanas ordenadas sin diacríticos + casefold + nombre exacto de desempate, profundidad ilimitada (construcción iterativa, sin recursión).
- ERRORES: `KeyError` uniforme para carpeta, origen o padre inexistente (la web responde 404); `ErrorCarpeta` para nombre vacío, colisión normalizada entre hermanas (espacios colapsados + casefold, excluyéndose a sí misma) y ciclos al mover (a sí misma o a un descendiente) — siempre antes de escribir nada.
- EFECTOS: cada operación válida se confirma completa en una transacción; `eliminar` reubica los orígenes directos y las subcarpetas hijas en el padre (o la raíz) conservando identificadores y subárbol, y NUNCA borra orígenes (CONTRACT-carpetas-eliminacion-conserva).
- USADO-POR: web (B16, único consumidor hoy); B15 lo serializará; implementado por almacenamiento.
- PROBADO-POR: tests/unit/test_catalogo_carpetas.py (reglas puras), tests/integracion/test_puerto_carpetas.py (SQLite real), tests/integracion/test_web_carpetas.py, tests/e2e/test_carpetas.py.
- CONTRATOS: CONTRACT-carpetas-eliminacion-conserva
- COMPATIBILIDAD: DTO nuevos en B16; añadir campos opcionales no rompe, quitar uno sí. El orden del árbol es parte del contrato.
- NO-DEBE: aceptar ni devolver tipos de `almacenamiento` (`CarpetaRegistro`); dejar mutaciones parciales; borrar orígenes al eliminar carpetas; serializar el bundle (B15).
- RIESGO: medio
- VERIFICADO: 2026-09-28

### API-web-rutas-carpetas

- ID: API-web-rutas-carpetas
- RUTA: src/ingesta/web/rutas_carpetas.py:19
- ESTADO: experimental
- FIRMA: `GET /origenes?idioma=&carpeta=` → HTML con árbol navegable, camino de navegación, subcarpetas y orígenes directos de la carpeta pedida (raíz por defecto); `POST /carpetas` (form: `nombre`, `carpeta_padre_id`, `idioma`) crea; `POST /carpetas/{id}/renombrar` (`nombre`); `POST /carpetas/{id}/mover` (`nuevo_padre_id` vacío = raíz); `GET /carpetas/{id}/eliminar` → página de confirmación con afectados directos; `POST /carpetas/{id}/eliminar` (`confirmar=si` obligatorio); `POST /origenes/{origen_id}/mover` (`carpeta_id` vacío = raíz). Toda operación válida responde `303` y el estado persistido se ve al recargar.
- PROPOSITO: las rutas de B16 (criterios 3-5): organizar y reorganizar la jerarquía desde la web, con eliminación confirmada que nunca pierde orígenes.
- ENTRADAS / SALIDAS: ver FIRMA; todo por `PuertoCarpetas` (INYECTADO en `crear_app`), nunca SQL ni `almacenamiento`.
- ERRORES: recurso ausente (carpeta, origen o padre) → `404` legible (`error_no_encontrado`); operación inválida (nombre vacío, colisión normalizada, ciclo) → `400` con el texto del código i18n en el idioma de la sesión; eliminar sin `confirmar=si` → `400` (`carpetas_error_confirmacion`); un `ValueError` no previsto → mensaje genérico traducido (`carpetas_error_interno`), sin filtrar detalles técnicos.
- EFECTOS: solo las operaciones nombradas; ninguna mutación parcial (el puerto es transaccional).
- USADO-POR: navegador local (uso personal, sin autenticación — F01 no la exige).
- PROBADO-POR: tests/integracion/test_web_carpetas.py, tests/e2e/test_carpetas.py.
- CONTRATOS: CONTRACT-carpetas-eliminacion-conserva
- COMPATIBILIDAD: primera versión (B16); `GET /origenes` cambia de listar todos a listar los de la carpeta pedida (raíz por defecto).
- NO-DEBE: importar `almacenamiento`, `sqlite3` ni `httpx`; eliminar orígenes; borrar carpetas sin confirmación; texto en duro (usa `config.i18n`).
- RIESGO: medio
- VERIFICADO: 2026-09-28

### INTF-catalogo-bundle

- ID: INTF-catalogo-bundle
- RUTA: src/ingesta/catalogo/bundle.py:106
- ESTADO: experimental
- FIRMA: `PuertoBundle` (Protocol, runtime-checkable): `exportar(ids_origenes) -> bytes` (JSON UTF-8 determinista, `schema_version` 1), `vista_previa(contenido) -> VistaPreviaBundle` (solo lectura: `altas`, `reutilizaciones`, `conflictos` con `sin_conflictos`), `importar(contenido, *, actor, motivacion, decision) -> ResumenImportacion` (única decisión aceptada: `DECISION_SIN_CONFLICTOS`); tipos en `ingesta.catalogo` (`BundleDatos`/`BundleDestino`/`BundleCarpeta`/`BundleOrigen`/`BundleCampo` congelados, `ErrorBundle(ValueError)` con `codigo` estable `bundle_error_*`, `bundle_de_texto`/`bundle_de_dict`/`serializar_bundle`)
- PROPOSITO: trasladar la CONFIGURACIÓN de orígenes elegidos entre instalaciones sin credenciales ni datos ingeridos (B15, O2), con vista previa de solo lectura e importación atómica; sin interfaz web/CLI en esta tarjeta.
- IMPLEMENTACION: `RepositorioBundle` (almacenamiento, `puerto_bundle.py`) sobre `Repositorio` con conexión nueva por llamada; el plan compartido por vista previa e importación vive en `_bundle_plan.py`.
- ERRORES: `ErrorBundle` con códigos estables para JSON malformado, versión ausente/no entera (`bundle_error_version`) o futura (`bundle_error_version_no_soportada`), estructura/tipos, valores cerrados, ids duplicados, referencias colgantes, ciclos y hermanas ambiguas de carpetas, URL con credenciales, decisión incorrecta y conflictos; la exportación de un origen desconocido sale como `KeyError`.
- EFECTOS: `exportar` y `vista_previa` no escriben; `importar` confirma el lote completo (carpetas, destinos, orígenes, campos y eventos iniciales `origen_cambio="importacion"`) en UNA transacción y remapea todos los ids del bundle a locales, reutilizando el destino SQLite interno y los csv idénticos. Ninguna operación toca la red ni programa trabajos.
- USADO-POR: consumidor previsto: futura interfaz de traslado (no-web en F01); implementado por almacenamiento.
- PROBADO-POR: tests/unit/test_catalogo_bundle.py (reglas puras), tests/integracion/test_bundle.py (SQLite real), tests/unit/test_fachada_repositorio.py (superficie).
- CONTRATOS: CONTRACT-bundle-traslado-configuracion
- COMPATIBILIDAD: primera versión (esquema 1); añadir campos exige nueva `schema_version`.
- NO-DEBE: incluir `credenciales_ref`, secretos, cadenas de conexión, `bd_externa`, ejecuciones, versiones, salud ni fechas operativas; hacer HTTP; programar trabajos; fusionar o sobrescribir conflictos; reescribir el historial de la instalación origen.
- RIESGO: medio
- VERIFICADO: 2026-09-28

### API-config-secretos

- ID: API-config-secretos
- RUTA: src/ingesta/config/secretos.py:62
- ESTADO: experimental
- FIRMA: `generar_clave() -> str` (64 caracteres hexadecimales, aleatoriedad del sistema), `leer_clave_cifrados(entorno: Mapping[str,str] | None = None) -> bytes`, `validar_clave(clave: bytes) -> None` (la misma validación cerrada, para operaciones sin sobre entre manos), `cifrar_credenciales(credenciales: Mapping[str, Any], clave: bytes) -> str` (valor opaco `credencial.v1:<base64url>` en su forma canónica exacta), `descifrar_credenciales(valor_opaco: str, clave: bytes) -> dict` · errores `ErrorSecretos(ValueError)` con `codigo` estable, `ErrorClaveCifrados` (`clave_ausente`, `clave_mal_formada`) y `ErrorCredencial` (`credencial_formato`, `credencial_version`, `credencial_autenticacion`) · constantes `VARIABLE_CLAVE_CIFRADO = "INGESTA_CLAVE_CIFRADO"`, `VERSION_FORMATO = 1`
- PROPOSITO: credenciales locales cifradas en reposo (NFR5, B25): serialización canónica (JSON compacto con claves ordenadas), cifrado autenticado AES-256-GCM con sobre versionado y nonce aleatorio, y descifrado que falla cerrado ante cualquier anomalía. Sin criptografía propia: la aporta DEP-cryptography (PyCA).
- ENTRADAS / SALIDAS: credenciales como mapeo clave-valor JSON-serializable y la clave SIEMPRE explícita (bytes de 32); sale el valor opaco para `origen.credenciales_ref` o el mapeo descifrado. `leer_clave_cifrados` acepta el entorno a consultar (por defecto `os.environ`); `ingesta.composicion.clave_cifrados` es su punto de uso en la app.
- PRECONDICIONES: la clave es AES-256 (32 bytes; desde el entorno, 64 caracteres hexadecimales exactos). No hay valor por defecto ni derivación desde contraseñas; la variable SOLO se exige al guardar o leer credenciales — la aplicación arranca sin ella (comprobado en P08).
- ERRORES: `ErrorClaveCifrados` para clave ausente, no hexadecimal o de longitud equivocada; `ErrorCredencial` para mapeo no-JSON, claves no-texto (a cualquier profundidad), estructuras circulares o demasiado profundas, NaN/Infinity, base64url no canónico —caracteres ajenos al alfabeto, alias con «+»/«/» del alfabeto estándar o relleno alterado: descifrar recodifica el cuerpo y solo acepta la forma exacta que produce `cifrar_credenciales`—, versión de formato desconocida, contenido autenticado que no es un objeto JSON canónico (tampoco NaN/Infinity, claves repetidas o JSON demasiado profundo: el descifrado es simétrico con el cifrado) y autenticación fallida (clave distinta o valor alterado: indistinguibles por diseño). Los mensajes son constantes: nunca incluyen clave, credencial, token ni el cifrado completo.
- EFECTOS: ninguno (funciones puras; el nonce aleatorio de cada cifrado garantiza que dos cifrados del mismo valor difieran).
- USADO-POR: almacenamiento (`Repositorio.guardar_credenciales`/`leer_credenciales`, CONTRACT-credenciales-locales); composición (`clave_cifrados` lee `INGESTA_CLAVE_CIFRADO` perezosamente).
- PROBADO-POR: tests/integracion/test_seguridad.py (P08: redondeo, cifrados distintos del mismo valor, clave ausente/mal formada/equivocada, valor alterado, formato y versión desconocidos, base64 con caracteres inválidos y forma canónica —alias «+»/«/», relleno alterado, el canónico sigue descifrando—, JSON autenticado que no es objeto, con NaN/Infinity, claves repetidas o demasiado profundo, estructuras circulares/profundas al cifrar, errores sin material secreto).
- CONTRATOS: CONTRACT-credenciales-locales, CONTRACT-sin-texto-claro-ni-telemetria
- COMPATIBILIDAD: el prefijo `credencial.v1:` y el byte de versión permiten añadir formatos futuros; subir `VERSION_FORMATO` exige seguir descifrando la v1 o migrar los datos (CONTRACT-credenciales-locales).
- NO-DEBE: conocer SQL ni hacer HTTP; leer el entorno por su cuenta (quien la usa aporta `os.environ` u otro mapeo); derivar claves de contraseñas; implementar primitivas criptográficas propias; incluir material secreto en un mensaje de error.
- RIESGO: alto
- VERIFICADO: 2026-09-29

### INTF-catalogo-avisos

- ID: INTF-catalogo-avisos
- RUTA: src/ingesta/catalogo/avisos.py:67
- ESTADO: experimental
- FIRMA: `PuertoAvisos` (Protocol, runtime-checkable): `registrar_fallo(origen_id, categoria, *, detalle=None, ejecucion_id=None) -> AvisoConsulta`, `registrar_recuperacion(origen_id, categoria) -> AvisoConsulta | None`, `avisos(origen_id=None) -> list[AvisoConsulta]`, `pendientes_de_entrega() -> list[AvisoConsulta]`, `registrar_intento_entrega(aviso_id, *, entregado) -> AvisoConsulta`; DTO congelado `AvisoConsulta` (id, origen_id, categoria, detalle, ejecucion_id, primera/ultima_ocurrencia, ocurrencias, cerrado_en, estado_entrega, intentos_entrega, ultimo_intento_entrega); protocolo `Notificador.entregar(aviso)`; funciones puras `validar_categoria`, `categoria_de_fallo(detalle_error)`, `entregar_pendientes(puerto, notificador)` y, desde B60, `vigilar_retrasos(saludes, puerto_avisos, notificador)`; `ErrorAviso(ValueError)` con `codigo` i18n; constantes `CATEGORIAS_AVISO = ("fallo","rotura_estructural","retraso")`, `ESTADOS_ENTREGA = ("pendiente","entregado","fallida")`
- PROPOSITO: el núcleo persistente de avisos de fallo y recuperación (B54, criterios 1-3): registrar y deduplicar por transición, cerrar una sola vez la recuperación y modelar una entrega reintentable, sin disparos (B58) ni presentación web (B61, `GET /avisos`). Cumple CE2/NFR7 consultando el aviso sin logs y NFR5 sin red nueva. Desde B60 posee también la regla de vigilancia de cadencia: `vigilar_retrasos` traduce la salud YA calculada a transiciones de `retraso` con el mismo aislamiento que el disparo de B58 (jamás lanza ni altera la salud que el llamador devuelve).
- IMPLEMENTACION: `RepositorioAvisos` (almacenamiento, `puerto_avisos.py`) sobre la migración 4 (tabla `aviso` con índice único parcial `(origen_id, categoria) WHERE cerrado_en IS NULL`); conexión nueva por llamada (`repositorio_fabrica`), igual que los puertos de B23/B24/B16.
- ENTRADAS / SALIDAS: ids de origen/aviso, categoría cerrada y el detalle del fallo (se sanea con `detalle_error_seguro` ANTES de persistir: sin credenciales, URLs con secretos ni filas de datos); salen DTO congelados. `ejecucion_id` enlaza la evidencia de la ocurrencia más reciente.
- ERRORES: `ErrorAviso` (codigo `avisos_error_categoria`) para una categoría fuera del conjunto cerrado — siempre antes de escribir—; `KeyError` estable para origen o aviso inexistente.
- EFECTOS: `registrar_fallo` abre un aviso por episodio de (origen, categoría) o absorbe la repetición en el abierto (ultima ocurrencia, contador y evidencia reciente; SIN reaviso: el estado de entrega no se toca); `registrar_recuperacion` cierra UNA vez (sin aviso abierto devuelve `None`: sin recuperaciones fantasma) y el cierre queda registrado en `cerrado_en` (la recuperación no es una cuarta categoría); `entregar_pendientes` registra cada intento en la misma fila del aviso y NO propaga el fallo del notificador (queda `fallida` = pendiente de reintento: nunca convierte una ingesta correcta en `error`). `vigilar_retrasos` (B60): por cada `SaludOrigen`, `retrasado` registra `retraso` (abre un único aviso por episodio y absorbe las repeticiones mientras persista; evidencia mínima, sin ejecución que enlazar) y cualquier otro estado cierra una sola vez el episodio abierto — ejecución a tiempo, reprogramación y pausa incluidas —; después entrega los pendientes. Sin purga propia en F02.
- USADO-POR: nucleo lo dispara desde `ejecutar_ingesta`/`ejecutar_ingesta_programada` (B58) y `RepositorioOrigenes.salud()` lo vigila (B60); web lo presenta desde B61 (`GET /avisos`, API-web-rutas-avisos, con el mismo `RepositorioAvisos` que inyecta la composición); implementado por almacenamiento (`puerto_avisos.py`).
- PROBADO-POR: tests/unit/test_catalogo_avisos.py (categorías cerradas, prefijo exacto, DTO inmutable, entrega y reintento con notificador falso), tests/integracion/test_puerto_avisos.py (SQLite real: creación, absorción, cierre único, historial, saneado al persistir, entrega atómica, índice del esquema, migración 4 sobre BD existente y persistencia tras reabrir; desde B60, la vigilancia de `RepositorioOrigenes.salud()` con cruce, repetición, recuperación, pausa, reactivación tardía, reinicio y fallo del puerto sin perder la salud), tests/integracion/test_web.py y tests/e2e/test_avisos.py (presentación web de B61: separación, enlaces y P18 completo).
- CONTRATOS: CONTRACT-esquema-versionado (migración 4), CONTRACT-error-estructura (la rotura estructural solo la marca el prefijo exacto `ErrorEstructura:`, vía `es_error_estructural`)
- COMPATIBILIDAD: primera versión (B54); añadir campos opcionales al DTO no rompe, quitar uno sí.
- NO-DEBE: aceptar categorías o estados de entrega fuera de los conjuntos cerrados; persistir detalle sin pasar por `detalle_error_seguro`; crear un aviso de "recuperación" o reabrir la entrega al absorber repeticiones; añadir red, procesos, canales (escritorio/webhook/correo) o dependencias; disparar desde el ejecutor o el programador (eso es B58).
- RIESGO: medio
- VERIFICADO: 2026-11-08
