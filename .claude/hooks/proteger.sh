#!/bin/bash
# Hace cumplir las reglas del kit en sesiones de Claude Code (lo que AGENTS.md solo pide por escrito).
# PreToolUse: recibe JSON por stdin; salir con 2 bloquea la llamada y devuelve el motivo al agente.
entrada=$(cat)
herramienta=$(printf '%s' "$entrada" | /usr/bin/python3 -c 'import json,sys;print(json.load(sys.stdin).get("tool_name",""))')
ruta=$(printf '%s' "$entrada" | /usr/bin/python3 -c 'import json,sys;print(json.load(sys.stdin).get("tool_input",{}).get("file_path",""))')
orden=$(printf '%s' "$entrada" | /usr/bin/python3 -c 'import json,sys;print(json.load(sys.stdin).get("tool_input",{}).get("command",""))')

bloquear() { echo "$1" >&2; exit 2; }
# La raíz del repo: la que diga Claude Code o, si no, la deducida de la ruta de este propio hook.
raiz=${CLAUDE_PROJECT_DIR:-$(cd "$(dirname "$0")/../.." && pwd)}

case "$herramienta" in
  Write|Edit|NotebookEdit)
    case "$ruta" in
      */docs/proyecto/backlog.md|*/docs/proyecto/ESTADO.md|*/docs/proyecto/METRICAS.md|*/docs/proyecto/CHANGELOG.md)
        bloquear "Fichero GENERADO: no se edita a mano. Usa make tablero / make estado / make metricas / make release." ;;
      */docs/atlas/generado/*)
        bloquear "Inventario generado del atlas: se regenera con make atlas." ;;
      */docs/proyecto/historico/*)
        bloquear "Histórico de fases cerradas: no se edita (solo lectura para auditar)." ;;
    esac
    # Lo gestionado lo decide el kit (lista de .kit-version), no la carpeta: tus scripts son tuyos.
    rel=${ruta#"$raiz/"}
    if [ -n "$rel" ] && [ "$rel" != "$ruta" ] && \
       /usr/bin/python3 "$raiz/scripts/seguimiento.py" es-gestionado "$rel" 2>/dev/null; then
      bloquear "Lo gestiona el kit: cámbialo en el repo del kit y trae la versión con make actualizar-kit."
    fi ;;
  Bash)
    case "$orden" in
      *"push --force"*|*"push -f "*|*"push --delete"*|*"rebase "*main*|*"reset --hard"*origin*)
        bloquear "Prohibido reescribir la historia compartida (trazabilidad-auditoria.md §Protección del historial)." ;;
      *"git commit"*"APROBADO"*)
        bloquear "APROBADO solo lo escribe el PO: usa make aprobar B=BNN cuando él lo pida." ;;
      *"git merge"*|*"gh pr merge"*)
        bloquear "Fusionar es del PO. Deja la rama subida y avísale." ;;
    esac ;;
esac
exit 0
