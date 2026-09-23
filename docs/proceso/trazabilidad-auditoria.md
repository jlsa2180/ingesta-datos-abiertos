# Trazabilidad y auditoría

> **Fecha:** 2026-09-21 · **Estado:** activo · **Ámbito:** todos los proyectos

Un proyecto es auditable cuando cualquiera puede responder, **solo con el repositorio**, a estas preguntas: *¿por qué existe esto?*, *¿quién lo decidió o aprobó, y cuándo?* y *¿qué evidencia demuestra que funciona?*

## IDs

| Prefijo | Qué identifica | Fichero dueño | Ejemplo |
|---|---|---|---|
| `O` | Objetivo medible | `charter.md` §Objetivos | `O1` |
| `CE` | Criterio de éxito | `charter.md` §Criterios de éxito | `CE2` |
| `NFR` | Requisito no funcional | `charter.md` §Requisitos no funcionales | `NFR3` |
| `R` | Riesgo | `riesgos.md` | `R4` |
| `D` | Decisión cerrada | `definicion-tecnica.md` §Decisiones cerradas | `D5` |
| `ADR-NNNN` | Decisión de medio plazo | `adr/NNNN-titulo.md` | `ADR-0001` |
| `F` | Fase | `roadmap.md` | `F01` (F00 = definición) |
| `B` | Tarjeta | `tarjetas/BNN-titulo.md` | `B07` |
| `P` | Caso de prueba | `plan-pruebas.md` §Casos de prueba | `P03` |
| `vX.Y.Z` | Versión publicada | `CHANGELOG.md` + tag git | `v0.1.0` |
| `SUB-`, `API-`, `INTF-`, `FLOW-`, `CONTRACT-`, `LIMIT-`, `DEP-` | Elementos del código | `atlas/` (ver `atlas/INDEX.md` §Convenciones) | `API-dominio-crear-pedido` |

Reglas:

- Un ID nunca se reutiliza ni se renumera. Si algo se descarta, se marca ~~tachado~~ (o tarjeta `Descartada`) con el motivo.
- `make ids` dice el siguiente ID libre de cada tipo; `make tarjeta` y `make adr` lo asignan solos.
- Los IDs aparecen en: tarjetas (`CUBRE:`, `PRUEBAS:`), ramas (`feat/B07-…`), **commits (obligatorio)** y actas.

### Formato de commit obligatorio

`tipo(ID): descripción`, con tipo `feat|fix|docs|refactor|test|chore|perf|build|ci|style|revert` e ID `B07`, `F01`, `ADR-0003` o `v0.1.0` (varios: `B07,B08`). Lo imponen el hook `commit-msg` (instalado por `make setup`) y `make verificar`, que revisa todos los commits de la rama (o, en `main`, desde `verificar_commits_desde`). Se admiten sin ID los `Merge …` y `Revert …` generados por git.

## Cadena de trazabilidad

```
O / NFR  ──►  CE  ──►  P (caso de prueba)  ──►  F (criterio de salida)  ──►  B (CUBRE / PRUEBAS)  ──►  commit tipo(B..)  ──►  vX.Y.Z  ──►  acta
                                    ▲
             R ── mitigado por ─────┘   D / ADR ── justifica ──► definicion-tecnica
```

## Evidencias obligatorias

| Evento | Evidencia | Dónde queda |
|---|---|---|
| Decisión de medio plazo | ADR con estado y fecha | `adr/` |
| Tarjeta terminada | §Cambios + §Revisión con **VISTO BUENO** del Validador + `make verificar test` verde | La propia tarjeta |
| Aprobación del PO | `APROBADO: PO · AAAA-MM-DD`, escrito en un **commit cuyo autor está en `po_autores`** (y firmado si `exigir_firma_po`); `make verificar` lo comprueba con `git log -S` | Cabecera de la tarjeta + git |
| Cambio de alcance | Edición del charter con fecha + fila en su §Historial de cambios | `charter.md` |
| Cierre de fase | Acta con evidencias por criterio de salida | `fases/FNN-acta.md` |
| Release | `make release V=X.Y.Z` (CHANGELOG desde las tarjetas + `VERSION:` en cada una) + tag `vX.Y.Z` | git + `CHANGELOG.md` + tarjetas |
| Cambio de código | Commits con ID + atlas regenerado; mapa de cambios por fase generado en `historico/FNN/cambios.md` | git + `historico/` |
| Jornada de trabajo | Diario con foto de inicio y de cierre, movimientos y commits | `diario/AAAA-MM-DD.md` |
| Prueba ejecutada | Estado del caso `P` en `plan-pruebas.md`; aceptación manual en el acta | `plan-pruebas.md` + acta |
| Cambio de responsable de un rol | Fila con fecha | `charter.md` §Roles |

## Actas de fase

- Cada fase se cierra con `fases/FNN-acta.md` (plantilla `plantillas/acta-cierre-fase.md`).
- `make cierre-fase F=FNN` mueve a `historico/FNN/` las tarjetas cerradas, los diarios y la foto de indicadores, genera el mapa de cambios y crea el borrador del acta.

