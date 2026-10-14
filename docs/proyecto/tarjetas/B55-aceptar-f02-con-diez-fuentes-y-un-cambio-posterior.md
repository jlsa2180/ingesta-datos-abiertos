# B55 — Aceptar F02 con diez fuentes y un cambio posterior real

ESTADO: Backlog
TIPO: funcionalidad
FASE: F02
PRIORIDAD: 70
CUBRE: CE2, R1, R2, R8
PRUEBAS: P19, P11, P18
RESPONSABLE: Desarrollador
MODELO: —
CREADA: 2026-10-03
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

- **Objetivo:** Acreditar el criterio de salida de F02 con diez orígenes reales estables durante catorce días y un cambio posterior real detectado en un ciclo programado.
- **Contexto:** depende de B50–B54, B56–B58, B60 y B61, y conserva P11/B37 como evidencia abreviada de F01, sin modificar su veredicto. `roadmap.md` §F02, `plan-pruebas.md` §5–6, `aceptacion/P11.md` §§8–12, SUB-nucleo §programación, SUB-fuentes §conectores y CONTRACT-programacion-persistente. R8 obliga a un anfitrión siempre activo: P11 perdió 51 de 72 intervalos horarios por origen en un portátil dormido.
- **Ficheros:** `docs/proyecto/aceptacion/P19.md` (nuevo guion y evidencia), `docs/proyecto/plan-pruebas.md` (resultado P19 cuando exista), esta tarjeta; configuraciones y datos de la observación fuera del repositorio, sin secretos ni filas de fuentes publicados aquí.
- **Criterios de aceptación:**
  1. Antes de empezar, el PO valida la selección de al menos diez orígenes públicos de varios tipos (API, fichero, tabla HTML), frecuencias respetuosas, permisos/robots, anfitrión siempre activo, código y configuración exactos. P19 registra inicio y fin UTC de catorce días completos por origen.
  2. Durante cada ventana se conserva historial de ejecuciones programadas, cadencia esperada y observada, avisos y recuperación, versiones y cualquier intervención humana. Un hueco no explicado, reinicio de configuración, sustitución de origen o recuperación manual reinicia la ventana de ese origen; los fallos se notifican sin leer logs.
  3. Después de la primera versión se observa un cambio genuino en una fuente pública: se coteja una captura externa fechada con el contenido previo, la ejecución programada siguiente `ok_con_cambios`, filas/conteos y versión publicada. Se acredita ≤ 1 ciclo programado desde que el cambio es observable; si la hora externa no se puede acotar, se informa como observación y no se afirma CE2 completo.
  4. El guion incluye una prueba controlada de rotura de fixture HTML para P18, separada de los diez orígenes reales; el PO recibe un informe de resultados y decide aceptación/acta. P11 no se reabre ni se reinterpreta.
- **No-objetivos:** no forzar ni simular el cambio real, no llamar a fuentes reales desde tests automatizados, no cerrar F02 ni publicar versión desde esta tarjeta.
- **Cómo probar:** revisión diaria de evidencia solo lectura en el host de observación; al terminar, verificar ventanas UTC, cadencias, transición real y alertas en `aceptacion/P19.md`; `make verificar test` para el commit de documentación.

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

- 2026-10-03 · En Backlog hasta implementar B50–B54, disponer del host siempre activo y acordar los orígenes con el PO. Si no hay cambio posterior real dentro de la ventana, se prolonga la aceptación; no se declara CE2 cerrado.
- 2026-10-12 · El corte de B51 añade B56 a las dependencias que deben completarse antes de iniciar la aceptación.
- 2026-10-13 · El corte de B53 añade B57 a las dependencias que deben completarse antes de iniciar la aceptación.
- 2026-10-14 · El corte aceptado de B54 añade B58 a las dependencias: P19 no empieza hasta
  disponer del disparo, la presentación y P18 completos.
- 2026-10-14 · El corte aceptado de B58 reparte el disparo en B58, la base temporal en B60 y
  la web/P18 en B61. P19 depende de B50–B54, B56–B58, B60 y B61.
