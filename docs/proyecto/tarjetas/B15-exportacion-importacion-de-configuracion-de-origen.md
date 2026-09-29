# B15 — Exportación/importación de configuración de orígenes

ESTADO: Hecho
TIPO: funcionalidad
FASE: F01
PRIORIDAD: 13
CUBRE: O2
PRUEBAS: —
RESPONSABLE: Desarrollador
MODELO: GLM 5.3 Flash
CREADA: 2026-09-18
INICIO: 2026-09-28
CIERRE: 2026-09-29
RAMA: feat/B15-bundle-configuracion
BLOQUEO: —
APROBADO: PO · 2026-09-29
VERSION: v0.3.0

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

- **Objetivo:** Exportar orígenes elegidos a un bundle JSON versionado e importarlo de
  forma previsualizable y atómica en otra instalación, sin trasladar credenciales ni
  datos ingeridos.
- **Contexto:** F01 · SUB-catalogo, con implementación del puerto en SUB-almacenamiento ·
  fila «Nuevo puerto o tipo público» del CHANGE-MAP de catálogo ·
  API-almacenamiento-repositorio, INTF-catalogo-origenes,
  INTF-catalogo-rutas-extraccion e INTF-catalogo-carpetas ·
  CONTRACT-historial-rutas-atomico, CONTRACT-esquema-versionado y
  CONTRACT-carpetas-eliminacion-conserva · `definicion-tecnica.md` §Modelo de datos
  (regla del bundle) · charter §Dentro del producto · D3, D7 y D8. B16 ya aporta la
  jerarquía de carpetas y B22 la programación; B25 no bloquea porque toda referencia o
  material de credenciales se excluye. La importación usa `origen_cambio="importacion"`
  al registrar las rutas de extracción y no puede envolver las operaciones auditadas en
  una transacción anidada.
- **Ficheros:** `src/ingesta/catalogo/bundle.py`, `src/ingesta/catalogo/__init__.py`,
  `src/ingesta/almacenamiento/puerto_bundle.py`,
  `src/ingesta/almacenamiento/__init__.py`,
  `tests/unit/test_catalogo_bundle.py`, `tests/integracion/test_bundle.py`,
  `tests/unit/test_fachada_repositorio.py`, `docs/atlas/subsistemas/catalogo.md`,
  `docs/atlas/subsistemas/almacenamiento.md`, `docs/atlas/INTERFACES.md` y
  `docs/atlas/CONTRATOS.md`.
- **Criterios de aceptación:**
  1. exportar una selección existente produce JSON UTF-8 determinista con
     `schema_version = 1` y solo los destinos referenciados, las carpetas necesarias
     (incluidos sus ancestros), los orígenes seleccionados y sus campos; conserva
     configuración de extracción, clave, programación, política de versiones, cortesía,
     destino y organización, pero no incluye ejecuciones, versiones de datos,
     `EstadoFila`, errores de salud ni fechas operativas
  2. el bundle no contiene `credenciales_ref`, claves, secretos ni cadenas de conexión;
     solo admite destinos `sqlite_interna` y `csv`, y para el destino interno representa
     el tipo lógico sin copiar rutas locales ni identificadores propios de la instalación
  3. antes de escribir, el importador valida por completo estructura, tipos, referencias,
     versión de esquema y valores cerrados; JSON malformado, una versión no soportada,
     referencias colgantes o un tipo no disponible producen un error de catálogo estable
     y dejan la instalación intacta
  4. la vista previa es de solo lectura y enumera, como mínimo, altas de carpetas,
     destinos, orígenes y campos, reutilizaciones compatibles y conflictos; detecta
     colisiones con carpetas/orígenes/destinos existentes usando las mismas reglas
     canónicas del catálogo y no realiza HTTP ni programa trabajos
  5. confirmar exige el bundle ya validado y una decisión explícita sin conflictos; crea
     todo en una única operación atómica, remapea los identificadores del bundle a los de
     destino, reutiliza el destino SQLite interno y destinos CSV de configuración idéntica,
     y conserva el árbol completo y la asignación de cada origen
  6. cada origen importado conserva todos los valores exportables y cada campo conserva
     nombre técnico/visible, descripción, tipo, inclusión y ruta de extracción; el alta
     inicial de cada ruta queda auditada con actor no vacío, motivación y
     `origen_cambio="importacion"`, sin reescribir el historial del sistema origen
  7. si cualquier escritura de la confirmación falla —incluido un campo o una rama
     profunda del árbol— se revierte el lote completo: no quedan destinos, carpetas,
     orígenes, campos ni eventos parciales
  8. exportar en una base con al menos dos orígenes que comparten destino y carpetas
     anidadas, e importar el resultado en otra base limpia, produce la misma configuración
     observable salvo identificadores y fechas locales; reexportarla da un bundle
     semánticamente equivalente y ninguna operación toca la red
