# Marco de trabajo — Kanban para un equipo humano + IA

> **Fecha:** 2026-09-21 · **Estado:** activo · **Ámbito:** todos los proyectos que usen el kit

Reglas del juego y protocolo operativo. Deliberadamente ligero: el recurso escaso es el tiempo de las personas (y los tokens de las IAs), no la falta de proceso. Funciona igual si todos los roles son humanos. Lo mecánico lo comprueba `make verificar`; aquí solo está lo que requiere entender.

## Principios

1. **Primero se define, luego se programa.** No hay código de producto hasta aprobar el acta de la Fase 0. Las pruebas de concepto van en ramas `poc/…`, nunca se fusionan y su conclusión se registra en un ADR.
2. **El repositorio es la memoria; el chat no.** Todo lo que deba sobrevivir a una sesión vive en ficheros (tarjetas, ADRs, diario, atlas). Nadie necesita "acordarse": necesita saber qué fichero leer.
3. **Contexto mínimo suficiente.** Cada rol lee solo lo suyo (§Mapa de contexto). Lo que ya está en un fichero se cita por ruta y sección, no se pega.
4. **La máquina hace lo mecánico.** El **portero** (`make verificar test`) valida lint, tests, cobertura, secretos, atlas, tablero, DoR/DoD, aprobaciones y formato de commits. El Validador no repite eso.
5. **Una ronda por rol.** El Validador entrega todos sus hallazgos de una vez y el Desarrollador los corrige de una vez.
6. **Las prioridades y las aprobaciones las decide siempre un humano.**

## Roles

Cada rol tiene su **ficha** en [roles/](roles/), que es la fuente única de lo que hace y lo que no:

| Rol | Tipo | En una línea | Ficha |
|---|---|---|---|
| **Product Owner (PO)** | Humano, siempre | Decide y aprueba | [po.md](roles/po.md) |
| **Asistente del PO** | IA, siempre | Le enseña lo relevante y ejecuta sus decisiones | [asistente-po.md](roles/asistente-po.md) |
| **Coordinador** | Humano o IA | Prepara tarjetas y vigila el flujo | [coordinador.md](roles/coordinador.md) |
| **Desarrollador** | Humano o IA | Implementa una tarjeta por rama | [desarrollador.md](roles/desarrollador.md) |
| **Validador** | Humano o IA, **distinto del Desarrollador** | Revisa el diff; VISTO BUENO o CAMBIOS | [validador.md](roles/validador.md) |

Quién ocupa cada rol (persona o modelo y versión) se declara en `charter.md` §Roles, con fecha. Una persona puede tener varios roles, pero **nadie valida su propio trabajo**.

## Tablero

Cada tarjeta es un fichero en `proyecto/tarjetas/` (fuente de verdad, [plantilla](../plantillas/tarjeta.md)). `backlog.md`, `ESTADO.md` y `METRICAS.md` se **generan**; no se editan a mano.

| Columna | WIP | Significado |
|---|---|---|
| Backlog | ∞ | Priorizado por `PRIORIDAD` (menor = antes) |
| Listo | ≤ 5 | Cumple la DoR |
| En curso | ≤ 2 | En implementación |
| En revisión | ≤ 2 | Validación contra la DoD |
| Bloqueada | — | Esperando algo externo (motivo y fecha en `BLOQUEO`) |
| Hecho | — | Aprobada por el PO; pasa al histórico al cerrar la fase |
| Descartada | — | No se hará (motivo en §Notas) |

Los límites de WIP son la parte más importante del marco: con una sola persona, más de 2 tarjetas en curso es la receta para no terminar nada.

## Protocolo por tarjeta

| Paso | Quién | Qué hace | Salida |
|---|---|---|---|
| 1. Preparar | Coordinador | `make tarjeta T="…"`; escribe el **brief** usando el atlas para localizar ficheros e interfaces. No toca código | Tarjeta en *Listo* (el PO fija `PRIORIDAD`) |
| 2. Implementar | Desarrollador | Entra por `AGENTS.md`; tarjeta *En curso* con `INICIO` y `MODELO`; lee **solo** el brief, la ficha del subsistema y los ficheros listados. Rama `feat/BXX-slug` (≤ 2 días), bucle `make lint test-rapido`, commits `tipo(BXX): …`. Rellena §Cambios | Rama lista |
| 3. Verificar | Portero | `make verificar test` en local y en el hook pre-push. Si falla, se corrige antes de pedir revisión | Tarjeta *En revisión* |
| 4. Validar | Validador | Revisa **solo el diff** (`git diff main...feat/BXX-…`) y **añade** un bloque de revisión en §Revisión | **VISTO BUENO** o CAMBIOS (vuelve al paso 2) |
| 5. Aprobar | PO | Tras el VISTO BUENO, revisa el resumen o la demo y escribe `APROBADO` y `CIERRE` **en un commit suyo** (`make aprobar B=BNN`), y fusiona a `main` (con GitHub: merge commit o rebase, nunca squash) | *Hecho* |
| 6. Cerrar | Coordinador | `make estado`; si surgió una decisión, `make adr` o fila `D#` | — |

Lotes: hasta 3 tarjetas triviales del mismo módulo pueden ir en una rama (`feat(B07,B08): …`); nunca se mezclan módulos.

