# B26 — Portabilidad: verificación en macOS, Windows y Linux

ESTADO: Hecho
TIPO: tecnica
FASE: F01
PRIORIDAD: 16
CUBRE: NFR1
PRUEBAS: P04
RESPONSABLE: Desarrollador
MODELO: GLM 5.3 Flash
CREADA: 2026-09-21
INICIO: 2026-10-01
CIERRE: 2026-10-01
RAMA: feat/B26-portabilidad
BLOQUEO: —
APROBADO: PO · 2026-10-01
VERSION: v0.4.0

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

- **Objetivo:** Demostrar, desde instalaciones limpias del mismo commit, que la aplicación se
  instala con el lock vigente y ejecuta la misma ingesta de fixture en macOS, Windows y Linux,
  dejando evidencia reproducible para resolver P04
- **Contexto:** NFR1 · `plan-pruebas.md` P04 y §6 paso 2 · Python 3.12 y `uv.lock` son
  la base común · las rutas y temporales deben ser portables y no depender de shell POSIX.
  B37/P11 continúa en paralelo durante su ventana de siete días: B26 usa exclusivamente un
  checkout, entorno, fixture y temporales propios, sin acceder a la instalación de aceptación.
  La ingesta común es la fixture versionada de World Bank que recorre
  `FuenteJsonApi` → núcleo → SQLite y es servida por `respx`, sin red real
- **Ficheros:** nuevo `docs/proyecto/aceptacion/P04.md`; nuevo workflow de proyecto
  `.github/workflows/portabilidad.yml` para ejecutar el guion en runners limpios cuando proceda;
  `docs/proyecto/plan-pruebas.md` solo para registrar el veredicto final de P04; ajustes de
  portabilidad y sus pruebas únicamente si el guion descubre un defecto reproducible. No modificar
  `.github/workflows/verificar.yml`, gestionado por el kit
- **Criterios de aceptación:**
  1. `docs/proyecto/aceptacion/P04.md` define un único guion copiable, sin `make` ni sintaxis
     específica de Bash o PowerShell, que parte de un checkout limpio, fija Python 3.12, ejecuta
     `uv sync --frozen` y registra commit, SO, arquitectura y versiones de Python y `uv`
  2. macOS, Windows y Linux ejecutan el mismo commit, `uv.lock`, comandos y fixture versionada;
     cada ejecución usa un entorno virtual y directorio temporal nuevos, sin base, caché de
     aplicación, configuración ni artefactos de otra plataforma
  3. en los tres sistemas la importación de `ingesta` funciona y el selector de
     `tests/e2e/test_ingesta_json_api.py` indicado en P04 termina en verde, sin red externa y con
     la misma secuencia observable: `ok_con_cambios` (3 nuevas), `ok_sin_cambios` y
     `ok_con_cambios` (1 cambiada); no se comparan bytes de SQLite dependientes de plataforma
  4. un workflow nuevo, propiedad del proyecto, ejecuta trabajos separados sobre los runners
     alojados `windows-2025` y `ubuntu-24.04`; macOS se acredita con el procedimiento local
     aislado o un runner limpio. Cada trabajo genera un resumen y un artefacto de texto
     `p04-<so>-<sha>` con retención explícita de 90 días. Ningún trabajo cancelado u omitido
     cuenta como evidencia
  5. la evidencia por sistema identifica commit, imagen/versión del SO, arquitectura, Python,
     `uv`, comandos, salida y código final; una tabla en `docs/proyecto/aceptacion/P04.md` conserva
     el veredicto y enlaces a la ejecución/artefacto antes de que caduquen los logs, sin guardar
     secretos, datos reales ni entornos virtuales
  6. cualquier diferencia se reproduce en un checkout limpio: si requiere código, se abre una
     tarjeta de defecto con prueba de regresión; si solo requiere documentación o workflow, se
     corrige dentro de B26. No se ocultan fallos con comandos alternativos por plataforma
  7. P04 permanece `pendiente` hasta que las tres evidencias válidas cumplan; solo entonces se
     actualiza a `pasa` y `make verificar test` queda verde
  8. ninguna ejecución de B26 lee o modifica la instalación, base, procesos, configuración,
     fuentes, credenciales, tarjeta ni evidencia de B37/P11
- **No-objetivos:** no empaquetado como aplicación de escritorio, instalador nativo, firma o
  publicación; no ampliar versiones de Python; no probar fuentes reales, red, scheduler ni P11;
  no resolver defectos funcionales ajenos mediante esta tarjeta; no modificar ficheros del kit;
  no tocar ni reutilizar recursos o evidencia de B37
- **Cómo probar:** seguir literalmente `docs/proyecto/aceptacion/P04.md` sobre el mismo commit en
  los tres sistemas; conservar los logs del workflow y la evidencia local aislada; ejecutar al
  final `make verificar test` en un entorno compatible con `make`. El núcleo portable del guion es
  `uv sync --frozen --python 3.12`, la sonda de entorno/importación y
  `uv run --python 3.12 pytest -q
  tests/e2e/test_ingesta_json_api.py::test_la_ingesta_worldbank_publica_la_version_y_entrega_el_mapeo_al_catalogo`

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
Ronda 1 · Revisor: Claude (Validador)   Modo: ligera   Commit/rama revisada: 7ad4650 · feat/B26-portabilidad (evidencia del commit 9cf37da)
Verificación: make verificar test → verde (0 errores, 2 avisos de diario ajenos; atlas OK; 827 passed, cobertura 98 %).
  Se ejecutó en el worktree con "avisar_version_kit": false (workaround de B48); sin él, el kit aborta por el defecto B48 (nota para B48, no de B26).