- **No-objetivos:** interfaz web o CLI para descargar/subir el bundle; XML; fusionar o
  sobrescribir conflictos; trasladar credenciales, datos ingeridos, ejecuciones,
  versiones o historial previo; admitir `bd_externa`; arrancar el scheduler de la
  instalación receptora (la composición lo reconciliará al iniciar).
- **Cómo probar:** `uv run pytest tests/unit/test_catalogo_bundle.py
  tests/integracion/test_bundle.py tests/unit/test_fachada_repositorio.py` y después
  `make verificar test`; incluir sondas de bundle con secretos señuelo ausentes del JSON,
  vista previa sin cambios, referencias/versión inválidas, colisiones, rollback con fallo
  inyectado y round-trip entre dos SQLite temporales sin red.

## Revisión

<!-- Plantilla C (la rellena el Validador). Una ronda = un bloque; si hay CAMBIOS, la siguiente ronda AÑADE otro bloque
     debajo (no se borra el anterior): así se mide el retrabajo. -->

```
Ronda 1 · Revisor: Validador · Claude (Validador)   Modo: completa   Commit/rama revisada: abdcaa9 · feat/B15-bundle-configuracion (diff desde main c9fc969)
Verificación: make verificar test secretos → verde (771 pruebas, cobertura 98 %, bundle.py y puerto_bundle.py al 100 %, 0 errores, 2 avisos no bloqueantes por diarios 27 y 28/09, ATLAS OK); las 58 pruebas de la tarjeta pasan
Criterios de la tarjeta: falta 4 y 5 (hallazgos 1 y 2); 1, 2, 3, 6, 7 y 8 cumplidos en lo probado
Checklist de lineamientos: ✓ 1-8 salvo hallazgo en corrección funcional (1, 2)
Hallazgos:
1. (BLOQUEANTE) Un hijo de carpeta NUEVA se reutiliza contra una carpeta RAÍZ local homónima y se pierde el árbol. src/ingesta/almacenamiento/_bundle_plan.py:~108-125 (bucle de carpetas): padre_local = local_carpeta_de.get(padre) es None si el padre es un alta, y la búsqueda `c.carpeta_padre_id == padre_local` con None casa con raíces locales. Criterio 4/5 (conservar el árbol completo y su asignación). Reproducción: origen en A/B en la base 1; en la base 2 existe solo la raíz "B"; vista previa reutiliza "B" y la importación crea "A" vacía y deja el origen en la raíz "B" (carpetas: A raíz, B raíz; origen.carpeta_id = B raíz). Corrección: distinguir "padre no resuelto por ser alta" de "raíz" (un hijo de alta siempre es alta) y añadir prueba de regresión.
2. (BLOQUEANTE) Colisión de nombre de destino csv no detectada: la vista previa dice sin conflictos y la importación falla con sqlite3.IntegrityError crudo (destino.nombre UNIQUE), no un error de catálogo estable. _bundle_plan.py:~64-80 y puerto_bundle.py:_insertar_destino. Criterios 3/4 (colisiones con destinos existentes con las reglas canónicas; error estable). Reproducción: base 2 con destino csv "csv:x" carpeta "otra"; bundle con csv "csv:x" carpeta "uno" → vista_previa conflictos=(), importar lanza IntegrityError (la transacción sí revierte). Corrección: registrar ConflictoBundle("destino", …) cuando el nombre exista con otra configuración (o renombrar de forma determinista, decisión del PO) y probarlo.
Veredicto: CAMBIOS
```

