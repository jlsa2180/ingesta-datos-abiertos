---
description: Abre o cierra la jornada (inicio | fin) y deja el diario registrado
argument-hint: inicio | fin
allowed-tools: Bash(git pull:*), Bash(make:*), Bash(git add:*), Bash(git commit:*), Bash(git push:*), Read, Edit
---

Momento: $1 (si está vacío, deduce: si el diario de hoy no existe → inicio; si existe sin cierre → fin).

1. `git pull` y `make inicio-dia` (o `make fin-dia` si es el cierre).
2. Muestra al PO el diario generado y pídele lo que falta: el plan del día ✍️ si es inicio, o las
   tres líneas del piloto (⏱ proceso/desarrollo · 📖 leídos · ⚠️ fricción) si es el cierre.
3. Con su respuesta, edita solo esas líneas del diario.
4. `make registrar-dia M=$1` (commit con su identidad y respaldo).
5. Resume en 5 líneas: estado, qué toca hoy, bloqueos, alertas de `make verificar` y qué mensaje
   debe pegar a qué IA.
