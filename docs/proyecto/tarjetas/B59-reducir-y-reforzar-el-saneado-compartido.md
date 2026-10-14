# B59 — Reducir y reforzar el saneado compartido

ESTADO: Backlog
TIPO: tecnica
FASE: F03
PRIORIDAD: 35
CUBRE: NFR5
PRUEBAS: P08
RESPONSABLE: Desarrollador
MODELO: —
CREADA: 2026-10-14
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

- **Objetivo:** Reducir la deuda de tamaño y duplicación moviendo el saneado a un módulo de catálogo y unificando la petición HTTP de los conectores, a la vez que se cierran los casos de seguridad aplazados de B57.
- **Contexto:** tarjeta técnica fuera de la cadena de F02: no bloquea B55 ni el cierre de F02. Recoge las notas del PO 4 y 5 de la ronda 1 de B57 (puntuación tras URL con query e IPv6/credenciales inválidas), 11(b) y 15 (heurística conservadora para delimitadores sin codificar en `userinfo`) y el hallazgo 16 (la propiedad debe buscar un marcador fijo para detectar fugas parciales). SUB-catalogo §salud/saneado y §CHANGE-MAP; SUB-fuentes §política de reintentos y §CHANGE-MAP; INTF-catalogo-origenes, INTF-nucleo-fuente, CONTRACT-error-estructura y CONTRACT-sin-texto-claro-ni-telemetria. `origenes.py` supera el límite recomendado y `json_api.py`, `archivo.py` y `tabla_html.py` duplican `_pedir`; CKAN conserva su acción equivalente y la delegación en archivo. La documentación de `CONTRACT-error-estructura` mantiene líneas desfasadas, pero no se corrige en la rama de preparación B54.
- **Ficheros:** nuevo `src/ingesta/catalogo/_saneado.py`, reexportación compatible desde `catalogo/origenes.py` y `catalogo/__init__.py`; nuevo helper privado común de petición en `src/ingesta/fuentes/` y adaptación de `json_api.py`, `archivo.py`, `tabla_html.py` y `ckan.py` cuando corresponda sin cambiar sus contratos; `tests/unit/test_catalogo_origenes.py` o un unitario específico de saneado, pruebas de los cuatro conectores y `tests/integracion/test_seguridad.py`; actualización de `docs/atlas/CONTRATOS.md` §CONTRACT-error-estructura, fichas de catálogo/fuentes, interfaces y atlas generado en la rama de implementación.
- **Criterios de aceptación:**
  1. `detalle_error_seguro` y sus auxiliares salen a `catalogo/_saneado.py`, conservan la API pública y todos los casos vigentes; `origenes.py` vuelve a quedar bajo el límite recomendado sin introducir dependencias entre subsistemas.
  2. Se decide e implementa del lado seguro la familia 11(b)/15: delimitadores `/`, `?` o `#` sin codificar dentro de `userinfo`, incluidos impostores Unicode, no dejan visible ninguna parte del secreto. La propiedad de Hypothesis incrusta un marcador fijo dentro de la contraseña, antes de esos delimitadores, y afirma que el marcador no aparece; no se limita a comprobar que la contraseña aleatoria completa esté ausente.
  3. Se fijan regresiones para las notas 4 y 5: la puntuación de prosa tras una URL con query se conserva cuando sea inequívoca; IPv6 conserva una representación válida; credenciales inválidas o ambiguas se ocultan de forma conservadora, aunque se pierda legibilidad. P08 sigue en verde.
  4. Un helper `_pedir` común concentra política de reintentos, cortesía, ejecución de la petición y traducción de errores sin alterar validación, streaming, límites, robots ni delegación CKAN→archivo. Los cuatro conectores conservan recuperación, agotamiento, no reintento y `Retry-After`, y no hacen red real en pruebas.
  5. `docs/atlas/CONTRATOS.md` §CONTRACT-error-estructura deja de citar líneas desfasadas y el atlas describe los nuevos módulos y el helper común; `make atlas --check` y `make verificar test` quedan en verde.
- **No-objetivos:** no cambiar categorías ni semántica de avisos, salud o `ErrorEstructura:`; no añadir dependencias ni canales de red; no bloquear B54, B58, B55 ni el cierre de F02; no editar `CONTRATOS.md` en la rama `docs/B54-preparar`.
- **Cómo probar:** propiedades y casos dirigidos de saneado (marcador parcial, delimitadores ASCII/Unicode, puntuación e IPv6); suites de integración de `json_api`, `archivo`, `ckan` y `tabla_html` con clientes falsos/respx; `uv run pytest tests/unit/test_catalogo_origenes.py tests/integracion/test_{json_api,archivo,ckan,tabla_html,seguridad}.py`; `make atlas verificar test`.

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

- 2026-10-14 · Deuda técnica recogida del VISTO BUENO y de las decisiones del PO en B57.
  F03/prioridad 35 propuesta por impacto de seguridad y reducción previa a la escala; queda en
  Backlog y fuera de la cadena de F02.
