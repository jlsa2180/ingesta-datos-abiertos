# B47 — Editar y eliminar origen con confirmación

ESTADO: Backlog
TIPO: funcionalidad
FASE: F04
PRIORIDAD: 56
CUBRE: O2, NFR2
PRUEBAS: P05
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

- **Objetivo:** añadir la edición y la eliminación de un origen con confirmación destructiva,
  mediante los métodos públicos de catálogo *`PuertoOrigenes.editar`* y
  *`PuertoOrigenes.eliminar`* (propuestos).
- **Contexto:** plan-interfaz.md §5 (matriz, fila Panel: editar y eliminar origen) y §5.1
  (capacidades 9 y 10) · decisión PI-D3 del plan (este es el corte del panel que sí depende del
  wizard: reutiliza sus formularios/campos para editar) · B08 (pantalla 1, acciones por fila) ·
  `PuertoOrigenes` hoy solo tiene `listar` y `dar_de_alta` (existente,
  `src/ingesta/catalogo/origenes.py`) · patrón de confirmación de `carpeta_eliminar.html`
  (afectados antes, `confirmar=si` obligatorio) · componentes de B39. Trabajo propio de F04.
- **Depende de:** B43 (formularios/flujo del wizard que la edición reutiliza), B40 y B46 (misma
  pantalla ya ampliada), B39 (componentes).
- **Ficheros:** `src/ingesta/catalogo/origenes.py` (*`editar(origen_id, cambios)`* y
  *`eliminar(origen_id)`* propuestos en `PuertoOrigenes`), su implementación en
  `src/ingesta/almacenamiento/`, `src/ingesta/web/app.py` (*`GET/POST /origenes/{id}/editar`*,
  *`GET/POST /origenes/{id}/eliminar`*, propuestas), plantillas *`origen_editar.html`* y
  *`origen_eliminar.html`* (nuevas, propuestas), `config/i18n/*`.
- **Criterios de aceptación:**
  1. *`PuertoOrigenes.editar`/`eliminar`* (propuestos, `Protocol` en `catalogo`; implementados
     por `almacenamiento`): operaciones atómicas; `web` solo consume el puerto inyectado, sin
     SQL ni `almacenamiento` directo (`make atlas-check` y AST de `test_web.py` en verde);
  2. edición: formulario con los valores actuales repoblados; validación con error por campo
     (`400` + `aria-describedby` + foco al primer inválido, plan §6.2); no toca ejecuciones ni
     historial pasados;
  3. eliminación: página de confirmación con afectados visibles ANTES (historial incluido como
     dato que se pierde) y `confirmar=si` obligatorio: sin él, `400` legible y ningún borrado;
  4. origen inexistente: `404` uniforme como el resto de la web;
  5. tras eliminar, `303` al panel sin el origen; tras editar, `303` con los datos nuevos
     visibles; sin JavaScript no se promete indicador durante la petición (plan §4.2);
  6. i18n es/en completo; estados con icono + texto + color; criterios del plan §6 en verde.
- **No-objetivos:** resumen, filtros, búsqueda y columnas (B40); ejecutar/pausar (B46); wizard
  (B41–B43); borrado masivo o de carpetas (ya existente para carpetas con su propio patrón);
  credenciales (B25); licencias/ediciones (B17/F06).
- **Cómo probar:** e2e nueva con dobles de `PuertoOrigenes` (editar feliz e inválido, eliminar
  con y sin confirmación, `404`) + P05 + `make atlas-check`; `make lint test` en verde.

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
