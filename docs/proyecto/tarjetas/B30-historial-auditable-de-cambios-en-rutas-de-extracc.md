# B30 — Historial auditable de cambios en rutas de extracción

ESTADO: Hecho
TIPO: funcionalidad
FASE: F01
PRIORIDAD: 4
CUBRE: —
PRUEBAS: —
RESPONSABLE: Desarrollador
MODELO: GLM 5.3 Flash
CREADA: 2026-09-24
INICIO: 2026-09-24
CIERRE: 2026-09-24
RAMA: feat/B30-historial-rutas
BLOQUEO: —
APROBADO: PO · 2026-09-24
VERSION: v0.0.1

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

- **Objetivo:** Mantener un historial inmutable y consultable de cada alta o cambio de `Campo.ruta_extraccion`, confirmado en la misma transacción que el estado vigente del campo
- **Contexto:** prerrequisito de B09 · SUB-catalogo y SUB-almacenamiento · CHANGE-MAP de almacenamiento: nueva migración y cambio de entidad `Campo` · nueva INTF-catalogo-rutas-extraccion, expuesta a `fuentes` sin SQL · API-almacenamiento-repositorio · CONTRACT-historial-rutas-atomico, CONTRACT-esquema-versionado y CONTRACT-identificadores-sql · `definicion-tecnica.md` §Arquitectura y §Modelo de datos (`Campo`) · D11 y ADR-0003. `almacenamiento` implementa la persistencia; `catalogo` posee el puerto que consume B09
- **Ficheros:** `src/ingesta/catalogo/` (puerto y tipos públicos del historial); `src/ingesta/almacenamiento/migraciones.py`; `src/ingesta/almacenamiento/modelos.py`; `src/ingesta/almacenamiento/_catalogo.py`; `src/ingesta/almacenamiento/repositorio.py` y `__init__.py` solo si la fachada/exportación lo exige; `tests/integracion/test_repositorio.py`; nuevo test de integración del historial si conviene separarlo; `docs/atlas/subsistemas/catalogo.md`; `docs/atlas/subsistemas/almacenamiento.md`; `docs/atlas/INTERFACES.md`; `docs/atlas/CONTRATOS.md`; `docs/atlas/DEPENDENCIAS.md`; `docs/atlas/generado/`
- **Criterios de aceptación:**
  1. una migración nueva, versionada y aditiva crea el historial de rutas sin editar migraciones aplicadas; cada evento guarda identificador, `campo_id`, `origen_id`, ruta anterior anulable, ruta nueva anulable, fecha/hora del reloj inyectado, actor no vacío, motivación y origen del cambio limitado a `manual`, `importacion` o `sistema`
  2. el alta inicial del campo y su primer evento se confirman o revierten juntos; registra ruta anterior nula, permite motivación vacía y usa actor/origen del cambio `sistema`. Si el alta no declara ruta, el evento conserva explícitamente ruta anterior y nueva nulas
  3. cambiar una ruta existente exige actor y motivación no vacíos y un origen del cambio válido; la actualización de `Campo.ruta_extraccion` y la inserción del evento son una sola operación transaccional. Cualquier validación o fallo inyectado deja tanto el campo como el historial en su estado anterior
  4. cambiar la ruta no modifica `nombre_visible` ni `incluido`; retirar un campo del mapeo (`incluido = false`) no elimina ni altera sus eventos. Los eventos son append-only e inmutables, también ante intentos de `UPDATE` o `DELETE` en el plano de control
  5. la consulta por campo devuelve todos sus eventos en orden cronológico determinista (fecha/hora y un desempate estable), como registros inmutables y sin exponer filas SQL; consultar un campo sin eventos devuelve una lista vacía y un campo inexistente mantiene el convenio de error del repositorio
  6. INTF-catalogo-rutas-extraccion permite dar de alta y cambiar rutas sin importar `sqlite3` ni `almacenamiento` desde `fuentes`; la implementación del puerto delega en el plano de control y conserva una sola frontera transaccional
  7. B09 recibe de su llamador un contexto de cambio y lo pasa sin reinterpretarlo al puerto: para aplicar un mapeo importado usa `origen_cambio="importacion"`, actor no vacío que identifica al importador/proceso y motivación obligatoria; para el descubrimiento/alta automática usa actor `sistema`, `origen_cambio="sistema"` y motivación opcional. Una futura edición humana usará `manual`, pero autenticación queda fuera de alcance
  8. las pruebas existentes siguen verdes y las nuevas cubren alta inicial, dos cambios con reloj controlado y consulta ordenada, preservación de `nombre_visible`/`incluido`, retirada sin borrado, los tres orígenes permitidos, rechazo de actor/motivación/origen incompletos y rollback en fallos entre actualizar el campo y anexar el evento
