# Limitaciones y deuda técnica

> **Fecha:** 2026-09-23 · **Estado:** vivo · **Ámbito:** código del proyecto

Lo que el código **no** hace bien hoy, con evidencia. Las correcciones propuestas no se implementan aquí: se convierten en tarjetas `B…`. Los riesgos de proyecto van en `docs/proyecto/riesgos.md`.

| ID | Limitación | Evidencia (`ruta:línea` / prueba) | Impacto | Corrección propuesta | Tarjeta | Estado |
|---|---|---|---|---|---|---|
| LIMIT-almacenamiento-bd-externa | Sin destino `bd_externa`: `abrir_destino` y `publicar_version` lanzan NotImplementedError | `src/ingesta/almacenamiento/destino.py:170`, `publicar.py:56` | medio | implementar el escritor tras la interfaz `Destino` | B27 (F03) | abierta |
| LIMIT-almacenamiento-csv-un-escritor | El destino CSV asume un único proceso escritor (sin bloqueo entre procesos) | `src/ingesta/almacenamiento/destino_csv.py` (renombrado atómico local) | bajo | coordinar escritores si se pasa a multiusuario | F06 | abierta |
| LIMIT-almacenamiento-ventana-csv-plano | Un corte del proceso entre el COMMIT del plano de control y el renombrado del CSV deja el plano con la v2 vigente y `vigente.csv` aún en la v1, hasta la siguiente publicación de ese origen (el renombrado fallido sí se compensa; el corte, no puede) | `src/ingesta/almacenamiento/publicar.py:56-67` (COMMIT → renombrado), `destino_csv.py:56-62` | bajo | reconciliar al arrancar o al volver a publicar: detectar la versión vigente del plano cuyo fichero no existe y restaurar la anterior o rehacer el renombrado | — | abierta |
| LIMIT-nucleo-avisos-sin-persistir | Los avisos de evolución de columnas que `publicar_version` devuelve no se persisten en la entidad `Ejecucion` (no tiene columna para ellos); vuelven al llamador en `ResumenIngesta.avisos` | `src/ingesta/nucleo/ejecutor.py:34`, `publicar.py:12` (contrato de avisos) | bajo | si B23 quiere mostrarlos en el historial, añadir columna con migración | — | abierta |
| LIMIT-fuentes-json-api-rutas | Las rutas declarativas solo soportan claves de objeto e índices de lista separados por punto (`country.value`, `[1]`): sin claves con punto, sin filtros ni JSONPath completo | `src/ingesta/fuentes/_config.py:236` (`_pasos`, `_PASO`) | medio | ampliar la sintaxis de rutas si una fuente MVP lo exige | — | abierta |
| LIMIT-fuentes-json-api-get-sin-auth | El conector `json_api` solo hace GET anónimo, sin reintentos ni rate limit (la cortesía hoy solo aporta el timeout); POST, autenticación y reintentos avanzados quedan para F02 | `src/ingesta/fuentes/_config.py` (`_metodo_de`), `json_api.py` (`_pagina`) | medio | auth y reintentos tras B22/B23, con `Configuracion` | — | abierta |
