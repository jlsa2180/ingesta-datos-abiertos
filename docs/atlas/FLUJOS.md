# Flujos de extremo a extremo

> **Fecha:** 2026-09-23 · **Estado:** vivo · **Ámbito:** código del proyecto

Cómo viaja una petición o un dato por el sistema: qué se toca, en qué orden y dónde puede fallar. Solo se documentan los flujos críticos (los que cubren los E2E y los CE del charter).

## Catálogo

| ID | Flujo | Disparador | Subsistemas | Prueba E2E |
|---|---|---|---|---|
| FLOW-ingesta-con-cambio | Ingesta de un origen con detección de cambios por hash | `ejecutar_ingesta` (manual o programada, B22) | nucleo → fuentes → almacenamiento (datos vía `Fuente`) | tests/e2e/test_cambio_detectado.py, test_ingesta_json_api.py |
| FLOW-web-alta-origen | Alta manual de un origen y su primera ingesta no bloqueante | `POST /origenes` (B23) | web → catalogo → almacenamiento (alta) · web → nucleo (despacho) → almacenamiento/fuentes (ingesta en segundo plano) | tests/e2e/test_web_origenes.py |

## FLOW-ingesta-con-cambio

- ID: FLOW-ingesta-con-cambio
- ESTADO: produccion
- CUBRE: CE2, NFR4
- VERIFICADO: 2026-09-23

| Paso | Dónde (`ruta:línea`) | Qué pasa | Si falla… |
|---|---|---|---|
| 1 | `src/ingesta/nucleo/ejecutor.py:45` | Abre `Ejecucion` (`iniciar_ejecucion`) | no hay origen: `KeyError` del plano de control |
| 2 | `src/ingesta/nucleo/ejecutor.py:22` | La `Fuente` entrega las filas crudas del origen (json_api: `FuenteJsonApi` recorre las páginas de la API) | excepción → ejecución en `error` con detalle, sin conteos |
| 3 | `src/ingesta/nucleo/cambios.py:69` | Clave canónica (de `Origen.clave`) y hash por fila; compara con `estado_fila`; calcula hash de archivo | clave ausente, duplicada o valor no serializable → ejecución en `error` |
| 4 | `src/ingesta/nucleo/ejecutor.py:74` | Entrada vacía → `error` (política: no publica ni elimina) | — |
| 5 | `src/ingesta/almacenamiento/publicar.py:12` | `publicar_version`: escritura atómica del destino + `VersionDatos` + `EstadoFila` + retención `versiones_max` | la versión anterior sigue vigente y la ejecución queda en `error` |
| 6 | `src/ingesta/nucleo/ejecutor.py:82` | Cierra `Ejecucion`: `ok_con_cambios` con conteos o `ok_sin_cambios` (0·3) sin publicar | — |

Contratos implicados: CONTRACT-cambios-por-hash, CONTRACT-publicacion-atomica, CONTRACT-destinos-paridad

## FLOW-web-alta-origen

- ID: FLOW-web-alta-origen
- ESTADO: produccion
- CUBRE: O2, NFR2, NFR3 (parte: no bloquear la interfaz)
- VERIFICADO: 2026-09-27

| Paso | Dónde (`ruta:línea`) | Qué pasa | Si falla… |
|---|---|---|---|
| 1 | `src/ingesta/web/app.py` (`dar_de_alta_origen`) | El formulario llega por `POST /origenes`; `formularios.construir_solicitud` arma `SolicitudAltaOrigen` y comprueba los campos independientes del conector (nombre, tipo, url) | campo obligatorio vacío → `ErrorAltaOrigen`, formulario repoblado, `400` |
| 2 | `src/ingesta/catalogo/origenes.py` (`validar_configuracion_extraccion`) | Valida que la configuración de extracción sea un JSON de objeto | JSON inválido o no-objeto → `ErrorAltaOrigen`, `400`, nada escrito |
| 3 | `src/ingesta/almacenamiento/puerto_origenes.py` (`RepositorioOrigenes.dar_de_alta`) | Tipo de conector contra `TIPOS_ORIGEN_DISPONIBLES`; resuelve destino (reutiliza csv por carpeta o usa el sqlite_interna por defecto); `Repositorio.crear_origen` en una operación del catálogo | tipo desconocido, destino no soportado, csv sin carpeta, nombre no normalizable o duplicado → `ErrorAltaOrigen` (código i18n), `400`, sin registro parcial |
| 4 | `src/ingesta/web/app.py` (tras el alta) | `PuertoDespacho.despachar(origen_id)` encola la primera ingesta y la petición redirige (`303`) sin esperar | el despachador ya tenía una ejecución de ese origen en curso → no encola una segunda, la respuesta redirige igual |
| 5 | `src/ingesta/nucleo/despachador.py` (`Despachador._ejecutar`, en un hilo aparte) | Abre su propia conexión, construye la `Fuente` del tipo del origen y llama a `ejecutar_ingesta` (FLOW-ingesta-con-cambio) | lo audita `ejecutar_ingesta` cerrando la `Ejecucion` en `error`; un fallo fuera de ese contrato se registra por logging y libera el origen |
| 6 | `src/ingesta/web/app.py` (`GET /origenes`, petición posterior) | `PuertoOrigenes.listar()` relee el catálogo persistido; el estado del origen refleja la última ejecución completada (`ultima_ejecucion_completada`) | ejecución aún en curso → estado `nunca_ejecutado` hasta que cierre |

Contratos implicados: FLOW-ingesta-con-cambio (paso 5 lo reutiliza entero). No hay CONTRACT propio nuevo: B23 no introduce invariantes de persistencia adicionales.
