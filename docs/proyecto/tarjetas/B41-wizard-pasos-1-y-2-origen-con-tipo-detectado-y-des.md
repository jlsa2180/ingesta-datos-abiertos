# B41 — Wizard pasos 1 y 2: origen con tipo detectado y descubrimiento de recursos

ESTADO: Backlog
TIPO: funcionalidad
FASE: F04
PRIORIDAD: 51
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

- **Objetivo:** implementar los pasos 1 y 2 del wizard de B08: pegar URL con tipo detectado
  confirmable, carpeta organizativa destino y elección de recurso descubierto.
- **Contexto:** plan-interfaz.md §3.1 (pasos 1–2), §5 (matriz, Wizard 1–2) y §5.1 (capacidad 11)
  · B08 (pasos 1–2 del flujo) · conectores B09/B10/B12/B13 (su conocimiento del dominio alimenta
  la detección) · INTF-catalogo-carpetas (selector de carpeta) · nuevo
  *`PuertoDescubrimiento.descubrir(url, tipo)`* (propuesto: lo tipa `catalogo`, lo implementa
  `fuentes`, lo consume `web` — la web jamás habla con `fuentes` directamente) ·
  API-web-crear-app (nuevo parámetro inyectado). Trabajo propio de F04; nada de esto se inicia
  en F01.
- **Ficheros:** `src/ingesta/web/app.py` (rutas `/origenes/asistente/1` y `/2`),
  `plantillas/asistente_paso1.html` + `asistente_paso2.html` (nuevas),
  `src/ingesta/catalogo/` (DTOs de descubrimiento), `src/ingesta/fuentes/` (implementación del
  puerto), `src/ingesta/composicion.py` (inyección), `config/i18n/*`.
- **Criterios de aceptación:**
  1. paso 1: campo de URL + nombre; el tipo se propone detectado y es confirmable; selector de
     carpeta organizativa del árbol con opción raíz; errores con foco al primer campo inválido;
  2. paso 2: lista de recursos con radio-buttons; «no encontró nada → probar otra URL» como
     estado vacío con acción; la espera del descubrimiento es una petición al servidor local;
  3. la web consume solo el puerto inyectado: sin `fuentes`, SQL ni httpx en `web`
     (`make atlas-check` y el AST de `test_web.py` en verde);
  4. el estado se lleva entre pasos en el servidor (sesión de wizard por formulario), nunca en
     JavaScript;
  5. i18n es/en completo; los estados usan icono + texto + color (componentes de B39);
  6. e2e con doble de descubrimiento: feliz, URL inaccesible, cero recursos, tipo no soportado.
- **No-objetivos:** pasos 3–6 (B42/B43); persistir el origen (eso ocurre en B43); probar contra
  fuentes reales (red prohibida en pruebas); cambiar los conectores existentes.
- **Cómo probar:** `make test` (e2e nueva + P05) + `make atlas-check`; recorrido manual del plan
  §8.2 en los dos idiomas y tres anchos.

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
