# B35 — bug: Robustecer extracción de gitleaks y trazar formateo mecánico de B28

ESTADO: Hecho
TIPO: defecto
FASE: F01
PRIORIDAD: 11
CUBRE: NFR5
PRUEBAS: —
RESPONSABLE: Desarrollador
MODELO: GLM 5.3 Flash
CREADA: 2026-09-27
INICIO: 2026-09-27
CIERRE: 2026-09-28
RAMA: fix/B35-gitleaks-extraccion
BLOQUEO: —
APROBADO: PO · 2026-09-28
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

- **Objetivo:** Hacer que la instalación fijada de gitleaks falle cerrada, con limpieza e instrucciones accionables, también cuando el paquete verificado no se puede extraer, y conservar la trazabilidad del formateo mecánico que entró en B28.
- **Contexto:** mantenimiento de la herramienta de seguridad estática entregada por B28 (NFR5) · hallazgos menores 1 y 2 de su ronda 1 de revisión · `make secretos`/`make test` · no pertenece a un SUB ni a una fila del CHANGE-MAP del código de producto y no cambia API/CONTRACT · B28 ya registra que `2e92535` solo reformateó dos cadenas de `src/ingesta/fuentes/_tabla_sencilla.py`, sin cambio textual ni funcional
- **Ficheros:** `tools/gitleaks.py`; pruebas unitarias nuevas o ampliadas bajo `tests/unit/` para la descarga/extracción; esta tarjeta B35 para la trazabilidad; `docs/proyecto/tarjetas/B28-realojar-el-escaneo-de-secretos-gitleaks-tras-reti.md` solo si hace falta añadir una referencia cruzada a B35; atlas generado si cambia el inventario de pruebas
- **Criterios de aceptación:**
  1. `descargar` captura los fallos al abrir o extraer un TAR/ZIP, la ausencia del miembro ejecutable esperado y los errores de E/S de esa fase; ninguno expone una traza Python sin tratar
  2. cualquiera de esos fallos termina con código distinto de cero, conserva el fallo cerrado y muestra un mensaje que identifica la extracción fallida e incluye las instrucciones accionables de instalación/reintento ya usadas por B28
  3. tras cada fallo de extracción no queda el archivo `*.descarga`, el ejecutable destino ni otro artefacto parcial creado por el intento; la prueba usa un directorio temporal y confirma explícitamente la limpieza
  4. la extracción TAR invoca la biblioteca estándar con `filter="data"` explícito, sin el aviso de cambio de comportamiento de Python 3.14; la extracción ZIP mantiene una protección equivalente dentro del alcance actual
  5. pruebas sin red real cubren, como mínimo, un TAR corrupto con checksum aceptado por la sonda, un ZIP corrupto, un paquete válido sin el miembro esperado y la limpieza posterior; las sondas no crean ni versionan secretos
  6. la descarga válida, la comprobación de SHA-256, la versión fijada 8.21.2, las plataformas soportadas, `GITLEAKS_BIN`, `--redact` y el escaneo del historial completo conservan el comportamiento de B28
  7. queda trazado explícitamente que `2e92535` fue un formateo mecánico de dos cadenas de `src/ingesta/fuentes/_tabla_sencilla.py`, incorporado en B28 para resolver un lint preexistente: no cambió el texto de los errores ni el comportamiento y no se revierte ni se vuelve a modificar ese fichero en B35
  8. `make verificar test secretos` queda en verde y `git diff main...HEAD -- src/ingesta/fuentes/_tabla_sencilla.py` no contiene cambios de B35
- **No-objetivos:** no actualizar gitleaks ni sus checksums; no cambiar las reglas o allowlist, el alcance del historial, `make secretos`, CI, ganchos o pre-commit; no modificar código de producto, incluido `_tabla_sencilla.py`; no reescribir B28 ni su historial; no ampliar este trabajo a un instalador genérico ni añadir dependencias; no implementar B23
- **Cómo probar:** con dobles de `urlretrieve` y paquetes construidos en directorios temporales, ejecutar las pruebas unitarias de extracción para TAR/ZIP corruptos y miembro ausente, comprobando código de salida, instrucciones y ausencia de temporales/destino; ejecutar `make verificar test secretos`; inspeccionar `git show 2e92535` y confirmar que el diff de B35 no toca `_tabla_sencilla.py` (PRUEBAS: —, no crea ni completa un caso P del plan)

