# Instrucciones para agentes

Aplican a cualquier IA (Claude, GPT/Codex, GLM, Copilot…) y a personas nuevas. **Lo gestiona el kit**
(`make actualizar-kit` lo sobrescribe): las reglas propias del proyecto van en `AGENTS.proyecto.md`,
que prevalece si hay conflicto. `CLAUDE.md` y otros ficheros de agente solo apuntan aquí.

## 1. Identifica tu rol y lee su ficha

| Rol | Ficha (lo que debes hacer y lo que no) |
|---|---|
| Product Owner | `docs/proceso/roles/po.md` — decide y aprueba; siempre humano |
| Asistente del PO | `docs/proceso/roles/asistente-po.md` — le enseña lo relevante y ejecuta sus decisiones |
| Coordinador | `docs/proceso/roles/coordinador.md` — prepara tarjetas y vigila el flujo |
| Desarrollador | `docs/proceso/roles/desarrollador.md` — implementa una tarjeta por rama |
| Validador | `docs/proceso/roles/validador.md` — revisa el diff y da VISTO BUENO o CAMBIOS |

Si no te han dado rol, pregunta antes de tocar nada. El protocolo completo (tablero, DoR/DoD,
ceremonias, relevos) está en `docs/proceso/marco-trabajo.md`.

## 2. Reglas comunes a todos los roles

- **Contexto mínimo:** entra por `docs/proyecto/ESTADO.md` y tu tarjeta; después, la ficha del
  subsistema en `docs/atlas/INDEX.md`. No leas de entrada todo `docs/`, el atlas entero,
  `docs/proyecto/historico/` ni los TSV: consúltalos con `rg`/`awk`.
- **Jerarquía de fuentes** si dos textos discrepan: código y pruebas actuales → `docs/atlas/` →
  `definicion-tecnica.md` y ADRs → `charter.md` → historial. Que algo aparezca en un documento no
  significa que exista: compruébalo en el código.
- **Commits obligatorios** `tipo(ID): descripción`, con **tu propia identidad**
  (`git -c user.name="<rol>" -c user.email="<rol>@asistente.local" commit …`), para que el
  historial y las métricas por implementador digan la verdad.
- **El portero manda:** `make verificar test` en verde antes de pedir revisión.
- **Lo generado no se edita a mano:** `backlog.md`, `ESTADO.md`, `METRICAS.md`, `CHANGELOG.md`,
  `docs/atlas/generado/`. Se regeneran con su `make`.
- **Los ganchos de git (`ganchos/`) hacen cumplir todo esto** en cualquier herramienta: rechazan
  commits con mensaje inválido, cambios en ficheros del kit, tablero desfasado, `APROBADO` ajeno y
  push que reescriba la historia. Si uno te para, léelo: te dice el comando correcto.
- **Tampoco se edita lo gestionado por el kit:** `docs/proceso/`, `scripts/`, `kit.mk`,
  `docs/proyecto/historico/`, actas aprobadas y ADRs aceptados.
- **Solo el PO aprueba:** nadie más escribe `APROBADO`, mueve tarjetas a *Hecho* ni fusiona.
  Con GitHub puedes abrir PRs, pero nunca fusionarlos ni saltarte las reglas de `main`.
- **Nada de** `git push --force` ni de reescribir la historia compartida.
- **Cada sesión termina** con su bloque de relevo y, durante el piloto, con
  `⏱ proceso: N min · 📖 leídos: … · ⚠️ fricción: …`.

## 3. Comandos

| Comando | Para qué |
|---|---|
| `make estado` / `make verificar` | foto del proyecto / todo lo que bloquea una entrega |
| `make lint` · `make test-rapido` · `make test` | bucle de calidad |
| `make atlas` · `make atlas-cambios` | inventario del código / qué se ha tocado |
| `make tarjeta T="…"` · `make ids` | nueva tarjeta / siguientes IDs libres |
| `make inicio-dia` · `make fin-dia` | diario (los ejecuta el asistente del PO) |
| `make ganchos` · `make help` | activar los ganchos de git / ver todos los comandos |
