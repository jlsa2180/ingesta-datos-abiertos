# Indicadores del proyecto

> **Fecha:** 2026-09-21 · **Estado:** activo · **Ámbito:** todos los proyectos

Se calculan solos a partir de las tarjetas, el roadmap, el plan de pruebas, los riesgos y los diarios (`make metricas` → `proyecto/METRICAS.md`; resumen en `ESTADO.md` y en cada inicio de día). **No se introducen datos a mano**: si un indicador sale vacío, falta un dato en su fuente (tabla de abajo).

## Avance y retraso (por fase)

| Indicador | Cálculo | Fuente | Lectura |
|---|---|---|---|
| **Avance de trabajo** | tarjetas Hecho / tarjetas de la fase (sin Descartadas) | tarjetas `FASE`, `ESTADO` | cuánto está terminado |
| **Avance de tiempo** | días transcurridos / (Fin previsto − Inicio) | roadmap §Resumen | cuánto plazo se ha consumido |
| **SPI** (índice de cumplimiento) | avance de trabajo / avance de tiempo | los dos anteriores | 1 = en plan · < 1 = retraso · > 1 = adelanto |
| **Semáforo** | 🟢 SPI ≥ 0,95 · 🟡 ≥ 0,80 · 🔴 < 0,80 | `semaforo_spi` en config | 🔴 → re-planificar o recortar alcance |
| **Previsión de fin** | hoy + tarjetas restantes / throughput medio | flujo | fecha probable al ritmo real |
| **Desvío** | previsión − Fin previsto (días) | — | + = retraso esperado |

El avance cuenta tarjetas, no esfuerzo: funciona si las tarjetas son de tamaño parecido (regla: ninguna rama dura más de `dias_max_rama`). Si una tarjeta es mucho mayor que el resto, se parte.

## Flujo

| Indicador | Cálculo | Lectura |
|---|---|---|
| **Lead time** p50 / p85 | CIERRE − CREADA | cuánto espera quien pide algo |
| **Cycle time** p50 / p85 | CIERRE − INICIO | cuánto se tarda en hacerlo; **p85 sirve para prometer plazos** ("el 85 % sale en ≤ N días") |
| **Throughput** | tarjetas cerradas por semana (últimas `semanas_throughput`) | capacidad real del equipo |
| **WIP medio** | media de En curso + En revisión en las fotos de los diarios | > límite WIP = multitarea |

## Bloqueos y plan diario

| Indicador | Cálculo | Lectura |
|---|---|---|
| **Días bloqueada** por tarjeta | días en que aparece Bloqueada en los diarios | dependencias externas que frenan |
| **Cumplimiento del plan diario** | ✅ / tarjetas planificadas (últimos 10 diarios) | < 60 % sostenido = se planifica de más o hay interrupciones |

## Calidad

| Indicador | Cálculo | Lectura |
|---|---|---|
| **Retrabajo** | tarjetas Hecho con > 1 ronda de revisión (más de un veredicto antes del VISTO BUENO) / tarjetas Hecho | calidad de la primera entrega |
| **Rondas medias** | veredictos en §Revisión por tarjeta | ídem |
| **Defectos** abiertos / cerrados | tarjetas `TIPO: defecto` | deuda de calidad |
| **Casos de prueba por estado** | columna Estado de `plan-pruebas.md` §4 | cobertura de verificación |

## Por implementador (persona o modelo de IA)

Agrupa por el campo `MODELO` de la tarjeta: tarjetas, rondas medias, retrabajo y cycle time p50. Es la evidencia para decidir **qué IA usar para qué tipo de tarjeta**. Se compara con al menos 5 tarjetas por modelo; con menos es anecdótico.

## Riesgos

Riesgos abiertos, riesgos altos (P × I ≥ 6) y exposición total (suma de P × I) de `riesgos.md`.

## Cómo se usan

| Momento | Qué mirar | Acción si va mal |
|---|---|---|
| Inicio del día | Resumen en el diario | Ajustar el plan del día |
| Semanal (opcional) | `METRICAS.md` completo | Revisar bloqueos y WIP |
| Cierre de fase | `historico/FNN/metricas.md` (foto congelada) + acta | Re-planificar la siguiente fase con el throughput real, no con estimaciones |
| Semáforo 🔴 | SPI y previsión | Recortar alcance, mover tarjetas a la siguiente fase o mover la fecha (anotado en el acta) |

Regla: **los indicadores sirven para decidir, no para evaluar personas**. Si se usan para presionar, se falsean (partir tarjetas artificialmente, aprobar sin revisar…).
