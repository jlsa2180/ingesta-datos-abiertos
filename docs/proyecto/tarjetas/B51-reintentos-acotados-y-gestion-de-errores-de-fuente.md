# B51 — Reintentos acotados y gestión de errores de fuente

ESTADO: Listo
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
- **Contexto:** SUB-fuentes §CHANGE-MAP de peticiones JSON API, archivo, CKAN y tabla HTML y «Cambiar la cortesía por dominio compartida (B50)»; SUB-config §CHANGE-MAP «Clave de Configuracion nueva»; INTF-nucleo-fuente, API-nucleo-ejecutar-ingesta y CONTRACT-cambios-por-hash. `definicion-tecnica.md` §Modelo de datos define `cortesia.reintentos` y `Configuracion.reintentos_default`; ambas son nuevas: hoy `limites.py` solo declara, para esta política, `rate_limit_default_por_dominio`. B50 ya aporta `CortesiaPorDominio` en `src/ingesta/fuentes/_cortesia.py`, compartida por composición, con reloj/espera inyectables y clave de host en minúsculas, sin credenciales ni puerto. Cada intento debe pasar por ella; con el global sembrado a 1 petición/s, la cortesía ya consume aproximadamente 1 s entre peticiones del mismo host y forma parte del tiempo total observado.
- **Ficheros:** `src/ingesta/fuentes/_cortesia.py`, `src/ingesta/fuentes/{json_api,archivo,ckan,tabla_html}.py`, `src/ingesta/config/limites.py`, `src/ingesta/composicion.py`, `tests/unit/test_{cortesia,configuracion}.py`, `tests/integracion/test_{json_api,archivo,ckan,tabla_html}.py`, `tests/e2e/test_cambio_detectado.py`; atlas afectado. `src/ingesta/nucleo/ejecutor.py` solo puede tocarse si es imprescindible para conservar una categoría segura en `detalle_error`: no ejecuta reintentos ni conoce HTTP, y su cierre actual ya crea una sola ejecución `error`, incluye tipo y último mensaje, omite conteos parciales y conserva la versión vigente.
- **Criterios de aceptación:**
  1. Solo timeout, fallo de conexión y HTTP 429/5xx admiten reintento. `cortesia.reintentos` manda sobre la nueva clave global `reintentos_default`; ambas expresan intentos **adicionales**, aceptan cero y rechazan booleanos, negativos y formatos no canónicos antes del primer HTTP. Los demás 4xx, robots denegado, configuración inválida, estructura inválida y límites de tamaño fallan en el primer intento.
  2. Cada petición, incluida cada repetición, reserva turno mediante la `CortesiaPorDominio` compartida de B50 y después aplica un backoff acotado; un `Retry-After` válido en 429/503 se respeta sin duplicar esperas ni superar el tope definido. Reloj/espera falsos prueban, sin `sleep` real, el número exacto de intentos y el tiempo total acumulado (cortesía + backoff + `Retry-After`), incluido el global a 1 petición/s sembrado por B50.
  3. Un intento finalmente correcto produce una sola ejecución y publicación; si se agotan los intentos, queda una ejecución `error` con categoría y último motivo seguros, sin conteos parciales ni alteración de la versión vigente. Fallar un origen no detiene otros.
  4. P15 cubre recuperación, agotamiento y no reintento; P07/P09 siguen en verde.
- **No-objetivos:** no reintentar escrituras de destino ni duplicar ejecuciones programadas; no introducir HTTP fuera de SUB-fuentes ni probar contra Internet.
- **Cómo probar:** `uv run pytest tests/unit/test_cortesia.py tests/unit/test_configuracion.py tests/integracion/test_json_api.py tests/integracion/test_archivo.py tests/integracion/test_ckan.py tests/integracion/test_tabla_html.py tests/e2e/test_cambio_detectado.py tests/integracion/test_transaccion.py`; `make verificar test`.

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
- 2026-10-12 · DoR contrastado con B50, código y atlas actuales; pasa a Listo. Riesgo de planificación: abarcar política compartida, cuatro conectores, configuración, composición, atlas y pruebas excede probablemente una sesión de Desarrollo de 45 min; el Coordinador propone al PO partir la ejecución antes de despacharla, sin dividir ni cambiar el alcance de la tarjeta por su cuenta.