### Modos de revisión

| Tipo de tarjeta | Modo | Alcance |
|---|---|---|
| Mecánica (UI simple, textos, config) | Ligera | Checklist + portero + criterios |
| Núcleo del dominio (lógica crítica, concurrencia, persistencia) | Completa | + diseño, casos límite, rendimiento |
| Integración externa nueva | Completa | + contrato de fixtures, timeouts/reintentos, resiliencia |
| Seguridad, datos personales o licencias | Completa | Checklist completo + secretos + dependencias |

Qué módulos son "núcleo" lo dice cada proyecto (`plan-pruebas.md` §2 y riesgo alto en el atlas).

### Secciones de la tarjeta

| Sección | La escribe | Contenido |
|---|---|---|
| Cabecera | Coordinador / Desarrollador / PO | `ESTADO`, `TIPO`, `FASE`, `CUBRE`, `PRUEBAS`, `MODELO`, fechas, `BLOQUEO`, `APROBADO` |
| §Brief | Coordinador | Objetivo · Contexto (SUB, CHANGE-MAP, API/CONTRACT) · Ficheros · Criterios · No-objetivos · Cómo probar |
| §Revisión | Validador | Un bloque por ronda: verificación, criterios, checklist 1–8, hallazgos (BLOQUEANTE/menor), veredicto **VISTO BUENO / CAMBIOS** (nunca "APROBADO": esa palabra es del PO) |
| §Cambios | Desarrollador | Línea de changelog (`Añadido/Cambiado/Corregido/Eliminado/Seguridad`), impacto, atlas actualizado |
| §Notas | Cualquiera | Decisiones y riesgos surgidos (ADR si son de medio plazo), diario breve con fecha |

## Definición de Listo (DoR)

- Objetivo en una frase y criterios de aceptación verificables; "Cómo probar" concreto
- `TIPO` y `CUBRE` rellenos (`—` si es técnica); `PRUEBAS` con los casos del plan si aplica
- Contexto suficiente para implementar sin investigar de más
- Prioridad asignada y encaje con la fase actual

## Definición de Hecho (DoD)

- Criterios cumplidos; tests del comportamiento nuevo; casos `P` de la tarjeta en *pasa*
- `make verificar test` en verde; lint sin avisos
- Documentación y atlas actualizados en la misma rama; §Cambios rellena
- Último veredicto **VISTO BUENO** del Validador, sin hallazgos bloqueantes
- `MODELO` indica quién la implementó
- `APROBADO` escrito por el PO en un commit suyo

## Ceremonias

| Ceremonia | Cuándo | Salida |
|---|---|---|
| **Daily de inicio** | Al empezar la jornada o la sesión de IA | `make inicio-dia`: cambios desde el último cierre, situación, indicadores y plan del día ✍️ |
| **Daily de cierre** | Al terminar | `make fin-dia`: movimientos, commits, plan vs realizado, mañana, notas ✍️; después `make respaldo` |
| Planificación de fase | Al iniciar cada fase | Tarjetas elegidas; riesgos y criterios de entrada de pruebas revisados; fechas en el roadmap |
| Revisión de indicadores | Semanal (opcional) | `make metricas` → semáforo, previsión, bloqueos ([indicadores.md](indicadores.md)) |
| Cierre de fase | Al cumplir el criterio de salida | Demo y guion de aceptación; `make cierre-fase F=FNN`; acta con retrospectiva de media página |

## Decisiones

| Tipo | Dónde |
|---|---|
| Medio/largo plazo (stack, almacenamiento, patrones, librerías clave): cara de revertir | ADR (`make adr T="…"`). Ciclo: propuesta → aceptada / rechazada / sustituida. Un ADR aceptado no se edita: se sustituye |
| Cerrada y barata, o resumen de un ADR | Fila `D#` en `definicion-tecnica.md` §Decisiones cerradas |

## Mapa de contexto (leer SOLO esto)

| Rol / tarea | Lee | No leas |
|---|---|---|
| Desarrollador | `AGENTS.md` · la tarjeta · ficha del subsistema en el atlas · `lineamientos-desarrollo.md` · secciones de `definicion-tecnica.md` que pida el brief | histórico, proceso completo, TSV enteros |
| Validador | tarjeta + diff · `lineamientos-desarrollo.md` §Revisión · contratos afectados del atlas | el resto |
| Coordinador | `ESTADO.md` · `roadmap.md` · este documento | definición técnica completa |
| PO / auditor | `ESTADO.md` · `METRICAS.md` · `charter.md` · [trazabilidad-auditoria.md](trazabilidad-auditoria.md) · actas | — |

Más reglas para ahorrar contexto: una sesión de IA = una tarjeta (si se alarga, se cierra y se abre otra); la siguiente sesión arranca por el último diario, no por el chat; ediciones quirúrgicas (la fila o el bloque mínimo); el brief dice qué NO leer; los TSV del atlas se consultan con `rg`/`awk`.

## Ciclo de vida de un proyecto

1. **Idea** → 2. **Validada** (el PO decide invertir) → 3. **Fase 0** (paquete `proyecto/`, cierre con acta) → 4. **Desarrollo** (F01…FNN, cada una con acta y versión) → 5. **Lanzado**, **mantenimiento** o **aparcado** (motivo en el README del proyecto).
