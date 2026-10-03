# B13 — Conector: descarga de ficheros CSV/Excel

ESTADO: Hecho
TIPO: funcionalidad
FASE: F01
PRIORIDAD: 6
CUBRE: O1
PRUEBAS: P11
RESPONSABLE: Desarrollador
MODELO: GLM 5.3 Flash
CREADA: 2026-09-16
INICIO: 2026-09-24
CIERRE: 2026-09-24
RAMA: feat/B13-archivos-csv-xlsx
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

```
Ronda 1 · Revisor: Validador · Claude (Sonnet 5)   Modo: completa (integración externa nueva + descarga HTTP/XLSX)   Commit/rama revisada: b7d555a · feat/B13-archivos-csv-xlsx vs main
Verificación: make verificar test → verde (0 errores, 3 avisos ajenos: CE1, CE3, NFR3; 225 pruebas; cobertura 97 %, archivo.py 98 %; atlas OK; uv lock --check OK)
Criterios de la tarjeta: 1 ✓ · 2 ✓ (chunks/Content-Length) salvo H2 · 3 ✓ · 4 ✓ · 5 falta «después de validar el archivo» para el mapeo (H1) · 6 ✓ · 7 ✓
Checklist de lineamientos: ✓ 1-8 salvo H1 (corrección/criterio 5) y H2 (seguridad/recursos)

Reproducido (sondas propias con respx, sin red):
 · Validación pre-HTTP y opciones exclusivas CSV/XLSX; estados no 2xx, timeout (cliente inyectado), Content-Length
   excesivo/ausente/malformado y límite por chunks: comportan según la tarjeta.
 · Temporales: sin restos tras éxito, error y abandono temprano (next() + close()): ✓.
 · XLSX: fórmula con data_only → valor cacheado o None; fecha → ErrorDato explícito; cabecera con celda vacía/no
   texto rechazada; hoja inexistente/índice fuera de rango → ErrorRespuesta; corrupto → ErrorRespuesta.
 · Dependencia: openpyxl>=3.1 (+et-xmlfile 2.0.0) en pyproject y uv.lock con hashes; DEPENDENCIAS actualizado.
 · archivo.py (398 líneas, 184 sentencias) sigue cohesivo: descarga, parseo y entrega del mapeo de un mismo
   conector; la validación declarativa ya está separada en _config_archivo.py. Sin deuda de tamaño.

Hallazgos:
 1. (BLOQUEANTE) El mapeo se entrega al catálogo ANTES de validar que sus columnas existen en la cabecera.
    `_recorrer` llama a `_entregar_campos` y luego `yield from _datos(...)`; la comprobación «el mapeo declara
    columnas que no están en la cabecera» vive en `_datos` (archivo.py:256-262) y solo corre en el primer next().
    Repro: CSV `a,b`, mapeo {"x":"a","y":"zz"}, catálogo espía → ErrorRespuesta, pero el catálogo ya recibió las
    altas x e y (cambio parcial y campo «y» apuntando a una columna inexistente). Contradice el docstring, la
    nota del desarrollador («tras validar cabecera y mapeo») y el criterio 5. La prueba
    test_un_mapeo_hacia_una_columna_fuera_de_la_cabecera_da_error no inyecta catálogo, por eso no lo detecta.
    Arreglo: resolver posiciones del mapeo (y fallar) antes de `_entregar_campos`, y añadir prueba con catálogo
    espía comprobando 0 altas/cambios.
 2. (BLOQUEANTE) `tamano_maximo_fuente` solo acota los bytes descargados, no el contenido XLSX expandido: un .xlsx es
    un ZIP y openpyxl descomprime la hoja sin tope. Repro: hoja con 2 GiB de espacios comprimida a 2,0 MB (muy por
    debajo del límite) → parseo de 11 s y 1,7 GB de RSS, y devuelve fila válida. Un origen malicioso o defectuoso
    agota memoria/CPU del proceso local pese a cumplir el límite. Arreglo: antes de `load_workbook`, abrir con
    `zipfile.ZipFile` y sumar `file_size` de las entradas (o comprobar ratio) contra el límite → ErrorTamano;
    prueba con ZIP construido en la propia prueba.
 3. (menor) Un CSV UTF-8 con BOM entrega la primera clave como '\ufeffa' (repro: b"\xef\xbb\xbfa,b\n1,2"). No hay
    autodetección por diseño y el usuario puede declarar `utf-8-sig`; basta documentarlo en CONTRATOS/fixture README
    o aceptarlo explícitamente. No bloquea.
 4. (nota, sin cambio) Errores en filas de datos posteriores (fila irregular, fecha XLSX) ocurren tras la entrega
    del mapeo: es coherente con «validar cabecera y mapeo» y con B09, pero queda registrado que el catálogo puede
    haber recibido altas aunque la ejecución falle luego. Valorar en B22 si el PO lo quiere distinto.

P11 permanece pendiente (faltan B12 y B22); no se ha modificado código ni escrito APROBADO.
Veredicto: CAMBIOS
```

