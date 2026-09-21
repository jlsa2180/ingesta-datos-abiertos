# Acta de cierre — FNN [Nombre de la fase]

> **Fecha:** AAAA-MM-DD · **Estado:** borrador / aprobada · **Ámbito:** proyecto
> Periodo: AAAA-MM-DD → AAAA-MM-DD · Versión entregada: vX.Y.Z (tag) / — · Relacionado: `roadmap.md` §FNN

<!-- Lo crea `make cierre-fase F=FNN` en proyecto/fases/FNN-acta.md. Una vez aprobada, no se edita. -->

## Criterios de salida

| Criterio (del roadmap) | Cumplido | Evidencia |
|---|---|---|
|  | sí / no / parcial | commit/tag, salida de `make test`, captura, guion ejecutado |

## Criterios de éxito y NFR cerrados

| ID | Resultado medido | Evidencia |
|---|---|---|
| CE1 |  |  |

## Casos de prueba obligatorios (plan-pruebas.md §5)

| Caso | Verifica | Resultado | Evidencia |
|---|---|---|---|
| P… | CE… | pasa / falla |  |

Defectos bloqueantes abiertos: 0 / lista de tarjetas.

## Aceptación manual (guion del PO, plan-pruebas.md §6)

| Paso | Resultado esperado | Resultado obtenido |
|---|---|---|

## Tarjetas

- Hecho: B01, B02 … (movidas a `historico/FNN/tarjetas/`)
- Mapa de cambios: `historico/FNN/cambios.md` · Indicadores congelados: `historico/FNN/metricas.md`
- Pasan a la siguiente fase: B… (motivo)
- Descartadas: B… (motivo)

## Checklist de auditoría

Ver `docs/proceso/trazabilidad-auditoria.md` §Checklist de auditoría:

- [ ] `make verificar` sin errores; avisos revisados
- [ ] Casos obligatorios en *pasa*; 0 defectos bloqueantes
- [ ] `make respaldo` y `make probar-restauracion` ✓ (registro en `respaldo.md`)
- [ ] `riesgos.md` revisado
- [ ] ADRs en estado final
- [ ] `CHANGELOG.md` y tag coinciden

## Indicadores de la fase (de `historico/FNN/metricas.md`)

| Indicador | Valor | Comentario |
|---|---|---|
| SPI final / desvío |  |  |
| Throughput medio |  |  |
| Cycle time p85 |  |  |
| Retrabajo |  |  |
| Defectos abiertos al cierre |  |  |
| Cumplimiento del plan diario |  |  |

## Retrospectiva (media página como máximo)

- **Qué aceleró:**
- **Qué frenó:**
- **Cambios al proceso:** (si afectan al kit → propuesta de nueva versión del kit)

## Decisión

Continuar / re-planificar / aparcar. Siguiente fase: FNN+1.

**Aprobado:** [PO] · AAAA-MM-DD
