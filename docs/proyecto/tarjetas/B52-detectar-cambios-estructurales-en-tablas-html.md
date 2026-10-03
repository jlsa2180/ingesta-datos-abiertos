# B52 — Detectar cambios estructurales en tablas HTML

ESTADO: Listo
TIPO: funcionalidad
FASE: F02
PRIORIDAD: 40
CUBRE: CE2, R1
PRUEBAS: P16, P01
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

- **Objetivo:** Identificar un cambio de estructura de una tabla HTML como fallo de ingesta diagnosticable, sin publicar datos incompletos.
- **Contexto:** SUB-fuentes §CHANGE-MAP «Cambiar el parseo y la entrega de tabla_html»; SUB-nucleo §CHANGE-MAP «Cambiar estados finales o conteos»; INTF-nucleo-fuente, CONTRACT-tabla-html-declarativa y CONTRACT-cambios-por-hash. El parser actual rechaza tablas complejas y mapeos inválidos; esta tarjeta añade una señal estable y explicable para el monitor y las alertas de B53/B54.
- **Ficheros:** `src/ingesta/fuentes/{tabla_html,_tabla_sencilla,_config_tabla_html}.py`, `src/ingesta/nucleo/ejecutor.py` solo si hace falta conservar la categoría, `tests/integracion/test_tabla_html.py`, `tests/e2e/test_ingesta_tabla_html.py`, `tests/e2e/test_cambio_detectado.py`; atlas afectado.
- **Criterios de aceptación:**
  1. Si desaparece la tabla, el selector deja de ser único, cambian las cabeceras necesarias, aparecen celdas/filas incompatibles o el mapeo ya no se puede resolver, la ejecución termina en `error` con categoría estable `estructura` y detalle que identifica origen y causa sin copiar contenido sensible.
  2. El fallo no actualiza rutas de extracción ni publica una versión parcial; la versión vigente y los hashes anteriores siguen intactos. Una tabla válida con cambios normales de filas continúa produciendo `ok_con_cambios` cuando corresponda.
  3. P16 usa un HTML modificado en fixture para comprobar fallo, persistencia y recuperación tras restaurar la estructura; P01 sigue en verde.
- **No-objetivos:** no detectar cambios de valores como rotura de estructura, no soportar tablas complejas ni extenderlo a API/CSV en F02.
- **Cómo probar:** `uv run pytest tests/integracion/test_tabla_html.py tests/e2e/test_ingesta_tabla_html.py tests/e2e/test_cambio_detectado.py`; `make verificar test`.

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

- 2026-10-03 · Puede avanzar en paralelo con B50 antes de B53/B54. Prioridad propuesta, pendiente del PO.