```
Ronda 2 · Revisor: Validador · Claude (Validador)   Modo: completa   Commit/rama revisada: 0797d6f · feat/B15-bundle-configuracion (correcciones 0f981fe..0797d6f; compatibilidad con el diff completo desde main c9fc969)
Verificación: independiente, no copiada del relevo. Las 63 pruebas dirigidas pasan (test_catalogo_bundle, test_bundle, test_fachada_repositorio); make verificar test secretos → 776 pruebas, cobertura 98 %, bundle.py y puerto_bundle.py al 100 %, 0 errores, 2 avisos no bloqueantes por diarios 27 y 28/09, ATLAS OK, gitleaks sin secretos. Alcance del diff de código de la corrección: solo _bundle_plan.py y puerto_bundle.py (+ pruebas y atlas); sin cambios en firmas ni __all__ públicos.
Reproducción propia (script fuera del repo, bases SQLite temporales):
 - H1 con profundidad 4: origen en A/B/C/D; receptora con raíces B, C y D preexistentes → la vista previa da altas A(raíz), B(bajo A), C(bajo B), D(bajo C) sin reutilizar ninguna raíz homónima; la importación deja A, A/B, A/B/C, A/B/C/D más B, C y D raíz intactas y el origen en A/B/C/D.
 - H1 con A ya existente: A se reutiliza y B/C/D son altas bajo la cadena correcta (una raíz B homónima no se toma).
 - H1 raíz auténtica compatible: se reutiliza (prueba de la tarjeta + verificada).
 - H2: csv "csv:x" con carpeta distinta, y con claves de configuración adicionales → ConflictoBundle("destino","csv:x") en la vista previa; importar lanza ErrorBundle "bundle_error_conflictos", no escapa sqlite3.IntegrityError; el estado completo de carpeta/destino/origen/campo/campo_ruta_evento es idéntico antes y después; dos vistas previas consecutivas son iguales (determinista). Mismo nombre y misma configuración → reutilización (prueba de la tarjeta).
Criterios de la tarjeta: 1-8 cumplidos; 4 y 5 (los abiertos en la ronda 1) ahora cumplidos.
Checklist de lineamientos: ✓ 1-8.
Cierre de hallazgos:
 1. CERRADO. _bundle_plan.py:119-148 separa explícitamente tres estados (raíz auténtica del bundle → padre_local None con búsqueda contra raíces locales; padre alta del propio bundle → alta directa sin buscar; padre reutilizado → resuelto en local_carpeta_de). Ya no hay un None ambiguo; puerto_bundle.py:_ejecutar indexa carpeta_local[padre] sin .get, de modo que un padre irresuelto sería KeyError visible en vez de raíz silenciosa (y el plan garantiza que no ocurre). Reexportación conserva A/B semántico. Sin escrituras parciales: el plan sigue rehaciéndose dentro del BEGIN IMMEDIATE.
 2. CERRADO. _bundle_plan.py:106-112 comprueba el nombre solo tras descartar la reutilización por carpeta idéntica, de modo que la regla B23 no cambia y la colisión con otra configuración es conflicto y no renombra ni fusiona. La confirmación aborta antes de escribir. Atlas (almacenamiento.md, CONTRACT-bundle-traslado-configuracion) coherentes con el código.
Hallazgos nuevos:
 - Ninguno bloqueante.
 - (menor, sin acción requerida en B15) Cobertura de _bundle_plan.py 98 %: líneas 159-160 (ValueError de normalizar_identificador) son de la ronda 1, no de la corrección.
Veredicto: VISTO BUENO
```

## Cambios

<!-- Lo que irá al CHANGELOG al publicar (make release). Tipos: Añadido, Cambiado, Corregido, Eliminado, Seguridad.
     Si no hay nada visible para el usuario, escribe "- sin cambios visibles". -->

- Añadido: exportación/importación de la configuración de orígenes como bundle JSON
  versionado (B15). En `catalogo`: el modelo y puerto públicos (`PuertoBundle` con
  `BundleDatos` y DTO congelados), la validación completa del esquema 1 y la
  serialización determinista UTF-8 (`schema_version = 1`). En `almacenamiento`:
  `RepositorioBundle` — exportar una selección (solo destinos referenciados, carpetas
  con ancestros, orígenes y campos; el destino interno solo como tipo lógico; jamás
  `credenciales_ref`, secretos, ejecuciones, versiones, salud ni fechas operativas;
  autovalida la salida contra el mismo esquema del importador), vista previa de solo
  lectura (altas, reutilizaciones compatibles y conflictos con las reglas canónicas del
  catálogo, sin HTTP ni scheduler) e importación atómica (exige bundle validado y
  `DECISION_SIN_CONFLICTOS`; remapea identificadores, reutiliza la SQLite interna y los
  csv idénticos, conserva árbol, asignación y valores exportables, audita cada alta
  inicial de ruta con `origen_cambio="importacion"` y revierte el lote completo ante
  cualquier fallo).
- Impacto en comportamiento: puramente aditivo — no cambia `Repositorio` ni ninguna
  firma existente; el traslado queda listo para una futura interfaz (fuera de alcance
  aquí). Módulos nuevos: `catalogo/bundle.py`, `catalogo/_bundle_esquema.py`,
  `catalogo/_bundle_tipos.py`, `almacenamiento/puerto_bundle.py`,
  `almacenamiento/_bundle_plan.py`.
- Atlas actualizado: generado · subsistemas/catalogo.md · subsistemas/almacenamiento.md ·
  INTERFACES INTF-catalogo-bundle · CONTRATOS CONTRACT-bundle-traslado-configuracion.

## Notas

<!-- Diario breve con fecha: qué avancé · qué bloquea · qué sigue. -->

