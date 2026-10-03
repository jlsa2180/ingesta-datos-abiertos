# B20 — Núcleo: ejecución de una ingesta y detección de cambios por hash

ESTADO: Hecho
TIPO: funcionalidad
FASE: F01
PRIORIDAD: 4
CUBRE: CE2, NFR4
PRUEBAS: P01, P12, P13
RESPONSABLE: Desarrollador
MODELO: GLM 5.3 Flash
CREADA: 2026-09-21
INICIO: 2026-09-23
CIERRE: 2026-09-24
RAMA: feat/B20-nucleo-ingesta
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
APROBADO: PO · AAAA-MM-DD   (lo escribe el PO en un commit suyo: make verificar comprueba el autor)
VERSION: la rellena `make release`
-->

## Brief

- **Objetivo:** Ejecutar la ingesta de un origen y calcular qué filas son nuevas, cambiadas o eliminadas por hash
- **Contexto:** depende de B19 y B21 · SUB-nucleo · D5, D11 · ADR-0005 · entidades `Ejecucion`, `VersionDatos`, `EstadoFila` · usa las interfaces de B21; `nucleo` no toca SQL ni HTTP
- **Ficheros:** src/ingesta/nucleo/ejecutor.py, src/ingesta/nucleo/cambios.py, tests/unit/test_hash.py, tests/e2e/test_cambio_detectado.py
- **Criterios de aceptación:**
  1. los campos de la clave se leen de `Origen.clave`, nunca de una constante global; con clave configurada, la clave canónica se obtiene de esos campos y el hash de fila del contenido normalizado; sin clave, el hash de fila actúa como clave y no existe la categoría «cambiada»; P12 cubre determinismo, orden declarado y cambio de celda con Hypothesis
  2. una ejecución termina exactamente en `ok_sin_cambios`, `ok_con_cambios` o `error`; registra totales de filas nuevas, cambiadas y eliminadas, y no publica conteos parciales en caso de error; una entrada vacía aplica explícitamente la política acordada (error registrado o todas las filas anteriores como eliminadas) y las claves duplicadas se rechazan y registran, sin colapsarlas en silencio
  3. compara con `EstadoFila` en el plano de control y obtiene los mismos conteos para `sqlite_interna` y `csv`; una segunda entrada controlada contiene al menos una fila de cada categoría (P01 y completa P13)
  4. coordina la confirmación definida por B21: solo publica `VersionDatos` y el nuevo `EstadoFila` después de confirmar el destino; ante fallo conserva la versión anterior y registra `error`
  5. `solo_ultima` conserva una versión vigente y `historico` delega la retención en B21; el hash de archivo queda registrado en ambas políticas
- **No-objetivos:** no scheduler (B22); no conectores reales ni HTTP (usa una `Fuente` falsa); no implementar persistencia
- **Cómo probar:** `make test` con P01, P12 y la igualdad de conteos de P13; todos los datos de entrada son fixtures locales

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

```
Ronda 1 · Revisor: Validador (IA, distinto del Desarrollador)   Modo: completa   Commit/rama revisada: 1cbc02a (entrega funcional) · feat/B20-nucleo-ingesta, sobre main 1c9106e (0 commits por detrás); ce135f4 solo añade diario
Verificación: make verificar test → verde (0 errores, 4 avisos ajenos: CE1/CE3/NFR3 y kit 1.14.1 disponible; ATLAS OK; 61 tests pasan, cobertura nucleo 100 %, total 98 %)
Reproducido: P01 (test_un_cambio_en_la_fuente_produce_ok_con_cambios_con_los_conteos_exactos) · P12 (10 tests unitarios con Hypothesis, verdes) · P13 conteos (test_los_mismos_conteos_con_sqlite_interna_y_csv: igual resultado, conteos, hash de archivo y estado de filas) y su corte a mitad en integracion/test_destinos (B21)
Criterios de la tarjeta: cumplidos
  1. Clave leída de Origen.clave (ejecutor.py pasa origen.clave; no hay constante global; un test con clave anio/poblacion lo prueba); hash SHA-256 de JSON canónico con columnas ordenadas; sin clave el hash hace de clave y «cambiada» no existe. Probado además con un sondeo propio: reordenar filas y columnas → ok_sin_cambios.
  2. Estados finales exactos; en error los conteos quedan a None; entrada vacía → error por política explícita, primera ingesta vacía incluida; duplicadas (también idénticas) → error listándolas, sin versión ni estado escritos. Conteos exactos nueva/cambiada/eliminada verificados (2/1/1 con es cambiada, fr eliminada, it y pt nuevas).
  3. Paridad sqlite_interna/csv con la misma entrada en dos pasos.
  4. Fallo al publicar (destino que corta) → error, versión vigente y EstadoFila intactos; solo se llama a publicar_version (B21), sin método nuevo en el plano de control.
  5. solo_ultima deja una versión vigente; historico con versiones_max=2 retira la más antigua vía B21; hash_archivo registrado en ambas.
Arquitectura: nucleo sin SQL ni HTTP (rg sin coincidencias; atlas --check OK); importa solo de almacenamiento y depende de un Protocol Fuente.
Checklist de lineamientos: ✓ 1-8
Hallazgos:
  1. (menor) La clave canónica no distingue el tipo: id 1 e id "1" (o None y "null") dan la misma clave y se rechazan como duplicadas (falso duplicado, error registrado, nunca colapso silencioso). Sondeado. Nota para el conector JSON (B09): normalizar el tipo de la clave, o incluir el tipo en la clave canónica en una tarjeta futura.
  2. (menor) Valores NaN/Infinity se aceptan y se serializan como «NaN» (JSON no estándar); es determinista pero un NaN cambia el hash de forma poco útil. Nota para B09/B13: los conectores deben normalizar nulos y no finitos (el docstring ya lo exige).
  3. (menor) La atomicidad ante fallo del destino se prueba en nucleo solo con sqlite_interna; el corte del CSV se prueba en B21 (test_destinos), no a través de ejecutar_ingesta. Cubierto en la práctica por reutilizar publicar_version; valorar una prueba e2e con csv al llegar B22.
  4. (menor) Si cerrar_ejecucion fallase tras publicar, la ejecución quedaría abierta sin resultado; caso remoto, fuera del alcance de B20 (nota para B24 si se decide barrer ejecuciones huérfanas).
Veredicto: VISTO BUENO
```

