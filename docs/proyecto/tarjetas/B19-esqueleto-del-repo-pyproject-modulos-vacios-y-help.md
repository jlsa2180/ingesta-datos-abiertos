# B19 — Esqueleto del repo: pyproject, módulos vacíos y helpers de prueba

ESTADO: En curso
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
Ronda 1 · Revisor: <rol · quién>   Modo: ligera | completa   Commit/rama revisada: …
Verificación: make verificar test → verde | rojo
Criterios de la tarjeta: cumplidos | falta X
Checklist de lineamientos: ✓ 1-8 | hallazgo en N
Hallazgos: 1. (BLOQUEANTE|menor) … | Ninguno
Veredicto: pendiente
```

## Cambios

<!-- Lo que irá al CHANGELOG al publicar (make release). Tipos: Añadido, Cambiado, Corregido, Eliminado, Seguridad.
     Si no hay nada visible para el usuario, escribe "- sin cambios visibles". -->

- Añadido: …
- Impacto en comportamiento: …
- Atlas actualizado: generado · subsistemas/… · INTERFACES API-… · CONTRATOS … · ninguno

## Notas

<!-- Diario breve con fecha: qué avancé · qué bloquea · qué sigue. -->

- 2026-09-21 · Nueva en la migración: el checklist de arranque v1.0 no tenía tarjeta.
