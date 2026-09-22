# Ingesta de datos abiertos · Mapa del proyecto

> **Fecha:** 2026-09-21 · **Estado:** Fase 0 (cierre) · **Ámbito:** proyecto
> Versión del kit: `.kit-version` · Versión del software: `make estado` · **Piloto del kit en curso:** [piloto.md](piloto.md)

Plataforma local para que personas no técnicas registren fuentes de datos abiertos (APIs, ficheros, tablas web) y el sistema las mantenga sincronizadas, consolidadas y explicadas. Detalle: [charter.md](charter.md).

## Ficheros: qué vive en cada uno

| Fichero | Contenido | Es dueño de… |
|---|---|---|
| [charter.md](charter.md) | Visión, problema, objetivos, MVP, fuera de alcance, CE, NFR, roles | `O`, `CE`, `NFR`, el *qué y porqué* |
| [riesgos.md](riesgos.md) | Registro de riesgos vivo | `R` |
| [definicion-tecnica.md](definicion-tecnica.md) | Decisiones cerradas, stack, arquitectura, datos, bucle local, arranque | `D`, el *cómo* |
| [adr/](adr/) | Decisiones de medio plazo | `ADR-NNNN` |
| [roadmap.md](roadmap.md) | Fases con criterios de salida | `F`, el *cuándo* |
| [tarjetas/](tarjetas/) | Una tarjeta por fichero: brief, estado, revisión, aprobación, cambios | `B`, fuente de verdad del trabajo |
| [backlog.md](backlog.md) | Tablero Kanban (**generado**: `make tablero`) | — |
| [ESTADO.md](ESTADO.md) | Qué toca ahora, indicadores clave, errores y avisos (**generado**: `make estado`) | — |
| `METRICAS.md` | Avance/retraso, flujo, bloqueos, calidad, IA, riesgos (**generado**: `make metricas`) | — |
| `historico/` | Fases cerradas: tarjetas, diarios, cambios, métricas. **No se lee por defecto** | — |
| `diario/` | Un fichero por día: foto de inicio y de cierre, movimientos, plan vs realizado (**generado**: `make inicio-dia` / `make fin-dia`) | jornadas |
| [plan-pruebas.md](plan-pruebas.md) | Alcance, herramientas, casos, datos, criterios por fase, defectos | `P` |
| [CHANGELOG.md](CHANGELOG.md) | Cambios por versión | `vX.Y.Z` |
| [fases/](fases/) | Actas de cierre de fase | evidencia de fases |
| [../atlas/](../atlas/INDEX.md) | Mapa del código: subsistemas, interfaces, flujos, contratos, dependencias, cambios | la arquitectura *real* |
| [glosario.md](glosario.md) | Vocabulario canónico (origen, ingesta, conector…) | términos |
| [inventario-fuentes.md](inventario-fuentes.md) | 17 fuentes; 5 MVP validadas | las fuentes |
| [analisis-mercado.md](analisis-mercado.md) | Competencia y decisiones DM1–DM6 | `DM` |
| [prompt-esqueleto-ui.md](prompt-esqueleto-ui.md) | Boceto de pantallas + prompt del esqueleto estático | diseño de interfaz |
| [operativa-agentes.md](operativa-agentes.md) | Guion del día con los agentes IA y los mensajes que darles | — |
| [prompts/](prompts/) | Prompt de arranque de sesión por rol (incluye el del asistente del PO) | — |
| [piloto.md](piloto.md) | Piloto del kit 1.6.0 (2026-09-22 → 2026-10-05) | — |

## Mapa de contexto por tarea — leer SOLO esto

| Si vas a… | Lee (y nada más) |
|---|---|
| **Implementar** una tarjeta | `AGENTS.md` · la tarjeta (brief) · [atlas](../atlas/INDEX.md) → ficha del subsistema · [definicion-tecnica.md](definicion-tecnica.md) (secciones del brief) · [lineamientos](../proceso/lineamientos-desarrollo.md) |
| **Validar** una tarjeta | la tarjeta + el diff · [lineamientos](../proceso/lineamientos-desarrollo.md) §Revisión |
| **Implementar un conector** | la tarjeta · [inventario-fuentes.md](inventario-fuentes.md) (tu fila) · [glosario.md](glosario.md) |
| **Trabajar la interfaz** | [prompt-esqueleto-ui.md](prompt-esqueleto-ui.md) · tarjetas B18/B23 |
| **Localizar código** | [atlas/INDEX.md](../atlas/INDEX.md) §2 y §3 (nunca el atlas entero) |
| **Preparar** una tarjeta | `make tarjeta T="…"` · [marco](../proceso/marco-trabajo.md) §Protocolo · [roadmap.md](roadmap.md) (fase actual) · [ESTADO.md](ESTADO.md) |
| **Diseñar pruebas** | [plan-pruebas.md](plan-pruebas.md) · [charter.md](charter.md) §Criterios de éxito y §Requisitos no funcionales |
| **Tomar una decisión** | [adr/](adr/) · [plantilla ADR](../plantillas/adr.md) · [definicion-tecnica.md](definicion-tecnica.md) §Decisiones cerradas |
| **Cerrar una fase** | [roadmap.md](roadmap.md) · [plantilla de acta](../plantillas/acta-cierre-fase.md) · [trazabilidad](../proceso/trazabilidad-auditoria.md) §Checklist |
| **Auditar** | este README · [trazabilidad](../proceso/trazabilidad-auditoria.md) · [fases/](fases/) · [CHANGELOG.md](CHANGELOG.md) |
| **Saber en qué vamos** | `make estado` → [ESTADO.md](ESTADO.md) · último fichero de `diario/` |
| **Empezar / terminar la jornada** | `make inicio-dia` / `make fin-dia` |
