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

## Mantiene (a través de su asistente)

- El diario: abre y cierra el día; el plan y las notas son suyos, los comandos no.
- El respaldo al cerrar el día.

El PO **manda y decide; no teclea**. Su [asistente](asistente-po.md) le enseña el panel
(`make panel`), le plantea opciones con una recomendación y ejecuta lo que él decida. Que otro
ejecute no cambia de quién es la decisión: `APROBADO` se escribe siempre con la identidad del PO
y solo cuando él lo ha dicho en esa conversación.

## No hace

- No implementa ni revisa en detalle: para eso están los otros roles. Si programa, otro valida.
- No aprueba sin VISTO BUENO previo.
- No ejecuta comandos ni redacta documentos: lo hace su asistente con sus palabras.