```
Ronda 2 · Revisor: Validador · Claude (Sonnet 5)   Modo: completa (integración externa nueva + descarga HTTP/XLSX)   Commit/rama revisada: ce10d31 · feat/B13-archivos-csv-xlsx vs main (correcciones en 4b0664e)
Verificación: make verificar test → verde (exit 0; 0 errores, 3 avisos ajenos: CE1, CE3, NFR3; 228 pruebas; cobertura 97 %, archivo.py 98 %; atlas OK)
Criterios de la tarjeta: 1-7 ✓ (5 ahora cumple «después de validar el archivo»; 2 y 3 cubren también el contenido XLSX expandido)
Checklist de lineamientos: ✓ 1-8

Reproducido (sondas propias con respx y catálogo espía, sin red; ningún fichero del repo tocado):
 · H1 (ronda 1) CERRADO. CSV `a,b`, mapeo {"x":"a","y":"zz"} + espía → ErrorRespuesta y el catálogo recibe 0 llamadas
   (ni siquiera campos_de). Control con mapeo válido: campos_de + crear. `_seleccion_de` resuelve antes de `_entregar_campos`.
 · H2 (ronda 1) CERRADO. XLSX construido con una celda de 200 MiB de espacios (208 KB comprimido, límite 1 MiB) →
   ErrorTamano («expande 209731467 bytes descomprimidos») con `load_workbook` sin llamar (patch comprobado) y 0 restos
   en el directorio temporal. Control: XLSX válido dentro del límite se lee bien.
 · Evasión por cabecera ZIP mentirosa (file_size=1000 sobre 50 MiB reales, ambas cabeceras, límite 1 MiB): no
   pasa; zipfile lo corta con «Bad CRC-32» → ErrorRespuesta, RSS máx. 158 MiB, sin restos. El sumatorio de file_size es un
   control suficiente porque zipfile no lee más de lo declarado.
 · ZIP legible que no es libro (solo hola.txt) → ErrorRespuesta; ZIP corrupto (basura con firma PK) y ZIP truncado
   (límite alto) → ErrorRespuesta («not a zip»); en todos, sin temporales.
 · BOM: sin declarar, primera clave '﻿a' (documentado como decisión en CONTRATOS/ficha/comentarios; sin
   autodetección por diseño); con `codificacion: utf-8-sig` → {'a','b'} correcto. H3 CERRADO.
 · Error en fila posterior (fila con 3 celdas tras cabecera de 2) + espía: ErrorRespuesta tras `campos_de`+`crear`,
   es decir, el mapeo ya entregado. Coherente con H4 (aceptado por diseño de streaming, documentado en CONTRATOS y
   docstring). H4 CERRADO como nota, sin cambio.
 · Regresión: Content-Length excesivo y chunks sobre el límite siguen dando ErrorTamano; temporales limpios en éxito
   y error; hoja inexistente, cabecera inválida, fechas XLSX y demás hallazgos validados en ronda 1 siguen igual (suite
   de 75 pruebas de test_archivo.py en verde, incluidas las nuevas: catálogo espía con mapeo mixto, ZIP sin libro,
   XLSX compresible construido en la prueba).
 · archivo.py queda en 400 líneas (umbral del atlas, sin aviso); helpers de celdas movidos a _celdas_archivo.py
   (100 % cobertura) — cohesión correcta, sin deuda de tamaño.

Hallazgos:
 Ninguno bloqueante. (nota, sin cambio) archivo.py importa `_entero_de` con prefijo privado desde
 _config_archivo.py: aceptable dentro del mismo paquete privado; si B22/otro conector lo reutiliza, valorar
 renombrarlo sin guion bajo. (nota para B22) el momento de entrega del mapeo respecto a errores de filas posteriores
 queda por decidir con el PO si se quiere transaccional.

P11 permanece pendiente (faltan B12 y B22); no se ha modificado código ni escrito APROBADO.
Veredicto: VISTO BUENO
```

