# B16 — Organización de orígenes en carpetas y subcarpetas

ESTADO: Hecho
TIPO: funcionalidad
FASE: F01
PRIORIDAD: 12
CUBRE: O2
PRUEBAS: P05
RESPONSABLE: Desarrollador
MODELO: GLM 5.3 Flash
CREADA: 2026-09-18
INICIO: 2026-09-28
CIERRE: 2026-09-28
RAMA: feat/B16-organizacion-origenes
BLOQUEO: —
APROBADO: PO · 2026-09-28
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

- **Objetivo:** Permitir que una persona organice los orígenes en una jerarquía de carpetas y
  subcarpetas desde la web local, sin alterar ni perder los orígenes al reorganizar el árbol.
- **Contexto:** SUB-catalogo, SUB-almacenamiento, SUB-web y SUB-config · CHANGE-MAP: nuevo puerto o
  tipo público de catálogo y nuevas rutas/pantallas web · D4 y D7 · `definicion-tecnica.md` §Modelo
  de datos (`Carpeta`, `Origen.carpeta_id`) y §Interfaz MVP · API-config-i18n,
  API-web-crear-app, API-web-rutas-origenes e INTF-catalogo-origenes. El esquema ya contiene
  `carpeta` auto-referenciada y `origen.carpeta_id`; B16 completa su contrato público, persistencia
  y manejo web. B15 consumirá después esta estructura al exportar/importar el bundle: no se crea
  el bundle en B16.
- **Ficheros:** `src/ingesta/catalogo/` (DTO y puerto públicos),
  `src/ingesta/almacenamiento/_catalogo.py`, `repositorio.py` y adaptador del puerto,
  `src/ingesta/web/app.py`, `plantillas/`, `src/ingesta/config/i18n/`, composición, pruebas
  unitarias/de integración/E2E y atlas afectado. Migración solo si el contrato exige una
  restricción que el esquema actual no pueda expresar sin ella.
- **Criterios de aceptación:**
  1. `catalogo` expone DTO congelados y un puerto público, sin tipos de `almacenamiento`, para
     listar el árbol completo, crear, renombrar, mover y eliminar carpetas, y mover un origen a
     una carpeta o a la raíz. `web` solo consume ese puerto; no importa `almacenamiento`,
     `sqlite3` ni tipos privados.
  2. La persistencia admite profundidad ilimitada y devuelve un árbol determinista. Crear o
     renombrar exige nombre no vacío y sin colisión normalizada entre carpetas hermanas; mover una
     carpeta a sí misma o bajo cualquiera de sus descendientes se rechaza sin cambios parciales.
  3. La web de orígenes muestra la raíz y la jerarquía navegable. Permite crear, renombrar, mover y
     eliminar carpetas, además de mover orígenes entre cualquier carpeta y la raíz; tras cada
     operación válida responde con redirección y el estado persistido es visible al recargar.
  4. Eliminar una carpeta nunca elimina orígenes. Antes de confirmar, la web informa cuántos
     orígenes directos y subcarpetas se verán afectados; al confirmar, sus orígenes directos y sus
     subcarpetas pasan a la carpeta padre (o a la raíz), conservando íntegramente el subárbol y los
     identificadores. La operación completa es atómica.
  5. Una carpeta u origen inexistente, una combinación padre/hijo inválida y una colisión producen
     errores estructurados del puerto y una respuesta HTTP legible (`404` para recursos ausentes;
     `400` para operación inválida), sin filtrar SQL ni dejar mutaciones parciales. Las peticiones
     modificadoras exigen confirmación explícita cuando eliminan una carpeta.
  6. Todos los textos visibles, incluidos árbol, formularios, confirmación y errores, existen en
     español e inglés mediante `config.i18n`; P05 sigue en verde y no hay texto de interfaz en duro.
  7. Las pruebas unitarias cubren las reglas puras y los ciclos; integración usa SQLite real y
     prueba profundidad mayor que dos, orden, colisiones, movimientos, borrado atómico y ausencia
     de borrado de orígenes; una prueba E2E recorre crear subcarpeta → mover origen → renombrar →
     eliminar con confirmación → comprobar reubicación. Sin Internet, `sleep` ni escrituras fuera
     de temporales.
  8. La estructura persistida queda expuesta por un contrato estable que B15 pueda serializar más
     adelante, y el atlas documenta puerto, rutas, orden, errores y semántica de eliminación. B16
     no implementa exportación/importación ni afirma que el bundle exista.
