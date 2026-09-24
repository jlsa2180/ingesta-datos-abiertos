# B13 — Conector: descarga de ficheros CSV/Excel

ESTADO: En revisión
TIPO: funcionalidad
FASE: F01
PRIORIDAD: 6
CUBRE: O1
PRUEBAS: P11
RESPONSABLE: Desarrollador
MODELO: GLM 5.3 Flash
CREADA: 2026-09-16
INICIO: 2026-09-24
CIERRE: —
RAMA: feat/B13-archivos-csv-xlsx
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

- **Objetivo:** Ingerir un CSV o XLSX publicado configurando URL, hoja, fila de cabecera y mapeo de campos sin código
- **Contexto:** depende de B19, B20 y B30; reutiliza los patrones ya implementados en B09 · SUB-fuentes · INTF-nucleo-fuente e INTF-catalogo-rutas-extraccion · entidades `Origen`, `Campo` y `Configuracion.tamano_maximo_fuente` · D5 · inventario #4 (OWID CSV) · contribuye a P11, que solo puede cerrarse con B09, B12 y B22. Se implementa antes de B22, pero no depende del scheduler
- **Ficheros:** `src/ingesta/fuentes/archivo.py`; `src/ingesta/fuentes/__init__.py`; configuración privada de `fuentes` solo si no cabe cohesionada en `archivo.py`; `pyproject.toml` y `uv.lock` (lector XLSX); `tests/integracion/test_archivo.py`; `tests/e2e/test_ingesta_archivo.py`; `tests/fixtures/owid_csv/`; nueva fixture XLSX mínima generada y versionada; `docs/atlas/subsistemas/fuentes.md`; `docs/atlas/INTERFACES.md`; `docs/atlas/CONTRATOS.md`; `docs/atlas/DEPENDENCIAS.md`; `docs/atlas/generado/`
- **Criterios de aceptación:**
  1. `FuenteArchivo` satisface estructuralmente `Fuente.leer(origen)` y valida antes del primer HTTP: URL `http|https`, tipo de origen `archivo_csv|archivo_excel`, formato coherente, índice no negativo de fila de cabecera, mapeo; para CSV, separador de un carácter y codificación; para XLSX, nombre o índice de hoja. Opciones exclusivas del otro formato se rechazan
  2. la descarga usa `httpx` inyectable y streaming: rechaza estados no 2xx y timeouts con los errores comunes de `fuentes`; el límite positivo `tamano_maximo_fuente` se inyecta obligatoriamente desde `Configuracion` al construir el conector (B13 no consulta persistencia ni espera a B22), se comprueba contra `Content-Length` si existe y también sobre bytes acumulados para cabeceras ausentes o falsas, abortando antes de parsear y sin dejar temporales
  3. CSV se lee con la biblioteca estándar respetando separador/codificación y XLSX con `openpyxl` en modo `read_only=True, data_only=True`; la dependencia se registra en `pyproject.toml`, `uv.lock` y DEPENDENCIAS. Solo se materializa el fichero descargado necesario para el parser y siempre se limpia, también ante error
  4. CSV y XLSX con el mismo contenido producen los mismos registros canónicos: claves de texto, nulos como `None`, y valores escalares JSON-estándar sin coercionar silenciosamente texto y número. Se rechazan cabeceras vacías/duplicadas y filas con más celdas que la cabecera; las celdas ausentes se completan con `None`
  5. el mapeo declarativo selecciona/renombra columnas y se entrega después de validar el archivo mediante `PuertoRutasExtraccion`, con el mismo contexto de auditoría y plan previo de B09: crea faltantes, cambia solo `ruta_extraccion`, preserva `nombre_visible`/`incluido` y no borra campos retirados. `fuentes` no importa `almacenamiento` ni `sqlite3`
  6. la fixture versionada `tests/fixtures/owid_csv/` cubre CSV; una fixture XLSX mínima cubre selección de hoja y cabecera desplazada. Las pruebas usan `respx`, nunca red real, y cubren además hoja inexistente, codificación/cabecera inválida, contenido corrupto, estado HTTP no exitoso, timeout, `Content-Length` excesivo y descarga por chunks que supera el límite
  7. un e2e con SQLite temporal ejecuta OWID mediante `ejecutar_ingesta`, comprueba filas y tipos en el destino, el alta auditada del mapeo y que un segundo archivo con un cambio detectable produce el resultado/conteos esperados sin duplicar campos
- **No-objetivos:** no implementar ni iniciar B22; no ZIP ni otros comprimidos; no XLS binario, ODS, SDMX, fórmulas evaluadas ni macros; no autodetectar separador/codificación; no autenticación ni reintentos avanzados; no persistencia o SQL desde `fuentes`; no web; no declarar P11 completo hasta integrar las demás vías y B22
- **Cómo probar:** `make test` completo; en particular `tests/integracion/test_archivo.py` con CSV/XLSX equivalentes, errores HTTP/parser y ambos caminos del límite, más `tests/e2e/test_ingesta_archivo.py` con OWID y SQLite temporal; `make verificar` debe confirmar dependencias, atlas y ausencia de red real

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

