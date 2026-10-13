# B52 — Detectar cambios estructurales en tablas HTML

ESTADO: En revisión
TIPO: funcionalidad
FASE: F02
PRIORIDAD: 40
CUBRE: CE2, R1
PRUEBAS: P16, P01
RESPONSABLE: Desarrollador
MODELO: GLM 5.3 Flash
CREADA: 2026-10-03
INICIO: 2026-10-13
CIERRE: —
RAMA: feat/B52-cambios-estructurales-html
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

- Añadido: los cambios de estructura de una tabla HTML —tabla ausente, selector no único,
  cabeceras necesarias cambiadas, celdas o filas incompatibles, mapeo no resoluble— terminan
  la ejecución en `error` con la categoría estable `ErrorEstructura` (subtipo de
  `ErrorRespuesta`, no transitoria: la política de reintentos no la reintenta) y un detalle
  que identifica origen (URL) y causa sin copiar contenido de celdas.
- Impacto en comportamiento: las ingestas `tabla_html` con la estructura alterada siguen
  terminando en `error` como antes, pero el detalle de la ejecución encabeza ahora con
  `ErrorEstructura:` en vez de `ErrorRespuesta:`, señal que el monitor y las alertas de
  B53/B54 pueden distinguir. La versión vigente, el mapeo y el estado de filas quedan
  intactos y, restaurada la estructura, la ingesta recupera (P16); una tabla válida con
  cambios normales de filas sigue dando `ok_con_cambios`. Los demás conectores no cambian;
  `nucleo/ejecutor.py` ni se toca: ya guardaba «Tipo: mensaje» y conserva la categoría.
- Atlas actualizado: generado (`make atlas`) · subsistemas/fuentes.md · CONTRATOS
  CONTRACT-tabla-html-declarativa · INTERFACES INTF-nucleo-fuente sin cambios · ninguno más

## Notas

<!-- Diario breve con fecha: qué avancé · qué bloquea · qué sigue. -->

- 2026-10-03 · Puede avanzar en paralelo con B50 antes de B53/B54. Prioridad propuesta, pendiente del PO.
- 2026-10-13 · Contraste brief (2026-10-03) ↔ código con B50/B51/B56 ya en main: los fallos
  de estructura ya se elevaban en `_tabla_sencilla.py` ANTES de entregar el mapeo al
  catálogo y `es_transitorio` (B51) ya los excluía del reintento, así que la categoría
  estable no exigió tocar `nucleo/ejecutor.py` (guarda `type(error).__name__: mensaje`) ni
  el esquema. Implementación: `ErrorEstructura` en `_config_tabla_html.py`, elevada por
  `_tabla_sencilla.py` en todos los fallos de estructura; el HTML no UTF-8 sigue siendo
  `ErrorRespuesta` (cambió la codificación, no la tabla; prueba de frontera añadida). Para
  que TODO detalle identifique origen y causa, `cabecera_de`/`celdas_de`/`seleccion_de`
  reciben ahora la URL del origen (solo las usa `tabla_html.py`). P16 en e2e con fixture
  alterada (fallo con categoría, versión/mapeo/estado intactos, recuperación y
  `ok_con_cambios` con cambios normales); P01 en verde. ⚠️ El sandbox impidió `make
  tablero` y `git commit`: quedan para el Asistente del PO (patrón de B56).
