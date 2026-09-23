# Registro de riesgos — Ingesta de datos abiertos

> **Fecha:** 2026-09-21 · **Estado:** vivo · **Ámbito:** proyecto
> Se revisa en cada planificación de fase. Probabilidad (P) e Impacto (I) de 1 (bajo) a 3 (alto); Exposición = P × I. Migrado del charter v1.0 (alta = 3, media = 2, baja = 1).

| ID | Riesgo | P | I | Exp. | Mitigación | Tarjetas | Responsable | Estado | Revisado |
|---|---|---|---|---|---|---|---|---|---|
| R1 | Fuentes sin API / scraping frágil | 3 | 2 | 6 | API-first como orden de evaluación; monitor de salud con alertas | B12, B14 | Coordinador | abierto | 2026-09-21 |
| R2 | Anti-bots en algunas webs | 2 | 2 | 4 | Rate limiting, backoff, User-Agent identificable, revisar ToS | B12 | Desarrollador | abierto | 2026-09-21 |
| R3 | Alcance excesivo (wizard/LLM demasiado pronto) | 3 | 3 | 9 | MVP cerrado; wizard solo en F04 y agente en F05 | — | PO | abierto | 2026-09-21 |
| R4 | Envolver herramientas cuesta más que lo que ahorra | 2 | 3 | 6 | Librerías ligeras (ADR-0001); B02 confirmó httpx puro y dejó dlt como plan B de F03 | B02 | Desarrollador | cerrado | 2026-09-23 |
| R5 | MiniCPM insuficiente para las tareas de asistencia | 2 | 1 | 2 | El agente es mejora, no bloqueador del MVP; interfaz LLM intercambiable (DM4) | — | PO | abierto | 2026-09-21 |
| R6 | Capacidad de una sola persona | 3 | 3 | 9 | WIP ≤ 2, fases pequeñas, "Hecho" estricto; indicadores de avance para re-planificar pronto | — | PO | abierto | 2026-09-21 |
| R7 | El proceso del kit consume demasiado tiempo frente al desarrollo (piloto) | 2 | 2 | 4 | Medir minutos de proceso en cada diario; poda al cerrar el piloto | — | PO | abierto | 2026-09-21 |

## Riesgos materializados

| ID | Fecha | Qué pasó | Acción tomada |
|---|---|---|---|
