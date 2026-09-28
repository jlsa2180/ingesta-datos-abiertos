# B35 — bug: Robustecer extracción de gitleaks y trazar formateo mecánico de B28

ESTADO: En revisión
TIPO: defecto
FASE: F01
PRIORIDAD: 11
CUBRE: NFR5
PRUEBAS: —
RESPONSABLE: Desarrollador
MODELO: GLM 5.3 Flash
CREADA: 2026-09-27
INICIO: 2026-09-27
CIERRE: —
RAMA: fix/B35-gitleaks-extraccion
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
Ronda 1 · Revisor: <rol · quién>   Modo: ligera | completa   Commit/rama revisada: …
Verificación: make verificar test → verde | rojo
Criterios de la tarjeta: cumplidos | falta X
Checklist de lineamientos: ✓ 1-8 | hallazgo en N
Hallazgos: 1. (BLOQUEANTE|menor) … | Ninguno
Veredicto: pendiente | VISTO BUENO | CAMBIOS   (el Validador nunca escribe APROBADO: eso es del PO)
```

## Cambios

<!-- Lo que irá al CHANGELOG al publicar (make release). Tipos: Añadido, Cambiado, Corregido, Eliminado, Seguridad.
     Si no hay nada visible para el usuario, escribe "- sin cambios visibles". -->

- Corregido: la instalación de gitleaks 8.21.2 (`tools/gitleaks.py::descargar`) falla cerrada también
  en la fase de extracción: TAR o ZIP corrupto/ilegible, paquete válido sin el ejecutable esperado y
  errores de E/S al abrir, extraer, mover o aplicar permisos terminan con código distinto de cero, un
  mensaje breve que identifica el paquete y las instrucciones accionables de instalación/reintento de
  B28, sin traza Python sin tratar.
- Seguridad: tras cada fallo de extracción no queda el `*.descarga`, el ejecutable destino ni
  artefactos parciales (la extracción ocurre en un directorio de ensayo dentro de la caché que se
  borra solo). TAR se extrae con `filter="data"` explícito —sin el aviso de cambio de comportamiento
  de Python 3.14 y rechazando rutas absolutas, `..`, enlaces y dispositivos— y ZIP conserva protección
  equivalente con el saneado de la biblioteca estándar, dentro del ensayo. Corrige además un fallo
  latente de la ruta Windows: `zipfile.ZipFile` no tiene `getmembers()` y la instalación de un paquete
  ZIP válido habría roto con `AttributeError`.
- Sin cambios: versión fijada 8.21.2, checksums SHA-256, plataformas soportadas, `GITLEAKS_BIN`,
  `--redact`, escaneo del historial completo, reglas y allowlist, `make secretos` y `make test`, y
  ningún cambio en `src/` (confirmado con `git diff main...HEAD -- src/ingesta/fuentes/_tabla_sencilla.py`: vacío).
- Añadido: pruebas sin red (`tests/unit/test_extraccion_gitleaks.py`, 13 casos) con dobles de
  `urlretrieve` y sonda que acepta el SHA-256 de los bytes servidos: TAR corrupto con checksum
  aceptado, ZIP corrupto, TAR/ZIP válido sin el miembro esperado, E/S en apertura/movimiento/permisos,
  limpieza explícita del temporal y del destino (incluido uno preexistente), control de regresión de
  instalación válida TAR y ZIP, ausencia de `DeprecationWarning` y rutas de fuga `../gitleaks`
  rechazadas (TAR) o confinadas (ZIP). Sin `sleep`, sin secretos versionados.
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
