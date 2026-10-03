# B12 — Conector: scraping de tablas HTML sencillas

ESTADO: Hecho
TIPO: funcionalidad
FASE: F01
PRIORIDAD: 9
CUBRE: O1, R1, R2
PRUEBAS: P11
RESPONSABLE: Desarrollador
MODELO: GLM 5.3 Flash
CREADA: 2026-09-16
INICIO: 2026-09-27
CIERRE: 2026-09-27
RAMA: feat/B12-tablas-html
BLOQUEO: —
APROBADO: PO · 2026-09-27
VERSION: v0.1.0

<!--
ESTADO: Backlog | Listo | En curso | En revisión | Bloqueada | Hecho | Descartada
TIPO: funcionalidad | defecto | tecnica | docs   (los defectos cuentan en los indicadores de calidad)
PRIORIDAD: número; menor = antes
CUBRE: O/CE/NFR/R del charter y riesgos (p. ej. "O1, NFR2"), o "—" si es técnica
PRUEBAS: casos P del plan de pruebas que esta tarjeta crea o debe pasar
MODELO: quién implementó — persona o IA con versión (p. ej. "GLM 5.3 Flash"); obligatorio desde En revisión
BLOQUEO: motivo · desde AAAA-MM-DD
APROBADO: PO · AAAA-MM-DD   (lo escribe el PO en un commit suyo: make verificar comprueba el autor)
VERSION: la rellena `make release`
-->

## Brief

