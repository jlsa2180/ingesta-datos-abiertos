# B51 — Política común de reintentos acotados

ESTADO: Hecho
TIPO: funcionalidad
FASE: F02
PRIORIDAD: 30
CUBRE: CE2, NFR4, NFR6, R2
PRUEBAS: P09
RESPONSABLE: Desarrollador
MODELO: GLM 5.3 Flash
CREADA: 2026-10-03
INICIO: 2026-10-12
CIERRE: 2026-10-12
RAMA: feat/B51-politica-reintentos
BLOQUEO: —
APROBADO: PO · 2026-10-12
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

```text
Ronda 1 · Revisor: Validador · Claude (Sonnet 5.5)   Modo: ligera   Commit/rama revisada: 8db9547 · feat/B51-politica-reintentos
Verificación: make verificar test → verde (951 pruebas, atlas OK; 0 errores, 5 avisos de ramas ajenas)
Criterios de la tarjeta: cumplidos (1 y 2). Solo ErrorRed y ErrorHttp 429/5xx son transitorios (un ErrorHttp sin
  estado no lo es); cortesia.reintentos manda sobre reintentos_default; cero válido; booleanos, negativos y no enteros
  rechazados antes del primer turno; Retry-After solo delay-seconds en 429/503, sustituye al backoff y se acota por
  tope y presupuesto; cada intento llama a esperar_turno; reloj/espera inyectables; valores en Configuracion.
  No se tocan conectores, composicion.py ni nucleo/ejecutor.py (diff contra main).
Checklist de lineamientos: ✓ 1-8 (hallazgos menores abajo, ninguno bloquea)
Hallazgos:
 1. (menor) `definicion-tecnica.md` §Modelo de datos (línea 74) solo nombra `reintentos_default`; faltan
    `reintento_base_segundos`, `reintento_tope_segundos` y `reintento_presupuesto_segundos`. Actualizar ese documento
    basta (lo hace el Coordinador, como propone el Desarrollador); NO hace falta ADR: no cambia ninguna decisión
    arquitectónica, sigue el patrón de NFR6 y de las claves ya existentes.
 2. (menor) Siembra de claves: coincido con la decisión (5). No debe sembrarse en B51 (sin consumidor), pero B56
    debe llevarlo explícito en su DoR/criterios: sembrar las 4 claves en la BD y verificar la composición con ellas,
    además de rellenar `estado`/`retry_after` en los `raise ErrorHttp` (nota para B56). Si no, la composición falla al leer.
 3. (menor) `_reintentos.py` `_espera_de`: `self._base * (2**intento)` lanza OverflowError si intento > ~1023
    (reintentos sin cota superior en config). Irreal hoy, pero trivial de blindar acotando el exponente. Opcional.
 4. (menor) La nota de §Cambios dice «Atlas generado PENDIENTE de make atlas», pero el diff ya incluye
    docs/atlas/generado/* y `make atlas --check` da OK: corregir la nota al cerrar.
Decisiones de diseño: (1) presupuesto sobre esperas de reintento sin cortesía y sin recortar intentos: aceptable, bien
  documentado; (2) fecha HTTP no válida → backoff: conforme al criterio; (3) `ErrorHttp` con estado/retry_after
  opcionales en _config.py: aceptable, retrocompatible, no cae en los ficheros prohibidos; (4) y (5) ver 1 y 2.
Veredicto: VISTO BUENO   (técnico; los hallazgos son menores y no exigen otra ronda. Aprobar es decisión del PO)
```

## Cambios

<!-- Lo que irá al CHANGELOG al publicar (make release). Tipos: Añadido, Cambiado, Corregido, Eliminado, Seguridad.
     Si no hay nada visible para el usuario, escribe "- sin cambios visibles".
     Una entrada puede ocupar varios renglones: sangra los de continuación; terminan en la siguiente viñeta,
     encabezado o línea en blanco (make release y make fe-erratas los leen completos). -->

