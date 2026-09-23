---
description: Cierra una tarjeta con el VISTO BUENO del Validador (solo a petición del PO)
argument-hint: BNN
allowed-tools: Bash(git:*), Bash(make:*), Read
---

Tarjeta: $1. Esto lo pide el PO: no lo hagas por iniciativa propia.

1. Comprueba en §Revisión que el último veredicto es VISTO BUENO; si no, para y dilo.
2. Enséñale al PO un resumen de lo que aprueba: objetivo, criterios cumplidos y §Cambios.
3. Con su confirmación explícita: `make aprobar B=$1 FUSIONAR=1 SUBIR=1` (aprueba, fusiona, sube y respalda).
4. Informa del resultado de `make verificar` y de si toca `make release` o `make cierre-fase`.