- **No-objetivos:** no implementar B09 ni ningún conector; no autenticación, usuarios, permisos o UI; no historial general de todos los atributos de `Campo`; no borrar ni reescribir eventos; no tocar datos ingeridos, versiones o `EstadoFila`; no mover B09 a En curso
- **Cómo probar:** `make test` completo; pruebas de integración con SQLite temporal y reloj inyectado que verifiquen ambos sentidos del rollback, eventos incompletos y orden determinista; reabrir una BD creada con la migración anterior y comprobar aplicación idempotente de la nueva; `make verificar` para validar atlas y que `fuentes` no importa `sqlite3` ni `almacenamiento`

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
Ronda 1 · Revisor: Validador · Claude (Sonnet 5)   Modo: completa (migración, transacciones, auditoría)   Commit/rama revisada: e4908c0 · feat/B30-historial-rutas vs main
Verificación: make verificar test → verde (verificar: 0 errores, 3 avisos ajenos CE1/CE3/NFR3; atlas OK; 77 pruebas, cobertura 98 %). Además, sondas propias sobre una BD temporal (fuera del repo).
Criterios de la tarjeta: cumplidos 1-3 y 5-8; el 4 NO se sostiene del todo (ver hallazgo 1)
  Comprobado OK: alta + evento y cambio + evento atómicos (rollback con fallo tras UPDATE/INSERT del campo y también con fallo tras anexar el evento, sondado aparte);
  triggers rechazan UPDATE y DELETE; actor/motivación/origen validados antes de escribir (y CHECK en BD para actor y origen); reloj inyectado y orden fecha+rowid;
  cambiar ruta no toca nombre_visible/incluido; retirada (incluido=0) sin tocar eventos; reapertura desde migración 1 → [1, 2] idempotente sin inventar eventos;
  campo sin eventos → [], inexistente → KeyError; alta sin ruta → evento con ambas rutas nulas; fuentes sin sqlite3 ni importaciones de almacenamiento
  (catalogo/rutas.py solo importa almacenamiento bajo TYPE_CHECKING; atlas-check OK).