## Revisión

<!-- Plantilla C (la rellena el Validador). Una ronda = un bloque; si hay CAMBIOS, la siguiente ronda AÑADE otro bloque
     debajo (no se borra el anterior): así se mide el retrabajo. -->

```text
Ronda 1 · Revisor: Validador · Claude Sonnet 5   Modo: completa (seguridad)
Commit/rama revisada: f2390c4 (fix/B35-gitleaks-extraccion, base main bfd1f82)
Verificación: make verificar test secretos → verde (seguimiento OK, atlas OK, gitleaks
  8.21.2 0 hallazgos en 199 commits, 547 pruebas incl. las 13 nuevas de
  tests/unit/test_extraccion_gitleaks.py, cobertura 96%); `secretos` como target extra
  fue no-op porque `test` ya lo ejecuta como dependencia.
Criterios de la tarjeta: 1 y 2 NO se cumplen del todo — ver hallazgo 1 (BLOQUEANTE);
  3, 4, 5, 6, 8 cumplidos (verificados de forma independiente); 7 cumplido (`git show
  2e92535` confirma formateo mecánico puro de dos cadenas, sin cambio de texto ni
  comportamiento; `git diff main...HEAD -- src/ingesta/fuentes/_tabla_sencilla.py`
  vacío, confirmado también por mí).
Checklist de lineamientos: ✓ 3-8 | hallazgo en 1 y 2 (cobertura de tests insuficiente
  frente al propio diseño de "fallar cerrado ante cualquier entrada del paquete")
Hallazgos:
  1. (BLOQUEANTE) `instalar_ejecutable`/`descargar` (tools/gitleaks.py:130-174) no
     capturan `KeyError`. Un miembro TAR de tipo hardlink (`tarfile.LNKTYPE`) cuyo
     `linkname` no resuelve a otro miembro del propio archivo (típico de un paquete
     corrupto o manipulado, no necesariamente "malicioso" en sentido estricto) hace que
     `TarFile.extract(..., filter="data")` llame internamente a `_find_link_target`,
     que lanza `KeyError("linkname %r not found" % linkname)` ANTES de que el filtro
     `data` pueda rechazar el miembro. Esa `KeyError` no es `tarfile.TarError` (es
     `LookupError`), así que se propaga fuera de `descargar()` sin `sys.exit` ni
     `limpiar_intento()`: viola el criterio 1 (traza Python cruda expuesta — reproducido:
     `KeyError: "linkname 'no_existe_en_el_archivo' not found"` con traceback completo
     hasta `tarfile.py`), el criterio 2 (no hay mensaje que identifique la extracción
     fallida ni instrucciones accionables: el proceso muere con la traza, no con
     `sys.exit`) y el criterio 3 (queda huérfano el `*.descarga`: reproducido con
     `.cache/gitleaks/.../malo.tar.gz.descarga` sobreviviendo al intento).
     Reproducción exacta (sin red, con doble de `urlretrieve` y checksum aceptado por la
     sonda, igual que hace la batería del Desarrollador): construir un TAR con un único
     miembro `TarInfo("gitleaks")`, `type=tarfile.LNKTYPE`, `linkname="no_existe"` (no
     hay ningún otro miembro en el archivo); registrar su SHA-256 en `SUMAS` bajo una
     plataforma ficticia; llamar a `gitleaks.descargar(sistema, maquina, destino)`. Con
     el código actual: `KeyError` sin capturar, código de salida no controlado (el de
     Python por excepción no manejada, no el "código distinto de cero con instrucciones"
     que pide el criterio 2), y `destino.parent` queda con el `.tar.gz.descarga`
     huérfano tras el intento. Un hardlink con destino existente en el mismo archivo SÍ
     se extrae bien con `filter="data"` (verificado aparte, sin bug); el problema es
     específico del hardlink con `linkname` no resoluble. Corrección propuesta: añadir
     `KeyError` (o más ampliamente, envolver en `except (tarfile.TarError, KeyError,
     zipfile.BadZipFile, StopIteration, OSError)`) al `except` de `descargar()`
     (tools/gitleaks.py:169), y añadir una prueba de regresión con hardlink de destino
     inexistente al mismo `tests/unit/test_extraccion_gitleaks.py`.
  2. (menor) Ligado al hallazgo 1: la batería de 13 pruebas no incluye ningún miembro
     TAR con `type` distinto de fichero regular salvo indirectamente (el "dispositivo de
     caracteres" no está cubierto tampoco, aunque ese caso sí funciona hoy porque cae
     limpio en `FilterError`, que es `TarError`). El criterio 5 pide "como mínimo" los
     cuatro casos listados y los cumple, pero el diseño declarado ("nada puede escapar
     del ensayo", docstring de `instalar_ejecutable`) apunta a cubrir también symlink,
     hardlink y dispositivo — que sí se probaron de forma independiente en esta ronda
     (symlink a ruta absoluta y dispositivo de caracteres: ambos fallan cerrado
     correctamente vía `FilterError`; solo el hardlink roto no). Sugerencia: cuando se
     corrija el hallazgo 1, añadir esos tres casos (symlink, hardlink roto, dispositivo)
     como pruebas explícitas para que la cobertura documente la garantía real.
Sondas independientes (fuera de las pruebas del Desarrollador, sin red real, en
  directorios temporales propios): TAR con miembro de ruta absoluta `/gitleaks`
  (saneado por `filter="data"`, instala correctamente el contenido dentro del ensayo,
  sin escapar — no es un fallo, es el comportamiento correcto); TAR con `../../gitleaks`
  (rechazado, `FilterError` vía `TarError`, sin restos); TAR symlink a `/etc/passwd`
  (rechazado, `FilterError`, sin restos); TAR hardlink con destino inexistente en el
  archivo (hallazgo 1: `KeyError` cruda, `.descarga` huérfano); TAR dispositivo de
  caracteres (rechazado, `FilterError`, sin restos); ZIP con ruta absoluta `/gitleaks`
  (saneado por la biblioteca estándar, extrae dentro del ensayo sin escapar); ZIP con
  `../../gitleaks` (saneado, contenido queda dentro del árbol temporal, verificado con
  recorrido de directorio y comprobando que `/etc/gitleaks` no se creó); ZIP con
  separador estilo Windows `..\..\gitleaks` (no coincide con el nombre buscado tras
  sanear, falla cerrado sin restos); ZIP con nombres parecidos pero no exactos
  (`gitleaks-fake`, `gitleaks.exe.bak`): `StopIteration` capturada, falla cerrado con
  instrucciones; ZIP con dos miembros candidatos ambiguos (`carpetaA/gitleaks`,
  `carpetaB/gitleaks`): elige el primero en el orden de `infolist()` de forma
  determinista (no hay criterio de la tarjeta que exija otra cosa, se deja como nota
  informativa, no hallazgo); control de regresión TAR y ZIP válidos: ambos instalan
  correctamente con permisos ejecutables; simulación de plataforma Windows
  (`platform.system() == "Windows"`) con ZIP e `infolist()`: instala sin `AttributeError`
  (confirma la corrección de la regresión latente que señala la tarjeta); TAR con
  `filter="data"` bajo `-W error::DeprecationWarning` (vía `warnings.catch_warnings`):
  cero avisos; precondición de `descargar()` confirmada por lectura y por sonda:
  `resolver()` comprueba la caché válida ANTES de tocar disco y solo llama a
  `descargar()` si no hay caché válida ni `GITLEAKS_BIN` ni binario en PATH — un intento
  de descarga fallido posterior nunca se dispara si ya existe una instalación válida, así
  que no puede destruirla; confirmado además que ninguna prueba nueva usa red real ni
  `sleep` (`rg` sin coincidencias) y que `git diff main...HEAD --
  src/ingesta/fuentes/_tabla_sencilla.py` está vacío.
Veredicto: CAMBIOS   (el Validador nunca escribe APROBADO: eso es del PO)
```

