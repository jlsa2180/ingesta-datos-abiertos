# ADR-0001 — Enfoque de herramientas: librerías ligeras, sin plataformas

- **Fecha:** 2026-09-16
- **Estado:** aceptada

## Contexto

La plataforma necesita: ingesta programada de cientos/miles de fuentes, conectores variados (APIs, CKAN, ficheros, scraping), detección de cambios y monitor de salud. Existen herramientas maduras para partes de eso (Airbyte para conectores, Dagster/Prefect/Windmill para orquestación, Scrapy/Playwright para scraping), pero el requisito diferencial es una **interfaz propia, trivial para usuarios no técnicos**, que oculte por completo la herramienta subyacente. El riesgo es doble: envolver puede costar más que construir lo mínimo, y construir desde cero puede costar más de lo que una persona puede mantener. El PO pidió definir todo antes de desarrollar, por lo que se decide con criterio documental y la validación práctica se difiere al inicio del desarrollo.

## Opciones consideradas

- **A. Construir desde cero** — control total y stack ligero local-first / contras: reimplementar scheduler, reintentos, cola y cada conector.
- **B. Envolver Airbyte** — cientos de conectores ya hechos / contras: plataforma pesada (Docker, varios servicios) para un producto local-first, y su modelo de configuración difícil de ocultar tras una UI propia.
- **C. Orquestador ligero (Dagster/Prefect/Windmill) + conectores propios** — scheduler robusto y observable / contras: dependencias pesadas y curva de aprendizaje de su modelo.
- **D. Híbrido de librerías (no plataformas)** — APScheduler + httpx + DuckDB/pandas, Scrapy/Playwright solo donde se justifique.

## Decisión

**Opción D: librerías ligeras ensambladas.** Encaja con el local-first (sin Docker ni servicios que instalar), da control total sobre la experiencia que verá el usuario no técnico y mantiene el mantenimiento al alcance de una persona. Como el PO quiere la definición cerrada antes de desarrollar, la validación práctica (PoC breve de media jornada con 2–3 ingestas simuladas, tarjeta B02) se ejecutará **en la carpeta del proyecto al iniciar el desarrollo**, no como bloqueo previo. Las opciones B/C quedan como plan B si la Fase 3 (escala) muestra límites.

## Consecuencias

- Conectores, reintentos, cola y monitor de salud son propios desde el día 1: más control, más responsabilidad.
- Peso mínimo real: instalar y correr en local sin contenedores.
- Punto de re-evaluación obligatorio: prueba de carga de la Fase 3 (~200 orígenes simulados).
