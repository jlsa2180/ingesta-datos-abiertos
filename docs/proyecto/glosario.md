# Glosario — Ingesta de datos abiertos

> **Fecha:** 2026-09-21 · **Estado:** vivo · **Ámbito:** proyecto
> Un concepto = un término. En código y documentos técnicos se usa solo el término canónico (acordado en el portafolio v1.0: "origen" e "ingesta").

| Término canónico | Definición | Sinónimos prohibidos | En código |
|---|---|---|---|
| Origen | Fuente de datos registrada en el sistema, con su configuración | fuente registrada, dataset, feed | `Origen` |
| Fuente | El sitio o servicio externo (portal, API, web) del que viene un origen | — (solo para lo externo) | — |
| Conector | Implementación que sabe leer un tipo de fuente (`json_api`, `ckan`, `archivo`, `tabla_html`) | adaptador, driver, scraper | `fuentes.<tipo>` |
| Ingesta | Una ejecución de traer datos de un origen | carga, sync, import | `Ejecucion` |
| Ejecución | Registro de una ingesta: inicio, fin, resultado, cambios, error | run, job | `Ejecucion` |
| Versión | Estado de los datos de un origen tras una ingesta con cambios | snapshot (solo para el fichero físico) | `VersionDatos` |
| Política de versiones | Si un origen guarda solo la última versión o el histórico | retención | `politica_versiones` |
| Cortesía | Límites para no molestar a la fuente: rate limit, timeout, reintentos | throttling | `cortesia` |
| Destino | Dónde se escriben los datos de un origen: `sqlite_interna`, `csv` o `bd_externa` (ADR-0005) | almacén, salida, sink | `Destino` |
| Estado de fila | Clave + hash de cada fila vigente, en la SQLite interna, para detectar cambios | caché de hashes | `EstadoFila` |
| Carpeta | Agrupación jerárquica de orígenes | grupo, categoría | `Carpeta` |
| Bundle | Fichero JSON de exportación/importación de configuración | backup, dump | `bundle` |
| Estado de salud | Situación derivada de un origen: `ok`, `ok_con_cambios`, `error`, `pausado`, `nunca_ejecutado` y, desde B53, `retrasado` (activo cuya cadencia esperada lleva más de `umbral_retraso_segundos` sin cumplirse) | status | `estado_salud` |

Términos del proceso (tarjeta, fase, ADR, DoR/DoD…): `docs/proceso/marco-trabajo.md`.
