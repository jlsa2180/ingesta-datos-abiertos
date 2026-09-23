#!/bin/bash
# PostToolUse: si se acaba de editar una tarjeta, regenera el tablero para que nunca quede desfasado.
ruta=$(cat | /usr/bin/python3 -c 'import json,sys;print(json.load(sys.stdin).get("tool_input",{}).get("file_path",""))')
case "$ruta" in
  */docs/proyecto/tarjetas/*.md) (cd "$CLAUDE_PROJECT_DIR" && /usr/bin/python3 scripts/seguimiento.py tablero >/dev/null 2>&1) ;;
esac
exit 0
