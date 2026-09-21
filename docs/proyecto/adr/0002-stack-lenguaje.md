# ADR-0002 — Lenguaje y stack: Python

- **Fecha:** 2026-09-16
- **Estado:** aceptada

## Contexto

El núcleo del producto es ingesta de datos: HTTP, APIs, ficheros, scraping puntual, scheduling y persistencia. La interfaz del MVP será una web local sencilla y en la Fase 5 se sumará un agente LLM local (MiniCPM). El desarrollador principal es un agente IA, lo que favorece stacks muy documentados y con convenciones establecidas.

## Opciones consideradas

- **A. Python** — ecosistema dominante en datos y scraping (httpx, Scrapy, Playwright, pandas/DuckDB, APScheduler); FastAPI cubre la web local en el mismo lenguaje; máxima documentación para agentes IA / contras: rendimiento y empaquetado de apps de escritorio más incómodo.
- **B. TypeScript/Node** — un solo lenguaje si la UI manda (Tauri/Electron) / contras: ecosistema de scraping y datos claramente más débil.
- **C. Híbrido: núcleo Python + UI Tauri/TypeScript** — lo mejor de cada mundo en fases tardías / contras: dos stacks que mantener siendo una sola persona.

## Decisión

**Opción A: Python 3.12+.** Un solo lenguaje para núcleo y web local (FastAPI + Jinja2 + HTML mínimo, sin build de frontend), el mejor ecosistema para el problema real (ingesta de datos) y la mayor abundancia de documentación para los agentes del equipo.

Stack fijado: `uv` (proyecto/lockfile), `httpx` (HTTP), `APScheduler` (programación), `DuckDB` (+pandas si hace falta) para datos y export, `FastAPI`+`Jinja2` (web local), `pytest`+`respx` (tests), `ruff` (lint/format), GitHub Actions (CI).

## Consecuencias

- El empaquetado como app de escritorio no es objetivo: la interfaz corre en el navegador contra un servidor local.
- Si en la Fase 4 la UI exigiera más, se re-evalúa el híbrido (C); el núcleo debe exponer una API local limpia desde el MVP para no cerrar esa puerta.
