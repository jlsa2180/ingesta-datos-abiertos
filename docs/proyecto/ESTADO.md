# Estado del proyecto (GENERADO 2026-09-21 — no editar)

> `make estado` lo regenera. Detalle de indicadores: [METRICAS.md](METRICAS.md).

**Fase actual:** F00 — Definición y decisiones · **Última versión:** — · **Último diario:** —

## Tarea autorizada actual (En curso)

- —

## En revisión

- —

## Bloqueadas

- —

## Siguientes en Listo

- **B02** — PoC del núcleo: httpx + APScheduler + SQLite (y dlt) · prioridad 1
- **B19** — Esqueleto del repo: pyproject, módulos vacíos y helpers de prueba · prioridad 2
- **B21** — Almacenamiento: repositorio SQLite (WAL) + exportación CSV · prioridad 3
- **B20** — Núcleo: ejecución de una ingesta y detección de cambios por hash · prioridad 4
- **B09** — Conector: API JSON genérica con configuración declarativa · prioridad 5

## Hecho pendiente de publicar (`make release V=X.Y.Z`)

- **B01** — Inventario de fuentes abiertas prioritarias
- **B04** — ADR-0001: enfoque de herramientas
- **B05** — ADR-0002: stack/lenguaje
- **B06** — ADR-0003: abstracción de almacenamiento
- **B07** — Modelo de datos del catálogo
- **B08** — Boceto del flujo 'registrar origen' en la web local
- **B11** — Definición técnica completa

## Indicadores clave

| Indicador | Valor |
|---|---|
| Avance F00 (trabajo / tiempo) | 88 % / 71 % |
| Semáforo (SPI) | 🟢 1.22 |
| Fin previsto → previsión | 2026-09-23 → 2026-09-25 (+2 d) |
| Throughput (media 4 sem.) | 1.8 tarjetas/sem |
| Cycle time p50 / p85 | 0 d / 2 d |
| Bloqueadas ahora | 0 |
| Cumplimiento del plan diario (10 días) | — |
| Retrabajo (tarjetas con >1 ronda) | 0 % |
| Defectos abiertos | 0 |
| Riesgos abiertos (altos) | 7 (4) |

## Errores (bloquean `make verificar`)

- ❌ B01: Hecho sin APROBADO (PO · fecha · commit)
- ❌ B04: Hecho sin APROBADO (PO · fecha · commit)
- ❌ B05: Hecho sin APROBADO (PO · fecha · commit)
- ❌ B06: Hecho sin APROBADO (PO · fecha · commit)
- ❌ B07: Hecho sin APROBADO (PO · fecha · commit)
- ❌ B08: Hecho sin APROBADO (PO · fecha · commit)
- ❌ B11: Hecho sin APROBADO (PO · fecha · commit)

## Avisos

- ⚠️ CE1: ninguna tarjeta lo cubre
- ⚠️ CE3: ninguna tarjeta lo cubre
- ⚠️ NFR3: ninguna tarjeta lo cubre
- ⚠️ respaldo_remotos vacío: el repo no tiene copia fuera de este equipo (`make respaldo`)

## Siguientes IDs libres

| Tipo | ID |
|---|---|
| Tarjeta | B27 |
| ADR | ADR-0005 |
| Decisión | D11 |
| Objetivo | O4 |
| Criterio de éxito | CE4 |
| NFR | NFR8 |
| Riesgo | R8 |
| Caso de prueba | P13 |
