# ADR-0003 — Almacenamiento: SQLite por defecto + exportación CSV

- **Fecha:** 2026-09-16
- **Estado:** aceptada

## Contexto

El dueño pide flexibilidad: base de datos interna SQLite, base de datos personalizada (local o remota) o exportación a ficheros planos CSV. El MVP debe ser local-first y sin infraestructura; la Fase 3 (escala, cientos/miles de fuentes) necesitará más músculo.

## Opciones consideradas

- **A. SQLite por defecto + exportación CSV** — cero infraestructura, encaja con local-first, WAL resuelve la concurrencia razonable / contras: límites si hay cientos de ingestas escribiendo a la vez.
- **B. Abstracción de repositorio con conectores (SQLite, Postgres, CSV) desde el día 1** — flexibilidad total / contras: sobrecosto inicial y riesgo de diseñar mal la abstracción antes de conocer el uso real.
- **C. CSV plano como formato canónico + índice SQLite** — portabilidad máxima / contras: consultas y actualizaciones lentas a escala.

## Decisión

**Opción A: SQLite (modo WAL) como almacenamiento por defecto y exportación CSV como requisito del MVP.** Se define una **interfaz de persistencia propia mínima** (no directamente acoplada a SQLite) que deje abierta la evolución hacia la opción B en la Fase 3, cuando la prueba de carga dé datos reales para diseñarla bien.

## Consecuencias

- El modelo de datos del catálogo (tarjeta B07) se diseña contra la interfaz de persistencia, no contra SQLite directamente.
- DuckDB actúa como capa de consulta/export sobre los datos consolidados (no sustituye a SQLite como almacén operativo).
- La prueba de carga de la Fase 3 (~200 orígenes simulados) es el momento de validar o revisar esta decisión.