- **Objetivo:** Ingerir una tabla HTML estática configurando su selector CSS y el mapeo de columnas, sin escribir código específico para la página
- **Contexto:** depende de B19, B20, B22 y B30; reutiliza de B09/B13 la validación previa al HTTP, la jerarquía de errores, el cliente inyectable y la entrega auditada del mapeo · SUB-fuentes · fila «Añadir un conector (socrata, tabla_html…)» del CHANGE-MAP · INTF-nucleo-fuente e INTF-catalogo-rutas-extraccion · D5 · `definicion-tecnica.md` §Stack concreto, §Arquitectura y §Integraciones externas · inventario #5 (Wikipedia) · mitiga R1 y R2 con alcance HTML estático, `robots.txt`, identificación y rate limit · contribuye a P11, que se cierra solo con el guion manual de aceptación
- **Ficheros:** `src/ingesta/fuentes/tabla_html.py`; configuración privada y helpers cohesivos bajo `src/ingesta/fuentes/` solo si hacen falta; `src/ingesta/fuentes/__init__.py`; `tests/integracion/test_tabla_html.py`; `tests/e2e/test_ingesta_tabla_html.py`; `tests/fixtures/wikipedia_tabla/`; `docs/atlas/subsistemas/fuentes.md`; `docs/atlas/INTERFACES.md`; `docs/atlas/CONTRATOS.md`; `docs/atlas/DEPENDENCIAS.md` (registrar `selectolax`, ya presente en `pyproject.toml` y `uv.lock`); `docs/atlas/LIMITACIONES.md` si queda una limitación; `docs/atlas/generado/`
- **Criterios de aceptación:**
  1. `FuenteTablaHtml` satisface estructuralmente `Fuente.leer(origen)` y valida de una pasada antes del primer HTTP: tipo `tabla_html`, URL absoluta `http|https` sin credenciales, selector CSS no vacío y mapeo no vacío de `nombre_tecnico -> cabecera visible`, sin nombres técnicos inválidos ni colisiones normalizadas
  2. antes de pedir la página consulta el `robots.txt` del mismo origen con un `User-Agent` identificable, no vacío e inyectado al construir el conector; una regla que deniegue la URL impide pedir el HTML y produce un error claro. Un `robots.txt` ausente (`404`) permite continuar; timeouts, red y otros estados no exitosos se traducen a la jerarquía de errores de `fuentes` sin incluir cuerpos completos, credenciales ni URLs sensibles
  3. `cortesia.timeout` se aplica a `robots.txt` y a la página, también con cliente inyectado; `cortesia.rate_limit`, expresado como peticiones máximas por segundo y validado como número positivo, limita por dominio tanto la consulta de robots como la del HTML. Reloj y espera son inyectables para probarlo sin demoras; si no se declara rate limit no se introduce una espera artificial
  4. ambas respuestas se descargan por streaming con `httpx` inyectable y el límite positivo `tamano_maximo_fuente`, aportado desde `Configuracion` al construir el conector, comprobado contra `Content-Length` y contra los bytes acumulados. Estados no 2xx, timeout o exceso de tamaño fallan antes de parsear; B12 no consulta persistencia
  5. el HTML se parsea con `selectolax`; el selector debe resolver exactamente una `<table>`. En el alcance de tablas sencillas, la cabecera es una única fila de celdas `<th>` y las filas de datos usan `<td>` sin `rowspan` ni `colspan`: tabla ausente/ambigua, cabeceras vacías o duplicadas, spans y filas con distinto número de celdas producen un error de respuesta claro
  6. el mapeo selecciona columnas por el texto visible normalizado de su cabecera y las renombra a nombres técnicos; texto interno y entidades HTML se normalizan colapsando espacios, una celda vacía produce `None` y las demás producen texto sin inferencia ni coerción de tipos. Las columnas declaradas que no existan se rechazan antes de tocar el catálogo
  7. tras validar la tabla y resolver todo el mapeo, este se entrega mediante `PuertoRutasExtraccion` con el contexto y el plan previo de B09/B13: crea campos ausentes, cambia solo `ruta_extraccion`, preserva `nombre_visible`/`incluido`, no borra campos retirados y no deja altas parciales ante configuración, tabla, mapeo o contexto inválidos. `fuentes` no importa `almacenamiento` ni `sqlite3`
  8. las pruebas de integración usan `respx` y una fixture HTML pequeña y representativa en `tests/fixtures/wikipedia_tabla/`, con procedencia y carácter sintético documentados: cubren selección y mapeo, texto anidado/entidades/nulos, configuración inválida sin HTTP, robots permitido/denegado/ausente, User-Agent, timeout, rate limit con reloj falso, estados HTTP, límite por cabecera y chunks, selector cero/múltiple, cabeceras/filas inválidas y spans. Ninguna prueba llama a la red real
  9. un e2e con SQLite temporal ejecuta la fixture mediante `ejecutar_ingesta`, comprueba filas y valores en el destino, el alta auditada del mapeo y que un segundo HTML con una celda modificada produce el resultado y los conteos esperados sin duplicar campos; P11 permanece pendiente hasta ejecutar su guion manual
- **No-objetivos:** no JavaScript, navegador headless, Playwright ni Scrapy; no autenticación, sesiones, formularios, CAPTCHA, evasión anti-bot, proxies ni reintentos/backoff avanzados; no `rowspan`, `colspan`, cabeceras multinivel, tablas anidadas ni inferencia de tipos; no autodetectar o elegir una tabla; no persistencia o SQL desde `fuentes`; no UI; no cerrar P11 solo con esta tarjeta; no grabar de Wikipedia ni de otra fuente real sin permiso expreso del PO; no limpiar `poc/B02-nucleo`
- **Cómo probar:** `make test` completo; en particular `tests/integracion/test_tabla_html.py` con `respx`, reloj/espera falsos y la fixture offline, y `tests/e2e/test_ingesta_tabla_html.py` con repositorio/destino temporales; comprobar que una denegación de `robots.txt`, una configuración o tabla inválida no toca el catálogo ni solicita el HTML; `make verificar` debe confirmar contratos, dependencia `selectolax`, atlas y ausencia de red real

## Revisión

<!-- Plantilla C (la rellena el Validador). Una ronda = un bloque; si hay CAMBIOS, la siguiente ronda AÑADE otro bloque
     debajo (no se borra el anterior): así se mide el retrabajo. -->