- **No-objetivos:** exportar/importar bundles (B15); permisos por carpeta (F06); arrastrar y soltar,
  edición/borrado de orígenes, búsqueda, paginación, orden manual, contadores agregados ni cambiar
  destinos, conectores, scheduler o historial de ejecuciones.
- **Cómo probar:** pruebas dirigidas nuevas de catálogo/almacenamiento/web y E2E; después
  `make verificar test secretos`. Mantener P05 en verde.

## Revisión

<!-- Plantilla C (la rellena el Validador). Una ronda = un bloque; si hay CAMBIOS, la siguiente ronda AÑADE otro bloque
     debajo (no se borra el anterior): así se mide el retrabajo. -->

```
Ronda 1 · Revisor: Validador · Claude Sonnet 5   Modo: completa   Commit/rama revisada: 9de9ed3 (feat/B16-organizacion-origenes, diff 1f7ca9b..9de9ed3)
Verificación: make verificar test secretos → verde (717 passed, 98% cobertura total; puerto_carpetas.py 100%, catalogo/carpetas.py 99%, app.py 100%; gitleaks sin secretos; aviso no bloqueante: diario 2026-09-27 sin fin-dia). Afirmaciones del Desarrollador reproducidas de forma independiente y confirmadas exactas.
Criterios de la tarjeta: cumplidos 1-8
Checklist de lineamientos: ✓ 1-8
Hallazgos:
1. (menor) `forma_canonica_carpeta` (catalogo/carpetas.py:96) no aplica normalización Unicode de forma canónica (NFC/NFD): dos nombres visualmente idénticos pero con distinta composición de acentos (p. ej. "café" precompuesto vs. "cafe" + acento combinante, que algunos teclados/SO producen) no colisionan. Reproducible: `forma_canonica_carpeta("café") == forma_canonica_carpeta("cafe" + chr(0x301))` → False (NFC vs. NFD del mismo texto visual). Es una decisión de diseño documentada en las Notas ("colisión de hermanas por forma canónica... no por identificador SQL") y el propio texto de Cambios la acota a "ignorando mayúsculas y espacios", por lo que no incumple el criterio 2 tal como quedó redactado; se deja constancia para valorar si conviene ampliar la normalización en una tarjeta futura.
2. (menor) Documentación desactualizada tras el refactor de módulos (commit 637c728): `docs/atlas/CONTRATOS.md` (entrada CONTRACT-carpetas-eliminacion-conserva, campo SE-HACE-CUMPLIR-EN) y `docs/atlas/subsistemas/web.md` (líneas ~85 y ~147) siguen refiriéndose a "`app.py` (rutas de carpetas)"/"`app.py` `eliminar_carpeta`", pero esa función vive en `src/ingesta/web/rutas_carpetas.py:121` desde el propio refactor de esta rama. `INTERFACES.md` sí quedó correcto (apunta a `rutas_carpetas.py`). No afecta a ningún criterio de aceptación ni a la exactitud del puerto/rutas documentados en INTERFACES.md, pero conviene corregir la referencia cruzada.
Comprobado explícitamente (más allá de la checklist): DTO congelados y puerto público sin tipos de `almacenamiento` (grep limpio en `web/` y `catalogo/`); profundidad ilimitada sin recursión (`construir_arbol` iterativo, probado a 5 niveles); orden determinista (sin diacríticos + casefold + nombre exacto); nombres vacíos/solo espacios rechazados; colisión normalizada por mayúsculas/espacios verificada y consistente en crear/renombrar/mover; ciclos (a sí misma, hijo directo, nieto) rechazados sin cambios parciales; atomicidad real comprobada con fallo inyectado a mitad del `eliminar` (rollback verificado, nada a medias); eliminar jamás borra orígenes (verificado en código y en pruebas); reubicación de orígenes directos y subcarpetas en el padre conservando ids y subárbol, en una sola transacción; 404 para recursos ausentes y 400 para operación inválida con errores estructurados (`ErrorCarpeta.codigo`/`KeyError`), nunca por texto; confirmación explícita (`confirmar=si`) exigida antes de eliminar; i18n es/en completo y sin texto en duro (test_i18n.py con parity automática); sin alcance añadido (no hay exportación/importación, drag-and-drop, permisos, búsqueda, paginación ni orden manual; `fuentes`/`nucleo`/conectores/scheduler sin tocar); el diseño (Protocol + DTO congelados) no cierra la puerta a que B15 lo serialice después. Pruebas unitarias/integración/E2E dirigidas ejecutadas de forma independiente: 71/71 en verde.
Veredicto: VISTO BUENO
```

