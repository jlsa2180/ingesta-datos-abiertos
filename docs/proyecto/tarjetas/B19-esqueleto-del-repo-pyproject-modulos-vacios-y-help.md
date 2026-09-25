# B19 — Esqueleto del repo: pyproject, módulos vacíos y helpers de prueba

ESTADO: Hecho
TIPO: tecnica
FASE: F01
PRIORIDAD: 2
CUBRE: —
PRUEBAS: —
RESPONSABLE: Desarrollador
MODELO: GLM 5.3 Flash
CREADA: 2026-09-21
INICIO: 2026-09-23
CIERRE: 2026-09-23
RAMA: feat/B19-esqueleto-repo
BLOQUEO: —
APROBADO: PO · 2026-09-23
VERSION: v0.0.1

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

```
Ronda 2 · Revisor: Validador · Claude Sonnet 5   Modo: ligera   Commit/rama revisada: 3b7cfe6 (feat/B19-esqueleto-repo) integrada con main cb51712 (kit 1.14.0)
Verificación: fusión de prueba en clon aparte (sin conflictos; .kit-version 1.14.0). `make setup` + `make verificar test` → 0 errores, 9 tests pasan, ATLAS OK, lint OK; 4 avisos (CE1/CE3/NFR3 preexistentes + "ganchos de git inactivos"). Con `make ganchos` activado, `make setup` FALLA.
Criterios de la tarjeta: 1-3 y 5 cumplidos; 4 NO se sostiene con el kit 1.14.0 (H1).
Checklist de lineamientos: ✓ salvo H1
Hallazgos:
  H1 (bloqueante) · Makefile:9-11 `setup` ejecuta `uv run pre-commit install …`, que choca con los ganchos nativos del kit 1.14.0 (`make ganchos` → `core.hooksPath=ganchos`, kit.mk:72). Con hooksPath configurado, pre-commit aborta ("Cowardly refusing to install hooks with `core.hooksPath` set") y `make setup` sale con error, incumpliendo el criterio 4 en cualquier clon que ya tenga los ganchos del kit. En un clon limpio `setup` "funciona", pero instala unos hooks paralelos en .git/hooks y deja los del kit inactivos: `make verificar` avisa "ganchos de git inactivos", y esos ganchos son los que protegen commits/push de cualquier agente (commit-msg `tipo(BXX)`, ficheros gestionados, pre-push).
  Sugerencia: que `setup` haga `uv sync` + `$(MAKE) ganchos`, y decidir si `.pre-commit-config.yaml` (ruff y comprobaciones básicas) se elimina o se integra en los ganchos del kit, sin dos mecanismos a la vez; `pre-commit` del grupo dev y el comentario del propio .pre-commit-config.yaml se ajustan en consecuencia.
  H2 (menor, consecuencia de H1) · la nota de §Cambios ("`setup` que usa `uv run pre-commit`") y la verificación "clon limpio" de la tarjeta quedan obsoletas; actualizarlas tras corregir H1.
Veredicto: CAMBIOS
```

```
Ronda 3 · Revisor: Validador · Claude Sonnet 5   Modo: ligera   Commit/rama revisada: b738086 (feat/B19-esqueleto-repo)
Verificación: clon limpio de la rama (kit 1.14.0), secuencia completa de la tarjeta `make setup && make lint test-rapido && make test && make atlas-check && make verificar` → todo en verde (ruff OK, 114 ficheros formateados, 9 tests pasan, ATLAS OK, 0 errores). Ganchos activos tras `setup` (core.hooksPath=ganchos); ya no aparece "ganchos de git inactivos". Avisos: CE1/CE3/NFR3 preexistentes y "kit 1.14.1 disponible" (ajeno a B19).
Criterios de la tarjeta: cumplidos (1-5); el 4 ahora se sostiene.
Checklist de lineamientos: ✓ 1-8 (punto 3, secretos: sin secretos en el diff; ver H3 sobre el escaneo)
Hallazgos:
  H1 (ronda 2) · RESUELTO: `setup` = `uv sync` + `make ganchos`; retirados `.pre-commit-config.yaml` y la dependencia `pre-commit`; un solo mecanismo de hooks.
  H2 (ronda 2) · RESUELTO: §Cambios y Notas actualizadas y coherentes con el resultado reproducido.
  H3 (menor · nota para B28 y el PO) · Traslado del escaneo de secretos: es correcto y está trazado (plan-pruebas.md:20 y §Cambios apuntan a B28; B28 en Backlog, prioridad 10), pero deja una pérdida real de protección que hoy no cubre nadie: gitleaks corría en el pre-commit de main, y ni los ganchos del kit, ni `make verificar`, ni `.github/workflows/verificar.yml` escanean secretos (lineamientos-desarrollo.md:29 y :84 siguen afirmando escaneo en pre-commit/CI, texto del kit). Además B28 es hoy la plantilla vacía (objetivo "…", sin contexto, criterios ni cómo probar): no cumple DoR. Antes de que el PO apruebe, conviene que lo decida conscientemente (aceptar el hueco hasta B28) y que el Coordinador rellene B28, subiéndole la prioridad si se quiere cerrar pronto.
  H4 (menor · nota para B28) · markdownlint también se iba en el pre-commit retirado y no se menciona en §Cambios ni tiene alojamiento; incluirlo en el alcance de B28 o descartarlo expresamente.
Veredicto: VISTO BUENO (técnico; sin bloqueantes. H3/H4 son deuda trasladada a B28, no de B19. La aprobación es del PO)
```