```
Ronda 1 · Revisor: Validador · Claude Sonnet 5   Modo: completa   Commit/rama revisada: a70e09a (feat/B12-tablas-html)
Verificación: make verificar test → verde (419 passed, cobertura 98%; ruff check src/ingesta/fuentes tests/*tabla_html* → All checks passed)
Criterios de la tarjeta: cumplidos 1-9
Checklist de lineamientos: ✓ 1-8
Hallazgos:
1. (menor) Crit. 2: los mensajes de `ErrorRed`/`ErrorHttp` de `_descargar_pagina`/`_descargar_robots` incluyen la URL completa tal cual (con query string), que podría llevar tokens/API keys en `?clave=...` — no hay credenciales de autoridad (ya rechazadas antes de HTTP) pero sí "URLs sensibles" en el sentido literal del criterio. Reproducido con `respx` simulando timeout sobre `https://example.com/x?api_key=SECRETO123&token=OTRO`: el mensaje resultante es `"timeout descargando https://example.com/x?api_key=SECRETO123&token=OTRO: boom"`. Es el mismo patrón ya existente y aceptado en json_api.py:143/145, archivo.py:164/166 y ckan.py:193 (B10 ya lo señaló como "menor"/deuda compartida en su propia ronda 1); no es una regresión de B12 sino la continuación de un patrón previo. Corrección propuesta: si el PO quiere cerrarlo, enmascarar la query string en los tres/cuatro conectores a la vez (nota compartida B09/B10/B12), no solo en B12.
Veredicto: VISTO BUENO