Criterios de la tarjeta: cumplidos (1-8)
Checklist de lineamientos: ✓ 1-8
Hallazgos:
 1. (menor) seguimiento.config.json: el workaround "avisar_version_kit": false entra en el diff de la rama y llegaría a main. Nota para B48: revertirlo al corregir el kit (ya anotado en la propia clave); el PO decide si lo acepta en main mientras tanto.
 2. (menor) aceptacion/P04.md, sección final previa ("No queda un bloqueo de entrada…") sigue diciendo "P04 sigue pendiente y B26 no puede cerrarse…". Está subsumida por "Resultado de B26: P04 pasa", pero queda texto obsoleto; conviene marcarlo como histórico.
 3. (menor) La evidencia de macOS es un log local autoinformado (clon en /tmp ya eliminado) y no es reproducible por el revisor; admisible según el criterio 4 ("procedimiento local aislado"). Los enlaces de Windows/Linux (run 36920913375) no se verificaron en línea, solo su coherencia con el workflow; el guion y los comandos del workflow coinciden literalmente.
 4. (menor, informativo) El workflow solo se dispara por push que toque su propio fichero o manualmente; correcto para evidencia, pero la comprobación de portabilidad no se repite sola ante cambios futuros del lock.
Veredicto: VISTO BUENO
```

## Cambios

<!-- Lo que irá al CHANGELOG al publicar (make release). Tipos: Añadido, Cambiado, Corregido, Eliminado, Seguridad.
     Si no hay nada visible para el usuario, escribe "- sin cambios visibles". -->

- Añadido: workflow propio `.github/workflows/portabilidad.yml` con jobs separados sobre
  `windows-2025` y `ubuntu-24.04` que ejecutan el guion de P04 y publican resumen y artefactos
  `p04-<so>-<sha>` (90 días); evidencia de las tres plataformas consolidada en
  `aceptacion/P04.md` y log macOS en `aceptacion/evidencia/p04-macos-9cf37da.txt`.
- Impacto en comportamiento: ninguno en el producto (solo CI y documentación de aceptación);
  P04 pasa a `pasa` en `plan-pruebas.md`.
- Atlas actualizado: ninguno (no hay código de producto nuevo).

## Notas

<!-- Diario breve con fecha: qué avancé · qué bloquea · qué sigue. -->

- 2026-09-21 · Nueva en la migración: `make verificar` detectó que NFR sin tarjeta tenía caso obligatorio en F01.
- 2026-10-01 · DoR completada y P04 separado de B37. macOS 26.6.2 arm64 disponible y
  comprobado en worktree aislado con Python 3.12.13: `uv sync --frozen` y las 2 pruebas E2E de
  ingesta de fichero pasan. Linux está disponible mediante GitHub Actions (`ubuntu-latest`) y
  tiene ejecuciones anteriores verdes, pero la ejecución del commit actual fue cancelada antes
  de ejecutar pasos y no sirve como evidencia. Windows no tiene job configurado ni evidencia.
  No hay Docker ni Podman local para una comprobación Linux independiente. Estos puntos no
  impiden autorizar el trabajo, pero Windows y una ejecución Linux no cancelada bloquean cerrar
  P04.
- 2026-10-01 · Conciliadas `docs/B26-portabilidad` y `docs/B26-portabilidad-dor`. P04 se
  ejecutará en Windows sobre el runner alojado de GitHub Actions `windows-2025`, con logs de la
  ejecución, resumen y artefacto de texto retenido 90 días; el veredicto y los enlaces se
  consolidan en `aceptacion/P04.md`. Linux queda confirmado operativo: la reejecución
  `36875491444` adquirió `ubuntu-latest`, completó instalación, `make verificar` y todas las
  pruebas en 30 s. Elegidos runners concretos, sin bloqueo de entrada: B26 puede permanecer
  `Listo`; obtener las tres evidencias es trabajo de la propia tarjeta, no una precondición.
- 2026-10-01 · En curso. Plan: commit candidato con el workflow propio
  `.github/workflows/portabilidad.yml` (jobs `windows-2025` y `ubuntu-24.04` que ejecutan el
  guion de P04 y publican resumen y artefacto `p04-<so>-<sha>` con 90 días de retención);
  evidencia macOS local en clon desechable del mismo SHA; veredictos y enlaces a la tabla de
  `aceptacion/P04.md`. Sin acceso a checkout, procesos ni evidencia de B37/P11.
- 2026-10-01 · Evidencia P04 completada y válida en el commit `9cf37dabf0b2e37498ea8a2482d9430ae3edc995`:
  macOS 26.6.2 arm64 local aislado (clon desechable en `/tmp`, eliminado al terminar) y jobs en
  verde de `windows-2025` (38 s) y `ubuntu-24.04` (13 s) en la
  [ejecución 36920913375](https://github.com/jlsa2180/ingesta-datos-abiertos/actions/runs/36920913375),
  con artefactos retenidos 90 días. En los tres sistemas `uv sync --frozen --python 3.12` terminó
  con código 0 sin tocar el lock, la sonda importó `ingesta` desde el checkout, el selector P04
  pasó y el checkout quedó sin cambios versionados. Ninguna ejecución cancelada u omitida; la
  primera copia del workflow (`695ccd7`) se descartó como evidencia y se reejecutó todo en el SHA
  final. P04 → `pasa` en `plan-pruebas.md`. Alta de B48 (kit roto en worktrees) con el
  workaround `avisar_version_kit: false` a revertir cuando el kit lo corrija. Sin acceso al
  checkout, procesos ni evidencia de B37/P11.