```text
Ronda 2 · Revisor: Validador · Claude Sonnet 5   Modo: completa (seguridad)
Commit/rama revisada: 36341b2 (fix/B35-gitleaks-extraccion, base de la corrección
  68532c1; commit funcional 1d40657, commit de pruebas 462612f)
Verificación: make verificar test secretos → verde (seguimiento 0 error/0 aviso, atlas
  OK, gitleaks 8.21.2 0 hallazgos en 204 commits, 551 pruebas incl. las 17 de
  tests/unit/test_extraccion_gitleaks.py —4 nuevas sobre la ronda 1—, cobertura 96%).
Criterios de la tarjeta: 1, 2 y 3 ahora cumplidos también para el hardlink roto
  (verificado de forma independiente, ver Sondas); 4, 5, 6, 7, 8 se mantienen cumplidos
  (repetido `git diff main...HEAD -- src/ingesta/fuentes/_tabla_sencilla.py`: vacío).
Checklist de lineamientos: ✓ 1-8.
Cierre de los hallazgos de la ronda 1:
  1. (BLOQUEANTE, cerrado) `descargar` (tools/gitleaks.py:169-183) captura ahora
     `KeyError` junto a `tarfile.TarError`, `zipfile.BadZipFile`, `StopIteration` y
     `OSError`, sin ampliar a `Exception`/`BaseException`. Reproducido en un worktree
     de la base `68532c1` que el `KeyError` seguía propagándose con traceback completo
     hasta `tarfile.py::_find_link_target` y `sys.exit()` nunca se alcanzaba (código de
     salida 0 en el proceso Python porque la excepción no controlada no se disparó vía
     `sys.exit`, solo se vio el traceback); en `36341b2`, con el mismo TAR (hardlink
     `linkname="no_existe"`), el proceso termina con `sys.exit` (código de salida
     distinto de cero, confirmado con `$?`), mensaje "ERROR: falló la extracción de
     ... ("linkname 'no_existe' not found"). Borra .cache/gitleaks/ y reintenta;
     gitleaks v8.21.2 no está disponible..." con las instrucciones de B28, sin
     "Traceback" en el mensaje ni en stderr, y `destino.parent` queda vacío (ni
     `.tar.gz.descarga` ni destino parcial). La prueba de regresión
     `test_tar_hardlink_con_destino_inexistente_falla_cerrado` reproduce exactamente
     el caso descrito en la ronda 1.
  2. (menor, cerrado) Se añadieron las 3 pruebas sugeridas:
     `test_tar_symlink_a_ruta_absoluta_falla_cerrado`,
     `test_tar_dispositivo_de_caracteres_falla_cerrado` (ambas fallan cerradas sin
     restos, comportamiento ya correcto pero ahora cubierto explícitamente) y
     `test_tar_hardlink_valido_a_miembro_regular_se_instala` (fija que `filter="data"`
     permite un hardlink interno cuyo destino existe, sin degradar la garantía real).
     El docstring de `instalar_ejecutable` y §Cambios ya no dicen "nada puede escapar"
     de forma ambigua respecto a enlaces: distinguen "enlaces que escapen del destino"
     (rechazados) de "hardlink interno a un miembro regular del propio paquete" (sí se
     permite), coherente con lo verificado.
Sondas independientes (propias, sin red real, con dobles de urlretrieve y checksum
  aceptado por SUMAS, en directorios temporales fuera del repo):
  - Hardlink roto (`type=LNKTYPE`, `linkname="no_existe"`, ningún otro miembro en el
    TAR): `sys.exit` con código de salida distinto de cero, mensaje "falló la
    extracción de sonda.tar.gz" con instrucciones de B28, sin "Traceback", y
    `destino.parent` vacío tras el intento.
  - Symlink TAR a ruta absoluta (`/etc/passwd`): `FilterError` capturada como
    `TarError`, mismo patrón de fallo cerrado, sin restos.
  - Dispositivo de caracteres TAR (`type=CHRTYPE`, devmajor/devminor): `FilterError`
    capturada, fallo cerrado, sin restos.
  - Hardlink interno válido (`linkname` apunta a un miembro `regular` presente en el
    mismo TAR): se instala correctamente, contenido idéntico al del miembro regular,
    sin `sys.exit`.
  - Regresión contra la base: en un `git worktree` de `68532c1` (antes del fix), el
    mismo TAR de hardlink roto produce un traceback Python completo terminado en
    `KeyError: "linkname 'no_existe' not found"`, sin `sys.exit`, confirmando que
    `36341b2` corrige exactamente el defecto descrito en la ronda 1 (worktree
    eliminado tras la comprobación, sin dejar cambios en el repositorio).
  - `git diff main...HEAD -- src/ingesta/fuentes/_tabla_sencilla.py` vacío (repetido,
    confirmado también por mí); `rg "sleep\(|httpx\.(get|post)|requests\."
    tests/unit/test_extraccion_gitleaks.py` sin coincidencias (no hay red real ni
    `sleep`).
  - `make verificar test secretos`: verde, 551 pruebas, gitleaks 8.21.2 sin hallazgos
    en 204 commits.
Hallazgos: ninguno.
Veredicto: VISTO BUENO   (el Validador nunca escribe APROBADO: eso es del PO)
```

