# B34 — Validar CE3 con persona no técnica en quince minutos

ESTADO: Backlog
TIPO: funcionalidad
FASE: F04
PRIORIDAD: 60
CUBRE: CE3, O2
PRUEBAS: P03
RESPONSABLE: PO + Desarrollador
MODELO: —
CREADA: 2026-09-27
INICIO: —
CIERRE: —
RAMA: docs/B32-cobertura-ce-nfr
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

- **Objetivo:** Validar CE3 haciendo que una persona no técnica registre y deje operativo un origen nuevo en quince minutos o menos usando solo la documentación.
- **Contexto:** F04 del roadmap · futura `SUB-web` y su CHANGE-MAP, creados por B23 · `SUB-catalogo` (CHANGE-MAP: nuevo puerto o tipo público, solo si el wizard exige ampliar el catálogo) · `API-nucleo-programador` · `INTF-catalogo-rutas-extraccion` · `CONTRACT-programacion-persistente` · `docs/proyecto/plan-pruebas.md` §§6 y P03. Depende de B18, B23 y de las tarjetas de implementación del wizard que B18 incorpore al tablero.
- **Ficheros:** `docs/proyecto/aceptacion/P03.md`, documentación de usuario del registro de orígenes, `docs/proyecto/plan-pruebas.md`; `tests/e2e/` solo para conservar regresiones objetivas descubiertas durante la sesión.
- **Criterios de aceptación:**
  1. el guion define perfil de participante sin experiencia en APIs ni en el proyecto, origen público de prueba, punto inicial limpio, tarea exacta, regla de cronometraje y condiciones de abandono;
  2. la persona completa sin ayuda humana el flujo pegar URL → descubrir/seleccionar recurso → revisar mapeo propuesto → previsualizar → confirmar y programar;
  3. el cronómetro empieza al entregar la documentación y termina cuando el origen queda guardado, programado y con una primera previsualización o ingesta correcta; el tiempo total es ≤ 15 min;
  4. cualquier pista verbal, manipulación de la interfaz por el observador, edición manual de configuración o consulta de documentación no entregada invalida la sesión;
  5. `docs/proyecto/aceptacion/P03.md` registra perfil anonimizado, entorno/versión, tiempos por etapa, errores observados, intervenciones y veredicto `CUMPLE`/`NO CUMPLE`, sin datos personales;
  6. los fallos de comprensión o accesibilidad se convierten en tarjetas separadas; P03 solo pasa con una ejecución completa y válida, no por revisión interna del equipo.
- **No-objetivos:** no implementar el wizard ni rediseñar la UI en esta tarjeta, no entrenar previamente a la persona, no usar a un miembro del proyecto como participante, no medir el agente LLM de F05.
- **Cómo probar:** restaurar el entorno inicial, entregar exclusivamente la documentación indicada y ejecutar el guion P03 con observación silenciosa; comprobar el origen y su programación al terminar, registrar el tiempo y ejecutar `make verificar test` si se añaden regresiones.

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
     Si no hay nada visible para el usuario, escribe "- sin cambios visibles". -->

- Añadido: …
- Impacto en comportamiento: …
- Atlas actualizado: generado · subsistemas/… · INTERFACES API-… · CONTRATOS … · ninguno

## Notas

<!-- Diario breve con fecha: qué avancé · qué bloquea · qué sigue. -->

- 2026-09-27 · Cobertura nueva: B18 planifica la interfaz y B23 solo entrega registro manual básico; ninguna valida P03 con una persona no técnica. Prioridad 60 propuesta; la decide el PO.
