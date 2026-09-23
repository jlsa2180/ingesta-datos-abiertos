# Acta de cierre — F00 Definición y decisiones

> **Fecha:** 2026-09-23 · **Estado:** borrador pendiente de aprobación del PO · **Ámbito:** proyecto
> Periodo: 2026-09-16 → 2026-09-23 · Versión entregada: — (F00 no publica producto) · Relacionado: `roadmap.md` §F00

<!-- Lo crea `make cierre-fase F=F00` en proyecto/fases/F00-acta.md. Una vez aprobada, no se edita. -->

## Criterios de salida

| Criterio (del roadmap) | Cumplido | Evidencia |
|---|---|---|
| ADRs aceptados o reabiertos según la PoC | sí | ADR-0001 a ADR-0005 aceptados; B02 registra un veredicto favorable separado para ADR-0001, ADR-0002, ADR-0003 y ADR-0005 |
| Documentos del kit aprobados | sí | B01, B04–B08 y B11 ratificadas por el PO; migración documental integrada en `main` |
| PoC B02 validada antes del código de producto | sí | B02, dos rondas de revisión; último veredicto `APROBADO`; aprobación del PO en `ee14c5e` |
| Portero sin errores | sí | `make verificar`: 0 errores; avisos CE1, CE3 y NFR3 corresponden a fases posteriores |
| Acta F00 aprobada | pendiente | requiere firma del PO en esta acta y fusión de la PR de cierre |

## Criterios de éxito y NFR cerrados

| ID | Resultado medido | Evidencia |
|---|---|---|
| — | F00 no cierra criterios de éxito ni NFR | `roadmap.md` §Resumen y §F00 |

## Casos de prueba obligatorios (plan-pruebas.md §5)

| Caso | Verifica | Resultado | Evidencia |
|---|---|---|---|
| — | F00 no tiene casos obligatorios | no aplica | `plan-pruebas.md` §5; B02 aporta evidencia experimental propia |

Defectos bloqueantes abiertos: 0.

## Aceptación manual (guion del PO, plan-pruebas.md §6)

| Paso | Resultado esperado | Resultado obtenido |
|---|---|---|
| Revisión del paquete de definición y la PoC | Decisiones suficientes para comenzar F01 | Conforme; B02 aprobada por el PO el 2026-09-23 |

## Tarjetas

- Hecho: B01, B02, B04, B05, B06, B07, B08, B11 (movidas a `historico/F00/tarjetas/`)
- Mapa de cambios: `historico/F00/cambios.md` · Indicadores congelados: `historico/F00/metricas.md`
- Pasan a la siguiente fase: ninguna; las tarjetas F01 ya estaban asignadas a F01
- Descartadas: ninguna

## Checklist de auditoría

Ver `docs/proceso/trazabilidad-auditoria.md` §Checklist de auditoría:

- [x] `make verificar` sin errores; avisos revisados
- [x] Casos obligatorios en *pasa*; 0 defectos bloqueantes (sin casos obligatorios en F00)
- [x] `make respaldo` y `make probar-restauracion` ✓ (`respaldo.md`, restauración de `f52810f` desde `origin`)
- [x] `riesgos.md` revisado; R4 cerrado por B02, los demás continúan abiertos
- [x] ADRs en estado final; ADR-0001 a ADR-0005 aceptados
- [x] `CHANGELOG.md` y tag coinciden (no aplica: F00 no entrega versión ni tag)

## Indicadores de la fase (de `historico/F00/metricas.md`)

| Indicador | Valor | Comentario |
|---|---|---|
| SPI final / desvío | 1,00 / +0 días | F00 terminó en la fecha prevista |
| Throughput medio | 1,8 tarjetas/semana | Incluye trabajo migrado del portafolio v1.0 |
| Cycle time p85 | 2 días | Siete tarjetas migradas y B02 ejecutada durante el piloto |
| Retrabajo | 12 % | B02 necesitó dos rondas; las otras siete, una |
| Defectos abiertos al cierre | 0 | Sin defectos registrados |
| Cumplimiento del plan diario | 33 % (1/3) | Se terminó B02; B19 y B21 pasan al plan de F01 |

## Retrospectiva (media página como máximo)

- **Qué aceleró:** decisiones previas recuperadas del portafolio v1.0, briefs verificables antes de implementar y separación de roles entre GLM, Claude, GPT y PO.
- **Qué frenó:** transferir documentación desde una rama PoC que nunca se fusiona; la primera prueba de concurrencia WAL no aislaba correctamente la ventana observada y exigió una segunda ronda.
- **Cambios al proceso:** una PoC no fusionable necesita desde el inicio una ruta explícita para trasladar sus conclusiones documentales; `make aprobar` debe evitar sugerir que `main` se fusione consigo misma cuando la rama de la tarjeta es no fusionable.

## Decisión

Propuesta: continuar con F01 — MVP núcleo de ingesta. Primer orden: B19 → B21 → B20.

**Aprobado:** pendiente del PO
