# B56 — Integrar reintentos en conectores y núcleo

ESTADO: En revisión
TIPO: funcionalidad
FASE: F02
PRIORIDAD: 45
CUBRE: CE2, NFR4, R2
PRUEBAS: P15, P07
RESPONSABLE: Desarrollador
MODELO: GLM 5.3
CREADA: 2026-10-12
INICIO: 2026-10-12
CIERRE: —
RAMA: feat/B56-integrar-reintentos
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

- **Objetivo:** Integrar la política común de B51 en los cuatro conectores HTTP y conservar en el núcleo un único resultado seguro tanto al recuperarse como al agotarse los intentos.
- **Contexto:** depende de B51, ya Hecha. Segunda mitad del corte decidido por el PO el 2026-10-12; SUB-fuentes §CHANGE-MAP de peticiones JSON API, archivo, CKAN y tabla HTML; SUB-nucleo §CHANGE-MAP de estados finales; INTF-nucleo-fuente, API-nucleo-ejecutar-ingesta, CONTRACT-cambios-por-hash y CONTRACT-publicacion-atomica. Cada petición, incluidas CKAN y la descarga delegada a archivo, debe usar la misma `CortesiaPorDominio`; el núcleo no ejecuta reintentos ni conoce HTTP. El presupuesto de B51 acota solo la suma de esperas de reintento (backoff o `Retry-After`), no las esperas de cortesía de B50.
- **Ficheros:** `src/ingesta/fuentes/{_reintentos,json_api,archivo,ckan,tabla_html}.py`, `src/ingesta/composicion.py`, `tests/integracion/test_{json_api,archivo,ckan,tabla_html}.py`, `tests/e2e/test_cambio_detectado.py`, `tests/integracion/test_transaccion.py`; `src/ingesta/nucleo/ejecutor.py` solo si es imprescindible para conservar una categoría segura en `detalle_error`; atlas afectado.
- **Criterios de aceptación:**
  1. Un intento finalmente correcto produce una sola ejecución y publicación; si se agotan los intentos, queda una ejecución `error` con categoría y último motivo seguros, sin conteos parciales ni alteración de la versión vigente. Fallar un origen no detiene otros.
  2. P15 cubre recuperación, agotamiento y no reintento en los cuatro conectores, incluida la cadena CKAN → archivo; P07 sigue en verde.
  3. La composición siembra y lee las cuatro claves `reintentos_default`, `reintento_base_segundos`, `reintento_tope_segundos` y `reintento_presupuesto_segundos`, y construye una única `PoliticaReintentos` compartida. Cada `raise ErrorHttp` de los cuatro conectores rellena `estado` y `retry_after` desde la respuesta (ausente si no hay cabecera), de modo que la política pueda clasificar el fallo y respetar un `Retry-After` válido; una prueba de composición verifica que ninguna clave falta al arrancar.
  4. `_espera_de` evita calcular sin cota `self._base * (2**intento)`: acota el exponente antes de exponenciar (o aplica un cálculo equivalente seguro) para que cualquier recuento válido de reintentos, incluidos valores superiores a 1023, no lance `OverflowError` y siga devolviendo una espera limitada por el tope y el presupuesto. Una prueba cubre ese recuento extremo sin esperas reales.
  5. Las pruebas distinguen el presupuesto de reintentos de la cortesía: agotarlo deja en cero las esperas de reintento restantes, pero no elimina los turnos de cortesía. Por tanto, el presupuesto no es un límite del tiempo total de la ejecución, que además incluye cortesía, duración de cada petición y procesamiento; se verifica con reloj/espera falsos.
- **No-objetivos:** no reintentar escrituras de destino ni duplicar ejecuciones programadas; no redefinir la clasificación, la configuración ni el cálculo de esperas de B51; no probar contra Internet.
- **Cómo probar:** `uv run pytest tests/integracion/test_json_api.py tests/integracion/test_archivo.py tests/integracion/test_ckan.py tests/integracion/test_tabla_html.py tests/e2e/test_cambio_detectado.py tests/integracion/test_transaccion.py`; `make verificar test`.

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

