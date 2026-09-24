# Dependencias

> **Fecha:** 2026-09-24 · **Estado:** vivo · **Ámbito:** código del proyecto

## Internas (entre subsistemas)

- El grafo real se genera en `generado/DEPENDENCIAS-INTERNAS.tsv` y el resumen por subsistema en `generado/RESUMEN.md`.
- Las **reglas** viven en `atlas.config.json` §dependencias_prohibidas y las hace cumplir el CI.

| Regla | Por qué |
|---|---|
| `fuentes` no importa `almacenamiento`, `catalogo` ni `web` (ni persiste) | La extracción solo entrega filas; el mapeo de campos va a la interfaz estructural `ReceptorCampos` que el ensamblado le inyecta |

## Externas (paquetes y servicios)

Versión exacta: en el lockfile, **no aquí**. Aquí van el porqué y el impacto.

| ID | Dependencia | Tipo | Para qué | Dónde se usa | Licencia | Decisión | Alternativa si falla |
|---|---|---|---|---|---|---|---|
| DEP-httpx | httpx | librería | Cliente HTTP de los conectores (json_api; ckan y socrata después) y, en pruebas, su doble respx | fuentes (json_api.py), pruebas | BSD-3-Clause | D2 (stack), PoC B02 | `urllib.request` de la stdlib |

Añadir una dependencia exige una fila aquí en la misma rama (checklist del Validador, punto 5).