Checklist de lineamientos: ✓ 1 (con reserva del 4), 2 (con menor 3), 3, 4, 5, 6, 7 · hallazgo en 1 y 2
Hallazgos:
 1. (BLOQUEANTE) La inmutabilidad se evade con REPLACE. Los triggers BEFORE UPDATE/DELETE no se disparan cuando un
    `INSERT OR REPLACE INTO campo_ruta_evento` (o `REPLACE INTO`) choca por PK, porque SQLite no ejecuta triggers de DELETE en ese
    caso con recursive_triggers desactivado (por defecto). Reproducido: tras el REPLACE, el evento inicial pasó a `ruta_nueva='$.PIRATA'`
    y actor 'x'. Incumple el criterio 4 (append-only, inmutable) y CONTRACT-historial-rutas-atomico. Añadir p. ej. un trigger
    BEFORE INSERT que aborte si ya existe el `id` (`WHEN EXISTS (SELECT 1 FROM campo_ruta_evento WHERE id = NEW.id)`) y una prueba
    con REPLACE. Como la migración 2 aún no se ha publicado (VERSION —), decidir con el PO si se edita o va como migración 3.
 2. (menor) Falta la prueba del sentido inverso del rollback: los tests inyectan el fallo sustituyendo `_anexar_evento_ruta` entero
    (solo cubre «UPDATE/INSERT del campo hecho, evento no»). Falta «evento anexado, fallo después» (sondado a mano: revierte bien) y
    un fallo real del INSERT del evento (p. ej. origen_cambio inválido que salte el CHECK de BD).
 3. (menor) Orden «cronológico» por texto: `fecha` se guarda con `isoformat()` y se ordena como cadena. Con un reloj inyectado con huso
    distinto de UTC, el orden no es cronológico (sondado: 10:00+05:00 queda DESPUÉS de 08:00Z). Con el reloj por defecto (UTC) no ocurre.
    Normalizar a UTC al escribir el evento, o exigirlo en el reloj, y probarlo.
 4. (menor) `rowid` como desempate: aquí es aceptable (tabla sin INTEGER PRIMARY KEY, DELETE bloqueado por trigger, no hay reutilización,
    y tras VACUUM el orden se conservó en la sonda de 30 eventos con misma fecha), pero SQLite no garantiza mantener rowids en VACUUM en
    tablas sin clave entera. Más sólido: columna `secuencia INTEGER` explícita e incremental. Documentar la limitación o cambiarlo.
 5. (menor) `cambiar_ruta_extraccion` lee `actual` ANTES de `BEGIN IMMEDIATE`: con dos conexiones/procesos (scheduler + web) `ruta_anterior`
    puede quedar obsoleta y romper la cadena del historial. Mover la lectura dentro de la transacción. (No reproducido; por lectura de código.)
 6. (menor) Cambiar a la misma ruta que ya tiene anexa un evento sin cambio real (ruta_anterior == ruta_nueva). Decidir si se rechaza o se ignora.
 7. Nota para B09: `transaccion()` usa BEGIN IMMEDIATE y no anida: llamar a `crear_campo`/`cambiar_ruta_extraccion` dentro de otra
    `with repo.transaccion()` falla («cannot start a transaction within a transaction», sondado). B09 debe llamarlos por separado o hay que decidir savepoints.
Veredicto: CAMBIOS   (bloqueante: 1; el resto, menores para esta ronda o notas)
```

```text
Ronda 2 · Revisor: Validador · Claude (Sonnet 5)   Modo: completa (migración, transacciones, auditoría)   Commit/rama revisada: 7ecec5d · feat/B30-historial-rutas vs main
Verificación: make verificar test → verde (verificar: 0 errores, 3 avisos ajenos CE1/CE3/NFR3; atlas OK; 85 pruebas, cobertura 98 %). Además, sondas propias sobre BD temporal fuera del repo (working tree limpio tras ellas).
Criterios de la tarjeta: cumplidos 1-8
  Hallazgos de la ronda 1, reproducidos:
  1. REPLACE: `INSERT OR REPLACE` con el mismo id → rechazado («no se permite REPLACE»); `REPLACE INTO` con id nuevo y misma (campo_id, secuencia) → rechazado (era la vía que
     escapaba a un trigger solo por id); UPDATE y DELETE siguen rechazados; el evento inicial queda intacto. Resuelto.
  2. Rollback: cubiertos los dos sentidos (fallo antes de anexar y fallo DESPUÉS de anexar el evento, ambos con estado idéntico tras revertir), el alta atómica, y un fallo real del
     CHECK de BD (origen 'pirata' saltando la validación previa → IntegrityError y nada persistido). En sonda propia, CHECK de origen y de actor vacío también rechazan. Resuelto.
  3. Husos: reloj +05:00 (10:00 → 05:00Z), UTC (08:00Z) y −03:00 (10:00 → 13:00Z) se persisten en UTC y la consulta los devuelve en orden cronológico correcto; un reloj sin huso
     se rechaza con ValueError sin escribir nada (ruta y eventos intactos). Resuelto.
  4. Secuencia: columna `secuencia` explícita, `UNIQUE (campo_id, secuencia)`, MAX+1 dentro de la transacción; orden `fecha, secuencia`; un campo legado sin eventos arranca en 1. Resuelto.
  5. Lectura dentro de BEGIN IMMEDIATE: `self.campo()` va dentro de `with self.transaccion()`. Sondado con dos conexiones: la segunda queda bloqueada («database is locked») mientras
     la primera tiene la transacción y, al recuperar el turno, lee la ruta ya confirmada y encadena bien (None→$.1, $.2→$.3). Resuelto.
  6. No-op: repetir la ruta vigente devuelve el campo sin anexar evento (comprobado con sonda y con la prueba, también None→None). Resuelto.
  7. Nota para B09: documentada en CONTRATOS (NOTA-PARA-B09), INTERFACES (USADO-POR) y SUB-catalogo; sondado que anidar `transaccion()` sigue fallando («cannot start a
     transaction within a transaction»), coherente con lo documentado. Resuelto.
  Migración 2 aditiva: `git diff main...HEAD` sobre migraciones.py solo tiene líneas añadidas (ninguna eliminada): la migración 1 no se toca. La migración 2 (aún sin publicar, VERSION —) se
  editó respecto a e4908c0 con la decisión del PO que consta en la nota del desarrollador; respecto a main sigue siendo una migración nueva y aditiva. Reapertura desde una BD de la
  migración 1 → [1, 2], idempotente, sin inventar eventos, y el primer cambio de un campo legado registra ($.vieja → $.nueva).
  Inmutabilidad: 3 triggers (BEFORE INSERT anti-REPLACE, BEFORE UPDATE, BEFORE DELETE) más CHECK de actor y origen; sin nuevas vías de escritura ni de borrado sobre los eventos.
  Arquitectura: `catalogo/rutas.py` importa almacenamiento solo bajo TYPE_CHECKING; `fuentes` sin sqlite3; atlas-check OK.
