# B38 — Sistema visual base sin build: tokens CSS y estructura de pagina

ESTADO: Backlog
TIPO: funcionalidad
FASE: F04
PRIORIDAD: 17
CUBRE: NFR2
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

- **Objetivo:** incorporar el sistema visual base de `docs/proyecto/plan-interfaz.md` §4.1 —tokens
  CSS, estructura de página y selector de idioma visible— a la web existente, sin build y sin
  JavaScript.
- **Contexto:** plan-interfaz.md §4.1 (tokens y estructura) y §10-PI-D1 (StaticFiles vs inline:
  ruta única acordada) · D4 (sin build de frontend) · NFR2 · SUB-web (fila CHANGE-MAP «texto
  visible nuevo o cambiado») · API-config-i18n · API-web-crear-app. Diferida por el PO de F01 a
  F04 el 2026-10-03; no adelanta el wizard.
- **Ficheros:** `src/ingesta/web/app.py` (solo el montaje `StaticFiles`, si el PO confirma
  PI-D1-a), `src/ingesta/web/plantillas/layout.html`, nuevo
  `src/ingesta/web/plantillas/static/estilos.css` — **ruta única acordada en el plan y esta
  tarjeta** —, servido en la URL `/static/estilos.css`; `src/ingesta/config/i18n/es.py` +
  `en.py` (claves nuevas).
- **Criterios de aceptación:**
  1. la hoja CSS define los tokens de plan-interfaz.md §4.1 (colores con contraste ≥ 4.5:1,
     espaciado, tipografía del sistema, ancho máximo) sin webfonts ni JavaScript, y vive en la
     ruta única de PI-D1 (`src/ingesta/web/plantillas/static/estilos.css` → `/static/estilos.css`);
  2. `layout.html` estructura toda página con `header` (título, navegación Panel con entrada
     «Todas las fuentes» que enlaza a `GET /origenes` sin filtro, selector es/en visible como
     enlaces), `main` y foco de teclado siempre visible;
  3. todo texto nuevo pasa por `t(clave)` con claves añadidas a los dos catálogos a la vez;
  4. ninguna ruta, endpoint, formulario ni comportamiento cambia: las pruebas web existentes
     pasan sin modificar sus aserciones funcionales;
  5. `make lint test` y `make atlas-check` en verde; P05 en verde.
- **No-objetivos:** macros de componentes (B39); pantallas nuevas; wizard; tocar `rutas_carpetas.py`;
  cambiar endpoints, puertos o catálogo de tipos; JavaScript, SPA o framework.
- **Cómo probar:** `make test` (P05 y pruebas web existentes) + revisión visual del listado, el
  alta, el historial y las páginas de error en los dos idiomas.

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

- 2026-10-03 · Decisión del PO: diferir B38 de F01 a F04. No se inicia ni se descarta; el sistema visual base queda preparado para la fase de interfaz.
