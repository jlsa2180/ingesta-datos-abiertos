# Reglas propias de este proyecto (para agentes)

Este fichero es del proyecto: el kit no lo toca. Complementa `AGENTS.md` y prevalece si hay conflicto.

- **Proyecto:** ingesta de datos abiertos local-first (ver `docs/proyecto/charter.md`). Paquete `src/ingesta/`.
- **Stack:** Python 3.12+, `uv`, `httpx`, `APScheduler`, SQLite (WAL), DuckDB, FastAPI + Jinja2, `pytest` + `respx` + `hypothesis`, `ruff`.
- **Vocabulario:** usa solo los términos de `docs/proyecto/glosario.md` (origen, ingesta, ejecución, conector…).
- **Reglas de arquitectura:** `nucleo` no toca SQL ni HTTP; `web` solo habla con `nucleo` y `catalogo`; `almacenamiento` es el único que toca SQL; `fuentes` no persiste (lo comprueba `make atlas-check`).
- **Nada en duro:** límites y umbrales en `Configuracion` (NFR6); textos de UI en catálogos i18n (NFR2).
- **Red:** las pruebas nunca llaman a fuentes reales; usa fixtures (`make grabar-fixture FUENTE=<id>` solo con permiso del PO).
- **Piloto del kit en curso** (`docs/proyecto/piloto.md`): al cerrar cada sesión, anota en §Notas del diario qué documentos abriste.
