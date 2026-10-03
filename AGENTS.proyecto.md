# Reglas propias de este proyecto (para agentes)

Este fichero es del proyecto: el kit no lo toca. Complementa `AGENTS.md` y prevalece si hay conflicto.

- **Proyecto:** ingesta de datos abiertos local-first (ver `docs/proyecto/charter.md`). Paquete `src/ingesta/`.
- **Stack:** Python 3.12+, `uv`, `httpx`, `APScheduler`, SQLite (WAL), DuckDB, FastAPI + Jinja2, `pytest` + `respx` + `hypothesis`, `ruff`.
- **Vocabulario:** usa solo los términos de `docs/proyecto/glosario.md` (origen, ingesta, ejecución, conector…).
- **Reglas de arquitectura:** `nucleo` no toca SQL ni HTTP; `web` solo habla con `nucleo` y `catalogo`; `almacenamiento` es el único que toca SQL; `fuentes` no persiste (lo comprueba `make atlas-check`).
- **Nada en duro:** límites y umbrales en `Configuracion` (NFR6); textos de UI en catálogos i18n (NFR2).
- **Red:** las pruebas nunca llaman a fuentes reales; usa fixtures (`make grabar-fixture FUENTE=<id>` solo con permiso del PO).
- **Piloto del kit en curso** (`docs/proyecto/piloto.md`): al cerrar cada sesión, anota en §Notas del diario qué documentos abriste.

## Directivas del Asistente del PO para relevo entre agentes

- Para cada tarjeta, el PO aprueba la **secuencia de envíos** al Coordinador, Desarrollador y Validador que corresponda. Esa aprobación no equivale a aprobar la tarjeta, fusionarla, publicarla ni cerrar una fase.
- **Antes de cada envío**, el Asistente del PO muestra al PO el destinatario, el modelo concreto que se usará y el prompt que enviará. Espera su confirmación para ese envío; el PO puede cambiar el modelo según la disponibilidad de uso. No presupone que el modelo del envío anterior siga disponible o autorizado.
- Tras la confirmación, el Asistente del PO puede enviar directamente el prompt al Desarrollador mediante la herramienta disponible para GLM (por ejemplo, `zcode`) y al Validador mediante la herramienta disponible para Claude (por ejemplo, `claude`). Comprueba que el modelo solicitado esté disponible antes de ejecutarlo; si no lo está, consulta al PO y no lo sustituye silenciosamente.
- Puede encargar al Coordinador la preparación de tarjetas como subagente, también tras mostrar destinatario, modelo y prompt y recibir confirmación para ese envío.
- Al terminar cada etapa, comunica al PO un resumen de lo desarrollado o preparado, las pruebas ejecutadas, los hallazgos y el estado de la rama. Ante `CAMBIOS`, prepara el siguiente relevo sin dar por aprobada la tarjeta; ante `VISTO BUENO`, solicita la decisión explícita del PO antes de escribir `APROBADO`, fusionar o cerrar.