## Cambios

<!-- Lo que irá al CHANGELOG al publicar (make release). Tipos: Añadido, Cambiado, Corregido, Eliminado, Seguridad.
     Si no hay nada visible para el usuario, escribe "- sin cambios visibles". -->

- Añadido: `nucleo.ejecutar_ingesta` (`ejecutor.py`): ejecuta la ingesta de un origen con cualquier `Fuente` y deja la `Ejecucion` terminada exactamente en `ok_sin_cambios`, `ok_con_cambios` o `error`, con totales completos de filas nuevas, cambiadas y eliminadas (en `error`, ningún conteo parcial y la versión anterior sigue vigente).
- Añadido: `nucleo.cambios`: clave canónica leída siempre de `Origen.clave` (sin clave, el hash de fila hace de clave y no existe la categoría «cambiada»); hash de fila y de archivo deterministas (SHA-256 sobre JSON canónico; el orden de columnas y de filas no cuenta); entrada vacía → `error` por política explícita (no elimina lo ingerido); claves duplicadas → rechazo registrado listándolas.
- Impacto en comportamiento: primera pieza funcional del núcleo sobre el esqueleto de B19/B21. P01 pasa (cambio con las tres categorías), P12 con Hypothesis y los conteos de P13 (misma detección con `sqlite_interna` y `csv`). La coordinación atómica y la retención siguen enteramente en `publicar_version` (B21); el hash de archivo queda registrado en `VersionDatos` con ambas políticas; el id de versión lo genera el ejecutor y es único en todo el plano de control.
- Atlas actualizado: generado · subsistemas/nucleo.md (nueva) y subsistemas/almacenamiento.md (referencias a B20 en presente) · INTERFACES API-nucleo-ejecutar-ingesta e INTF-nucleo-fuente · CONTRATOS CONTRACT-cambios-por-hash · FLUJOS FLOW-ingesta-con-cambio · LIMITACIONES LIMIT-nucleo-avisos-sin-persistir

## Notas

<!-- Diario breve con fecha: qué avancé · qué bloquea · qué sigue. -->

- 2026-09-21 · Nueva en la migración: alcance de F01 sin tarjeta en v1.0.
- 2026-09-22 · Hallazgo 4 de la revisión de B02: la PoC guardaba `origen.clave`, pero calculaba con una constante global; B20 debe leer siempre la clave configurada en `Origen`.
- 2026-09-22 · Hallazgo 5 de la revisión de B02: una entrada vacía provocaba `IndexError` antes de registrar la ejecución y las claves duplicadas se colapsaban silenciosamente; B20 debe definir la política de vacío y registrar el rechazo de duplicados.
- 2026-09-23 · Implementado en feat/B20-nucleo-ingesta (cobertura de nucleo 100 %; 61 tests en verde). Decisiones de política: entrada vacía → `error` (una extracción vacía se trata como fallo de la fuente, no como borrado) y claves duplicadas → `error` listándolas (ni colapso ni "gana la primera"). La clave canónica lleva prefijo de longitud por campo (imposible colisionar por separadores); por eso las claves del estado de filas se ven como `2:es`. Colaboración con `Repositorio` exactamente la prevista (B29): `iniciar/cerrar_ejecucion`, `estado_fila`, `destino` y `publicar_version`; no se añadió ningún método nuevo al plano de control. Los avisos de evolución de columnas no caben en `Ejecucion` (sin columna): vuelven en `ResumenIngesta.avisos`, registrado como LIMIT-nucleo-avisos-sin-persistir para B23.
  ⏱ proceso: 55 min · 📖 leídos: AGENTS.md, AGENTS.proyecto.md, rol Desarrollador, ESTADO, tarjeta B20, SUB-almacenamiento, INDEX, INTERFACES, CONTRATOS, FLUJOS, LIMITACIONES, definicion-tecnica §Modelo de datos, ADR-0005, plan-pruebas, lineamientos §Revisión, glosario, código de almacenamiento y tests · ⚠️ fricción: los primeros tests asumieron claves sin prefijo (`es` vs `2:es`) y el test de paridad comparó `version_id` (único por origen, como debe ser); ambos se corrigieron en el mismo bucle.