Checklist de lineamientos: ✓ 1-8
Hallazgos:
 1. (menor, sin bloquear) Falta una prueba automática de concurrencia (dos conexiones) que fije el hallazgo 5 de la ronda 1; hoy solo lo protege la lectura del código y mi sonda manual.
    Sugerido para una tarjeta técnica o para B09, no para esta.
 Nota para B09: ver NOTA-PARA-B09 (llamar a `crear_campo`/`cambiar_ruta_extraccion` por separado, sin transacción propia envolvente).
Veredicto: VISTO BUENO   (técnico; el cierre y APROBADO son del PO)
```

## Cambios

<!-- Lo que irá al CHANGELOG al publicar (make release). Tipos: Añadido, Cambiado, Corregido, Eliminado, Seguridad.
     Si no hay nada visible para el usuario, escribe "- sin cambios visibles". -->

- Añadido: historial inmutable y consultable de `Campo.ruta_extraccion`: migración 2
  (`campo_ruta_evento`, con triggers que rechazan UPDATE, DELETE y cualquier
  `INSERT OR REPLACE`/`REPLACE` que repita un identificador o la secuencia del campo),
  puerto INTF-catalogo-rutas-extraccion en `catalogo` (`PuertoRutasExtraccion`,
  `EventoRutaExtraccion`, `ORIGENES_CAMBIO`, `validar_contexto_cambio`) y en
  `Repositorio`: `cambiar_ruta_extraccion` y `historial_rutas_extraccion`.
- Impacto en comportamiento: `crear_campo` anexa ahora el primer evento del historial en
  la misma transacción del alta (actor/origen `sistema` por defecto; `importacion`/`manual`
  exigen motivación); cambiar una ruta exige actor y motivación no vacíos y origen válido,
  lee la ruta vigente dentro de la transacción y confirma ruta y evento juntos (rollback
  en ambos sentidos y ante un CHECK real de la base); repetir la ruta vigente es un no-op
  sin evento; la consulta devuelve registros inmutables en orden cronológico determinista
  (fechas persistidas en UTC, desempate por `secuencia` explícita, no rowid). Los campos
  creados antes de la migración no inventan eventos (historial vacío hasta su primer
  cambio). `fuentes` puede consumir el puerto de `catalogo` sin SQL; B09 debe invocar
  las operaciones auditadas por separado, sin envolverlas en otra transacción.
- Atlas actualizado: generado · subsistemas/catalogo.md (nueva) · subsistemas/almacenamiento.md ·
  INTERFACES (INTF-catalogo-rutas-extraccion, API-almacenamiento-repositorio) ·
  CONTRATOS CONTRACT-historial-rutas-atomico · INDEX.md. Nota: `modelos.py`,
  `repositorio.py` y `__init__.py` de almacenamiento no necesitaron cambios (los tipos
  del puerto viven en `catalogo`; la fachada no exportó nada nuevo).

## Notas

<!-- Diario breve con fecha: qué avancé · qué bloquea · qué sigue. -->

- 2026-09-24 · Preparada como dependencia previa de B09. La interfaz pertenece a `catalogo`; `fuentes` puede consumir ese puerto, pero sigue sin persistir ni conocer SQL. B09 permanece Listo y sin iniciar.
  ⏱ proceso: 15 min · 📖 leídos: ESTADO, roadmap F01, B09, definición técnica (arquitectura/modelo), SUB-almacenamiento, interfaces, contratos, dependencias, `_catalogo.py`, modelos y migraciones · ⚠️ fricción: la regla previa prohibía `fuentes` → `catalogo` pese a que B09 ya debía entregar cambios al catálogo
- 2026-09-24 · Implementados los ocho criterios: migración 2 aditiva con triggers de inmutabilidad, alta con primer evento atómico, cambio transaccional con validación previa, consulta cronológica (fecha + rowid) con tipos congelados, y pruebas de rollback con fallo inyectado, UPDATE/DELETE rechazados y reapertura de una BD de la migración 1. B09 sigue detenida con CAMBIOS, sin tocar.
  ⏱ proceso: 95 min · 📖 leídos: ficha desarrollador, B30, SUB-almacenamiento, SUB-catalogo (plantilla), INTERFACES, CONTRATOS, DEPENDENCIAS, INDEX, definición técnica §Arquitectura/§Modelo, ADR-0003, `_catalogo.py`, `_versiones.py`, `migraciones.py`, `modelos.py`, `repositorio.py`, test_repositorio, test_fachada_repositorio, conftest/ayudas, kit.mk, atlas.py · ⚠️ fricción: la superficie pública fija por test (B29) y la ordenación de imports de ruff exigieron ajustes menores; el evento guarda `rowid` como desempate, decisión documentada en el atlas.
- 2026-09-24 · Ronda 2, corrijo los 6 hallazgos y la nota: (1) migración 2 editada antes de publicarse (decisión del PO) con trigger BEFORE INSERT que rechaza id repetido y la colisión de `UNIQUE (campo_id, secuencia)` — por ahí escapaba un REPLACE con id nuevo — más pruebas de REPLACE por ambas vías; (2) pruebas nuevas de rollback tras anexar el evento y ante el CHECK real de `origen_cambio` (saltando la validación previa); (3) fechas normalizadas a UTC al persistir y un reloj sin huso se rechaza; prueba con relojes +05:00 y −03:00; (4) desempate por `secuencia` explícita, no rowid; (5) la lectura de la ruta vigente pasa dentro del `BEGIN IMMEDIATE`; (6) repetir la ruta vigente es no-op sin evento (probado también None→None); (7) nota para B09 documentada en contrato, interfaz y SUB-catalogo. B09 sigue detenida.
  ⏱ proceso: 40 min · 📖 leídos: ESTADO, ficha desarrollador, B30 (ronda 1), SUB-almacenamiento, SUB-catalogo, CONTRACT-historial-rutas-atomico, INTF-catalogo-rutas-extraccion, `migraciones.py`, `_catalogo.py`, `rutas.py`, `repositorio.py`, test_historial_rutas, conftest · ⚠️ fricción: el contrato estrenó el campo `NOTA-PARA-B09` (el kit no valida campos de CONTRATOS.md); si el Validador prefiere otro sitio, se mueve.
