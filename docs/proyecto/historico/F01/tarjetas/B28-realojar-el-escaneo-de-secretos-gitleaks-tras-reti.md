# B28 — Realojar el escaneo de secretos (gitleaks) tras retirar pre-commit en B19

ESTADO: Hecho
TIPO: tecnica
FASE: F01
PRIORIDAD: 9
CUBRE: NFR5
PRUEBAS: —
RESPONSABLE: Desarrollador
MODELO: GLM 5.3 Flash
CREADA: 2026-09-23
INICIO: 2026-09-27
CIERRE: 2026-09-27
RAMA: feat/B28-gitleaks
BLOQUEO: —
APROBADO: PO · 2026-09-27
VERSION: v0.2.0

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

- **Objetivo:** Restaurar un único escaneo efectivo y reproducible de secretos con gitleaks en el
  bucle local y en GitHub Actions, sin reinstalar pre-commit ni competir con los ganchos del kit.
- **Contexto:** depende de B19, terminada · hallazgos H3/H4 de su revisión · seguridad estática de
  `docs/proyecto/plan-pruebas.md` §2 · NFR5 y checklist de seguridad · el kit fija
  `core.hooksPath=ganchos` y sus ficheros son gestionados: el proyecto integra el escaneo mediante
  un objetivo propio de Make y el workflow del proyecto, no editando `ganchos/`, `scripts/` ni
  `kit.mk` · no afecta APIs ni contratos de ejecución del producto.
- **Ficheros:** `Makefile`, un instalador mínimo propiedad del proyecto fuera de `scripts/` (por
  ejemplo `tools/gitleaks.py`) si hace falta obtener el binario multiplataforma fijado y verificar
  su checksum, `.gitleaks.toml` solo si hacen falta reglas propias, retirada de la
  `.pre-commit-config.yaml` inerte, prueba/canario generado en un repositorio temporal bajo
  `tests/`, `docs/proyecto/plan-pruebas.md` y documentación operativa afectada. El workflow
  `.github/workflows/verificar.yml` es del kit: se comprueba, no se edita.
- **Criterios de aceptación:**
  1. Existe `make secretos`, documentado en `make help`, que ejecuta gitleaks en modo `detect`
     sobre el repositorio Git completo (no solo el diff o el árbol vigente), redacta el valor del
     secreto en la salida y devuelve código distinto de cero ante un hallazgo. El comando fija la
     versión soportada de gitleaks y da un error accionable si el binario no está disponible.
  2. `make verificar` continúa siendo propiedad del kit y no se modifica. `make test` depende de
     `secretos` antes de pytest, por lo que el `pre-push` nativo (`make verificar test`) y el bucle
     local bloquean un secreto sin instalar un segundo gancho.
  3. El job obligatorio `verificar` de `.github/workflows/verificar.yml` sigue sin cambios: ya usa
     `fetch-depth: 0` y ejecuta `make test`, que ahora incluye gitleaks. Así cada `pull_request` y
     `push` a `main` escanea el historial completo y un hallazgo falla el mismo check obligatorio,
     sin subir resultados ni secretos.
  4. Se elimina `.pre-commit-config.yaml`: reapareció en `main`, pero es inerte porque B19 retiró
     `pre-commit` y `make setup` activa exclusivamente los ganchos nativos del kit. No se reinstala
     `pre-commit` ni se cambia `core.hooksPath`.
  5. Si existe `.gitleaks.toml`, parte de la configuración por defecto y solo añade exclusiones
     estrechas, comentadas y ancladas a ruta/regla o huella; queda prohibida una allowlist global
     por palabra, entropía, extensión o directorio amplio. Los secretos reales nunca se versionan.
  6. Una prueba automatizada crea un repositorio Git temporal con una credencial ficticia canaria,
     demuestra que se detecta y que una excepción deliberada, si existe, solo excluye su ruta
     exacta. La prueba no versiona la canaria en este repositorio, no imprime el valor completo y no
     necesita red. Si el proyecto descarga el binario la primera vez, fija versión, plataforma y
     SHA-256, guarda solo el ejecutable en una ruta ignorada y reutiliza la caché; un fallo de red o
     checksum falla cerrado con instrucciones accionables.
  7. `docs/proyecto/plan-pruebas.md` refleja los comandos y lugares reales: gitleaks en
     `make secretos` y en CI. Markdownlint, retirado junto a pre-commit en B19, queda expresamente
     fuera de B28 y no se presenta como protección vigente.
  8. `make setup`, `make lint`, `make verificar`, `make test` y `make secretos` quedan verdes; no
     se modifican archivos gestionados por el kit ni se introduce una segunda infraestructura de
     hooks.
