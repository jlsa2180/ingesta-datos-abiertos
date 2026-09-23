---
description: Lanza la revisión de una tarjeta con el subagente Validador
argument-hint: BNN
allowed-tools: Task, Bash(git:*), Bash(make:*), Read, Grep, Glob
---

Tarjeta a revisar: $1.

1. Comprueba que está En revisión y localiza su rama (`RAMA:` en la tarjeta o `git branch -a`).
2. Lanza el subagente `validador` con la tarjeta y la rama; que revise solo ese diff.
3. Cuando termine, resume al PO en 5 líneas: veredicto, hallazgos bloqueantes, menores, qué
   decide él y el mensaje listo para pegar al Desarrollador (si hay CAMBIOS) o el comando
   `make aprobar B=$1 FUSIONAR=1` (si hay VISTO BUENO).
