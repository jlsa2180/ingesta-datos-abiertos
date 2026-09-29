# B40 — Panel ampliado: resumen, filtros y acciones por fila

ESTADO: Backlog
TIPO: funcionalidad
FASE: F04
PRIORIDAD: 50
CUBRE: O2, NFR2
PRUEBAS: P05, P10
RESPONSABLE: Desarrollador
MODELO: —
CREADA: 2026-09-29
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

- **Objetivo:** completar el panel hacia el boceto B08: tarjetas de resumen, filtros, buscador y
  acciones por fila (ejecutar ahora, pausar/reanudar, editar, eliminar con confirmación), con
  columnas de última y próxima ejecución.
- **Contexto:** plan-interfaz.md §3.2 (panel) y §5 (matriz, fila Panel: resumen/acciones) · B08
  (pantalla 1) · SUB-web («no hace»: contadores, búsqueda, edición/borrado de orígenes — esta
  tarjeta los añade) · INTF-catalogo-origenes/ejecuciones/carpetas · API-nucleo-programador
  (próxima ejecución y pausa exigen exponer la programación por puerto, §10-D3) · componentes de
  B39. Trabajo propio de F04; requiere F03 cerrada según el plan de pruebas.
- **Ficheros:** `src/ingesta/web/app.py`, `plantillas/origenes_lista.html`, `config/i18n/*`,
  puerto de programación en `src/ingesta/nucleo/` (si el PO aprueba D3-a) y su implementación.
- **Criterios de aceptación:**
  1. tarjetas de resumen (total, activas, con error) calculadas por puertos, nunca en la
     plantilla ni con SQL;
  2. filtros por tipo y salud más buscador por nombre funcionan por parámetros de URL
     (enlazables, sin JavaScript);
  3. acciones por fila con los estados de la matriz del plan §5; eliminar origen con página de
     confirmación como `carpeta_eliminar.html`; ninguna acción bloquea la respuesta HTTP;
  4. columnas «última ejecución» y, si el PO aprueba D3-a, «próxima ejecución»;
  5. insignias y mensajes siempre con icono + texto + color; i18n es/en completo (P05);
  6. criterios de plan-interfaz.md §6 para el panel en verde (lo automático en pruebas, lo
     manual registrado en las Notas).
- **No-objetivos:** wizard (B41–B43); límite del plan personal (fuera de alcance, §10-D4);
  credenciales (B25); paginación.
- **Cómo probar:** e2e nueva de acciones y filtros (dobles de puertos) + P05 + `make atlas-check`.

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
