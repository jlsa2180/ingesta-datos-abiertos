# Flujos de extremo a extremo

> **Fecha:** 2026-09-23 · **Estado:** vivo · **Ámbito:** código del proyecto

Cómo viaja una petición o un dato por el sistema: qué se toca, en qué orden y dónde puede fallar. Solo se documentan los flujos críticos (los que cubren los E2E y los CE del charter).

## Catálogo

| ID | Flujo | Disparador | Subsistemas | Prueba E2E |
|---|---|---|---|---|
| FLOW-ingesta-con-cambio | Ingesta de un origen con detección de cambios por hash | `ejecutar_ingesta` (manual hoy; programada en B22) | nucleo → fuentes → almacenamiento (datos vía `Fuente`) | tests/e2e/test_cambio_detectado.py, test_ingesta_json_api.py |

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
