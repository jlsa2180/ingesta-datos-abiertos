# Registro de riesgos — Ingesta de datos abiertos

> **Fecha:** 2026-09-21 · **Estado:** vivo · **Ámbito:** proyecto
> Se revisa en cada planificación de fase. Probabilidad (P) e Impacto (I) de 1 (bajo) a 3 (alto); Exposición = P × I. Migrado del charter v1.0 (alta = 3, media = 2, baja = 1).

| ID | Riesgo | P | I | Exp. | Mitigación | Tarjetas | Responsable | Estado | Revisado |
|---|---|---|---|---|---|---|---|---|---|
| R1 | Fuentes sin API / scraping frágil | 3 | 2 | 6 | API-first como orden de evaluación; B12 cubre HTML sencillo; monitor de salud con alertas pendiente en B14/F02. P11 ejercitó una tabla real sin error durante la observación abreviada, pero no demuestra estabilidad prolongada ni cambios de estructura | B12, B14 | Coordinador | abierto | 2026-10-03 |
| R2 | Anti-bots en algunas webs | 2 | 2 | 4 | Rate limiting, `robots.txt` y User-Agent identificable en B12; backoff/alertas pendientes de F02. P11 no encontró bloqueo anti-bot en la ventana abreviada, evidencia insuficiente para cerrar el riesgo | B12, B14 | Desarrollador | abierto | 2026-10-03 |
| R3 | Alcance excesivo (wizard/LLM demasiado pronto) | 3 | 3 | 9 | MVP cerrado; wizard solo en F04 y agente en F05 | — | PO | abierto | 2026-09-21 |
| R4 | Envolver herramientas cuesta más que lo que ahorra | 2 | 3 | 6 | Librerías ligeras (ADR-0001); B02 confirmó httpx puro y dejó dlt como plan B de F03 | B02 | Desarrollador | cerrado | 2026-09-23 |
| R5 | MiniCPM insuficiente para las tareas de asistencia | 2 | 1 | 2 | El agente es mejora, no bloqueador del MVP; interfaz LLM intercambiable (DM4) | — | PO | abierto | 2026-09-21 |
| R6 | Capacidad de una sola persona | 3 | 3 | 9 | WIP ≤ 2, fases pequeñas, "Hecho" estricto; indicadores de avance para re-planificar pronto | — | PO | abierto | 2026-09-21 |
| R7 | El proceso del kit consume demasiado tiempo frente al desarrollo (piloto) | 2 | 2 | 4 | Medir minutos de proceso en cada diario; poda al cerrar el piloto | — | PO | abierto | 2026-09-21 |
| R8 | El equipo anfitrión duerme o se suspende y omite ejecuciones programadas | 3 | 3 | 9 | No depender de un portátil despierto para observaciones prolongadas; ejecutar en host siempre activo y monitorizar *misfires*/cadencia con alerta en F02 | B14 | PO + Desarrollador | abierto | 2026-10-03 |

## Riesgos materializados

| ID | Fecha | Qué pasó | Acción tomada |
|---|---|---|---|
| R8 | 2026-09-29–2026-10-02 | P11 registró solo 21 de 72 intervalos horarios por origen: 51 quedaron sin ejecución por periodos de sueño del equipo anfitrión, pese a `caffeinate -is` | Evidencia conservada sin reinterpretarla; P11 queda `pasa con observaciones`. Para la siguiente observación se exige host siempre activo y vigilancia de cadencia/alertas en F02 |