- **No-objetivos:** no recuperar pre-commit ni editar ganchos/scripts/kit; no escanear el equipo,
  variables del entorno, bases locales o remotos ajenos al repositorio; no rotar credenciales ni
  reescribir/purgar el historial (si aparece un secreto real, se abre defecto y el PO coordina la
  respuesta); no añadir auditoría de dependencias, SAST general, SBOM o markdownlint; no implementar
  el cifrado de credenciales de B25.
- **Cómo probar:** `make verificar test secretos`; comprobar que el objetivo usa el historial del
  clon y `--redact`; ejecutar la prueba canaria aislada; revisar que el workflow conserva
  `fetch-depth: 0`, dispara en PR/main y llama a `make test`; `rg -n 'pre-commit' Makefile pyproject.toml
  .github .pre-commit-config.yaml` debe confirmar que no queda mecanismo paralelo (la última ruta
  debe no existir). La prueba automática nunca hace red; CI es responsable de disponer del binario.

## Revisión

<!-- Plantilla C (la rellena el Validador). Una ronda = un bloque; si hay CAMBIOS, la siguiente ronda AÑADE otro bloque
     debajo (no se borra el anterior): así se mide el retrabajo. -->

```text
Ronda 1 · Revisor: Validador · Claude Sonnet 5   Modo: completa (seguridad)
Commit/rama revisada: 1097f69 (feat/B28-gitleaks, base main)
Verificación: make verificar test secretos → verde (421 pruebas + gitleaks 8.21.2,
  0 hallazgos en 178 commits de main); repetido tras `rm -rf .cache` (descarga fresca
  con SHA-256 verificado contra checksums.txt oficial de GitHub) y en un clon limpio
  en /tmp: mismo resultado en ambos casos.
Criterios de la tarjeta: cumplidos 1-8 (verificados de forma independiente, no solo
  leídos): historial completo (`--source` a la raíz del repo, no el diff), gitleaks
  v8.21.2 exacto + `--redact`, código de salida 1 ante hallazgo (probado con canaria
  real en repos temporales fuera de este proyecto), `.pre-commit-config.yaml`
  eliminado y sin pre-commit reinstalado (`rg pre-commit` limpio en Makefile/
  pyproject/uv.lock/.github), allowlist estrecha regla+ruta (probado que una canaria
  fuera de la ruta exenta sigue detectándose), `make test` depende de `secretos`
  (confirmado en Makefile y en la ejecución), workflow `.github/workflows/verificar.yml`
  y `ganchos/`, `scripts/`, `kit.mk`, `docs/proceso/` sin diff alguno, plan-pruebas.md
  §2 actualizado con el mecanismo real.
Checklist de lineamientos: ✓ 1-8
Hallazgos:
  1. (menor) `tools/gitleaks.py::descargar` no envuelve la extracción del tar/zip
     (`tarfile.open`/`zipfile.ZipFile` y el `next()` que busca el miembro) en manejo
     de errores: si el archivo descargado pasa la verificación SHA-256 pero no es un
     tar/zip válido (o no contiene el miembro esperado), la excepción se propaga sin
     capturar en vez de fallar con el mismo mensaje accionable que ya usan la descarga
     y el checksum. Probado de forma aislada monkeypatcheando `urllib.request.urlretrieve`
     para escribir bytes basura cuyo SHA-256 se hizo coincidir con el `SUMAS` fijado:
     `tarfile.ReadError: file could not be opened successfully (...)`, traza Python sin
     las instrucciones de `instrucciones()`. Es un caso de baja probabilidad en la práctica
     (el SHA-256 ya protege contra corrupción real de la descarga), pero el criterio 6
     pide explícitamente que "archivo corrupto… falle cerrado con instrucciones claras";
     hoy solo lo hace vía el paso de checksum, no vía la extracción. Corrección propuesta:
     envolver el bloque desde `abrir(temporal)` hasta `destino.chmod` en un
     `try/except (tarfile.TarError, zipfile.BadZipFile, StopIteration, OSError)` que
     borre `temporal`/`destino` y llame a `sys.exit` con el mismo formato de
     `instrucciones()`.
  2. (menor) `paquete.extract(miembro, destino.parent)` (tools/gitleaks.py:137) emite
     `DeprecationWarning: Python 3.14 will, by default, filter extracted tar archives...`
     en cada descarga (reproducido con `rm -rf .cache && make secretos`). No falla hoy
     (Python 3.12), pero es un riesgo de compatibilidad futura si el proyecto sube a
     Python 3.14: el comportamiento de extracción cambiará por defecto. Corrección
     propuesta: pasar `filter="data"` explícito a `.extract(...)`.
  3. (nota, no bloqueante) El commit `2e92535` (formateo de `_tabla_sencilla.py`) es
     puramente mecánico: comparado con el commit anterior (`45c19e2`) y con `git show
     2e92535`, solo reflow de dos strings de error a una sola línea (mismo contenido
     textual), confirmado también por los desplazamientos de número de línea en
     `docs/atlas/generado/SIMBOLOS.tsv` (sin símbolos añadidos/eliminados). No hay cambio
     de comportamiento. Está fuera del alcance declarado de B28 (`Ficheros:` de la
     tarjeta no lo menciona) y corresponde a un lint preexistente en `main`, no a esta
     tarjeta; el propio Desarrollador lo señaló con transparencia en Notas y pidió
     trazarlo aparte si el PO lo quiere. No lo considero bloqueante para dar visto bueno
     a B28 (es mecánico, aislado en su propio commit, revisado y no oculta nada), pero
     sí debería vivir en su propia tarjeta/defecto en vez de colarse en el histórico de
     B28; nota para el Coordinador: abrir un defecto de mantenimiento para el lint de
     `_tabla_sencilla.py` si se quiere trazabilidad limpia.
Sondas independientes (fuera de las pruebas del Desarrollador): descarga fresca con
  checksum verificado contra el checksums.txt oficial de gitleaks 8.21.2 (coincide
  byte a byte); fallo de red simulado con proxy inalcanzable → falla cerrado con
  instrucciones; plataforma desconocida (`freebsd/weird`) → falla cerrado; SHA-256
  incorrecto → falla cerrado, no deja fichero parcial; `GITLEAKS_BIN` inexistente →
  falla cerrado; `GITLEAKS_BIN` con versión incompatible (7.0.0 simulado) → falla
  cerrado exigiendo la versión fijada; caché ignorada por git (`git check-ignore -v`)
  y ningún binario versionado (`git status` limpio tras `make secretos`); ejecución
  en un clon git limpio en /tmp/b28-scratch/clon (sin caché ni estado local
  compartido) → misma detección correcta.
Veredicto: VISTO BUENO   (el Validador nunca escribe APROBADO: eso es del PO)
```

