# Operativa con los agentes IA — guion del día

> **Fecha:** 2026-09-22 · **Estado:** vivo · **Ámbito:** proyecto
> Qué le dices a cada IA y cuándo. Los prompts largos (§Prompts de arranque de sesión) se pegan **una vez por sesión nueva**; los cortos (§Mensajes del día a día) son los del uso diario. El proceso está en [marco-trabajo.md](../proceso/marco-trabajo.md); esto es solo su aplicación práctica.

## Reparto

| Rol | Quién | Sesiones |
|---|---|---|
| PO | José Luis (tú) | Decide y aprueba; **no teclea** |
| Asistente del PO | Claude Code (sesión con el PO) | Le enseña el panel, le prepara las decisiones y ejecuta los `make` |
| Coordinador | GPT | Una sesión por jornada |
| Desarrollador | GLM 5.3 Flash | **Una sesión por tarjeta** (si se alarga, se corta y se abre otra) |
| Validador | Claude | Una sesión por revisión. Da **VISTO BUENO** o **CAMBIOS**; nunca "APROBADO" (esa palabra es del PO) |

Cada IA firma sus commits con su identidad (`git -c user.name=… -c user.email=…`). Ninguna escribe `APROBADO`, mueve tarjetas a *Hecho* ni fusiona.

## Flujo de un día

| Momento | Tú | Coordinador (GPT) | Desarrollador (GLM) | Validador (Claude) |
|---|---|---|---|---|
| **Inicio** | dices "abre el día": el asistente hace `git pull`, `make inicio-dia` y registra tu plan ✍️ | Mensaje 1: revisa estado, propone plan y prepara tarjetas | — | — |
| | Apruebas el plan y asignas la tarjeta | | | |
| **Desarrollo** | Disponible para dudas | Mensaje 2 si hace falta una tarjeta nueva o un brief | Mensaje 3: implementa la tarjeta asignada | — |
| **Revisión** | Compruebas que la tarjeta está *En revisión* | — | Mensaje 5 si vuelve con CAMBIOS | Mensaje 4 (ronda 1) / Mensaje 6 (ronda N) |
| **Aprobación** | el asistente te resume qué apruebas y, con tu sí, hace `make aprobar B=BNN FUSIONAR=1 SUBIR=1` | — | — | — |
| **Cierre** | dices "cierra el día": el asistente hace `make fin-dia`, te pide las notas ✍️ (⏱ 📖 ⚠️) y respalda | Mensaje 7: cierre y preparación de mañana | — | — |

## Tú no ejecutas: mandas

Todo lo de abajo lo hace tu asistente (`docs/proceso/roles/asistente-po.md`). Le basta con que le
digas la decisión; él te enseña antes lo que necesitas para tomarla.

| Le dices | Él hace |
|---|---|
| "¿cómo vamos?" | `make panel` → 5 líneas y las decisiones que te esperan, con opciones y recomendación |
| "abre el día" / "cierra el día" | `make inicio-dia` / `make fin-dia`, tus notas ✍️ y `make registrar-dia` |
| "que entre BNN" | prepara el mensaje 3 para GLM con la tarjeta y la rama |
| "aprobado" (tras el VISTO BUENO) | `make aprobar B=BNN FUSIONAR=1 SUBIR=1` y te confirma `make verificar` |
| "publica" / "cierra la fase" | `make release V=X.Y.Z` / `make cierre-fase F=FNN` |

Si prefieres teclear tú, los comandos son esos mismos: `make help` los lista todos.

## Mensajes del día a día

### 1. Inicio — a GPT (Coordinador)

```
Buenos días. Arranca la jornada: git pull y lee docs/proyecto/ESTADO.md y el diario de
hoy (docs/proyecto/diario/AAAA-MM-DD.md).
1) Resume el estado en 5 líneas. 2) Di si el plan del día es realista y qué cambiarías.
3) Comprueba WIP, bloqueos y tarjetas en Listo que no cumplan la DoR. 4) Propón qué
tarjeta entra En curso hoy y por qué. 5) Señala riesgos para la fecha de fin de la fase.
No toques código ni ficheros generados.
```

### 2. Durante el día — a GPT (tarjeta o brief nuevo)

```
Prepara la tarjeta <BNN o "nueva: título"> para que cumpla la DoR: Objetivo, Contexto
(SUB/ADR/secciones), Ficheros, Criterios numerados y verificables, No-objetivos, Cómo
probar, y las cabeceras TIPO, CUBRE, PRUEBAS, FASE y PRIORIDAD propuesta.
Si es nueva, usa el siguiente ID libre de ESTADO.md. Trabaja en rama docs/BNN-…,
commits docs(BNN): … con tu identidad, make tablero verificar, y súbela.
```

### 3. Desarrollo — a GLM (Desarrollador)

```
Tu tarjeta de hoy es BNN (docs/proyecto/tarjetas/BNN-*.md). Sigue AGENTS.md y
AGENTS.proyecto.md. Pon ESTADO: En curso, INICIO y MODELO; rama feat/BNN-slug;
commits tipo(BNN): … con tu identidad. Al terminar: make atlas, rellena §Cambios,
ESTADO: En revisión, make tablero, `make verificar test` en verde y git push.
Reporta en 5 líneas: ficheros, decisiones, pruebas, riesgos, dudas.
Si la tarjeta no está clara, NO adivines: dilo y paramos.
```