- Añadido: política común de reintentos acotados (`fuentes/_reintentos.py`; en la fachada,
  `PoliticaReintentos`): clasifica los fallos transitorios (timeout, conexión y HTTP 429/5xx;
  los demás fallan en el primer intento), resuelve los intentos adicionales con
  `cortesia.reintentos` del origen sobre el nuevo global `reintentos_default` (cero válido;
  booleanos, negativos y formatos no canónicos rechazados antes del primer HTTP) y calcula la
  espera: backoff exponencial acotado por tope y presupuesto total, sustituido por un
  `Retry-After` válido en 429/503, reservando turno en la `CortesiaPorDominio` de B50 en cada
  intento. Sin integrar aún en conectores ni núcleo (B56): sin impacto visible todavía.
- Añadido: claves de `Configuracion` `reintentos_default`, `reintento_base_segundos`,
  `reintento_tope_segundos` y `reintento_presupuesto_segundos`, con sus lectores en
  `limites.py` (`entero_no_negativo` nuevo: acepta el cero) y fachada de `ingesta.config`.
- Cambiado: `ErrorHttp` acepta `estado` y `retry_after` opcionales —portadores que B56
  rellenará al levantar el error para que la política clasifique; los `raise` actuales no
  cambian y sin ellos el fallo no es transitorio—.
- Impacto en comportamiento: ninguno todavía (la política existe y está probada; ningún
  conector la usa hasta B56).
- Atlas actualizado: generado (PENDIENTE de `make atlas`: bloqueado por el sandbox) ·
  subsistemas/fuentes.md · subsistemas/config.md · INTERFACES API-config-limites · CONTRATOS
  ninguno (los contratos de reintentos llegan con la integración de B56)

## Notas

<!-- Diario breve con fecha: qué avancé · qué bloquea · qué sigue. -->

- 2026-10-03 · En Backlog hasta que B50 establezca la política de cortesía compartida. Prioridad propuesta, pendiente de decisión del PO.
- 2026-10-12 · DoR contrastado con B50, código y atlas actuales; pasa a Listo. Riesgo de planificación: abarcar política compartida, cuatro conectores, configuración, composición, atlas y pruebas excede probablemente una sesión de Desarrollo de 45 min; el Coordinador propone al PO partir la ejecución antes de despacharla, sin dividir ni cambiar el alcance de la tarjeta por su cuenta.
- 2026-10-12 · El PO decide partirla: B51 conserva la política común y queda en Listo; B56 integra los cuatro conectores y el núcleo cuando B51 esté Hecha. El alcance conjunto conserva los cuatro criterios originales.
- 2026-10-12 · Implementada la política en `_reintentos.py` junto a `_cortesia.py` y probada sin red ni sueño (reloj falso en la cortesía, espera inyectable en ambas: ninguna prueba duerme). Suite completa: 951 pruebas en verde (`uv run pytest`; `make verificar test` queda para el Asistente, el sandbox me bloquea `make` y los scripts del kit). Decisiones de diseño que el Validador debe conocer: (1) el presupuesto acota la SUMA de esperas de reintento (backoff + `Retry-After`), no incluye la cortesía de B50 —esa la gobierna el rate limit—; agotado el presupuesto, el número de intentos no cambia (lo decide solo la configuración de reintentos) y las esperas restantes son cero; (2) `Retry-After` se negocia solo en 429/503 y solo con delay-seconds canónico (una fecha HTTP no es válida: cae al backoff); (3) para que la clasificación vea el código, `ErrorHttp` añade `estado` y `retry_after` opcionales en `_config.py` (fichero no prohibido por la tarjeta, aunque tampoco estaba en su lista de ficheros: lo argumento como portador que el criterio 1 exige); B56 deberá pasarlos al levantar el error; (4) las claves del backoff (base/tope/presupuesto) no figuran aún en `definicion-tecnica.md` §Modelo de datos, que solo nombra `reintentos_default`: que el Coordinador las añada allí; (5) sin sembrar las claves nuevas en la BD, la composición de B56 fallará al leerlas (NFR6: sin valor por defecto): la semilla toca a B56 o a una tarjeta de persistencia.
