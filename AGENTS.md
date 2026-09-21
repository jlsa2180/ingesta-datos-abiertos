# Instrucciones para agentes de desarrollo

Aplican a cualquier IA (Claude, GPT/Codex, GLM, Copilot…) y a personas nuevas. Fuente única: `CLAUDE.md` y otros ficheros de agente solo apuntan aquí. **Lo gestiona el kit** (`make actualizar-kit` lo sobrescribe): las reglas propias del proyecto van en `AGENTS.proyecto.md`, que prevalece si hay conflicto.

## Lectura mínima (en este orden, y nada más)

1. Este fichero y `AGENTS.proyecto.md`.
2. Si empiezas jornada: `make inicio-dia` (o lee el último `docs/proyecto/diario/`); al terminar: `make fin-dia`.
3. **`docs/proyecto/ESTADO.md` §Tarea autorizada actual** → la tarjeta en `docs/proyecto/tarjetas/`. Su brief dice objetivo, contexto, ficheros y no-objetivos; `PRUEBAS:` dice qué casos debe pasar.
4. `docs/atlas/INDEX.md` → la **ficha del subsistema** que toca la tarjeta → su **CHANGE-MAP**.
5. Solo los ficheros reales que nombren el brief o el CHANGE-MAP. Verifica las APIs en el código antes de usarlas o crear tipos nuevos.

**No leas de entrada** todo `docs/`, todo el atlas, `docs/proyecto/historico/`, el historial ni los TSV completos. Consulta el atlas con `rg`/`awk` (`docs/atlas/INDEX.md` §3).

## Jerarquía de fuentes (si dos textos discrepan)

1. Código y pruebas actuales.
2. `docs/atlas/` (contratos, interfaces).
3. `docs/proyecto/definicion-tecnica.md` y ADRs.
4. `docs/proyecto/charter.md`.
5. Historial, conversaciones antiguas.

Que algo aparezca en un documento no significa que exista: compruébalo en el código.

## Ejecución

- Trabaja **solo la tarjeta En curso asignada**. Si detectas otra cosa, créala con `make tarjeta T="…"` (queda en Backlog); no la implementes.
- Rama `feat/BXX-slug`; **commits `tipo(BXX): …` obligatorios** (el hook rechaza los demás).
- Bucle: `make lint test-rapido` en cada cambio; `make verificar test` antes de pedir revisión.
- No reviertas, borres ni reformatees trabajo ajeno. Ediciones quirúrgicas.
- No toques: `.env`, datos locales, `docs/proceso/`, `docs/proyecto/historico/`, `scripts/`, `kit.mk`, actas aprobadas, ADRs aceptados, ficheros **generados** (`backlog.md`, `ESTADO.md`, `CHANGELOG.md`, `docs/atlas/generado/`) salvo con su `make`.
- No rellenes `APROBADO` ni muevas tarjetas a *Hecho*: es decisión del PO.
- Nada de `git push --force`, ni fusionar, ni publicar sin autorización humana. En GitHub: puedes abrir PRs (`tipo(BXX): …`), pero **nunca fusionarlos, aprobarlos ni saltarte las reglas de `main`**, aunque la cuenta lo permita.
- Stack y convenciones: `docs/proyecto/definicion-tecnica.md` §Stack concreto · `docs/proceso/lineamientos-desarrollo.md`.

## Cierre de la tarjeta (en la misma rama)

1. `make atlas` y actualizar la ficha o las secciones del atlas afectadas.
2. Rellenar §Cambios de la tarjeta (línea de changelog, impacto, atlas) y §Notas si hubo decisiones.
3. Actualizar los casos `P` en `plan-pruebas.md` si los creaste.
4. Poner la tarjeta *En revisión* y `make tablero`.
5. `make verificar test` en verde.
6. Reportar brevemente: ficheros, decisiones, pruebas, riesgos.

## Comandos

| Comando | Qué hace |
|---|---|
| `make lint` / `make test-rapido` / `make test` | calidad y pruebas |
| `make atlas` | regenera el inventario del atlas |
| `make atlas-check` | comprobaciones del atlas (incluidas en `make verificar`) |
| `make atlas-cambios` | rutas cambiadas agrupadas por subsistema |
| `make estado` / `make verificar` | foto del proyecto / todo lo que bloquea una entrega |
| `make tarjeta T="…"` / `make ids` | nueva tarjeta / siguientes IDs libres |
| `make inicio-dia` / `make fin-dia` | daily de inicio / cierre en `docs/proyecto/diario/` |