## Histórico

`proyecto/historico/FNN/` guarda lo que **solo se consulta si hace falta** (auditoría, investigar una regresión): tarjetas cerradas, diarios, mapa de cambios e indicadores de cada fase. Nadie lo lee por defecto (`AGENTS.md` lo excluye) y no se edita. Los scripts sí lo leen para IDs y métricas.
- El acta enlaza la evidencia de cada criterio de salida, de cada CE y de cada caso `P` obligatorio: commit o tag, salida de `make test`, capturas o guion de aceptación ejecutado.
- Se aprueba con el nombre del PO y la fecha. A partir de ahí no se edita; las correcciones van en la siguiente acta.

## Protección del historial

- A `main` solo llegan ramas de tarjeta con `make verificar test` en verde y veredicto APROBADO en la tarjeta. Nadie hace commits directos en `main`, salvo `chore(vX.Y.Z)` de release.
- Prohibido reescribir la historia de `main` (`push --force`, `rebase`) y los tags publicados.
- **Ganchos de git** (`ganchos/`, se activan con `make ganchos` en cada clon): valen para cualquier herramienta —persona, IA de web, editor o terminal— porque los aplica git, no el agente.

| Gancho | Qué impide |
|---|---|
| `commit-msg` | Mensajes sin `tipo(ID): descripción` |
| `pre-commit` | Tocar lo que gestiona el kit (`docs/proceso/`, `scripts/`, `ganchos/`, `kit.mk`); commitear el tablero desfasado; escribir `APROBADO` desde una identidad que no está en `po_autores`; pasar una tarjeta a *Hecho* sin VISTO BUENO ni APROBADO |
| `pre-push` | Reescribir la historia compartida (force-push, rebase o reset ya publicado), borrar ramas del remoto y subir la rama principal con `make verificar` en rojo |

  `--no-verify` los salta, pero deja rastro: `make verificar` y el CI vuelven a comprobar lo mismo sobre el historial. El gancho evita el error; la auditoría detecta el atajo.
- Si se usa un servidor git, se protege además `main` contra force-push y borrado.
- **Respaldo:** al menos un remoto fuera de este equipo en `respaldo_remotos` (NAS, otro disco, servidor). `make respaldo` al final del día; `make verificar` avisa de commits sin respaldar; `make probar-restauracion` en cada cierre de fase (queda registrado en `respaldo.md`).
- **Ramas cortas:** ninguna rama vive más de `dias_max_rama` (2) días sin integrarse; `make verificar` avisa.

### Con GitHub (opcional)

`make github-configurar REPO=usuario/nombre` deja el repositorio así:

| Pieza | Efecto |
|---|---|
| CI `verificar` (`.github/workflows/verificar.yml`) | Repite `make verificar` y `make test` en cada push y PR, con historial completo (formato de commits y autoría de aprobaciones) |
| Regla `main-intocable` | Nadie, ni el administrador, puede hacer force-push ni borrar `main` |
| Regla `main-por-pr` | A `main` se llega por PR con el check `verificar` en verde. El PO (administrador) puede saltarla para los commits de diario y release |
| Sin *squash merge* | Solo *merge commit* o *rebase*: el squash reescribiría la autoría y rompería la verificación de `APROBADO` |
| Revisiones requeridas: 0 | La aprobación válida es el commit `APROBADO` del PO, que el CI verifica. GitHub no deja aprobar tus propios PR, y las IAs suelen abrirlos con tu cuenta |
| `origin` como respaldo | Se añade a `respaldo_remotos`: `make respaldo` también empuja a GitHub |

Las reglas de `main` en repos **privados** requieren GitHub Pro/Team. En el plan Free, el script avisa y la protección sigue siendo el hook pre-push local (o se usa un repo público).

## Auditoría rápida (comandos)

```bash
# Historial completo de un ID (docs + commits)
grep -rn "B07" docs/ && git log --oneline --grep="B07"

# Todas las comprobaciones (DoR/DoD, aprobaciones, WIP, cobertura O/CE/NFR, casos P, commits, atlas)
make verificar

# Foto del proyecto: tarea en curso, bloqueos, pendientes de publicar, errores y avisos
make estado && cat docs/proyecto/ESTADO.md

# ADRs y su estado
grep -H "Estado:" docs/proyecto/adr/*.md
```

## Checklist de auditoría (por fase)

- [ ] `make verificar` sin errores y avisos revisados (cubre aprobaciones, DoD, cobertura O/CE/NFR y casos P)
- [ ] Casos `P` obligatorios de la fase en *pasa*; 0 defectos bloqueantes abiertos
- [ ] `riesgos.md` revisado en la fecha de planificación de la fase
- [ ] ADRs en estado final (ninguno en *propuesta* olvidado)
- [ ] `CHANGELOG.md` y tag coinciden con lo entregado
- [ ] `make cierre-fase F=FNN` ejecutado; fichas del atlas tocadas con `VERIFICADO:` al día
- [ ] Acta de fase aprobada
