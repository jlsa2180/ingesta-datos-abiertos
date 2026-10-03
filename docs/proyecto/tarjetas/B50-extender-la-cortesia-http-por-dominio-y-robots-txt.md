# B50 — Extender la cortesía HTTP por dominio y robots.txt

ESTADO: Listo
TIPO: funcionalidad
FASE: F02
PRIORIDAD: 20
CUBRE: NFR5, NFR6, R2
PRUEBAS: P14, P08, P09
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

- Añadido: …
- Impacto en comportamiento: …
- Atlas actualizado: generado · subsistemas/… · INTERFACES API-… · CONTRATOS … · ninguno

## Notas

<!-- Diario breve con fecha: qué avancé · qué bloquea · qué sigue. -->

- 2026-10-03 · Tarjeta preparada para F02. Prioridad propuesta, pendiente de decisión del PO.
