# Flujos de extremo a extremo

> **Fecha:** AAAA-MM-DD · **Estado:** vivo · **Ámbito:** código del proyecto

Cómo viaja una petición o un dato por el sistema: qué se toca, en qué orden y dónde puede fallar. Solo se documentan los flujos críticos (los que cubren los E2E y los CE del charter).

## Catálogo

| ID | Flujo | Disparador | Subsistemas | Prueba E2E |
|---|---|---|---|---|
| FLOW-[nombre] |  | petición / comando / tarea programada | a → b → c | tests/e2e/… |

## FLOW-[nombre]

- ID: FLOW-[nombre]
- ESTADO: produccion / FUTURO, NO IMPLEMENTADO
- CUBRE: CE…, NFR…
- VERIFICADO: AAAA-MM-DD

| Paso | Dónde (`ruta:línea`) | Qué pasa | Si falla… |
|---|---|---|---|
| 1 |  |  |  |

Contratos implicados: CONTRACT-…
