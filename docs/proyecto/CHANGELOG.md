# Changelog — Ingesta de datos abiertos

> **Fecha:** 2026-09-27 · **Estado:** generado · **Ámbito:** proyecto

Formato [Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/), versionado [SemVer](https://semver.org/lang/es/).

**No se edita a mano.** Cada tarjeta escribe sus líneas en su §Cambios; `make release V=X.Y.Z` las reúne aquí, marca las tarjetas con su versión y deja listo el tag. Lo pendiente de publicar se ve en `ESTADO.md` (tarjetas Hecho sin versión).

<!-- RELEASES -->

<!-- fe-erratas:v0.4.0 inicio (generado por `make fe-erratas V=0.4.0`; no editar) -->
## Fe de erratas de 0.4.0

> Corrige solo las notas de [0.4.0], no el contenido publicado en v0.4.0.

### Añadido

- `docs/proyecto/plan-interfaz.md` — plan de la interfaz final: inventario verificable de la web de B16/B23/B24, contraste con B08 (existente/adaptar/nuevo/fuera de alcance), sistema visual sin build (§4), matriz pantalla→plantilla→endpoint→puerto→componente→estados (§5), criterios verificables por pantalla con separación P05/revisión manual (§6-7), protocolo P03/CE3 enlazado a B34 (§8), recorrido del PO preparado con la limitación declarada (§2), decisiones pendientes (§10) y trazabilidad (§11). (B18)
- tarjetas hijas B38–B45 en Backlog con DoR completo (B38–B39 deuda/preparación de F01; B40–B45 trabajo de F04; ninguna iniciada ni autorizada). Tras la ronda 1: B46 y B47 nuevas (también en Backlog, con DoR) y B40–B45 actualizadas. (B18)
- `config.secretos` (B25, NFR5): credenciales de cada origen cifradas en local con AES-256-GCM (dependencia `cryptography` de PyCA, sin criptografía propia), sobre versionado `credencial.v1:` con nonce aleatorio — dos cifrados del mismo valor son distintos — y clave local `INGESTA_CLAVE_CIFRADO` (AES-256 en hexadecimal, exigida solo al guardar o leer credenciales; la app arranca sin ella). (B25)
- `Repositorio.guardar_credenciales`/`leer_credenciales`: cifrar antes de escribir, solo el valor opaco en `origen.credenciales_ref` (sin migración nueva), lectura únicamente bajo petición explícita con la clave, actualización atómica y eliminación solo con `None` o un mapeo vacío — los falsy de otro tipo (`[]`, `""`, `0`) se rechazan sin alterar lo guardado —; origen inexistente con el `KeyError` estable de siempre. (B25)
- workflow propio `.github/workflows/portabilidad.yml` con jobs separados sobre `windows-2025` y `ubuntu-24.04` que ejecutan el guion de P04 y publican resumen y artefactos `p04-<so>-<sha>` (90 días); evidencia de las tres plataformas consolidada en `aceptacion/P04.md` y log macOS en `aceptacion/evidencia/p04-macos-9cf37da.txt`. (B26)

### Cambiado

- P11 queda registrado como pasa con observaciones tras una observación abreviada de 71 h 26 min; no acredita las 168 horas del criterio original, hubo 51 intervalos sin ejecución por origen y no se observó un cambio posterior de las fuentes reales (B37)

### Seguridad

- formato de credenciales estricto y CANÓNICO (el sobre solo vale en su forma exacta de base64url: se rechazan los alias del alfabeto estándar —«+»/«/»— y los rellenos no canónicos; claves de texto y únicas a cualquier profundidad, sin NaN/Infinity ni estructuras circulares o demasiado profundas; descifrado simétrico que exige un objeto JSON canónico y rechaza también NaN/Infinity, claves repetidas y JSON demasiado profundo en un sobre autenticado) y clave validada en TODAS las operaciones —también al eliminar y al leer orígenes sin credenciales (con clave válida, esa lectura sigue devolviendo `None`)—; `repr`/`str` de `OrigenRegistro` y `DestinoRegistro` ocultan `credenciales_ref` (`field(repr=False)`). (B25)
- ausencia de texto claro demostrada por P08 (`tests/integracion/test_seguridad.py`) sobre la SQLite temporal, su volcado y sus bytes, los logs, los mensajes y repr de errores y el bundle exportado/importado (regresión añadida a `test_bundle.py`); cerco de red real AUTOUSE en las pruebas de seguridad —conexión IPv4/IPv6, envío UDP/TCP (`send`/`sendall`/`sendto`/`sendmsg`), `create_connection` y resolución DNS por `socket`, con sus límites documentados (funciones DNS de `_socket`, métodos de la clase base `_socket.socket` invocados evitando `socket.socket`, procesos hijo y sockets `_socket.socket` directos)— con cero intentos salientes en el ciclo de vida completo y en una ingesta real simulada con respx contra la URL del origen; inventario AST (con `from X import Y` resuelto y comparación por prefijo; no detecta imports dinámicos ni `from X import *`, límite documentado: lo compensan la lista cerrada de dependencias y el cerco de ejecución) y de dependencias (`[project].dependencies` contrastada con DEPENDENCIAS.md por la fila `DEP-<nombre>`; una mención casual del nombre no cuenta): sin SDK de telemetría/analítica y sin cliente HTTP fuera de SUB-fuentes; ninguna prueba de B25 toca Internet, fuentes reales ni DNS; sin acceso a la instalación de B37/P11. (B25)

<!-- fe-erratas:v0.4.0 fin -->

## [0.4.0] — 2026-10-03

### Añadido

- `docs/proyecto/plan-interfaz.md` — plan de la interfaz final: inventario verificable (B18)
- tarjetas hijas B38–B45 en Backlog con DoR completo (B38–B39 deuda/preparación de F01; (B18)
- `config.secretos` (B25, NFR5): credenciales de cada origen cifradas en local (B25)
- `Repositorio.guardar_credenciales`/`leer_credenciales`: cifrar antes de (B25)
- workflow propio `.github/workflows/portabilidad.yml` con jobs separados sobre (B26)

### Seguridad

- formato de credenciales estricto y CANÓNICO (el sobre solo vale en su (B25)
- ausencia de texto claro demostrada por P08 (`tests/integracion/test_seguridad.py`) (B25)

## [0.3.0] — 2026-09-29

### Añadido

- historial de ejecuciones consultable desde la web: `GET (B24)
- carpetas y subcarpetas para organizar orígenes desde la web local, con (B16)
- exportación/importación de la configuración de orígenes como bundle JSON (B15)

## [0.2.0] — 2026-09-28

### Añadido

- prueba canaria (`tests/unit/test_escaneo_secretos.py`) en un repositorio Git temporal: (B28)
- primera web local (`GET/POST /origenes`, `GET /origenes/nuevo`) para registrar un (B23)
- `ingesta.composicion` (raíz de composición) para `make run`, y `Despachador` (B23)
- pruebas sin red (`tests/unit/test_extraccion_gitleaks.py`, 17 casos) con dobles de (B35)
- prueba de composición real (`tests/integracion/test_composicion.py`): montaje completo bajo `TestClient` (los componentes son todos reales; no hay doble en el ciclo de vida), alta válida contra un servidor HTTP local real en `127.0.0.1` (sin Internet), listado persistido, reinicio que reconcilia un solo trabajo y cierre completo; `composicion.py` pasa de 0 % a 100 % de cobertura. `import ingesta.composicion` es ahora inerte y `app` se construye al pedirse el atributo (uvicorn `modulo:app` sin cambio; verificado con humo de uvicorn: 200 en las dos rutas y cierre por SIGINT sin el error de carrera). (B36)
- sonda determinista de la carrera de B22 (sin `sleep`, con un `AlmacenEspiado` que anota todo acceso al almacén tras su cierre): el apagado hace dos ciclos completos y falla si aparece el error de BD cerrada o cualquier consulta posterior; validada reintroduciendo el comportamiento antiguo (la prueba falla con el aviso exacto). (B36)

### Cambiado

- `make test` ejecuta `secretos` antes de pytest, por lo que el pre-push del kit (B28)
- `Programador` abre una conexión dedicada por operación y por ejecución de trabajo (`repositorio_fabrica` + factoría que recibe esa conexión, patrón del `Despachador`); `DependenciasEjecucion` lleva la fábrica, no una conexión. Cierra LIMIT-nucleo-programador-hilo-unico y un defecto latente que la limitación ocultaba: una ejecución programada real habría usado la conexión del hilo que compuso la app. (B36)
- orden único de apagado documentado en `construir_app._apagar` (impedir nuevas ingestas → resolver lo aceptado → detener y esperar al scheduler → cerrar el job store → cerrar el repositorio del plano de control), seguro por construcción ante repetición; la conexión del plano de control de la composición nace en el hilo del lifespan para no cruzar de hilo al cerrarse. (B36)
- `pyproject.toml` §`filterwarnings`: toda advertencia es error salvo la `StarletteDeprecationWarning` exacta de la cadena de pruebas (matriz fijada: fastapi 0.141.1 · starlette 1.7.0 · httpx 0.28.1, sin `httpx2`; origen: `starlette/testclient.py`, fallback a `httpx` cuando falta `httpx2`, importada vía `fastapi.testclient`). Decisión de la tarjeta: no se actualizan dependencias para silenciarla; ni `pyproject` (deps) ni `uv.lock` cambian. (B36)
- `nucleo/programador.py` superó el límite de 400 líneas y se partió: `PuertoTrabajos` y `TrabajosApscheduler` viven ahora en `nucleo/trabajos.py` (dependencia en un solo sentido; la función persistida `ingesta.nucleo.programador:ejecutar_ingesta_programada` no cambia de ruta, los trabajos ya guardados siguen resolviéndose). (B36)

### Corregido

- la instalación de gitleaks 8.21.2 (`tools/gitleaks.py::descargar`) falla cerrada también (B35)
- el apagado ya no consulta el job store cerrado. `TrabajosApscheduler.close` detiene y ESPERA al scheduler (idempotente: repetido es no-op) y la conexión del job store la cierra después el propietario (`AlmacenTrabajosSQLite.close`, idempotente; `shutdown`, llamado por el propio APScheduler, ya no cierra mientras su bucle pueda consultar). Desaparece el «Error getting due jobs from job store 'default': Cannot operate on a closed database» al cerrar `make run`, heredado de B22. (B36)

### Eliminado

- `.pre-commit-config.yaml`, inerte desde B19; sin reinstalar `pre-commit` y con (B28)

### Seguridad

- `make secretos` (documentado en `make help`) escanea el historial Git completo con (B28)
- tras cada fallo de extracción no queda el `*.descarga`, el ejecutable destino ni (B35)

## [0.1.0] — 2026-09-27

### Añadido

- conector `ckan` (`FuenteCkan`, `src/ingesta/fuentes/ckan.py`): descubrimiento de (B10)
- conector `tabla_html` — ingesta declarativa de tablas HTML estáticas sencillas: validación de una pasada antes del primer HTTP (URL http(s) sin credenciales, selector CSS, mapeo obligatorio), robots.txt del mismo origen con User-Agent identificable inyectado (denegación aborta antes del HTML; 404 permite continuar), `cortesia.timeout` y `cortesia.rate_limit` (peticiones/segundo por dominio, reloj y espera inyectables), descarga por streaming con `tamano_maximo_fuente`, parseo selectolax de la única `<table>` sencilla y mapeo entregado auditado al catálogo tras validar la tabla completa (B12)

### Corregido

- importación de `ingesta.almacenamiento` (y `ingesta.almacenamiento.destino`) en Python 3.12: las anotaciones de `abrir_destino` se guardan sin evaluar (PEP 563) y ya no lanzan `NameError` por los tipos bajo `TYPE_CHECKING`. (B31)

## [0.0.1] — 2026-09-24

### Añadido

- `pyproject.toml` (Python ≥ 3.12; httpx, APScheduler, DuckDB, FastAPI, Jinja2, uvicorn, selectolax; grupo dev con pytest, pytest-cov, respx, hypothesis y ruff) y `uv.lock` sincronizado; ruff configurado (línea 100, py312, reglas E/F/I/UP/B/SIM). (B19)
- paquetes `src/ingesta/{fuentes,nucleo,almacenamiento,catalogo,web,config}` vacíos, con descripción breve que fija su frontera; `tests/conftest.py` con reloj inyectable (`RelojFalso`) y soporte respx (`respx_mock`); test de humo (imports de los 6 subsistemas, reloj y HTTP simulado sin red); directorios de fixture marcados para las 5 fuentes MVP (worldbank, hdx, nyc_socrata, owid_csv, wikipedia_tabla). (B19)
- plano de control en SQLite (WAL) con migraciones versionadas: entidades Origen, Carpeta, Destino, Campo, Ejecucion, VersionDatos, EstadoFila y Configuracion; destino `sqlite_interna` por defecto sembrado por la migración (exactamente uno) (B21)
- interfaz `Destino` con implementaciones `sqlite_interna` (tabla `datos_<origen>` con columnas reales y `_clave`, `_hash`, `_version`) y `csv` (`<carpeta>/<origen>/vigente.csv` y `versiones/<version>.csv` solo con política `historico`); exportación CSV de lo vigente idéntica en ambos (B21)
- `publicar_version` escribe la versión en el destino y confirma destino + plano de control de forma atómica; evolución de columnas (nuevas y desaparecidas con NULL y aviso) y retención `versiones_max` (retira primero la histórica más antigua, nunca la vigente) (B21)
- `nucleo.ejecutar_ingesta` (`ejecutor.py`): ejecuta la ingesta de un origen con cualquier `Fuente` y deja la `Ejecucion` terminada exactamente en `ok_sin_cambios`, `ok_con_cambios` o `error`, con totales completos de filas nuevas, cambiadas y eliminadas (en `error`, ningún conteo parcial y la versión anterior sigue vigente). (B20)
- `nucleo.cambios`: clave canónica leída siempre de `Origen.clave` (sin clave, el hash de fila hace de clave y no existe la categoría «cambiada»); hash de fila y de archivo deterministas (SHA-256 sobre JSON canónico; el orden de columnas y de filas no cuenta); entrada vacía → `error` por política explícita (no elimina lo ingerido); claves duplicadas → rechazo registrado listándolas. (B20)
- historial inmutable y consultable de `Campo.ruta_extraccion`: migración 2 (B30)
- conector `json_api` declarativo (`FuenteJsonApi`): URL, método GET, ruta de (B09)
- entrega del mapeo de `Campo` del `Origen` al catálogo por el puerto (B09)
- fixtures versionadas de World Bank en `tests/fixtures/worldbank/` (sintéticas, (B09)
- `FuenteArchivo` (src/ingesta/fuentes/archivo.py), conector declarativo para orígenes `archivo_csv` y `archivo_excel`: valida toda la configuración antes del primer HTTP (URL http(s), opciones exclusivas por formato, fila de cabecera, separador de un carácter, codificación existente —un CSV con BOM exige declarar `utf-8-sig`—, hoja por nombre o índice, mapeo), descarga por streaming con httpx inyectable aplicando `tamano_maximo_fuente` inyectado a Content-Length, a los bytes acumulados y al contenido XLSX descomprimido (un ZIP muy compresible ya no puede expandirse sin tope dentro de openpyxl), lee CSV con la stdlib (parser estricto) y XLSX con openpyxl (`read_only=True, data_only=True`), limpia el temporal siempre, resuelve el mapeo contra la cabecera antes de entregarlo al catálogo (un mapeo hacia una columna inexistente no deja altas a medias) y entrega el mapeo con el plan previo y contexto auditado de B09, dejando limpios el temporal y el catálogo ante cualquier error. (B13)
- errores `ErrorTamano` y módulos privados de apoyo `_config_archivo.py` (configuración) y `_celdas_archivo.py` (celdas y temporal); exportados los públicos por la fachada de `fuentes`. (B13)
- dependencia DEP-openpyxl (pyproject, uv.lock); fixtures sintéticas `tests/fixtures/owid_csv/muestra.csv` y `tests/fixtures/owid_xlsx/muestra.xlsx` (con su README); pruebas `tests/integracion/test_archivo.py` (75: errores HTTP/parser, ambos caminos del límite más el XLSX descomprimido, limpieza de temporales, equivalencia CSV/XLSX, BOM con `utf-8-sig`, catálogo espía sin altas con mapeo huérfano, entrega de mapeo) y `tests/e2e/test_ingesta_archivo.py` (OWID con `ejecutar_ingesta`, tipos en el destino, cambio detectado sin duplicar campos). (B13)
- subsistema `config` (`src/ingesta/config/limites.py`): convierte los valores de la entidad `Configuracion` a tipos de dominio y valida la forma canónica de los intervalos —entero positivo en segundos como texto decimal— rechazando ausentes, booleanos, decimales, cero, negativos y `frecuencia_minima > frecuencia_maxima` con errores que nombran la clave; lee `frecuencia_minima`, `frecuencia_maxima`, `tamano_maximo_fuente` y la nueva `misfire_gracia_segundos`, sin valores por defecto ni límites en duro (NFR6, P09). (B22)
- `Programador` (`src/ingesta/nucleo/programador.py`): programación por origen con exactamente un trabajo persistido por origen activo e id estable `ingesta:<origen_id>`; reconciliación completa contra el catálogo al arrancar (crea ausentes, reprograma frecuencias distintas, retira huérfanos e inactivos, descarta los no reconciliables sin bloquear al resto), arranque en pausa → reconcilia → reanuda (los disparos solo se aceptan con el store ya reconciliado), conservación de la próxima ejecución de los trabajos sin cambio (un reinicio no ejecuta dos veces), API `programar`/`pausar`/`reactivar` que validan límites inclusivos antes de tocar el catálogo y compensan si el job store falla, y `PuertoTrabajos` inyectable (adaptador `TrabajosApscheduler` con `max_instances=1`, coalescencia y `misfire_gracia` de `Configuracion`). (B22)
- `AlmacenTrabajosSQLite` (`src/ingesta/almacenamiento/trabajos.py`): job store de APScheduler 3.x sobre la SQLite interna (tabla `job_programado`, migración 3 nueva; sin dependencia SQLAlchemy), con conexión y cerrojo propios para el hilo del scheduler y limpieza de trabajos irrecuperables. (B22)
- `ejecutar_ingesta_programada` (punto de entrada persistido: función por ruta de importación y argumentos primitivos `clave_dependencias`+`origen_id`), con registro en proceso de `DependenciasEjecucion` (repositorio + factoría de fuentes inyectadas): el job store nunca serializa conexiones ni conectores; un fallo de ingesta queda como `Ejecucion` en `error` (tipo `programada`) y no elimina el trabajo ni afecta a otros orígenes. (B22)
- `Repositorio.origenes()` (listado para reconciliar) y `Repositorio.cambiar_programacion()` (persistencia de `programacion_activa`/`frecuencia`); dependencia DEP-apscheduler documentada (ya estaba en pyproject, sin extra SQLAlchemy); pruebas `tests/unit/test_configuracion.py` (P09), `tests/unit/test_programador.py` y `tests/integracion/test_programador_persistente.py` (scheduler y reloj falsos y store SQLite real, sin `sleep`). (B22)

### Cambiado

- `Makefile` con comandos reales (sin guardas SIN_PY); `setup` ejecuta `uv sync` y activa los ganchos nativos del kit (`make ganchos`, un solo mecanismo de hooks). (B19)
- documentación alineada (`definicion-tecnica.md` §Stack concreto, `piloto.md` §Primeros pasos, `plan-pruebas.md` §2); escaneo de secretos (gitleaks) queda pendiente de realojar en B28 (Backlog). (B19)

### Corregido

- `crear_origen` rechaza un nombre cuya forma normalizada ya tiene otro origen («Año» y «ano» compartirían tabla y carpeta); aislamiento probado en ambos destinos (B21)
- columnas de fuente que empiezan por dígito («2023» → «_2023») sobreviven publicaciones sucesivas; las metacolumnas se distinguen por lista explícita (`_COLUMNAS_META`), no por prefijo, y ninguna columna de la fuente puede ocuparlas (B21)
- atomicidad CSV ante fallos tras confirmar el plano: el renombrado ordena `versiones/` → `vigente.csv` y, si falla, se compensa el plano (vuelven la versión y el estado anteriores) y se retiran los ficheros confirmados y los temporales; la retención corre al final y su fallo llega como aviso, sin revertir lo publicado (probado con fallos inyectados en ambos puntos) (B21)
- `registrar_version` rechaza con error claro un id de versión ya registrado en el plano o que, normalizado, colisione con otra versión del mismo origen («A-1» y «a_1») (B21)
- filas con clave repetida dentro de una versión se rechazan al construir `VersionAEscribir`, antes de escribir el destino, con mensaje que nombra las claves (B21)
- sobrante `return self` en `EscrituraCsv._preparar` (tipo `-> None`) (B21)
- `crear_origen` reserva el sufijo `__historico` de la tabla histórica: rechaza un origen cuya forma normalizada es la de otro o la de otro más ese sufijo, en ambos órdenes de creación («x» con política `historico` y «x__historico» compartirían la tabla `datos_x__historico`); el histórico ya publicado queda intacto (B21)

### Eliminado

- `.pre-commit-config.yaml` y la dependencia `pre-commit` (chocaba con `core.hooksPath` del kit 1.14.0); ruff queda en `make lint` y el CI. (B19)
