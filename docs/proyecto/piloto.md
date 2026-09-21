# Piloto del kit 1.6.0

> **Fecha:** 2026-09-21 · **Estado:** vivo · **Ámbito:** proyecto (se cierra al terminar el piloto)

## Objetivo

Comprobar con trabajo real si el kit **ayuda más de lo que cuesta**, y decidir con datos qué se conserva, qué se simplifica y qué se elimina. El producto avanza de verdad durante el piloto: no es un simulacro.

| Pregunta | Cómo se responde |
|---|---|
| ¿Cuánto tiempo va al proceso frente al desarrollo? | Línea `⏱` en las notas de cada diario (abajo) |
| ¿Qué documentos se leen de verdad? | Línea `📖` en las notas de cada diario |
| ¿El seguimiento refleja la realidad? | `ESTADO.md` y `METRICAS.md` frente a la percepción del PO |
| ¿Los scripts molestan o ayudan? | Fricciones anotadas con `⚠️` en las notas del diario |
| ¿Qué IA rinde mejor en cada rol? | `METRICAS.md` §Por implementador (retrabajo, cycle time) |

## Alcance y duración

**2 semanas: del 2026-09-22 al 2026-10-05.**

| Semana | Tarjetas | Resultado esperado |
|---|---|---|
| 1 | Ratificación · B02 (PoC) · cierre de F00 · B19 (esqueleto) · B21 (almacenamiento) | F00 cerrada con acta; repo con `make lint test` en verde |
| 2 | B20 (ejecución y hash) · B09 (API JSON) · B13 (ficheros CSV/Excel) | primera ingesta real de extremo a extremo con detección de cambios (P01, P12) |

Si sobra tiempo: B22 (scheduler). La F01 completa sigue su plan de 6 semanas; el piloto solo cubre su primer tercio.

## Roles durante el piloto

Según `charter.md` §Roles:

- **PO:** José Luis.
- **Coordinador:** GPT.
- **Desarrollador:** GLM 5.3 Flash.
- **Validador:** Claude.

Cada IA entra por `AGENTS.md` y anota su `MODELO` en la tarjeta.

## Rutina diaria

```
make inicio-dia            → revisar el plan del día y ajustarlo ✍️
  trabajo por tarjetas     → make verificar test antes de pedir revisión
make fin-dia               → completar las notas ✍️ con estas tres líneas:
    ⏱ proceso: N min · desarrollo: M min
    📖 leídos: AGENTS.md, B20, atlas/INDEX…   (lo que se abrió de verdad)
    ⚠️ fricción: …                            (o "ninguna")
git add -A && git commit -m "docs(F01): diario AAAA-MM-DD fin" && make respaldo
```

## Primeros pasos (día 1, antes de empezar)

1. **Identidad de git** (una sola vez; las aprobaciones se verifican por el email del autor):
   ```bash
   git config --global user.name "José Luis" && git config --global user.email "xiaomismartv791@gmail.com"
   ```
2. **Dependencias y hooks:** instala `uv` (`brew install uv`) y `pre-commit` (`brew install pre-commit`), y después:
   ```bash
   pre-commit install --hook-type pre-commit --hook-type commit-msg --hook-type pre-push
   ```
   `make setup` completo funcionará después de B19, cuando exista el `pyproject.toml`.
3. **Respaldo:** crea un remoto fuera de este disco (NAS, disco externo o servidor) y regístralo:
   ```bash
   git init --bare /Volumes/<DISCO>/ingesta-datos-abiertos.git
   git remote add respaldo /Volumes/<DISCO>/ingesta-datos-abiertos.git
   ```
   Pon `"respaldo_remotos": ["respaldo"]` en `seguimiento.config.json` y ejecuta `make respaldo`.
4. **Ratificar la migración.** Revisa el charter, el roadmap (sobre todo las fechas propuestas de F00 y F01), el plan de pruebas y las tarjetas. Después aprueba las tarjetas de F00 que ya estaban hechas en la v1.0, con un commit tuyo:
   ```bash
   for f in docs/proyecto/tarjetas/B0{1,4,5,6,7,8}-*.md docs/proyecto/tarjetas/B11-*.md; do
     sed -i '' 's/^APROBADO: —/APROBADO: PO · 2026-09-22 (ratifica v1.0)/' "$f"; done
   make tablero && git add -A && git commit -m "docs(F00): PO ratifica la migración al kit"
   ```
   Hasta ese momento, `make verificar` muestra esas 7 tarjetas como error "Hecho sin APROBADO". Es lo esperado: el kit no deja que nadie más apruebe por ti.
5. `make inicio-dia` y empezar por **B02**.

## Criterios para cerrar el piloto (2026-10-05)

- **F00 cerrada** con su acta.
- **Al menos 3 tarjetas de F01 en Hecho**, con revisión y aprobación registradas.
- **Proceso por debajo del 15 % del tiempo total**, medido con la línea ⏱. Si se supera, se simplifica.
- **Lista de decisiones sobre el kit.** Para cada documento o comando: conservar, simplificar o eliminar, según las líneas 📖 y ⚠️. Se registra en un ADR del kit y da lugar a la versión 1.7.

## Resultado

*(Se rellena al cerrar el piloto: tiempos medios, documentos leídos/no leídos, fricciones, decisiones.)*
