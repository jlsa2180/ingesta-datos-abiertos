# .claude/ — sesiones de Claude Code en este repo

Gestionado por el kit (`make actualizar-kit` lo actualiza). Lo tuyo va en `.claude/settings.local.json`,
que no se versiona. Solo aplica a sesiones de **Claude Code**: las IAs que trabajan en web (ChatGPT,
GLM) siguen guiándose por `AGENTS.md` y los prompts de `docs/proyecto/prompts/`.

| Pieza | Para qué |
|---|---|
| `settings.json` + `hooks/proteger.sh` | Hace cumplir las reglas: no editar ficheros generados ni lo gestionado por el kit, no reescribir la historia, no escribir APROBADO, no fusionar. Si el agente lo intenta, la llamada se bloquea con el motivo |
| `hooks/tras-editar-tarjeta.sh` | Tras editar una tarjeta, regenera el tablero: nunca queda desfasado |
| `agents/` | Roles como subagentes (contexto limpio): `validador`, `coordinador`, `desarrollador` |
| `commands/` | Atajos del PO: `/dia inicio`, `/dia fin`, `/validar B02`, `/aprobar B02`, `/estado` |

Los hooks son una red de seguridad, no un sustituto del proceso: las reglas siguen escritas en
`docs/proceso/marco-trabajo.md` y `AGENTS.md`, que es lo que leen todas las IAs.
