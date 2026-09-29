# B42 — Wizard pasos 3 y 4: vista previa y mapeo de campos

ESTADO: Backlog
TIPO: funcionalidad
FASE: F04
PRIORIDAD: 52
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

- **Objetivo:** implementar los pasos 3 y 4 del wizard de B08: vista previa de los primeros N
  registros y mapeo de campos (nombre visible, descripción, tipo sugerido, incluir).
- **Contexto:** plan-interfaz.md §3.1 (pasos 3–4), §5 (matriz, Wizard 3–4) y §5.1 (capacidad 12)
  · B08 (pasos 3–4) · INTF-catalogo-origenes (los campos mapeados ya existen en el modelo; B15
  los serializa) · nuevo *`PuertoVistaPrevia.previsualizar(...)`* (propuesto, patrón igual que
  `PuertoDescubrimiento` de B41: lo tipa `catalogo`, lo implementa `fuentes`, lo consume `web`) ·
  componentes de B39. Trabajo propio de F04; depende de B41.
- **Ficheros:** `src/ingesta/web/app.py` (rutas `/origenes/asistente/3` y `/4`),
  `plantillas/asistente_paso3.html` + `asistente_paso4.html` (nuevas),
  `src/ingesta/catalogo/` (DTOs), `src/ingesta/fuentes/` (implementación),
  `src/ingesta/composicion.py`, `config/i18n/*`.
- **Criterios de aceptación:**
  1. paso 3: tabla con los primeros N registros (N fijo y visible, «N filas detectadas»),
     vacío con acción, y foco que entra a la tabla de forma previsible;
  2. paso 4: por cada campo detectado, nombre técnico no editable, nombre visible y
     descripción editables, tipo sugerido y casilla «incluir»; volver al paso 3 conserva lo
     tecleado;
  3. la vista previa se obtiene por el puerto inyectado (sin SQL ni HTTP en `web`) y nunca
     escribe datos;
  4. i18n es/en completo; estados con icono + texto + color;
  5. e2e con doble de vista previa: feliz, 0 filas, campos sin tipo reconocible.
- **No-objetivos:** pasos 1–2 y 5–6; persistir nada; inferencia de tipos sofisticada (sugerir
  y permitir corregir basta para CE3).
- **Cómo probar:** `make test` (e2e nueva + P05) + `make atlas-check`; recorrido manual §8.2.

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