## Cambios

<!-- Lo que irá al CHANGELOG al publicar (make release). Tipos: Añadido, Cambiado, Corregido, Eliminado, Seguridad.
     Si no hay nada visible para el usuario, escribe "- sin cambios visibles". -->

- Añadido: `pyproject.toml` (Python ≥ 3.12; httpx, APScheduler, DuckDB, FastAPI, Jinja2, uvicorn, selectolax; grupo dev con pytest, pytest-cov, respx, hypothesis y ruff) y `uv.lock` sincronizado; ruff configurado (línea 100, py312, reglas E/F/I/UP/B/SIM).
- Añadido: paquetes `src/ingesta/{fuentes,nucleo,almacenamiento,catalogo,web,config}` vacíos, con descripción breve que fija su frontera; `tests/conftest.py` con reloj inyectable (`RelojFalso`) y soporte respx (`respx_mock`); test de humo (imports de los 6 subsistemas, reloj y HTTP simulado sin red); directorios de fixture marcados para las 5 fuentes MVP (worldbank, hdx, nyc_socrata, owid_csv, wikipedia_tabla).
- Cambiado: `Makefile` con comandos reales (sin guardas SIN_PY); `setup` ejecuta `uv sync` y activa los ganchos nativos del kit (`make ganchos`, un solo mecanismo de hooks).
- Eliminado: `.pre-commit-config.yaml` y la dependencia `pre-commit` (chocaba con `core.hooksPath` del kit 1.14.0); ruff queda en `make lint` y el CI.
- Cambiado: documentación alineada (`definicion-tecnica.md` §Stack concreto, `piloto.md` §Primeros pasos, `plan-pruebas.md` §2); escaneo de secretos (gitleaks) queda pendiente de realojar en B28 (Backlog).
- Impacto en comportamiento: `make setup && make lint test-rapido && make test && make atlas-check && make verificar` termina en verde con el kit 1.14.0 (verificado en la rama tras integrar main; el aviso «ganchos de git inactivos» desaparece); sin lógica de producto.
- Atlas actualizado: generado (ARCHIVOS/RESUMEN/DEPENDENCIAS-INTERNAS con el esqueleto) · INTERFACES, CONTRATOS y fichas de subsistema: ninguno (llegan con B09/B20/B21/B22/B23).

## Notas

<!-- Diario breve con fecha: qué avancé · qué bloquea · qué sigue. -->

- 2026-09-21 · Nueva en la migración: el checklist de arranque v1.0 no tenía tarjeta.
- 2026-09-23 · Decisiones: APScheduler acotado a 3.x (la v4 sigue en beta; migrar sería otra tarjeta); scraping con selectolax (el stack admite "selectolax o BeautifulSoup"); `scripts/` (kit) y `poc/` (desechable) excluidos de ruff; las 5 fixtures quedan como marcador documentado porque grabarlas exige permiso del PO. `make verificar` en clon limpio: 0 errores, 3 avisos previos (CE1/CE3/NFR3, ya visibles en ESTADO.md). Sigue: revisión del Validador y aprobación del PO.
- 2026-09-23 · Ronda 2 (H1): `setup` pasa a `uv sync` + `make ganchos` y se retira `.pre-commit-config.yaml` con su dependencia — un solo mecanismo de hooks (los nativos del kit; no ejecutan ruff, que sigue en `make lint` y el CI). Integrada main (kit 1.14.0) en la rama para que exista `make ganchos`. Gitleaks se quedó sin alojamiento al retirar pre-commit: creada B28 (Backlog) para que el PO decida dónde vive.
