# B50 — Extender la cortesía HTTP por dominio y robots.txt

ESTADO: En revisión
TIPO: funcionalidad
FASE: F02
PRIORIDAD: 20
CUBRE: NFR5, NFR6, R2
PRUEBAS: P14, P08, P09
RESPONSABLE: Desarrollador
MODELO: GLM 5.3 Flash
CREADA: 2026-10-03
INICIO: 2026-10-11
CIERRE: —
RAMA: feat/B50-cortesia-http-robots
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

- **Objetivo:** Aplicar una política de cortesía por dominio a todas las peticiones de ingesta HTTP y conservar la evaluación de `robots.txt` del origen `tabla_html`.
- **Contexto:** SUB-fuentes §CHANGE-MAP «Cambiar la evaluación de robots.txt» y «Cambiar los límites y la cortesía de tabla_html»; SUB-config §CHANGE-MAP «Clave de Configuracion nueva»; INTF-nucleo-fuente, CONTRACT-tabla-html-declarativa y CONTRACT-sin-texto-claro-ni-telemetria; `definicion-tecnica.md` §Modelo de datos (`Origen.cortesia`, `Configuracion`). B12 ya comprueba robots, User-Agent y límite por dominio solo para `tabla_html`: extender sin duplicar ni rebajar esa protección.
- **Ficheros:** `src/ingesta/fuentes/{json_api,archivo,ckan,tabla_html,_robots}.py`, nuevo módulo privado de cortesía en `src/ingesta/fuentes/` si procede, `src/ingesta/config/limites.py`, `src/ingesta/composicion.py`, `tests/integracion/test_{json_api,archivo,ckan,tabla_html}.py`, `tests/unit/test_configuracion.py`; atlas de subsistemas e interfaces afectados.
- **Criterios de aceptación:**
  1. JSON API, CKAN (resolución y descarga), archivo y tabla HTML respetan `cortesia.rate_limit` o la clave global `rate_limit_default_por_dominio` al compartir dominio, incluso con orígenes concurrentes; reloj y espera son inyectables para probarlo sin dormir.
  2. `tabla_html` sigue consultando y respetando `robots.txt` antes de la página, con User-Agent identificable; denegación no descarga la página y conserva la versión anterior. Las demás peticiones solo consultan robots cuando su tipo de acceso lo requiere; no se añaden solicitudes a dominios ajenos.
  3. Límites y valores heredados se validan desde `Configuracion`, sin constantes de política en duro; solicitudes bloqueadas o inválidas dejan un error identificable en la ejecución, sin exponer credenciales.
  4. P14 cubre dominios compartidos, concurrencia, robots permitido/denegado/ausente y cliente falso; P08/P09 siguen en verde.
- **No-objetivos:** no implementar reintentos/backoff (B51), no saltar `robots.txt`, no llamar a fuentes reales en pruebas.
- **Cómo probar:** `uv run pytest tests/integracion/test_json_api.py tests/integracion/test_archivo.py tests/integracion/test_ckan.py tests/integracion/test_tabla_html.py tests/unit/test_configuracion.py tests/integracion/test_seguridad.py`; `make verificar test`.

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

- Añadido: cortesía HTTP por dominio compartida (B50): los cuatro conectores
  (json_api, archivo, ckan —resolución, descarga y descubrimiento— y tabla_html)
  esperan su turno por dominio antes de cada petición, con la `CortesiaPorDominio`
  (`src/ingesta/fuentes/_cortesia.py`) que la composición comparte entre todo el
  proceso: turnos reservados bajo cerrojo, seguros para orígenes concurrentes, con
  reloj y espera inyectables.
- Añadido: clave global `rate_limit_default_por_dominio` en `Configuracion`
  (NFR6), validada con el nuevo `numero_positivo` (admite decimales: "0.5");
  la composición la siembra a "1" en instalaciones nuevas y la inyecta al arrancar.
- Impacto en comportamiento: un origen sin `cortesia.rate_limit` propio hereda el
  global (antes no esperaba); dos orígenes del mismo dominio ya no pueden hacer
  racha aunque corran en hilos distintos; el rate limit declarado manda sobre el
  global; un rate limit no válido (incluido NaN/infinito, que se colaba) se
  rechaza antes del primer HTTP; `tabla_html` sigue consultando el robots.txt del
  origen antes de la página (denegación: `ErrorRobots` sin descargar, la versión
  anterior queda intacta) y los demás conectores no añaden solicitudes a dominios
  ajenos (ninguno consulta robots.txt: probado); sin rate limit declarado ni
  global no hay espera artificial; sin reintentos ni backoff (B51).
- Atlas actualizado: subsistemas/fuentes y subsistemas/config · INTERFACES
  API-config-limites e INTF-nucleo-fuente · CONTRATOS json-api/archivo/ckan/
  tabla-html-declarativa · LIMITACIONES (ancla de línea) · `generado/`
  regenerado con `make atlas`.

## Notas

<!-- Diario breve con fecha: qué avancé · qué bloquea · qué sigue. -->

- 2026-10-03 · Tarjeta preparada para F02. Prioridad propuesta, pendiente de decisión del PO.
- 2026-10-12 · Implementada en feat/B50-cortesia-http-robots. Decisiones: (1) el
  global heredado viaja DENTRO de la `CortesiaPorDominio` (un solo objeto inyectado
  por conector; ckan se lo pasa a su `FuenteArchivo` interna: resolución y descarga
  comparten turnos, cada URL por su dominio); (2) el turno se RESERVA bajo cerrojo
  antes de dormir (antes se marcaba tras dormir): el comportamiento secuencial no
  cambia (las pruebas de B12 siguen en verde) y los hilos concurrentes obtienen
  turnos separados; (3) `numero_positivo` en `limites.py` para límites con
  decimales, con la unidad en el mensaje. Pruebas: 878 en verde, incluidas 27
  nuevas (P14 en los cuatro test de integración + P09 + cableado de composición).
  ⚠️ Bloqueos de sandbox: no puedo ejecutar `make` (tablero lo regeneró el gancho
  del kit, pero `make atlas`/`make verificar`/`make lint` quedan sin correr) ni
  `uv run ruff`/`uv run python`: `docs/atlas/generado/` está DESFASADO hasta que
  alguien haga `make atlas`, y el lint/format debe pasarlo el portero. Sigue: 1)
  `make atlas` y subirlo a esta rama; 2) `make verificar test` en verde; 3) Validador.
- 2026-10-12 · Para el Coordinador: `archivo.py` queda en 409 líneas (> 400 del
  atlas; aviso no bloqueante). Propongo tarjeta para partir la entrega al catálogo
  (`_entregar_campos`/`_validar_plan`/`_validar_contexto`/`_rechazar_colision`,
  hoy duplicada en json_api, archivo y tabla_html) en un módulo privado común.
  Para B51: el hueco dejado a propósito es reintento/backoff; la cortesía ya
  queda lista para espaciar también los reintentos.
- 2026-10-12 · Cierre (relevo de la implementación): `make atlas` regenerado y
  `archivo.py` recortado a 392 líneas moviendo el resolutor de hoja a
  `_celdas_archivo.hoja_de` (sin cambio de comportamiento); resueltos 4 hallazgos
  de lint/format que la sesión previa no pudo correr (imports, 3 líneas largas).
  `make verificar test` en verde: 0 errores y 878 pruebas.
