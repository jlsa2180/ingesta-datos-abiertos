# B51 — Reintentos acotados y gestión de errores de fuente

ESTADO: Backlog
TIPO: funcionalidad
FASE: F02
PRIORIDAD: 30
CUBRE: CE2, NFR4, NFR6, R2
PRUEBAS: P15, P07, P09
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

- **Objetivo:** Recuperar fallos transitorios de HTTP mediante reintentos y backoff acotados, y registrar con claridad los fallos definitivos.
- **Contexto:** SUB-fuentes §CHANGE-MAP de peticiones JSON API, archivo, CKAN y tabla HTML; SUB-nucleo §CHANGE-MAP «Cambiar estados finales o conteos»; SUB-config §CHANGE-MAP «Clave de Configuracion nueva»; INTF-nucleo-fuente, API-nucleo-ejecutar-ingesta y CONTRACT-cambios-por-hash. `definicion-tecnica.md` §Modelo de datos define `cortesia.reintentos` y `Configuracion.reintentos_default`; depende de B50 para que cada intento respete la cortesía por dominio.
- **Ficheros:** módulo privado de HTTP/cortesía de `src/ingesta/fuentes/` creado en B50, `src/ingesta/fuentes/{json_api,archivo,ckan,tabla_html}.py`, `src/ingesta/config/limites.py`, `src/ingesta/composicion.py`, `src/ingesta/nucleo/ejecutor.py` solo si la clasificación del error lo exige, `tests/integracion/test_{json_api,archivo,ckan,tabla_html}.py`, `tests/e2e/test_cambio_detectado.py`; atlas afectado.
- **Criterios de aceptación:**
  1. Solo fallos transitorios (timeout, conexión, HTTP 429/5xx) admiten hasta `cortesia.reintentos` o `reintentos_default` adicionales; 4xx no transitorios, robots denegado, configuración inválida, estructura inválida y límites de tamaño fallan de inmediato.
  2. Cada reintento espera un backoff acotado y respeta `Retry-After` válido en 429/503, sin violar el rate limit de B50; reloj/espera falsos permiten probar tiempos, tope y presupuesto total sin `sleep` real.
  3. Un intento finalmente correcto produce una sola ejecución y publicación; si se agotan los intentos, queda una ejecución `error` con categoría y último motivo seguros, sin conteos parciales ni alteración de la versión vigente. Fallar un origen no detiene otros.
  4. P15 cubre recuperación, agotamiento y no reintento; P07/P09 siguen en verde.
- **No-objetivos:** no reintentar escrituras de destino ni duplicar ejecuciones programadas; no introducir HTTP fuera de SUB-fuentes ni probar contra Internet.
- **Cómo probar:** `uv run pytest tests/integracion/test_json_api.py tests/integracion/test_archivo.py tests/integracion/test_ckan.py tests/integracion/test_tabla_html.py tests/e2e/test_cambio_detectado.py tests/integracion/test_transaccion.py tests/unit/test_configuracion.py`; `make verificar test`.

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

- 2026-10-03 · En Backlog hasta que B50 establezca la política de cortesía compartida. Prioridad propuesta, pendiente de decisión del PO.
