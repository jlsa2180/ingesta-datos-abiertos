# B29 — Refactorizar repositorio de almacenamiento antes de B20

ESTADO: Hecho
TIPO: tecnica
FASE: F01
PRIORIDAD: 3
CUBRE: —
PRUEBAS: —
RESPONSABLE: Desarrollador
MODELO: GLM 5.3 Flash
CREADA: 2026-09-23
INICIO: 2026-09-23
CIERRE: 2026-09-23
RAMA: refactor/B29-repositorio-almacenamiento
BLOQUEO: —
APROBADO: PO · 2026-09-23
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

- **Objetivo:** Dividir `src/ingesta/almacenamiento/repositorio.py` separando las altas y consultas de orígenes/destinos de las operaciones de versiones/estado de filas, sin cambiar comportamiento ni APIs públicas
- **Contexto:** deuda detectada y aceptada al cerrar B21; debe completarse antes de B20 · SUB-almacenamiento · CHANGE-MAP: «Nueva columna de entidad» y «Cambio en la escritura de datos» como zonas de riesgo, aunque esta tarjeta no cambia esquema ni escritura · API-almacenamiento-repositorio · CONTRACT-identificadores-sql, CONTRACT-publicacion-atomica, CONTRACT-esquema-versionado y CONTRACT-destinos-paridad · `definicion-tecnica.md` §Modelo de datos · ADR-0003 y ADR-0005. `Repositorio` sigue siendo la fachada pública y todos los colaboradores extraídos comparten su misma conexión y frontera transaccional
- **Ficheros:** `src/ingesta/almacenamiento/repositorio.py`; nuevos módulos privados bajo `src/ingesta/almacenamiento/` para (a) altas/consultas de orígenes, destinos y su catálogo asociado y (b) versiones/estado de filas; `tests/integracion/test_repositorio.py`; `tests/integracion/test_transaccion.py`; `tests/integracion/test_destinos.py`; `docs/atlas/subsistemas/almacenamiento.md`; `docs/atlas/INTERFACES.md`; `docs/atlas/generado/`
- **Criterios de aceptación:**
  1. `Repositorio` conserva su ruta de importación, constructor, métodos públicos, firmas, tipos de retorno y excepciones; `src/ingesta/almacenamiento/__init__.py` no cambia su API pública
  2. las altas y consultas de orígenes/destinos quedan separadas de las operaciones de `VersionDatos`/`EstadoFila` en módulos privados cohesivos; `repositorio.py` permanece como fachada y queda por debajo del umbral de 400 líneas sin desactivar ni elevar `max_lineas_fichero`
  3. la extracción no cambia SQL, migraciones, normalización de identificadores, orden de operaciones ni semántica transaccional: `publicar_version`, la compensación CSV y `transaccion()` usan la misma conexión y conservan CONTRACT-publicacion-atomica
  4. pasan sin modificaciones funcionales los 38 tests heredados de B21, incluidos los de repositorio, transacción y destinos; cualquier prueba estructural nueva solo puede fijar la API o la separación y no sustituye esa regresión
  5. `make verificar` ya no muestra el aviso de `repositorio.py` mayor de 400 líneas; el atlas generado y la ficha SUB-almacenamiento reflejan los nuevos papeles/rutas y usan el ID exacto `LIMIT-almacenamiento-csv-un-escritor`
- **No-objetivos:** no implementar B20 ni iniciar/mover su tarjeta; no añadir comportamiento, entidades, migraciones o API; no cambiar destinos, políticas de retención, atomicidad ni la limitación CSV; no elevar/ignorar el umbral de tamaño; no hacer una reescritura general del subsistema
- **Cómo probar:** ejecutar `make test` y comprobar que los 38 tests de B21 siguen verdes; ejecutar `make verificar` y confirmar que no aparece el aviso de archivo mayor de 400 líneas; comprobar `wc -l src/ingesta/almacenamiento/repositorio.py` (< 400) y que `from ingesta.almacenamiento import Repositorio` mantiene constructor y métodos; revisar en particular `tests/integracion/test_repositorio.py`, `test_transaccion.py` y `test_destinos.py`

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
Ronda 1 · Revisor: Validador (IA, distinto del Desarrollador)   Modo: completa   Commit/rama revisada: 35144dc · refactor/B29-repositorio-almacenamiento
Verificación: make verificar test → verde (0 errores, 3 avisos CE1/CE3/NFR3 ajenos a B29; ATLAS OK; 42 tests pasan, cobertura 97 %; sin aviso de fichero >400 líneas)
Criterios de la tarjeta: cumplidos
  1. __init__.py sin cambios en el diff; Repositorio conserva ruta, constructor y API (test estructural + comparación AST).
  2. _catalogo.py (211) y _versiones.py (142) separados; repositorio.py = 140 líneas; max_lineas_fichero sin tocar (pyproject y scripts fuera del diff).
  3. Comparación AST con main: todos los métodos y funciones movidos (incluidos _nuevo_id y _ultimo_id) son idénticos (SQL, docstrings, orden de operaciones, excepciones); ninguno falta ni sobra salvo los dos mixins.
     publicar_version/compensación CSV (revertir_publicacion con self.transaccion()) y transaccion() usan la misma self._conexion.
  4. Ningún test heredado tocado (el diff solo añade tests/unit/test_fachada_repositorio.py, +56): test_destinos 12 + test_repositorio 14 + test_transaccion 3 + test_humo 9 = 38 heredados, verdes; +4 estructurales verdes.
  5. Atlas generado y ficha SUB-almacenamiento actualizados; LIMIT-almacenamiento-csv-un-escritor exacto en LIMITACIONES.md:10 y almacenamiento.md:93.
