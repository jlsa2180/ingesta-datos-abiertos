# Dependencias

> **Fecha:** AAAA-MM-DD · **Estado:** vivo · **Ámbito:** código del proyecto

## Internas (entre subsistemas)

- El grafo real se genera en `generado/DEPENDENCIAS-INTERNAS.tsv` y el resumen por subsistema en `generado/RESUMEN.md`.
- Las **reglas** viven en `atlas.config.json` §dependencias_prohibidas y las hace cumplir el CI.

| Regla | Por qué |
|---|---|
| `dominio` no importa `adaptadores` ni `aplicacion` | El dominio no depende de E/S (ver definicion-tecnica.md §Arquitectura) |

## Externas (paquetes y servicios)

Versión exacta: en el lockfile, **no aquí**. Aquí van el porqué y el impacto.

| ID | Dependencia | Tipo | Para qué | Dónde se usa | Licencia | Decisión | Alternativa si falla |
|---|---|---|---|---|---|---|---|
| DEP-[nombre] |  | librería / servicio / API / runtime | | subsistema | MIT | D… / ADR-… | |

Añadir una dependencia exige una fila aquí en la misma rama (checklist del Validador, punto 5).