## Cambios

<!-- Lo que irá al CHANGELOG al publicar (make release). Tipos: Añadido, Cambiado, Corregido, Eliminado, Seguridad.
     Si no hay nada visible para el usuario, escribe "- sin cambios visibles". -->

- Corregido: la instalación de gitleaks 8.21.2 (`tools/gitleaks.py::descargar`) falla cerrada también
  en la fase de extracción: TAR o ZIP corrupto/ilegible, paquete válido sin el ejecutable esperado y
  errores de E/S al abrir, extraer, mover o aplicar permisos terminan con código distinto de cero, un
  mensaje breve que identifica el paquete y las instrucciones accionables de instalación/reintento de
  B28, sin traza Python sin tratar.
- Corregido (ronda 2, hallazgo 1 de revisión): un hardlink TAR cuyo `linkname` no resuelve a otro
  miembro del propio paquete hacía que la extracción con `filter="data"` lanzara `KeyError`
  (LookupError, no `TarError`) antes de aplicar el filtro: escapaba sin tratar, con traza Python cruda
  y `*.descarga` huérfano. `descargar` captura ahora `KeyError` en esa frontera, junto a
  `tarfile.TarError`, `zipfile.BadZipFile`, `StopIteration` y `OSError` (sin ampliar a
  `Exception`/`BaseException`): el fallo termina con código controlado, mensaje de extracción fallida
  con instrucciones de B28 y limpieza de temporal, ensayo y destino.
