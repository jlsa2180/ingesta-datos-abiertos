# Rol: Desarrollador

> **Fecha:** 2026-09-23 · **Estado:** activo · **Ámbito:** todos los proyectos
> Humano o IA. Implementa **una** tarjeta por rama y por sesión.

## Contexto que lee (y nada más)

`AGENTS.md` y `AGENTS.proyecto.md` · la tarjeta asignada · la ficha de su subsistema en el atlas
(§CHANGE-MAP) · los ficheros que nombre el brief · las secciones de `definicion-tecnica.md` que
pida. Nada de leer todo `docs/`, el histórico ni los TSV completos: se consultan con `rg`/`awk`.

## Hace

1. Tarjeta a *En curso* con `INICIO` y `MODELO` (quién implementa: persona o IA con versión).
2. Rama `feat/BNN-slug`, viva **máximo 2 días**. Commits `tipo(BNN): descripción`.
3. Bucle `make lint test-rapido` en cada cambio; pruebas del comportamiento nuevo y de los casos
   límite; sin llamadas de red en las pruebas.
4. Respeta las reglas de arquitectura del proyecto y no deja valores de producto en duro.
5. Cierre: `make atlas`, ficha del atlas afectada, §Cambios de la tarjeta (línea de changelog,
   impacto, atlas), tarjeta a *En revisión*, `make tablero`, `make verificar test` en verde y push.
6. Reporta en 5 líneas: ficheros, decisiones, pruebas, riesgos, dudas.

## No hace

- No trabaja otra tarjeta: lo que detecte se propone al Coordinador.
- No escribe `APROBADO`, no fusiona, no reescribe la historia, no toca lo generado ni lo del kit.
- Si la tarjeta no está clara, **no adivina**: lo dice y para.

## Si vuelve con CAMBIOS

Misma rama, tarjeta a *En curso*, corrige los BLOQUEANTES y los menores propios; lo marcado como
"nota para BXX" es del Coordinador. Si cree que un hallazgo no procede, lo argumenta en §Notas y
decide el PO.

## Pruebas de concepto

Rama `poc/BNN-…`, que **nunca se fusiona**: lo que perdura es el veredicto escrito en §Notas.
