# B48 — bug: el kit falla en worktrees de git porque asume .git como directorio

ESTADO: Backlog
TIPO: defecto
FASE: F02
PRIORIDAD: 10
CUBRE: —
PRUEBAS: —
RESPONSABLE: Desarrollador
MODELO: —
CREADA: 2026-10-01
INICIO: —
CIERRE: —
RAMA: —
BLOQUEO: —
APROBADO: —
VERSION: —

<!--
ESTADO: Backlog | Listo | En curso | En revisión | Bloqueada | Hecho | Descartada
TIPO: defecto | defecto | tecnica | docs   (los defectos cuentan en los indicadores de calidad)
PRIORIDAD: número; menor = antes
CUBRE: O/CE/NFR/R del charter y riesgos (p. ej. "O1, NFR2"), o "—" si es técnica
PRUEBAS: casos P del plan de pruebas que esta tarjeta crea o debe pasar
MODELO: quién implementó — persona o IA con versión (p. ej. "GLM 5.3 Flash"); obligatorio desde En revisión
BLOQUEO: motivo · desde AAAA-MM-DD
APROBADO: PO · AAAA-MM-DD   (SOLO el PO, en un commit suyo: make verificar comprueba el autor.
             El Validador no aprueba: da VISTO BUENO en §Revisión)
VERSION: la rellena `make release`
-->

## Brief

- **Objetivo:** que los comandos del kit (`make estado`, `make verificar`, `make tablero`) funcionen
  dentro de un *worktree* de git sin lanzar excepciones
- **Contexto:** detectado al iniciar B26 en worktree propio (rama `feat/B26-portabilidad`,
  2026-10-01). `scripts/seg_verificar.py::version_kit` guarda su caché en
  `RAIZ / ".git" / "kit-ultima-comprobacion.json"`, pero en un worktree `.git` es un fichero
  (puntero a `.git/worktrees/<nombre>`), por lo que `cache.parent.mkdir(...)` lanza
  `FileExistsError` y `make estado`/`make verificar` abortan. Reproducción: `git worktree add`
  desde `main` y ejecutar `make estado` en el worktree nuevo. Único punto afectado del kit
  (grep de `.git` en `scripts/`).
- **Ficheros:** `scripts/seg_verificar.py` (gestionado por el kit: se corrige en el origen del kit
  y se trae con `make actualizar-kit`; no se edita en este repo)
- **Criterios de aceptación:**
  1. en un worktree limpio, `make estado`, `make tablero` y `make verificar` terminan con código 0
     y sin traceback
  2. la caché de versión del kit se escribe en el directorio git real
     (`git rev-parse --git-dir`) o la comprobación se omite sin error cuando `.git` no sea directorio
- **No-objetivos:** no editar `scripts/` desde el proyecto; no cambiar cuándo ni a quién se avisa
  de la versión del kit
- **Cómo probar:** crear un worktree del commit vigente, ejecutar `make estado` y `make verificar`,
  y comprobar código 0 (sin caso P asociado; es tooling del kit)

## Revisión

<!-- Plantilla C (la rellena el Validador). Una ronda = un bloque; si hay CAMBIOS, la siguiente ronda AÑADE otro bloque
     debajo (no se borra el anterior): así se mide el retrabajo. -->

```text
Ronda 1 · Revisor: <rol · quién>   Modo: ligera | completa   Commit/rama revisada: …
Verificación: make verificar test → verde | rojo
Criterios de la tarjeta: cumplidos | falta X
Checklist de lineamientos: ✓ 1-8 | hallazgo en N
Hallazgos: 1. (BLOQUEANTE|menor) … | Ninguno
Veredicto: pendiente | VISTO BUENO | CAMBIOS   (el Validador nunca escribe APROBADO: eso es del PO)
```

## Cambios

<!-- Lo que irá al CHANGELOG al publicar (make release). Tipos: Añadido, Cambiado, Corregido, Eliminado, Seguridad.
     Si no hay nada visible para el usuario, escribe "- sin cambios visibles". -->

- Añadido: …
- Impacto en comportamiento: …
- Atlas actualizado: generado · subsistemas/… · INTERFACES API-… · CONTRATOS … · ninguno

## Notas

<!-- Diario breve con fecha: qué avancé · qué bloquea · qué sigue. -->

- 2026-10-01 · Alta desde B26 al chocar con el fallo. Mientras el kit no lo corrija, la rama
  `feat/B26-portabilidad` fija `"avisar_version_kit": false` en `seguimiento.config.json` (clave
  prevista por el kit) para desactivar solo esa comprobación; revertir al corregirse B48.
- 2026-10-03 · Decisión del PO: B48 se tratará en una próxima versión del kit, no de forma retroactiva en 1.15.0. Permanece en Backlog sin autorización de implementación; F01 sigue abierta mientras se revisa su acta.
- 2026-10-03 · Decisión del PO al atender el acta: reasignada de F01 a F02. No cambia su
  estado ni se autoriza su implementación; se mantiene la mitigación documentada hasta una versión
  futura del kit.
