# B16 — Organización de orígenes en carpetas y subcarpetas

ESTADO: En curso
TIPO: funcionalidad
FASE: F01
PRIORIDAD: 12
CUBRE: O2
PRUEBAS: P05
RESPONSABLE: Desarrollador
MODELO: GLM 5.3 Flash
CREADA: 2026-09-18
INICIO: 2026-09-28
CIERRE: —
RAMA: feat/B16-organizacion-origenes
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
Ronda 1 · Revisor: <rol · quién>   Modo: ligera | completa   Commit/rama revisada: …
Verificación: make verificar test → verde | rojo
Criterios de la tarjeta: cumplidos | falta X
Checklist de lineamientos: ✓ 1-8 | hallazgo en N
Hallazgos: 1. (BLOQUEANTE|menor) … | Ninguno
Veredicto: pendiente
```

## Cambios

<!-- Lo que irá al CHANGELOG al publicar (make release). Tipos: Añadido, Cambiado, Corregido, Eliminado, Seguridad.
     Si no hay nada visible para el usuario, escribe "- sin cambios visibles". -->

- Añadido: …
- Impacto en comportamiento: …
- Atlas actualizado: generado · subsistemas/… · INTERFACES API-… · CONTRATOS … · ninguno

## Notas

<!-- Diario breve con fecha: qué avancé · qué bloquea · qué sigue. -->

- 2026-09-28 · DoR completada tras B24. Se rompe la dependencia circular del brief inicial:
  B16 entrega la jerarquía y su contrato; B15 la consume después y será responsable de conservarla
  en el bundle. Prioridad 12 propuesta por valor visible y por desbloquear B15.