## Cambios

<!-- Lo que irá al CHANGELOG al publicar (make release). Tipos: Añadido, Cambiado, Corregido, Eliminado, Seguridad.
     Si no hay nada visible para el usuario, escribe "- sin cambios visibles". -->

- Seguridad: `make secretos` (documentado en `make help`) escanea el historial Git completo con
  gitleaks 8.21.2 —versión, plataforma y SHA-256 fijados en `tools/gitleaks.py`—, redacta los
  valores en la salida y falla ante cualquier hallazgo; sin binario, falla cerrado con
  instrucciones (o `GITLEAKS_BIN`). El binario solo se guarda en `.cache/` (ignorada por git).
- Añadido: prueba canaria (`tests/unit/test_escaneo_secretos.py`) en un repositorio Git temporal:
  detecta una credencial ficticia aleatoria (jamás versionada aquí), comprueba la redacción de la
  salida y que una excepción deliberada `[allowlist]` (regla + ruta exacta, sintaxis 8.21.x) solo
  excluye su ruta anclada. Sin red: si no hay binario cacheado, se omite avisando de `make secretos`.
- Cambiado: `make test` ejecuta `secretos` antes de pytest, por lo que el pre-push del kit
  (`make verificar test`) y el job `verificar` de GitHub Actions (sin cambios: ya usa
  `fetch-depth: 0` y `make test`) bloquean secretos sin segundo gancho ni resultados subidos.
