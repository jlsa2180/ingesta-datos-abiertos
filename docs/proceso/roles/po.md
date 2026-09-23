# Rol: Product Owner (PO)

> **Fecha:** 2026-09-23 · **Estado:** activo · **Ámbito:** todos los proyectos
> **Siempre humano.** Quién lo ejerce: `charter.md` §Roles.

## Decide

- Visión, alcance y prioridades (`PRIORIDAD` de las tarjetas).
- Decisiones de medio plazo: acepta o rechaza los ADR.
- Qué entra en cada fase y cuándo se cierra.
- Qué se hace con un hallazgo discutido: si el Desarrollador cree que no procede, decide el PO.

## Aprueba (nadie más)

- Tras el **VISTO BUENO** del Validador: `make aprobar B=BNN FUSIONAR=1`, que escribe `APROBADO` y
  `CIERRE` **en un commit suyo** (`make verificar` comprueba el autor contra `po_autores`).
- Cierra fases (`make cierre-fase F=FNN`) y publica versiones (`make release V=X.Y.Z`).
- Acepta el acta de cada fase.

## Mantiene

- El diario: `make inicio-dia` y `make fin-dia`, con el plan del día y las notas.
- El respaldo: `make respaldo` al cerrar el día.

## No hace

- No implementa ni revisa en detalle: para eso están los otros roles. Si programa, otro valida.
- No aprueba sin VISTO BUENO previo.