- 2026-09-28 · DoR completado y prioridad 13 propuesta como siguiente trabajo de F01:
  B09/B10/B12/B13 cubren las tres vías, B22 la programación y B16 la jerarquía que el
  bundle debe conservar. B15 completa una capacidad explícita del alcance y deja después
  B18, B25 y B26; no sustituye el guion manual P11 ni los casos obligatorios aún
  pendientes del cierre de fase. WIP tras el cambio: Listo 1, En curso 0, En revisión 0.
  Sigue: decisión del PO sobre prioridad y autorización; no se ha iniciado implementación.
  ⏱ proceso: 25 min · 📖 leídos: AGENTS/AGENTS.proyecto, rol Coordinador, marco de
  trabajo, ESTADO, roadmap F01, plan de pruebas, riesgos, B15, SUB-catalogo, modelo de
  datos, interfaces/contratos relacionados y puertos/modelos actuales · ⚠️ fricción: el
  brief original no fijaba semántica de colisiones, atomicidad, remapeo de identificadores
  ni el límite entre importar configuración y activar el scheduler
- 2026-09-28 · Implementación completa en `feat/B15-bundle-configuracion` (los 8
  criterios; 58 pruebas nuevas, 771 en total en verde con `make verificar test
  secretos`). Decisiones: la importación NO envuelve `crear_campo`/`crear_origen`
  (no anidan) — replica sus INSERTs dentro de UNA `transaccion()` propia y anexa a mano
  el evento inicial con `origen_cambio="importacion"`; colisiones solo de orígenes
  (normalización + reserva `__historico`, también intra-bundle): carpetas y destinos
  compatibles se REUTILIZAN (forma canónica entre hermanas; destino interno siempre;
  csv por carpeta idéntica), no hay fusiones; la exportación autovalida el bundle contra
  el esquema del importador (URL con credenciales incluida); el orden canónico del JSON
  es semántico (por nombre) para que la reexportación sea comparable entre
  instalaciones; errores `ErrorBundle` con códigos `bundle_error_*` estables, sin
  entradas i18n todavía (no hay interfaz que los muestre: quedan para su tarjeta).
  Sigue: revisión del Validador. ⏱ proceso: 150 min · 📖 leídos: rol Desarrollador,
  ESTADO, B15, SUB-catalogo/SUB-almacenamiento, API-almacenamiento-repositorio,
  INTF-catalogo-origenes/rutas/carpetas, CONTRACT-historial-rutas-atomico /
  esquema-versionado / carpetas-eliminacion-conserva, definicion-tecnica (D3, D7, D8,
  regla del bundle), código de catalogo y almacenamiento · ⚠️ fricción: el límite de
  400 líneas obligó a partir los módulos (`_bundle_esquema`, `_bundle_tipos`,
  `_bundle_plan`); el orden canónico por id aleatorio rompía la equivalencia del
  round-trip y hubo que hacerlo semántico
- 2026-09-29 · Corrección de la ronda 1, los dos BLOQUEANTES, misma rama (decisión
  aplicada del hallazgo 2: NO se renombra automáticamente). Hallazgo 1: `planificar`
  distingue ya «raíz auténtica del bundle» de «hijo cuyo padre es un alta del propio
  bundle» —en el segundo caso el hijo es también alta bajo ese padre lógico y nunca se
  busca contra raíces locales, sin el None ambiguo— y `_ejecutar` resuelve el padre de
  cada alta solo desde carpetas ya locales (reutilizada o alta previa). Hallazgo 2: un
  destino del bundle cuyo nombre ya exista aquí con otra configuración registra ahora
  `ConflictoBundle("destino", …)` en la vista previa y la confirmación aborta con
  `bundle_error_conflictos` antes de escribir: ningún `sqlite3.IntegrityError` expuesto
  y la instalación intacta; mismo nombre con configuración idéntica sigue
  reutilizándose y el csv con carpeta idéntica y nombre distinto conserva la regla de
  reutilización de B23. Pruebas de regresión nuevas (5; 776 en total en verde con
  `make verificar test secretos`): A/B con «B» raíz preexistente (la vista previa
  anuncia A y B bajo A, la importación deja A/B, la raíz queda separada, el origen
  dentro de A/B y la reexportación conserva la estructura), variante de profundidad
  A/B/C con «C» raíz preexistente, raíz auténtica compatible que SÍ se reutiliza, csv
  homónimo con configuración idéntica reutilizable y csv homónimo con otra
  configuración bloqueado sin escrituras. Atlas: reglas del plan actualizadas en
  SUB-almacenamiento y CONTRACT-bundle-traslado-configuracion. Sigue: revisión ronda 2.
  ⏱ proceso: 60 min · 📖 leídos: rol Desarrollador, B15 con la ronda 1,
  SUB-almacenamiento, CONTRACT-bundle-traslado-configuracion, `_bundle_plan.py`,
  `puerto_bundle.py`, `_bundle_esquema.py` y `test_bundle.py` · ⚠️ fricción: el
  hallazgo 2 dejaba abierta la alternativa de renombrar y hubo que esperar la decisión
  funcional (sin renombrar) para cerrarlo
