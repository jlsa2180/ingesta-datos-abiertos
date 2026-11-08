# B62 — Ordenar transiciones concurrentes de avisos

ESTADO: Backlog
TIPO: tecnica
FASE: F03
PRIORIDAD: 70
CUBRE: —
PRUEBAS: —
RESPONSABLE: Desarrollador
MODELO: —
CREADA: 2026-10-26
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
APROBADO: PO · AAAA-MM-DD   (SOLO el PO, en un commit suyo: make verificar comprueba el autor.
             El Validador no aprueba: da VISTO BUENO en §Revisión)
VERSION: la rellena `make release`
-->

## Brief

- **Objetivo:** Hacer que las transiciones concurrentes de avisos respeten la última ejecución completada y preparar una entrega única cuando exista un canal real.
- **Contexto:** deuda técnica diferida por decisión del PO desde los hallazgos 3 y 4 de la ronda 1 de B58. SUB-nucleo §CHANGE-MAP de ejecución y programación; SUB-catalogo §avisos; API-nucleo-disparar-avisos e INTF-catalogo-avisos. El `Despachador` y el executor del scheduler pueden cerrar y disparar casi simultáneamente para el mismo origen; `max_instances=1` solo serializa el trabajo programado. Además, ambos hilos pueden seleccionar el mismo aviso en `entregar_pendientes()`. F02 acepta ambos límites por falta de holgura; esta tarjeta pertenece a F03, queda fuera de la cadena B60 → B61 → B55 y no bloquea su cierre.
- **Ficheros:** `src/ingesta/nucleo/{ejecutor,despachador,programador}.py`; `src/ingesta/catalogo/avisos.py`; `src/ingesta/almacenamiento/puerto_{avisos,ejecuciones}.py`; `src/ingesta/composicion.py`; `tests/unit/test_{catalogo_avisos,disparo_avisos,despachador,programador}.py`; `tests/integracion/test_{puerto_avisos,puerto_ejecuciones,programador_persistente}.py` y atlas de núcleo, catálogo, almacenamiento e interfaces afectados.
- **Criterios de aceptación:**
  1. Antes de mutar avisos, cada transición por resultado (`fallo`, `rotura_estructural`) o vigilancia (`retraso`) se contrasta con la última ejecución completada persistida del origen; una transición asociada a una ejecución anterior se ignora, o se aplica un orden equivalente que garantice que el estado final representa la ejecución más reciente.
  2. Una prueba determinista con barreras reproduce el orden invertido: una ejecución `error` cierra primero, una `ok_*` cierra después y dispara, y por último dispara la `error`; el estado final no deja avisos abiertos por la ejecución antigua. La variante inversa conserva exactamente las categorías de la última ejecución. No usa `sleep` y cubre los caminos manual y programado, o una regla común usada por ambos.
  3. Cuando se introduzca un canal real, dos llamadas concurrentes a `entregar_pendientes()` no entregan dos veces el mismo aviso: la reserva, idempotencia o exclusión queda definida en el puerto y cubierta con dos hilos sincronizados. Hasta que exista ese canal, este criterio puede implementarse junto con él y no obliga a cambiar `NotificadorSilencioso` por anticipado.
- **No-objetivos:** no bloquear B60, B61, B55 ni el cierre de F02; no cambiar la base temporal del retraso; no añadir ahora un canal real, red, dependencia, cola o cerrojo global; no alterar resultados de ingesta ni el aislamiento de fallos de B58.
- **Cómo probar:** barreras para invertir de forma determinista cierre y disparo de dos ejecuciones del mismo origen; dos hilos sincronizados sobre entrega cuando exista el canal real; regresión de deduplicación y recuperación de las tres categorías; pruebas unitarias e integración SQLite pertinentes; `make verificar test`.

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
     Si no hay nada visible para el usuario, escribe "- sin cambios visibles".
     Una entrada puede ocupar varios renglones: sangra los de continuación; terminan en la siguiente viñeta,
     encabezado o línea en blanco (make release y make fe-erratas los leen completos). -->

- Añadido: …
- Impacto en comportamiento: …
- Atlas actualizado: generado · subsistemas/… · INTERFACES API-… · CONTRATOS … · ninguno

## Notas

<!-- Diario breve con fecha: qué avancé · qué bloquea · qué sigue. -->

- 2026-10-26 · Creada por decisión del PO con el siguiente ID libre de `make ids`. Reúne
  los hallazgos 3 y 4 de la ronda 1 de B58: orden persistido de transiciones y entrega
  concurrente cuando exista un canal real. Es técnica de F03, permanece en Backlog y no
  bloquea B61, B55 ni el cierre de F02.
- 2026-10-26 · Nota trasladada del hallazgo 5 de la ronda 1 de B60, sin cambiar los
  criterios: existe una instantánea obsoleta entre `salud()` y `vigilar_retrasos`; una
  ejecución `ok_*` puede cerrar `retraso` en esa ventana y la vigilancia reabrirlo con
  salud ya caducada hasta la consulta siguiente. Es un límite aceptado de F02 y B62 debe
  ordenar también esta transición.
