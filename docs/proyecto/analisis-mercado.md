# Análisis de mercado y competencia — 001 Ingesta de datos abiertos

> **Fecha:** 2026-09-18 · **Estado:** aprobado · **Ámbito:** proyecto (documento opcional, migrado del portafolio v1.0)
> Fecha: 2026-09-18 · Origen: pregunta del PO sobre alternativas comerciales · Este documento registra el análisis y las decisiones adoptadas a partir de él.

## Panorama por categorías

| Categoría | Herramientas | Modelo | Qué hacen bien | Por qué no cubren nuestro hueco |
|---|---|---|---|---|
| Scraping no-code | Browse AI (~$19–249/mes), Octoparse (~$99–199/mes), ParseHub, DataMiner | Cloud, suscripción | UX "apunta y extrae"; Browse AI incluye monitorización de cambios | Cloud (los datos pasan por sus servidores), sin consolidación en BD propia, sin catálogo, sin foco open data |
| Plataformas de scraping | Apify, Bright Data | Cloud, por uso | Ecosistema de scrapers, escala, anti-bots | Orientadas a desarrolladores; sobrecarga técnica |
| Pipelines de datos gestionados | Fivetran, Stitch, Hevo, Estuary | Cloud, por volumen | Conectores gestionados fiables | Sin scraping; cloud-first; coste por fila |
| Plataformas de conectores | Airbyte | Open source + cloud | Amplitud (550+ conectores) | Pesadas (Docker/K8s); contradicen el local-first (descartadas en ADR-0001) |
| Librerías de ingesta | dlt, Meltano/Singer | Open source | Pipelines declarativos, inferencia y evolución de esquema, cero infraestructura | Son componentes, no producto: sin UX para no técnicos. **Complementarias, no competencia** |
| Monitorización de cambios | changedetection.io (open source, self-hosted), Visualping, Distill | Gratis/open / suscripción | Vigilancia de páginas con snapshots y alertas | Solo detectan cambios; no extraen a una base consolidada ni gestionan catálogo |
| Scraping con IA (ola 2025–2026) | Firecrawl, ScrapeGraphAI (open source, soporta modelos locales), AgentQL | Open source + cloud | "Describe qué extraer"; selectores auto-reparables | No gestionan programación a escala, catálogo ni consolidación; coste/latencia de LLM por ejecución |
| Nicho open data | CKAN + ckanext-harvest, Socrata, OpenDataSoft | Open source / SaaS | Agregación de metadatos entre portales | Son para **operadores de portales**, no para consumidores que consolidan datos en su propia base |

## Lectura estratégica

- **El hueco es real**: nadie combina registro no técnico + 3 vías de ingesta (API/scraping/ficheros) + programación + detección de cambios + consolidación en base propia + catálogo/base de conocimiento + local-first con LLM local.
- **Competidor más cercano en UX**: Browse AI (robots + monitorización), pero cloud y por suscripción — lo contrario de nuestra apuesta local-first.
- **Diferenciadores defendibles**: privacidad (los datos no salen de tu máquina), coste (licencia por escala de uso frente a suscripciones mensuales), conectores específicos de open data (descubrimiento CKAN) y la base de conocimiento como producto.
- **Amenaza**: la ola de scraping-con-IA avanza hacia "describe qué quieres y lo extraigo"; la ventana de oportunidad es ahora — y esa ola también es aprovechable (ScrapeGraphAI funciona con modelos locales y puede ser componente nuestro).
- **Cuña de entrada**: no competir en amplitud de conectores; ganar por vertical (open data) con el conector CKAN + la experiencia no técnica.

## Decisiones adoptadas (2026-09-18)

| # | Decisión | Estado |
|---|---|---|
| DM1 | Evaluar `dlt` en el PoC B02 como alternativa a conectores httpx a mano | Adoptada → tarjeta [B02](backlog.md) |
| DM2 | Foco en el diferenciador (CKAN + UX no técnico), sin competir en amplitud de conectores | Adoptada (estrategia de producto) |
| DM3 | Estudiar changedetection.io antes de diseñar el monitor de salud | Anotada → tarjeta [B14](backlog.md) (Fase 2) |
| DM4 | Interfaz de LLM abstracta e intercambiable (Ollama / llama.cpp / LM Studio) desde el diseño | Adoptada → [definición técnica](definicion-tecnica.md) (Fase 5) |
| DM5 | Comercialización clásica por escala de uso: **personal hasta 20 fuentes, empresarial más de 20**, con las mismas features en ambas (sin dividir por pago) | Adoptada → [ADR-0004](adr/0004-modelo-de-comercializacion.md) y roadmap Fase 6 |
| DM6 | La IA ayuda a la *configuración*, no es el motor de cada ejecución (coste/latencia a escala) | Adoptada (ya estaba en la definición; se confirma) |

## Fuentes

- [Octoparse — 7 Best Browse AI Alternatives](https://www.octoparse.com)
- [Browse AI](https://browse.ai)
- [Bruin — dlt Alternatives (dlt vs Airbyte vs Sling vs Meltano vs Fivetran)](https://getbruin.com)
- [Leolytix — Meltano vs Airbyte vs dlt](https://www.leolytixco.com)
- [dltHub — benchmarks self-hosted](https://dlthub.com)
- [Airbyte — comparativa con dltHub](https://airbyte.com)
- [Kestra — custom connectors](https://kestra.io)
- [CKAN — open-source data portal software](https://casrai.org)
- [Data.gov / CKAN (resources.data.gov)](https://resources.data.gov)
- [Open Government Data Toolkit — World Bank](https://opendatatoolkit.worldbank.org)
- [mjanez/ckan-ogc — harvesters Docker](https://github.com)