- Seguridad: tras cada fallo de extracción no queda el `*.descarga`, el ejecutable destino ni
  artefactos parciales (la extracción ocurre en un directorio de ensayo dentro de la caché que se
  borra solo). TAR se extrae con `filter="data"` explícito —sin el aviso de cambio de comportamiento
  de Python 3.14, rechazando rutas absolutas, `..`, dispositivos y enlaces que escapen del destino; un
  hardlink interno a un miembro regular del propio paquete sí se permite (precisión de ronda 2, ver
  Notas)— y ZIP conserva protección equivalente con el saneado de la biblioteca estándar, dentro del
  ensayo. Corrige además un fallo
  latente de la ruta Windows: `zipfile.ZipFile` no tiene `getmembers()` y la instalación de un paquete
  ZIP válido habría roto con `AttributeError`.
- Sin cambios: versión fijada 8.21.2, checksums SHA-256, plataformas soportadas, `GITLEAKS_BIN`,
  `--redact`, escaneo del historial completo, reglas y allowlist, `make secretos` y `make test`, y
  ningún cambio en `src/` (confirmado con `git diff main...HEAD -- src/ingesta/fuentes/_tabla_sencilla.py`: vacío).
- Añadido: pruebas sin red (`tests/unit/test_extraccion_gitleaks.py`, 17 casos) con dobles de
  `urlretrieve` y sonda que acepta el SHA-256 de los bytes servidos: TAR corrupto con checksum
  aceptado, ZIP corrupto, TAR/ZIP válido sin el miembro esperado, E/S en apertura/movimiento/permisos,
  limpieza explícita del temporal y del destino (incluido uno preexistente), control de regresión de
  instalación válida TAR y ZIP, ausencia de `DeprecationWarning` y rutas de fuga `../gitleaks`
  rechazadas (TAR) o confinadas (ZIP). Ronda 2: regresión exacta del hardlink TAR con `linkname`
  inexistente (código controlado, instrucciones, sin traza ni restos), symlink TAR a ruta absoluta y
  dispositivo de caracteres TAR (ambos fallan cerrados y sin restos) y hardlink interno válido que se
  instala (fija la garantía exacta de `filter="data"`). Sin `sleep`, sin secretos versionados.