- Eliminado: `.pre-commit-config.yaml`, inerte desde B19; sin reinstalar `pre-commit` y con
  `core.hooksPath=ganchos` intacto (no hay referencias en Makefile, pyproject, uv.lock ni .github).
- Documentación: `plan-pruebas.md` §2 refleja los comandos y lugares reales (gitleaks en
  `make secretos` y en CI); markdownlint queda expresamente fuera, sin protección vigente.
- Impacto en comportamiento: primera ejecución de `make secretos`/`make test` descarga el binario
  (~10 MB) y lo cachea; a partir de ahí el escaneo añade < 1 s al bucle.
- Atlas actualizado: generado (la canaria entra en el inventario del subsistema pruebas; `tools/`
  queda fuera de los globs del atlas) · ninguno más.

## Notas

<!-- Diario breve con fecha: qué avancé · qué bloquea · qué sigue. -->

- 2026-09-27 · DoR completado y B19 confirmado: pre-commit y su dependencia se retiraron para no
  chocar con `core.hooksPath=ganchos`; hoy ni los ganchos, ni `make verificar`, ni el workflow
  ejecutan gitleaks. La `.pre-commit-config.yaml` volvió a `main`, pero no se instala ni se ejecuta:
  B28 debe retirarla. Pasa a Listo con prioridad 9 propuesta por ser un hueco activo de seguridad;
  queda pendiente la ratificación del PO. Markdownlint queda descartado expresamente de esta tarjeta.
  ⏱ proceso: 12 min · 📖 leídos: ESTADO, B28, B19 rondas 2/3, plan de pruebas, lineamientos,
  Makefile, kit.mk, ganchos nativos, workflow verificar, pyproject y configuración pre-commit
  reaparecida · ⚠️ fricción: la configuración retirada por B19 reapareció en main y puede dar una
  falsa sensación de cobertura aunque no exista el ejecutable ni ningún invocador
- 2026-09-27 · Implementación completa y verificada (`make setup lint verificar test secretos` en
  verde; canaria aislada pasa; historial de `main` limpio: 0 hallazgos, no hubo que parar). Dos
  detalles de gitleaks 8.21.2 que conviene recordar: solo lee `.gitleaks.toml` del directorio actual
  (la herramienta pasa `--config` explícito) y la sintaxis de allowlist global de esa serie es
  `[allowlist]` con campo `rules` (la `[[allowlists]]` con `ruleID` llegó en 8.25); la canaria fija
  por contrato una excepción estrecha regla+ruta. Fuera de tarjeta (para el Coordinador): `make
  lint` ya estaba en rojo en `main` por formato de `src/ingesta/fuentes/_tabla_sencilla.py`;
  aplicado `ruff format` mecánico (sin lógica) para poder dejar el portero en verde — si el PO lo
  quiere trazado, abrir defecto. Sigue: revisión del Validador.
  ⏱ proceso: 35 min · 📖 leídos: ESTADO, B28, ficha desarrollador, AGENTS/AGENTS.proyecto,
  plan-pruebas §2, charter §NFR, atlas/INDEX, Makefile, kit.mk, workflow verificar, atlas.config,
  scripts/atlas.py (globs) · ⚠️ fricción: la semántica de allowlists cambió dos veces en gitleaks
  (8.21 y 8.25): cualquier futura exclusión debe seguir anclada a regla+ruta y documentarse en la
  canaria; y `make lint` en rojo preexistente en main retrasó el cierre