- Añadido: `FuenteArchivo` (src/ingesta/fuentes/archivo.py), conector declarativo para orígenes `archivo_csv` y `archivo_excel`: valida toda la configuración antes del primer HTTP (URL http(s), opciones exclusivas por formato, fila de cabecera, separador de un carácter, codificación existente, hoja por nombre o índice, mapeo), descarga por streaming con httpx inyectable aplicando `tamano_maximo_fuente` inyectado a Content-Length y a los bytes acumulados, lee CSV con la stdlib (parser estricto) y XLSX con openpyxl (`read_only=True, data_only=True`), limpia el temporal siempre, entrega el mapeo al catálogo con el plan previo y contexto auditado de B09 y deja limpios el temporal y el catálogo ante cualquier error.
- Añadido: errores `ErrorTamano` y configuración privada `_config_archivo.py`; exportados los públicos por la fachada de `fuentes`.
- Añadido: dependencia DEP-openpyxl (pyproject, uv.lock); fixtures sintéticas `tests/fixtures/owid_csv/muestra.csv` y `tests/fixtures/owid_xlsx/muestra.xlsx` (con su README); pruebas `tests/integracion/test_archivo.py` (72: errores HTTP/parser, ambos caminos del límite, limpieza de temporales, equivalencia CSV/XLSX, entrega de mapeo) y `tests/e2e/test_ingesta_archivo.py` (OWID con `ejecutar_ingesta`, tipos en el destino, cambio detectado sin duplicar campos).
- Impacto en comportamiento: los orígenes `archivo_csv`/`archivo_excel` pasan de no implementados a ingestables; P11 sigue pendiente (faltan B12 y B22). `fuentes` sigue sin persistir ni importar `almacenamiento`/`sqlite3`.
- Atlas actualizado: generado · subsistemas/fuentes.md · INTERFACES (INTF-nucleo-fuente) · CONTRATOS (CONTRACT-archivo-declarativa) · DEPENDENCIAS (DEP-openpyxl)

## Notas

<!-- Diario breve con fecha: qué avancé · qué bloquea · qué sigue. -->

- 2026-09-24 · Preparada en Listo con prioridad 6, anterior a B22 (prioridad 7). Reutiliza los contratos y el puerto de catálogo ya probados por B09/B30; B22 permanece Backlog y sin iniciar.
  ⏱ proceso: 10 min · 📖 leídos: ESTADO, B13, B22, SUB-fuentes, INTF-nucleo-fuente, plan P11, inventario #4, fixture OWID y patrones de B09 · ⚠️ fricción: el brief original no definía cómo recibir el límite global sin hacer persistencia desde `fuentes`
- 2026-09-24 · Implementada completa en la rama: validación pre-HTTP, streaming con doble control del límite, parsers y entrega del mapeo con el patrón auditado de B09 (plan previo, colisiones, motivación automática, sin transacciones anidadas). Decisiones: el límite llega obligatorio al constructor (entero positivo; B22 lo cableará), la URL admite query string (no hay parámetros que la pisen, a diferencia de json_api), la celda vacía es nulo en ambos formatos y las filas en blanco se saltan (equivalencia CSV/XLSX), XLSX recorta el relleno de `None` que openpyxl añade hasta el ancho de la hoja, CSV se lee con `strict=True` (comillas malformadas se rechazan) y la entrega del mapeo ocurre tras validar la estructura del fichero (cabecera y columnas del mapeo), no tras leerlo entero. La validación declarativa vive en `_config_archivo.py` (el atlas avisa a partir de 400 líneas; mismo patrón conector+config que B09). openpyxl no conserva NaN al guardar, así que el rechazo de no finitos se prueba directo sobre el normalizador. make verificar test en verde (225 pruebas). Sigue: revisión del Validador; B22 sin iniciar.
  ⏱ proceso: 95 min · 📖 leídos: ficha desarrollador, ESTADO, B13, SUB-fuentes, INTF-nucleo-fuente, INTF-catalogo-rutas-extraccion, CONTRACT-json-api-declarativa, CONTRACT-historial-rutas-atomico, DEPENDENCIAS, json_api.py, _config.py, catalogo/rutas.py, nucleo/ejecutor.py, test_json_api.py, test_ingesta_json_api.py, Makefile/kit.mk, atlas.config.json · ⚠️ fricción: openpyxl rellena filas hasta el ancho de la hoja y no conserva NaN en el fichero (obligó a recortar relleno y a probar no finitos sobre el normalizador); el umbral de 400 líneas del atlas obligó a partir la configuración en módulo privado