## Cambios

<!-- Lo que irá al CHANGELOG al publicar (make release). Tipos: Añadido, Cambiado, Corregido, Eliminado, Seguridad.
     Si no hay nada visible para el usuario, escribe "- sin cambios visibles". -->

- Añadido: carpetas y subcarpetas para organizar orígenes desde la web local, con
  profundidad ilimitada y orden determinista. La vista de orígenes muestra la raíz y el
  árbol navegable con su ruta de navegación, y permite crear, renombrar y mover carpetas,
  mover orígenes entre cualquier carpeta y la raíz, y eliminar carpetas con confirmación:
  al eliminar, los orígenes directos y las subcarpetas pasan a la carpeta padre (o a la
  raíz) conservando identificadores y subárbol — ningún origen se elimina nunca, y la
  operación es atómica.Errores legibles en el idioma de la sesión: 404 para recursos
  ausentes y 400 para operaciones inválidas (nombre vacío, colisión de nombres que
  coincidan ignorando mayúsculas y espacios, o mover una carpeta dentro de sí misma o de
  una subcarpeta). Todo el texto visible existe en español e inglés.
- Impacto en comportamiento: `GET /origenes` muestra ahora la carpeta pedida (raíz por
  defecto) en lugar de todos los orígenes; el árbol lateral permite navegar. `crear_app`
  exige el nuevo puerto `carpetas` (cambio de firma deliberado, llamadores actualizados:
  composición y pruebas). El `ResumenOrigen` de `PuertoOrigenes` incorpora `carpeta_id`
  (opcional, compatible). B16 entrega el contrato estable `PuertoCarpetas` (DTO
  congelados, árbol determinista, semántica de eliminación) que B15 serializará en el
  bundle; B16 NO implementa exportación/importación.
- Atlas actualizado: generado · subsistemas/catalogo.md, subsistemas/almacenamiento.md,
  subsistemas/web.md, subsistemas/config.md e INDEX.md · INTERFACES API-web-crear-app,
  API-web-rutas-carpetas (nueva), API-web-rutas-origenes e INTF-catalogo-carpetas (nueva)
  · CONTRATOS CONTRACT-carpetas-eliminacion-conserva (nuevo).

## Notas

<!-- Diario breve con fecha: qué avancé · qué bloquea · qué sigue. -->

- 2026-09-28 · DoR completada tras B24. Se rompe la dependencia circular del brief inicial:
  B16 entrega la jerarquía y su contrato; B15 la consume después y será responsable de conservarla
  en el bundle. Prioridad 12 propuesta por valor visible y por desbloquear B15.
- 2026-09-28 · Implementación completa (Veredicto del Validador pendiente). Decisiones:
  colisión de hermanas por forma canónica (espacios colapsados + casefold), no por
  identificador SQL (las carpetas no derivan tablas); orden del árbol sin diacríticos +
  casefold + nombre exacto de desempate, construido de forma iterativa para que la
  profundidad ilimitada no dependa del límite de recursión; renombrar solo mayúsculas/
  espacios de sí misma no colisiona; mover al mismo padre es no-op; `eliminar` reubica
  primero (FK inmediatas) y borra después, en una transacción. `crear_app` exige
  `carpetas` (mismo criterio que `ejecuciones` en B24); el árbol se ofrece también como
  contrato estable para el bundle de B15. Los avisos de tamaño (>400 líneas) que la
  propia tarjeta provocó en `_catalogo.py` y `app.py` se resolvieron partiendo: mixins
  `_carpetas.py` y módulos web `rutas_carpetas.py`/`ayudas.py`. Qué sigue: revisión del
  Validador; P05 sigue en verde.
