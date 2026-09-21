# Subsistema: [nombre]

<!-- Copiar a subsistemas/<nombre>.md (el nombre debe coincidir con atlas.config.json). Máx. ~250 líneas. -->

ID: SUB-[nombre]
RUTA: src/[nombre]/
ESTADO: produccion
RESPONSABILIDAD: una frase
DEPENDE-DE: subsistemas y DEP-… que usa
USADO-POR: subsistemas que lo usan
PROBADO-POR: tests/[…]
DOCS: definicion-tecnica.md §Arquitectura, ADR-…
RIESGO: alto / medio / bajo
VERIFICADO: AAAA-MM-DD

## Objetivo y límites

Qué hace y, sobre todo, **qué NO hace** (y qué subsistema lo hace en su lugar).

## Ficheros por papel

Detalle completo: `awk -F '\t' '$2=="[nombre]"' docs/atlas/generado/ARCHIVOS.tsv`

| Papel | Ficheros |
|---|---|
| Punto de entrada |  |
| Lógica principal |  |
| Tipos / modelos |  |

## Interfaces que expone

| ID | Nombre | Ficha |
|---|---|---|
| API-[nombre]-… |  | [INTERFACES.md](../INTERFACES.md) |

## CHANGE-MAP

| Tipo de cambio | Ficheros a inspeccionar | Pruebas mínimas | Contratos / flujos afectados | Riesgos |
|---|---|---|---|---|
|  |  | `make test-rapido` + … | CONTRACT-… / FLOW-… |  |

## Reglas locales

Invariantes, convenciones y trampas propias del subsistema (con etiqueta de evidencia).

## Limitaciones conocidas

LIMIT-… (detalle en [LIMITACIONES.md](../LIMITACIONES.md)).