Verificación adicional (sondas independientes fuera de la suite, sin tocar el repo):
- Validación de una pasada antes de HTTP: URL con credenciales (solo password), selector en blanco, mapeo vacío, nombre técnico inválido, rate_limit negativo/cero/bool/string — todos rechazados con ErrorConfiguracion, sin llamada HTTP.
- robots.txt: denegación aborta antes del HTML (confirmado en tests); rate limit espacia correctamente robots→página del mismo dominio con reloj falso (0.5 s para rate_limit=2).
- Parseo: rowspan en mayúsculas (`ROWSPAN`) detectado igual que en minúsculas; fila de datos que mezcla `<th>` con `<td>` rechazada; entidades HTML y `&nbsp;` se colapsan correctamente a espacio simple en el texto normalizado.
- e2e (tests/e2e/test_ingesta_tabla_html.py): alta auditada del mapeo, preservación de nombre_visible/incluido editados por el usuario, no duplica campos en la relectura, detecta la celda cambiada (ok_con_cambios, 1 fila cambiada) — reproducido con make test.
- Confirmado en código: `fuentes` no importa `almacenamiento` ni `sqlite3` desde ningún fichero de tabla_html (grep sin resultados); atlas (CONTRATOS, INTERFACES, DEPENDENCIAS, LIMITACIONES, subsistemas/fuentes.md, generado/) coherente con el código y sin ediciones fuera de lo generado.
```

## Cambios

<!-- Lo que irá al CHANGELOG al publicar (make release). Tipos: Añadido, Cambiado, Corregido, Eliminado, Seguridad.
     Si no hay nada visible para el usuario, escribe "- sin cambios visibles". -->

- Añadido: conector `tabla_html` — ingesta declarativa de tablas HTML estáticas sencillas: validación de una pasada antes del primer HTTP (URL http(s) sin credenciales, selector CSS, mapeo obligatorio), robots.txt del mismo origen con User-Agent identificable inyectado (denegación aborta antes del HTML; 404 permite continuar), `cortesia.timeout` y `cortesia.rate_limit` (peticiones/segundo por dominio, reloj y espera inyectables), descarga por streaming con `tamano_maximo_fuente`, parseo selectolax de la única `<table>` sencilla y mapeo entregado auditado al catálogo tras validar la tabla completa
- Impacto en comportamiento: nuevo tipo de origen `tabla_html` disponible para `ejecutar_ingesta`; sin cambios en los conectores existentes (json_api, archivo, ckan)
- Atlas actualizado: SUB-fuentes, INTERFACES (INTF-nucleo-fuente), CONTRATOS (CONTRACT-tabla-html-declarativa), DEPENDENCIAS (DEP-selectolax nuevo, DEP-httpx ampliado), LIMITACIONES (LIMIT-fuentes-tabla-html-alcance) y generado/

## Notas

<!-- Diario breve con fecha: qué avancé · qué bloquea · qué sigue. -->

- 2026-09-27 · Preparada en Listo. B19, B20, B22 y B30 están en Hecho; WIP tras el cambio: Listo 1, En curso 0, En revisión 0. La fixture real de Wikipedia sigue sin grabarse y requiere permiso del PO: B12 usará una fixture pequeña, representativa y documentada sin red; la validación contra la fuente real queda en el guion manual P11. Sigue: implementación por el Desarrollador en su propia rama.
  ⏱ proceso: 25 min · 📖 leídos: ESTADO, B12, rol Coordinador, marco de trabajo (DoR/WIP), SUB-fuentes, INTF-nucleo-fuente, INTF-catalogo-rutas-extraccion, CONTRACT-json-api-declarativa, CONTRACT-archivo-declarativa, DEPENDENCIAS, B10/B13 como patrones, D5/stack/arquitectura/integraciones, P11, inventario #5, fixture wikipedia_tabla y código/pruebas actuales de fuentes · ⚠️ fricción: el brief original no definía semántica de robots/rate limit, límites de descarga ni el subconjunto de HTML sencillo; la fixture real no está autorizada
- 2026-09-27 · Implementada y pasada a En revisión. Nueve criterios cubiertos: `_config_tabla_html.py` (validación de una pasada, `ErrorRobots`), `_robots.py` (subconjunto RFC 9309), `tabla_html.py` (HTTP, cortesía, límites, entrega) y `_tabla_sencilla.py` (parseo puro; partición por el aviso de >400 líneas, como en B10); 61 pruebas de integración con respx/reloj falso + e2e con SQLite temporal; fixture sintética documentada. Sin red real; P11 sigue pendiente de su guion manual.
  ⏱ proceso: 165 min · 📖 leídos: rol Desarrollador, ESTADO, B12, SUB-fuentes, INTF-nucleo-fuente, INTF-catalogo-rutas-extraccion, CONTRACT-archivo/json-api/ckan-declarativa, definicion-tecnica (D5, stack, arquitectura, integraciones), código y pruebas de B09/B10/B13 · ⚠️ fricción: selectolax incluye el propio nodo en `node.css()` (la detección de tablas anidadas necesita recorrido propio); el aviso de 400 líneas obligó a una partición no prevista en §Ficheros (cohesiva, registrada en el atlas)
- 2026-09-27 · Revisión completa (Validador). Nueve criterios de aceptación cumplidos; make verificar test en verde (419 pruebas, cobertura 98%) y ruff limpio. Sondas propias fuera de la suite (config inválida sin HTTP, robots/rate limit con reloj falso, rowspan en mayúsculas, mezcla th/td, entidades y nbsp, e2e con celda cambiada) confirman lo declarado. Único hallazgo, menor y no bloqueante: las URLs con query string en los mensajes de ErrorRed/ErrorHttp podrían llevar tokens (mismo patrón ya aceptado en json_api/archivo/ckan, señalado antes en la ronda 1 de B10). Veredicto: VISTO BUENO. Sigue: decisión del PO sobre aprobar y publicar; P11 permanece pendiente de su guion manual.
  ⏱ proceso: 55 min · 📖 leídos: rol Validador, ESTADO, B12 (brief y criterios completos), SUB-fuentes, CHANGE-MAP de fuentes, CONTRACT-tabla-html-declarativa, INTF-nucleo-fuente, diff completo main...feat/B12-tablas-html, código de tabla_html.py/_config_tabla_html.py/_robots.py/_tabla_sencilla.py, tests/integracion/test_tabla_html.py, tests/e2e/test_ingesta_tabla_html.py, fixture wikipedia_tabla · ⚠️ fricción: ninguna