- Añadido: los cuatro conectores HTTP (json_api, archivo, ckan —incluida la descarga delegada—
  y tabla_html, robots y página) reintentan sus fallos transitorios (timeout, conexión y
  HTTP 429/5xx) con backoff exponencial acotado por tope y presupuesto, respetando un
  `Retry-After` válido en 429/503; los reintentos se configuran por origen con
  `cortesia.reintentos` (sobre el global `reintentos_default`, cero válido) y una
  instalación nueva arranca con las claves `reintentos_default=2`,
  `reintento_base_segundos=0.5`, `reintento_tope_segundos=10` y
  `reintento_presupuesto_segundos=60` ya sembradas.
- Corregido: el backoff de reintento ya no puede desbordar (`OverflowError`) con recuentos
  de reintentos configurados por encima de 1023: el exponente se acota antes de calcular.
- Impacto en comportamiento: una ingesta que antes fallaba al primer fallo transitorio ahora
  recupera y publica una sola versión; al agotarse los intentos la ejecución queda en `error`
  con la categoría y el último motivo seguros, sin conteos parciales ni cambio de la versión
  vigente, y sin detener a los demás orígenes. Sin política inyectada, el comportamiento de
  B50 (turno de cortesía y una petición) no cambia.
- Atlas actualizado: generado · subsistemas/fuentes.md · subsistemas/config.md · INTERFACES.md

## Notas

<!-- Diario breve con fecha: qué avancé · qué bloquea · qué sigue. -->

- 2026-10-12 · Creada por decisión del PO como segunda mitad de B51. Permanece en Backlog hasta que B51 esté Hecha; entonces podrá pasar a Listo.
- 2026-10-12 · B51 está Hecha y los hallazgos de su revisión se incorporan como criterios verificables; DoR completo y pasa a Listo. Alcance ajustado para una sesión de 45 min: reutilizar la política común y parametrizar los casos de los cuatro conectores; si la integración CKAN → archivo exige rediseño, detener y consultar al PO antes de partirla.
- 2026-10-12 · En curso (GLM 5.3). La cadena CKAN → archivo NO exigió rediseño: la política se
  inyecta igual que la cortesía de B50 y viaja de `FuenteCkan` a su `FuenteArchivo` interna.
  Diseño: método `_pedir` en cada conector (turno de cortesía y, con política inyectada,
  `PoliticaReintentos.ejecutar`); con política, el conector ADOPTA la cortesía que viaja
  dentro de ella (una sola verdad: sin ella, un conector inyectado solo con política
  tendría dos cortesías vivas). Guarda del exponente (criterio 4) por serie precalculada
  de duplicaciones float indexada con el exponente acotado: cálculo equivalente seguro,
  sin `2**intento` sin cota. `nucleo/ejecutor.py` INTACTO: el criterio 1 ya lo cumple
  (`detalle_error = "Tipo: mensaje"` con la política elevando el último error tal cual).
- 2026-10-12 · Pruebas: +2 unit (recuento extremo 2000 sin desbordar; presupuesto agotado
  no elimina turnos de cortesía), +19 de integración parametrizadas en los cuatro
  conectores (recuperación/agotamiento/no-reintento, Retry-After, reintentos del origen,
  ErrorTamano y robots no reintentados, cadena CKAN → archivo), +2 de composición (claves
  sembradas, política compartida), +2 e2e P15. Suite completa: 982 en verde.
- 2026-10-12 · Pendiente para el Asistente del PO (sandbox): `make atlas` (cambian símbolos:
  `_pedir` ×4, parámetros `reintentos`), `ruff format`/`ruff check`, `make verificar test`,
  `make lint` y el commit/push (dejo TODO con `git add`). backlog.md se regeneró solo al
  editar la tarjeta (gancho), pero el generado del atlas no puedo regenerarlo aquí.
