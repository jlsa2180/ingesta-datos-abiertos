# B19 — Esqueleto del repo: pyproject, módulos vacíos y helpers de prueba

ESTADO: Listo
TIPO: tecnica
FASE: F01
PRIORIDAD: 2
CUBRE: —
PRUEBAS: —
RESPONSABLE: Desarrollador
MODELO: —
CREADA: 2026-09-21
INICIO: —
CIERRE: —
RAMA: —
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

- **Objetivo:** Dejar el repo listo para desarrollar: estructura de módulos, dependencias, bucle local y helpers de prueba
- **Contexto:** definicion-tecnica.md §Stack y §Arquitectura · plan-pruebas.md §2 · atlas.config.json
- **Ficheros:** pyproject.toml, uv.lock, src/ingesta/*/__init__.py, tests/conftest.py, tests/fixtures/, Makefile (comandos reales)
- **Criterios de aceptación:**
  1. `uv` con las dependencias del stack; ruff configurado
  2. módulos vacíos fuentes/nucleo/almacenamiento/catalogo/web/config, cada uno con su comentario de responsabilidad
  3. helpers: reloj inyectable, respx, fixtures de las 5 fuentes MVP (grabadas con `make grabar-fixture`)
  4. `make lint test` en verde con un test de humo; `make atlas` sin ficheros sin subsistema
- **No-objetivos:** no lógica de producto
- **Cómo probar:** make setup && make lint test && make verificar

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