- Impacto en comportamiento: solo la ruta de fallo de instalación; la instalación correcta sigue
  descargando, verificando SHA-256, cacheando y ejecutando exactamente igual que en B28.
- Atlas actualizado: generado (la prueba nueva entra en el inventario `pruebas`: 53→54) ·
  subsistemas: ninguno (`tools/` y sus pruebas están fuera de los globs del atlas) · INTERFACES:
  ninguno · CONTRATOS: ninguno.

## Notas

<!-- Diario breve con fecha: qué avancé · qué bloquea · qué sigue. -->

- 2026-09-27 · DoR completado a partir de los dos hallazgos menores de la ronda 1 de B28 y de la orden del PO de conservar la trazabilidad de `2e92535`. Queda Listo: no tiene dependencias, el WIP lo permite y no bloquea B23; prioridad 11 propuesta, inmediatamente después de B23, porque el checksum ya reduce la probabilidad pero el fallo cerrado de seguridad debe quedar cubierto en F01. Sigue: ratificación de prioridad y autorización del PO al Desarrollador.
  ⏱ proceso: 12 min · 📖 leídos: ESTADO, B28 ronda 1 y notas, B31 como referencia de defecto, roadmap F01, plan de pruebas §2, atlas INDEX/LIMITACIONES, `tools/gitleaks.py`, canaria B28, Makefile y tablero · ⚠️ fricción: el hallazgo combina una corrección ejecutable con una trazabilidad documental ya presente en B28; B35 la hace explícita sin fingir un cambio funcional ni volver a tocar `_tabla_sencilla.py`
- 2026-09-27 · El PO autoriza B35 al Desarrollador como siguiente tarjeta. Prioridad 11 ratificada; B36 queda a continuación con prioridad 12. B35 permanece Listo hasta que el Desarrollador inicie su rama.
- 2026-09-27 · Implementación completa en `fix/B35-gitleaks-extraccion` (8/8 criterios): la extracción
  del paquete verificado queda envuelta en un try que captura `tarfile.TarError`, `zipfile.BadZipFile`,
  `StopIteration` (miembro ausente) y `OSError`, limpia temporal/destino y sale con el mensaje de
  instrucciones de B28; extracción en directorio de ensayo, TAR con `filter="data"` y ZIP saneado.
  De paso, las pruebas destaparon que la ruta ZIP original habría roto siempre con `AttributeError`
  (`ZipFile` no tiene `getmembers()`): corregido usando `infolist()`/`.filename`. `make verificar
  test secretos` en verde (547 pruebas, gitleaks 8.21.2, 0 hallazgos); el único aviso de pytest es el
  de FastAPI/testclient, preexistente y ajeno. Sigue: revisión del Validador.
  ⏱ proceso: 45 min · 📖 leídos: ESTADO, ficha desarrollador, AGENTS/AGENTS.proyecto, B35, B28
  (brief, ronda 1, Cambios y Notas), `tools/gitleaks.py`, `tests/unit/test_escaneo_secretos.py`,
  Makefile, kit.mk, seguimiento/seg_verificar (flujo de estados y portero), pyproject, conftest,
  atlas INDEX · ⚠️ fricción: ninguna digna de mención
