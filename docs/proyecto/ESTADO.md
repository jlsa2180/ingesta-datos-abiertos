# Estado del proyecto (GENERADO 2026-10-13 — no editar)

> `make estado` lo regenera. Detalle de indicadores: [METRICAS.md](METRICAS.md).

**Fase actual:** F02 — Robustez y salud · **Última versión:** v0.4.0 · **Último diario:** [2026-10-13](diario/2026-10-13.md)

## Tarea autorizada actual (En curso)

- —

## En revisión

- —

## Bloqueadas

- —

## Siguientes en Listo

- **B53** — Monitor persistente de salud de orígenes · prioridad 50

## Hecho pendiente de publicar (`make release V=X.Y.Z`)

- **B14** — Estudiar changedetection.io antes del monitor de salud
- **B50** — Extender la cortesía HTTP por dominio y robots.txt
- **B51** — Política común de reintentos acotados
- **B52** — Detectar cambios estructurales en tablas HTML
- **B56** — Integrar reintentos en conectores y núcleo

## Indicadores clave

| Indicador | Valor |
|---|---|
| Avance F02 (trabajo / tiempo) | 50 % / 24 % |
| Semáforo (SPI) | 🟢 2.05 |
| Fin previsto → previsión | 2026-11-13 → 2026-10-17 (-27 d) |
| Throughput (media 4 sem.) | 8.0 tarjetas/sem |
| Cycle time p50 / p85 | 0 d / 1 d |
| Bloqueadas ahora | 0 |
| Cumplimiento del plan diario (10 días) | 50 % |
| Retrabajo (tarjetas con >1 ronda) | 44 % |
| Defectos abiertos | 1 |
| Riesgos abiertos (altos) | 7 (4) |

## Errores (bloquean `make verificar`)

- ninguno

## Avisos

- ⚠️ diario 2026-09-27: día abierto sin `make fin-dia`
- ⚠️ diario 2026-09-28: día abierto sin `make fin-dia`
- ⚠️ diario 2026-10-03: día abierto sin `make fin-dia`
- ⚠️ rama test/B37-p11-fuentes-reales: 10 días sin integrar (máx. 2); parte la tarjeta o intégrala
- ⚠️ 51 ramas locales ya integradas en main ocupan sitio: `make ramas` las lista, `make ramas LIMPIAR=1` las borra (solo las integradas)

## Siguientes IDs libres

| Tipo | ID |
|---|---|
| Tarjeta | B58 |
| ADR | ADR-0006 |
| Decisión | D12 |
| Objetivo | O4 |
| Criterio de éxito | CE4 |
| NFR | NFR8 |
| Riesgo | R9 |
| Caso de prueba | P20 |