Checklist de lineamientos: ✓ 1-8
  Mixins: MRO Repositorio(MixinCatalogo, MixinVersiones) sin colisión de nombres ni estado propio; dependencias implícitas (_conexion, _ahora, _fila, transaccion, origen) las aporta la fachada y están documentadas en las docstrings; sin SQL fuera de almacenamiento; sin ciclos de importación (repositorio -> _catalogo/_versiones).
Hallazgos:
  1. (menor, sin acción requerida) Acoplamiento implícito de los mixins con la fachada (self._fila, self._conexion) sin Protocol/tipado: aceptable y documentado en esta tarjeta; si B20 añade más colaboradores, valorar un Protocol. Nota para B20.
  2. (menor) La tarjeta habla de "38 tests heredados de B21 (repositorio, transacción, destinos)": esos tres ficheros suman 29; el total 38 incluye los 9 de test_humo. Solo redacción; no afecta.
Veredicto: VISTO BUENO
```

## Cambios

<!-- Lo que irá al CHANGELOG al publicar (make release). Tipos: Añadido, Cambiado, Corregido, Eliminado, Seguridad.
     Si no hay nada visible para el usuario, escribe "- sin cambios visibles". -->

- sin cambios visibles: refactor interno del subsistema `almacenamiento`; `Repositorio` conserva su ruta de importación, constructor, métodos públicos, firmas, SQL, migraciones y semántica transaccional
- Impacto en comportamiento: ninguno; los 38 tests heredados de B21 pasan sin modificaciones funcionales y se añaden 4 pruebas estructurales que fijan la fachada (`tests/unit/test_fachada_repositorio.py`). `repositorio.py` queda en 140 líneas (antes 462) y `make verificar` ya no muestra el aviso de fichero mayor de 400 líneas
- Atlas actualizado: generado · subsistemas/almacenamiento.md (papeles, CHANGE-MAP, reglas) · INTERFACES.md (API-almacenamiento-repositorio) · CONTRATOS: ninguno

## Notas

<!-- Diario breve con fecha: qué avancé · qué bloquea · qué sigue. -->

- 2026-09-23 · `repositorio.py` (462 líneas) dividido en dos módulos privados cohesivos: `_catalogo.py` (destinos, carpetas, orígenes y campos) y `_versiones.py` (`VersionDatos`/`EstadoFila`, incluida la compensación de publicaciones). Los métodos se movieron literalmente a mixins privados de la misma clase, así que no cambia SQL, orden de operaciones ni frontera transaccional (`publicar.py` y `destino.py` siguen importando `Repositorio` desde `.repositorio`). El ID `LIMIT-almacenamiento-csv-un-escritor` ya consta exacto en LIMITACIONES.md y en la ficha SUB-almacenamiento (lo corrigió el Coordinador al preparar B29, bda2f1e); la forma con espacio solo queda en §Revisión de B21, acta histórica que no se edita. B20 sigue Listo y sin iniciar.
  ⏱ proceso: 45 min · 📖 leídos: AGENTS.md, AGENTS.proyecto.md, rol Desarrollador, ESTADO, tarjeta B29, SUB-almacenamiento, API-almacenamiento-repositorio, lineamientos-desarrollo §Revisión, operativa-agentes §Relevo, código de almacenamiento y tests · ⚠️ fricción: la corrección del ID ya estaba hecha al preparar la tarjeta, así que aquí solo cabía verificarla; menor: mi test de superficie pública omitió `origen` y lo ajusté antes del commit.
- 2026-09-23 · Preparada a partir de los dos hallazgos menores de la ronda 3 de B21; prioridad anterior a B20 para retirar la deuda antes de ampliar el repositorio. B20 permanece Listo y sin iniciar.
  ⏱ proceso: 10 min · 📖 leídos: ESTADO, roadmap F01, rol Coordinador, marco de trabajo, B20, B21, SUB-almacenamiento, API-almacenamiento-repositorio y contratos de almacenamiento · ⚠️ fricción: la tarjeta ya estaba generada como borrador sin completar