- 2026-09-27 · Ronda 2 (corrección del BLOQUEANTE y del menor propio de la ronda 1): `descargar`
  captura `KeyError` en la frontera de extracción, junto a `tarfile.TarError`, `zipfile.BadZipFile`,
  `StopIteration` y `OSError` (sin ampliar a `Exception`/`BaseException`); el hardlink roto sale por
  `sys.exit` controlado, con mensaje de extracción fallida + instrucciones de B28 y limpieza de
  `*.descarga`, ensayo y destino, sin traza. Ajustadas las afirmaciones demasiado amplias: sondeado
  en la propia biblioteca que `filter="data"` SÍ extrae un hardlink interno a miembro regular
  (coincide con la sonda del Validador), así que el docstring de `instalar_ejecutable` y §Cambios
  dicen ahora "enlaces que escapen del destino", no "todos los enlaces". +4 pruebas (17 en total en
  `test_extraccion_gitleaks.py`): regresión exacta del hardlink roto (comprobado que falla sin el
  fix, vía stash), symlink TAR a ruta absoluta y dispositivo de caracteres (ambos fallan cerrados y
  sin restos) y hardlink válido que se instala (fija la garantía real). Sin cambios de versión,
  checksums, plataformas, `GITLEAKS_BIN`, `--redact`, reglas, allowlist ni alcance del escaneo;
  trazabilidad de `2e92535` intacta. `make verificar test secretos` en verde (551 pruebas, cobertura
  96%, gitleaks 8.21.2 con 0 hallazgos); `git diff main...HEAD --
  src/ingesta/fuentes/_tabla_sencilla.py` vacío. Sigue: ronda 2 del Validador.
  ⏱ proceso: 30 min · 📖 leídos: ficha desarrollador, B35 (brief y ronda 1), `tools/gitleaks.py`,
  `tests/unit/test_extraccion_gitleaks.py`, kit.mk/Makefile (recetas tablero/estado), `tarfile` de
  CPython 3.12 (sondeo de filter="data") · ⚠️ fricción: la trampa de la ronda era documental — el
  `KeyError` llega ANTES del filtro y un hardlink válido sí se extrae, así que "rechaza enlaces"
  era falso; resuelto con sondeo directo + prueba positiva que fija el límite exacto

**Trazabilidad del formateo mecánico `2e92535` (criterio 7):** verificado con `git show 2e92535`:
ese commit —`style(B28): formatear _tabla_sencilla (lint rojo preexistente en main)`— fue
exclusivamente un formateo mecánico (`ruff format`) de dos cadenas de error de
`src/ingesta/fuentes/_tabla_sencilla.py` (refundido a una línea cada una), incorporado en B28 para
resolver un lint preexistente en `main`. No cambió el texto de los errores (las cadenas concatenadas
son idénticas carácter a carácter) ni comportamiento alguno. En B35 no se revierte ni se vuelve a
tocar ese fichero: `git diff main...HEAD -- src/ingesta/fuentes/_tabla_sencilla.py` está vacío en
esta rama. La evidencia de la ronda 1 de B28 queda referenciada aquí para que el histórico de B28 no
necesite reescritura.

**Relevo para el Validador:** revisar `fix/B35-gitleaks-extraccion` (base `bfd1f82`), commits
`fix/test/docs(B35)`. En verde: `make verificar test secretos`. Las 13 pruebas nuevas están en
`tests/unit/test_extraccion_gitleaks.py` (sin red: doble de `urlretrieve` + sonda de SHA-256).
Puntos de atención sugeridos: que `descargar` no exponga traza en ningún fallo de extracción, que la
carpeta de caché quede vacía tras cada fallo (lo comprueba cada prueba) y que el diff no toque `src/`.

**Relevo para el Validador (ronda 2):** misma rama `fix/B35-gitleaks-extraccion`, corrección del
hallazgo 1 (BLOQUEANTE) y del menor 2 sobre lo ya revisado en `68532c1`; ronda 1 intacta. Commits de
hoy: `fix/test/docs(B35)`. La `KeyError` del hardlink roto se captura en `descargar`
(tools/gitleaks.py) junto a las excepciones ya tratadas, sin ampliar a `Exception`; su regresión
exacta es
`tests/unit/test_extraccion_gitleaks.py::test_tar_hardlink_con_destino_inexistente_falla_cerrado`
(comprueba código controlado, instrucciones de B28, ausencia de traza y limpieza completa). El menor
2 queda cubierto con las pruebas nuevas de symlink absoluto y dispositivo (fallan cerrados sin
restos) y de hardlink válido (instala: fija la garantía exacta de `filter="data"`, que ya no se
documenta como "rechaza enlaces" a secas). En verde: `make verificar test secretos` (551 pruebas);
`git diff main...HEAD -- src/ingesta/fuentes/_tabla_sencilla.py` sigue vacío.
