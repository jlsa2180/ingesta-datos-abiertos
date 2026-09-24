# Dependencias

> **Fecha:** 2026-09-24 · **Estado:** vivo · **Ámbito:** código del proyecto

## Internas (entre subsistemas)

- El grafo real se genera en `generado/DEPENDENCIAS-INTERNAS.tsv` y el resumen por subsistema en `generado/RESUMEN.md`.
- Las **reglas** viven en `atlas.config.json` §dependencias_prohibidas y las hace cumplir el CI.

| Regla | Por qué |
|---|---|
| `fuentes` puede importar solo los puertos públicos de `catalogo`, nunca `almacenamiento` ni `sqlite3` | B30 permite entregar cambios de mapeo sin que los conectores persistan ni conozcan SQL |
| `almacenamiento` es el único subsistema que importa `sqlite3` | Mantiene el plano de control y las transacciones detrás de interfaces |
| `web` solo importa `nucleo` y `catalogo` | La UI no conoce conectores ni persistencia |

## Externas (paquetes y servicios)

Versión exacta: en el lockfile, **no aquí**. Aquí van el porqué y el impacto.

| ID | Dependencia | Tipo | Para qué | Dónde se usa | Licencia | Decisión | Alternativa si falla |
|---|---|---|---|---|---|---|---|
| DEP-httpx | httpx | librería | Cliente HTTP de los conectores (json_api, archivo; ckan y socrata después) y, en pruebas, su doble respx | fuentes (json_api.py, archivo.py), pruebas | BSD-3-Clause | D2 (stack), PoC B02 | `urllib.request` de la stdlib |
| DEP-openpyxl | openpyxl | librería | Lector XLSX del conector archivo, en modo `read_only` (no carga la hoja en memoria) y `data_only` (valor calculado, no la fórmula) | fuentes (archivo.py), generación de su fixture en pruebas | MIT | D2 (stack), B13 | hoja de cálculo exportada a CSV por la fuente |

Añadir una dependencia exige una fila aquí en la misma rama (checklist del Validador, punto 5).