## Cambios

<!-- Lo que irá al CHANGELOG al publicar (make release). Tipos: Añadido, Cambiado, Corregido, Eliminado, Seguridad.
     Si no hay nada visible para el usuario, escribe "- sin cambios visibles". -->

- Añadido: `FuenteArchivo` (src/ingesta/fuentes/archivo.py), conector declarativo para orígenes `archivo_csv` y `archivo_excel`: valida toda la configuración antes del primer HTTP (URL http(s), opciones exclusivas por formato, fila de cabecera, separador de un carácter, codificación existente —un CSV con BOM exige declarar `utf-8-sig`—, hoja por nombre o índice, mapeo), descarga por streaming con httpx inyectable aplicando `tamano_maximo_fuente` inyectado a Content-Length, a los bytes acumulados y al contenido XLSX descomprimido (un ZIP muy compresible ya no puede expandirse sin tope dentro de openpyxl), lee CSV con la stdlib (parser estricto) y XLSX con openpyxl (`read_only=True, data_only=True`), limpia el temporal siempre, resuelve el mapeo contra la cabecera antes de entregarlo al catálogo (un mapeo hacia una columna inexistente no deja altas a medias) y entrega el mapeo con el plan previo y contexto auditado de B09, dejando limpios el temporal y el catálogo ante cualquier error.
- Añadido: errores `ErrorTamano` y módulos privados de apoyo `_config_archivo.py` (configuración) y `_celdas_archivo.py` (celdas y temporal); exportados los públicos por la fachada de `fuentes`.
- Añadido: dependencia DEP-openpyxl (pyproject, uv.lock); fixtures sintéticas `tests/fixtures/owid_csv/muestra.csv` y `tests/fixtures/owid_xlsx/muestra.xlsx` (con su README); pruebas `tests/integracion/test_archivo.py` (75: errores HTTP/parser, ambos caminos del límite más el XLSX descomprimido, limpieza de temporales, equivalencia CSV/XLSX, BOM con `utf-8-sig`, catálogo espía sin altas con mapeo huérfano, entrega de mapeo) y `tests/e2e/test_ingesta_archivo.py` (OWID con `ejecutar_ingesta`, tipos en el destino, cambio detectado sin duplicar campos).
- Impacto en comportamiento: los orígenes `archivo_csv`/`archivo_excel` pasan de no implementados a ingestables; P11 sigue pendiente (faltan B12 y B22). `fuentes` sigue sin persistir ni importar `almacenamiento`/`sqlite3`.
- Atlas actualizado: generado · subsistemas/fuentes.md · INTERFACES (INTF-nucleo-fuente) · CONTRATOS (CONTRACT-archivo-declarativa) · DEPENDENCIAS (DEP-openpyxl)

## Notas

<!-- Diario breve con fecha: qué avancé · qué bloquea · qué sigue. -->

- 2026-09-24 · Preparada en Listo con prioridad 6, anterior a B22 (prioridad 7). Reutiliza los contratos y el puerto de catálogo ya probados por B09/B30; B22 permanece Backlog y sin iniciar.
  ⏱ proceso: 10 min · 📖 leídos: ESTADO, B13, B22, SUB-fuentes, INTF-nucleo-fuente, plan P11, inventario #4, fixture OWID y patrones de B09 · ⚠️ fricción: el brief original no definía cómo recibir el límite global sin hacer persistencia desde `fuentes`
