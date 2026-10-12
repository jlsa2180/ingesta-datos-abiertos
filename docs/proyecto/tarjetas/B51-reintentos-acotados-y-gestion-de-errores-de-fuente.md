# B51 — Política común de reintentos acotados

ESTADO: Listo
TIPO: funcionalidad
FASE: F02
PRIORIDAD: 30
CUBRE: CE2, NFR4, NFR6, R2
PRUEBAS: P09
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

- **Objetivo:** Definir y probar en una pieza compartida la política que clasifica fallos HTTP y calcula reintentos y esperas acotados, sin integrar todavía los cuatro conectores.
- **Contexto:** primera mitad del corte decidido por el PO el 2026-10-12; B56 integrará esta política. SUB-fuentes §CHANGE-MAP «Cambiar la cortesía por dominio compartida (B50)»; SUB-config §CHANGE-MAP «Clave de Configuracion nueva»; `definicion-tecnica.md` §Modelo de datos define `cortesia.reintentos` y `Configuracion.reintentos_default`. B50 ya aporta `CortesiaPorDominio` en `src/ingesta/fuentes/_cortesia.py`, compartida por composición, con reloj/espera inyectables y clave de host en minúsculas, sin credenciales ni puerto. Con el global sembrado a 1 petición/s, la cortesía consume aproximadamente 1 s entre peticiones del mismo host y forma parte del tiempo total observado.
- **Ficheros:** pieza compartida junto a `src/ingesta/fuentes/_cortesia.py`, `src/ingesta/config/limites.py`, `tests/unit/test_{cortesia,configuracion}.py`; fachada y atlas afectados. No tocar los cuatro conectores, `src/ingesta/composicion.py` ni `src/ingesta/nucleo/ejecutor.py`: corresponden a B56.
- **Criterios de aceptación:**
  1. Solo timeout, fallo de conexión y HTTP 429/5xx admiten reintento. `cortesia.reintentos` manda sobre la nueva clave global `reintentos_default`; ambas expresan intentos **adicionales**, aceptan cero y rechazan booleanos, negativos y formatos no canónicos antes del primer HTTP. Los demás 4xx, robots denegado, configuración inválida, estructura inválida y límites de tamaño fallan en el primer intento.
  2. Cada petición, incluida cada repetición, reserva turno mediante la `CortesiaPorDominio` compartida de B50 y después aplica un backoff acotado; un `Retry-After` válido en 429/503 se respeta sin duplicar esperas ni superar el tope definido. Reloj/espera falsos prueban, sin `sleep` real, el número exacto de intentos y el tiempo total acumulado (cortesía + backoff + `Retry-After`), incluido el global a 1 petición/s sembrado por B50.
- **No-objetivos:** no integrar aún la política en los conectores ni en el núcleo, no introducir HTTP fuera de SUB-fuentes ni probar contra Internet.
- **Cómo probar:** `uv run pytest tests/unit/test_cortesia.py tests/unit/test_configuracion.py`; `make verificar test`.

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
- 2026-10-12 · El PO decide partirla: B51 conserva la política común y queda en Listo; B56 integra los cuatro conectores y el núcleo cuando B51 esté Hecha. El alcance conjunto conserva los cuatro criterios originales.
