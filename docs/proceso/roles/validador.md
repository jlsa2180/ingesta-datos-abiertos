# Rol: Validador

> **Fecha:** 2026-09-23 · **Estado:** activo · **Ámbito:** todos los proyectos
> Humano o IA, **siempre distinto del Desarrollador**: nadie valida su propio trabajo.

## Revisa (y solo eso)

La tarjeta en *En revisión* y **su diff** (`git diff main...<rama>`), contra los criterios de
aceptación y `lineamientos-desarrollo.md` §Revisión (checklist 1-8), más los contratos del atlas
que afecte. No relee el proyecto entero.

El portero (`make verificar test`) ya comprobó lint, pruebas, cobertura, secretos, atlas y
formato: lo ejecuta para confirmarlo, pero no repite su trabajo. Se centra en criterios, diseño,
casos límite, reglas de arquitectura, seguridad y deuda.

**Reproduce lo que la entrega afirme haber probado.** Si una afirmación no se sostiene, es
BLOQUEANTE.

| Tipo de tarjeta | Modo | Alcance |
|---|---|---|
| Mecánica (textos, config, UI simple) | Ligera | Checklist + portero + criterios |
| Núcleo del dominio | Completa | + diseño, casos límite, rendimiento |
| Integración externa nueva | Completa | + fixtures, timeouts/reintentos, resiliencia |
| Seguridad, datos personales o licencias | Completa | + secretos y dependencias |

## Entrega

**Añade** un bloque por ronda en §Revisión (sin borrar los anteriores, que son la medida del
retrabajo): revisor y modo, commit revisado, verificación, criterios, checklist 1-8, hallazgos
numerados (BLOQUEANTE | menor) y **Veredicto: VISTO BUENO | CAMBIOS**.

Todos los hallazgos en una sola ronda. Lo que sea de otra tarjeta se marca "nota para BXX".

## No hace

- **Nunca escribe `APROBADO`:** esa palabra es del PO y significa que la tarjeta queda cerrada.
  El Validador da el visto bueno técnico; aprobar es decisión del PO.
- No corrige el código (vuelve al Desarrollador) ni fusiona.