### 4. Revisión — a Claude (Validador), ronda 1

```
Revisa la tarjeta BNN, que está En revisión. Rama <rama>. Revisa SOLO el diff
(git diff main...<rama>) contra los criterios de la tarjeta y
docs/proceso/lineamientos-desarrollo.md §Revisión (checklist 1-8).
Modo completa si toca nucleo/almacenamiento/fuentes/destinos; ligera si es texto o UI.
Ejecuta `make verificar test` para confirmar el portero, pero no repitas su trabajo.
AÑADE un bloque "Ronda 1 · Revisor: Claude (Validador) …" en §Revisión con hallazgos
numerados (BLOQUEANTE | menor) y veredicto VISTO BUENO | CAMBIOS (nunca "APROBADO": es del PO).
Commit docs(BNN): revisión ronda 1 con tu identidad y git push.
```

### 5. Corrección — a GLM, cuando el veredicto es CAMBIOS

```
BNN vuelve con CAMBIOS. Lee la última ronda en §Revisión de la tarjeta.
Trabaja en la misma rama, ESTADO: En curso.
Corrige los BLOQUEANTES y los menores que sean de esta tarjeta; los marcados como
"nota para BXX" NO se tocan (los pasa el Coordinador).
Si crees que un hallazgo no procede, arguméntalo en §Notas; decide el PO.
Al terminar: ESTADO: En revisión, make tablero verificar, git push y avisa.
```

### 6. Revisión — a Claude, rondas siguientes

```
BNN vuelve a revisión: ronda N. Lee tus rondas anteriores y revisa SOLO lo corregido,
más que no se haya roto nada de lo ya aprobado. AÑADE "Ronda N · …" debajo, sin borrar
las anteriores, con el veredicto final. Commit docs(BNN): revisión ronda N y push.
```

### 7. Cierre — a GPT

```
Cerramos el día. git pull y mira ESTADO.md y el diario de hoy.
1) Qué se movió hoy y qué quedó a medias. 2) Tarjetas que incumplen DoR/DoD o WIP.
3) Bloqueos y su antigüedad. 4) Propón el plan de mañana (máx. 2 En curso).
5) Una línea para ⚠️ fricción del piloto, si la hubo.
No edites ficheros generados: yo ejecuto make fin-dia.
```

## Relevo entre agentes (handoff)

Cada IA termina su turno con un **bloque de relevo**: el mensaje listo para copiar y pegar al
siguiente rol. Tú solo lo revisas y lo pegas.

Reglas del relevo:

- Es una **plantilla fija con huecos** (tarjeta, rama, ronda). Ninguna IA añade instrucciones,
  alcance ni criterios nuevos dentro del bloque: eso sería decidir por ti.
- Lo que una IA quiera proponer va **fuera del bloque**, como `NOTA PARA EL PO:`.
- Los pasos que decides tú (asignar tarjeta, aprobar, fusionar, cerrar fase) **nunca** vienen en
  un relevo: el bloque dice "PARA EL PO" y describe la acción, pero la decisión es tuya.
- Antes de pegar un relevo, comprueba que el ID de tarjeta y la rama son los que esperas.

Formato:

```
=== RELEVO → <COORDINADOR | DESARROLLADOR | VALIDADOR | PO> ===
<mensaje corto de §Mensajes del día a día, con los huecos rellenos>
=== FIN RELEVO ===
```

Quién releva a quién:

| Termina | Bloque que emite |
|---|---|
| Coordinador (inicio) | → PO: qué tarjeta propone poner En curso · → DESARROLLADOR: mensaje 3 con la tarjeta |
| Desarrollador (tarjeta lista) | → VALIDADOR: mensaje 4 con tarjeta y rama |
| Validador VISTO BUENO | → PO: `make aprobar B=BNN FUSIONAR=1` |
| Validador CAMBIOS | → DESARROLLADOR: mensaje 5 · → COORDINADOR: solo si hay "nota para BXX" |
| Desarrollador (corregido) | → VALIDADOR: mensaje 6 con el número de ronda |
| Coordinador (cierre) | → PO: make fin-dia y el plan de mañana |

## Reglas que no cambian

- **Una tarjeta = una rama = una sesión de IA.** Si la sesión se alarga, se cierra y se abre otra con la misma tarjeta.
- **El portero manda:** sin `make verificar test` en verde no hay revisión. Además, los **ganchos de git** (`ganchos/`, `make ganchos` en cada clon) rechazan por su cuenta los commits y push que rompen las reglas, sea cual sea la herramienta.
- **Nadie valida su propio trabajo** y **nadie aprueba salvo el PO**: el Validador da VISTO BUENO, el PO aprueba.
- **Lo generado no se edita a mano:** `backlog.md`, `ESTADO.md`, `METRICAS.md`, `CHANGELOG.md`, `docs/atlas/generado/`.
- **Durante el piloto**, cada IA cierra su sesión con: `⏱ proceso: N min · 📖 leídos: … · ⚠️ fricción: …`.

## Prompts de arranque de sesión

Los prompts largos de rol se pegan **al abrir una sesión nueva** con cada IA; están en `docs/proyecto/prompts/` (uno por rol) y son cortos a propósito: remiten a la ficha del rol en `docs/proceso/roles/`, que es la fuente única. Los mensajes de arriba asumen que la sesión ya tiene su prompt.