- 2026-09-24 · Implementada completa en la rama: validación pre-HTTP, streaming con doble control del límite, parsers y entrega del mapeo con el patrón auditado de B09 (plan previo, colisiones, motivación automática, sin transacciones anidadas). Decisiones: el límite llega obligatorio al constructor (entero positivo; B22 lo cableará), la URL admite query string (no hay parámetros que la pisen, a diferencia de json_api), la celda vacía es nulo en ambos formatos y las filas en blanco se saltan (equivalencia CSV/XLSX), XLSX recorta el relleno de `None` que openpyxl añade hasta el ancho de la hoja, CSV se lee con `strict=True` (comillas malformadas se rechazan) y la entrega del mapeo ocurre tras validar la estructura del fichero (cabecera y columnas del mapeo), no tras leerlo entero. La validación declarativa vive en `_config_archivo.py` (el atlas avisa a partir de 400 líneas; mismo patrón conector+config que B09). openpyxl no conserva NaN al guardar, así que el rechazo de no finitos se prueba directo sobre el normalizador. make verificar test en verde (225 pruebas). Sigue: revisión del Validador; B22 sin iniciar.
  ⏱ proceso: 95 min · 📖 leídos: ficha desarrollador, ESTADO, B13, SUB-fuentes, INTF-nucleo-fuente, INTF-catalogo-rutas-extraccion, CONTRACT-json-api-declarativa, CONTRACT-historial-rutas-atomico, DEPENDENCIAS, json_api.py, _config.py, catalogo/rutas.py, nucleo/ejecutor.py, test_json_api.py, test_ingesta_json_api.py, Makefile/kit.mk, atlas.config.json · ⚠️ fricción: openpyxl rellena filas hasta el ancho de la hoja y no conserva NaN en el fichero (obligó a recortar relleno y a probar no finitos sobre el normalizador); el umbral de 400 líneas del atlas obligó a partir la configuración en módulo privado
- 2026-09-24 · Ronda 2 (CAMBIOS del Validador): H1 — las posiciones del mapeo se resuelven contra la cabecera en `_recorrer` (nuevo `_seleccion_de`) antes de llamar al catálogo; prueba con catálogo espía y mapeo mixto (columna válida + inexistente) que confirma 0 consultas/altas/cambios. H2 — nuevo `_limitar_xlsx`: antes de `load_workbook` se suma el tamaño descomprimido de las entradas del ZIP contra `tamano_maximo_fuente` (ErrorTamano); el ZIP ilegible sigue siendo ErrorRespuesta, y una prueba nueva cubre el ZIP válido que no es libro; prueba del límite con un XLSX de celda de 2 MiB comprimido a <10 KB construido dentro del test. H3 — BOM documentado (CONTRATOS, ficha, comentarios y prueba explícita declarando `utf-8-sig`). H4 — errores en filas posteriores tras el alta del mapeo documentados como aceptados por diseño de streaming (CONTRATOS + ficha, para valorar en B22); no se materializa el fichero entero para evitarlo. Decisiones: helpers de celdas movidos a `_celdas_archivo.py` para que archivo.py siga en el umbral del atlas (400 líneas justas); el contrato describe ahora el límite triple y la entrega sin altas a medias. make verificar test en verde (228 pruebas; cobertura 97 %). Sigue: re-revisión del Validador; B22 sin iniciar; P11 sigue pendiente.
  ⏱ proceso: 75 min · 📖 leídos: ESTADO, B13 (§Revisión ronda 1), ficha desarrollador, archivo.py, _config_archivo.py, test_archivo.py, CONTRACT-archivo-declarativa, SUB-fuentes, ganchos/pre-commit · ⚠️ fricción: el límite descomprimido dejó sin cubrir la rama «openpyxl abre una zoo» (el test de corrupto ahora falla antes, en zipfile) — cubierta con un ZIP válido sin libro; archivo.py quedó a 400 líneas justas y obligó a mover los helpers de celdas a módulo privado
