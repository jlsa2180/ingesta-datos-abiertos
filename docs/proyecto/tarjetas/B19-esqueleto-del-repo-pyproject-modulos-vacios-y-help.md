# B19 — Esqueleto del repo: pyproject, módulos vacíos y helpers de prueba

ESTADO: En revisión
TIPO: tecnica
FASE: F01
PRIORIDAD: 2
CUBRE: —
PRUEBAS: —
RESPONSABLE: Desarrollador
MODELO: GLM 5.3 Flash
CREADA: 2026-09-21
INICIO: 2026-09-23
CIERRE: —
RAMA: feat/B19-esqueleto-repo
BLOQUEO: —
APROBADO: —
VERSION: —

<!--
ESTADO: Backlog | Listo | En curso | En revisión | Bloqueada | Hecho | Descartada
TIPO: funcionalidad | defecto | tecnica | docs   (los defectos cuentan en los indicadores de calidad)
PRIORIDAD: número; menor = antes
CUBRE: O/CE/NFR/R del charter y riesgos (p. ej. "O1, NFR2"), o "—" si es técnica
PRUEBAS: casos P del plan de pruebas que esta tarjeta crea o debe pasar
MODELO: quién implementó — persona o IA con versión (p. ej. "GLM 5.3 Flash"); obligatorio desde En revisión
BLOQUEO: motivo · desde AAAA-MM-DD
APROBADO: PO · AAAA-MM-DD   (lo escribe el PO en un commit suyo: make verificar comprueba el autor)
VERSION: la rellena `make release`
-->

## Brief

- **Objetivo:** Dejar el repositorio listo para desarrollar con estructura de módulos, dependencias bloqueadas, bucle local y helpers de prueba
- **Contexto:** depende del cierre de B02/F00 · `definicion-tecnica.md` §Stack concreto y §Arquitectura · `plan-pruebas.md` §2 y §3 · `atlas.config.json`
- **Ficheros:** pyproject.toml, uv.lock, src/ingesta/*/__init__.py, tests/conftest.py, tests/fixtures/, Makefile (comandos reales)
- **Criterios de aceptación:**
  1. `pyproject.toml` declara Python 3.12+, dependencias del stack y grupos de desarrollo; `uv.lock` queda sincronizado y ruff configurado
  2. existen los paquetes vacíos `fuentes`, `nucleo`, `almacenamiento`, `catalogo`, `web` y `config`, cada uno con una descripción breve que respeta las fronteras de `AGENTS.proyecto.md`
  3. `tests/conftest.py` ofrece reloj inyectable y soporte `respx`; cada una de las cinco fuentes MVP tiene un directorio de fixture versionable o un marcador documentado si su captura requiere permiso del PO
  4. `make setup`, `make lint`, `make test-rapido`, `make test` y `make verificar` ejecutan comandos reales y terminan en verde desde un clon limpio; hay al menos un test de humo
  5. `make atlas` y `make atlas-check` terminan en verde, sin rutas nuevas fuera de subsistema
- **No-objetivos:** no implementar lógica de producto ni conectores; no llamar a fuentes reales ni grabar fixtures sin permiso del PO
- **Cómo probar:** desde un clon limpio, ejecutar `make setup && make lint test-rapido && make test && make atlas-check && make verificar`

## Revisión

<!-- Plantilla C (la rellena el Validador). Una ronda = un bloque; si hay CAMBIOS, la siguiente ronda AÑADE otro bloque
     debajo (no se borra el anterior): así se mide el retrabajo. -->

```
Ronda 1 · Revisor: Validador · Claude Sonnet 5   Modo: ligera   Commit/rama revisada: 1b954c6 (feat/B19-esqueleto-repo)
Verificación: make verificar test → verde (0 errores, 3 avisos preexistentes CE1/CE3/NFR3, ya reflejados en ESTADO.md; 9 tests pasan)
Criterios de la tarjeta: cumplidos (1-5)
Checklist de lineamientos: ✓ 1-8
Hallazgos: Ninguno
Veredicto: sin bloqueantes
```

## Cambios

<!-- Lo que irá al CHANGELOG al publicar (make release). Tipos: Añadido, Cambiado, Corregido, Eliminado, Seguridad.
     Si no hay nada visible para el usuario, escribe "- sin cambios visibles". -->

- Añadido: `pyproject.toml` (Python ≥ 3.12; httpx, APScheduler, DuckDB, FastAPI, Jinja2, uvicorn, selectolax; grupo dev con pytest, pytest-cov, respx, hypothesis, ruff y pre-commit) y `uv.lock` sincronizado; ruff configurado (línea 100, py312, reglas E/F/I/UP/B/SIM).
- Añadido: paquetes `src/ingesta/{fuentes,nucleo,almacenamiento,catalogo,web,config}` vacíos, con descripción breve que fija su frontera; `tests/conftest.py` con reloj inyectable (`RelojFalso`) y soporte respx (`respx_mock`); test de humo (imports de los 6 subsistemas, reloj y HTTP simulado sin red); directorios de fixture marcados para las 5 fuentes MVP (worldbank, hdx, nyc_socrata, owid_csv, wikipedia_tabla).
- Cambiado: `Makefile` con comandos reales (sin guardas SIN_PY) y `setup` que usa `uv run pre-commit` para funcionar en clon limpio.
- Impacto en comportamiento: `make setup && make lint test-rapido && make test && make atlas-check && make verificar` termina en verde desde un clon limpio (verificado en /tmp); sin lógica de producto.
- Atlas actualizado: generado (ARCHIVOS/RESUMEN/DEPENDENCIAS-INTERNAS con el esqueleto) · INTERFACES, CONTRATOS y fichas de subsistema: ninguno (llegan con B09/B20/B21/B22/B23).

## Notas

<!-- Diario breve con fecha: qué avancé · qué bloquea · qué sigue. -->

- 2026-09-21 · Nueva en la migración: el checklist de arranque v1.0 no tenía tarjeta.
- 2026-09-23 · Decisiones: APScheduler acotado a 3.x (la v4 sigue en beta; migrar sería otra tarjeta); scraping con selectolax (el stack admite "selectolax o BeautifulSoup"); `scripts/` (kit) y `poc/` (desechable) excluidos de ruff; las 5 fixtures quedan como marcador documentado porque grabarlas exige permiso del PO. `make verificar` en clon limpio: 0 errores, 3 avisos previos (CE1/CE3/NFR3, ya visibles en ESTADO.md). Sigue: revisión del Validador y aprobación del PO.
