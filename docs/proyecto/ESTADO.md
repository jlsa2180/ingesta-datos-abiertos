# Estado del proyecto (GENERADO 2026-09-24 — no editar)

> `make estado` lo regenera. Detalle de indicadores: [METRICAS.md](METRICAS.md).

**Fase actual:** F01 — MVP núcleo de ingesta · **Última versión:** — · **Último diario:** [2026-09-24](diario/2026-09-24.md)

## Tarea autorizada actual (En curso)

- —

## En revisión

- —

## Bloqueadas

- —

## Siguientes en Listo

- —

## Hecho pendiente de publicar (`make release V=X.Y.Z`)

- **B19** — Esqueleto del repo: pyproject, módulos vacíos y helpers de prueba
- **B21** — Almacenamiento: plano de control SQLite + destinos por origen (SQLite interna y CSV)
- **B29** — Refactorizar repositorio de almacenamiento antes de B20
- **B20** — Núcleo: ejecución de una ingesta y detección de cambios por hash
- **B30** — Historial auditable de cambios en rutas de extracción
- **B09** — Conector: API JSON genérica con configuración declarativa
- **B13** — Conector: descarga de ficheros CSV/Excel
- **B22** — Scheduler por origen con configuración parametrizable

## Indicadores clave

| Indicador | Valor |
|---|---|
| Avance F01 (trabajo / tiempo) | 44 % / 2 % |
| Semáforo (SPI) | 🟢 18.67 |
| Fin previsto → previsión | 2026-11-04 → 2026-11-03 (-1 d) |
| Throughput (media 4 sem.) | 1.8 tarjetas/sem |
| Cycle time p50 / p85 | 0 d / 1 d |
| Bloqueadas ahora | 0 |
| Cumplimiento del plan diario (10 días) | 60 % |
| Retrabajo (tarjetas con >1 ronda) | 44 % |
| Defectos abiertos | 0 |
| Riesgos abiertos (altos) | 6 (3) |

## Errores (bloquean `make verificar`)

- ninguno

## Avisos

- ⚠️ CE1: ninguna tarjeta lo cubre
- ⚠️ CE3: ninguna tarjeta lo cubre
- ⚠️ NFR3: ninguna tarjeta lo cubre
- ⚠️ 15 commit(s) de main sin respaldar en 'origin': `make respaldo`

## Siguientes IDs libres

| Tipo | ID |
|---|---|
| Tarjeta | B31 |
| ADR | ADR-0006 |
| Decisión | D12 |
| Objetivo | O4 |
| Criterio de éxito | CE4 |
| NFR | NFR8 |
| Riesgo | R8 |
| Caso de prueba | P14 |
