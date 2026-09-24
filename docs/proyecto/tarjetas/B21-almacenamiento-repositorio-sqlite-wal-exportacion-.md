# B21 — Almacenamiento: plano de control SQLite + destinos por origen (SQLite interna y CSV)

ESTADO: En revisión
TIPO: funcionalidad
FASE: F01
PRIORIDAD: 3
CUBRE: O3, NFR4
PRUEBAS: P07, P13
RESPONSABLE: Desarrollador
MODELO: GLM 5.3 Flash
CREADA: 2026-09-21
INICIO: 2026-09-23
CIERRE: —
RAMA: feat/B21-almacenamiento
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

- **Objetivo:** Persistir el catálogo y el estado de filas en la SQLite interna, y escribir los datos de cada origen en su destino (`sqlite_interna` o `csv`) tras la interfaz `Destino`
- **Contexto:** depende de B19 y precede a B20 · SUB-almacenamiento · D3, D11 · ADR-0003, ADR-0005 · `definicion-tecnica.md` §Modelo de datos (`Destino`, `EstadoFila`, `VersionDatos`) · B20 completará la detección y los conteos de P13
- **Ficheros:** src/ingesta/almacenamiento/, tests/integracion/test_repositorio.py, tests/integracion/test_transaccion.py, tests/integracion/test_destinos.py
- **Criterios de aceptación:**
  1. el plano de control usa SQLite en modo WAL y migraciones versionadas; persiste las entidades de `definicion-tecnica.md`, incluidas `Destino`, `EstadoFila` y `VersionDatos`, y crea exactamente un destino `sqlite_interna` por defecto
  2. la interfaz `Destino` tiene implementaciones `sqlite_interna` (tabla `datos_<origen>` con columnas reales y `_clave`, `_hash`, `_version`) y `csv` (`<carpeta>/<origen>/vigente.csv` y `versiones/<version>.csv` solo para política `historico`)
  3. un fallo antes de confirmar conserva íntegros el destino vigente y `EstadoFila`: SQLite revierte la transacción; CSV elimina el temporal y no sustituye `vigente.csv`; un origen fallido no altera otro (P07 y parte atómica de P13)
  4. una columna nueva se añade con NULL para filas anteriores; una desaparecida se conserva con NULL y genera un aviso de ejecución; `versiones_max` elimina primero la versión histórica más antigua sin borrar la vigente
  5. la exportación devuelve un CSV de la versión vigente con las mismas columnas y filas para cualquier destino; los tests usan entradas y fallos inyectados, sin depender de B20
  6. cualquier nombre de origen usado para formar identificadores SQL se valida y normaliza mediante una única función, sin interpolar texto arbitrario; la retirada de filas evita un parámetro SQL por clave (por ejemplo, marcando por `_version` o mediante tabla temporal) y se prueba con un volumen superior al límite de variables de SQLite
- **No-objetivos:** no detectar cambios ni calcular sus conteos (B20); no implementar `bd_externa` (B27, F03); no acceder a SQL desde `nucleo` o `fuentes`
- **Cómo probar:** `make test` debe cubrir P07 y la atomicidad de P13; dejar documentado que B20 completa en P13 la igualdad de conteos nueva/cambiada/eliminada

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
Ronda 1 · Revisor: Validador · IA (independiente del Desarrollador)   Modo: completa   Commit/rama revisada: 2875103 · feat/B21-almacenamiento vs main
Verificación: make verificar test → verde (27 pruebas, cobertura 97 %; 3 avisos de seguimiento ajenos: CE1, CE3, NFR3)
Criterios de la tarjeta: 1, 2, 5 y 6 cumplidos; 3 y 4 con fallos (ver hallazgos 1-3)
Checklist de lineamientos: hallazgo en casos límite y aislamiento (1-3)
Reproducido: la prueba de 40 000 filas (criterio 6) pasa y es válida: retiro por `_version`, sin parámetro por clave. Normalización única (`normalizar_identificador`) sin interpolar texto crudo; la inyección por nombre hostil está probada. Exportación idéntica en ambos destinos, retención `versiones_max` y avisos de columnas correctos en los caminos probados. P07 y la parte atómica de P13 se cumplen para cortes ANTES de confirmar (SQLite y CSV); no se exige B20.
Hallazgos (reproducidos con sondas propias fuera del repo):
1. BLOQUEANTE · Aislamiento entre orígenes: `origen.nombre` es UNIQUE pero la ubicación se deriva del nombre NORMALIZADO. Los orígenes «Año» y «ano» comparten tabla `datos_ano` (sqlite) y carpeta `ano/` (csv): publicar el segundo borra las filas del primero (`DELETE … _version <> ?`) mientras `estado_fila` del primero sigue diciendo {'es'}. Incumple criterio 3 («un origen fallido no altera otro»). Corregir: rechazar en `crear_origen` un nombre cuya forma normalizada ya exista (o UNIQUE sobre la forma normalizada) y probarlo con ambos destinos.
2. BLOQUEANTE · Evolución de columnas rota con nombres que empiezan por dígito (típico en datos abiertos: «2023»). `normalizar_identificador` da `_2023` y `columnas_de_tabla` descarta todo nombre que empiece por «_», así que la 2.ª publicación intenta `ALTER TABLE ADD COLUMN "_2023"` → `OperationalError: duplicate column name`. Criterio 4 incumplido para ese caso; además una columna de fuente que normaliza a `_clave`/`_hash`/`_version` no se rechaza. Corregir: distinguir metacolumnas por lista explícita (`_COLUMNAS_META`) en vez de por prefijo, rechazar las que colisionen con ellas y añadir prueba con columna «2023» en dos publicaciones.
3. BLOQUEANTE · Atomicidad CSV ante fallo DESPUÉS de confirmar el plano de control: en `publicar.py` el `COMMIT` de `version_datos`/`estado_fila` ocurre antes del `os.replace`, y `_retener` corre entre ambos. Si `eliminar_version` (o el renombrado) falla, `vigente.csv` conserva la v1 mientras el plano marca v2 vigente y `estado_fila` = {'de'} (reproducido inyectando un `OSError` en `eliminar_version`). Corregir: hacer la retención después del renombrado y sin que su fallo revierta lo publicado; ordenar el renombrado de modo que un fallo posterior no deje plano y CSV divergentes (o compensar/reconciliar), y añadir prueba con fallo inyectado tras el commit. La prueba actual solo corta dentro de `aplicar`.
4. menor · `EscrituraCsv._preparar` devuelve `self` con tipo `-> None`; sobra el `return`.
5. menor · Nombre de versión para `versiones/<id>.csv` pasa por `normalizar_identificador`: ids distintos («A-1», «a_1») colisionarían en fichero. Nota para B20 (ids uuid lo evitan) o validar unicidad.
6. menor · Filas con clave repetida dentro de una misma versión revientan por PK en `estado_fila` tras haber escrito el destino (se revierte en SQLite, pero el error llega tarde y sin mensaje claro); valorar validarlo en `VersionAEscribir`.
Nota: la ausencia de comparativa WAL/DELETE está declarada por el Desarrollador y no es exigible a B21.
Veredicto: CAMBIOS
```

## Cambios

<!-- Lo que irá al CHANGELOG al publicar (make release). Tipos: Añadido, Cambiado, Corregido, Eliminado, Seguridad.
     Si no hay nada visible para el usuario, escribe "- sin cambios visibles". -->

- Añadido: plano de control en SQLite (WAL) con migraciones versionadas: entidades Origen, Carpeta, Destino, Campo, Ejecucion, VersionDatos, EstadoFila y Configuracion; destino `sqlite_interna` por defecto sembrado por la migración (exactamente uno)
- Añadido: interfaz `Destino` con implementaciones `sqlite_interna` (tabla `datos_<origen>` con columnas reales y `_clave`, `_hash`, `_version`) y `csv` (`<carpeta>/<origen>/vigente.csv` y `versiones/<version>.csv` solo con política `historico`); exportación CSV de lo vigente idéntica en ambos
- Añadido: `publicar_version` escribe la versión en el destino y confirma destino + plano de control de forma atómica; evolución de columnas (nuevas y desaparecidas con NULL y aviso) y retención `versiones_max` (retira primero la histórica más antigua, nunca la vigente)
- Corregido: `crear_origen` rechaza un nombre cuya forma normalizada ya tiene otro origen («Año» y «ano» compartirían tabla y carpeta); aislamiento probado en ambos destinos
- Corregido: columnas de fuente que empiezan por dígito («2023» → «_2023») sobreviven publicaciones sucesivas; las metacolumnas se distinguen por lista explícita (`_COLUMNAS_META`), no por prefijo, y ninguna columna de la fuente puede ocuparlas
- Corregido: atomicidad CSV ante fallos tras confirmar el plano: el renombrado ordena `versiones/` → `vigente.csv` y, si falla, se compensa el plano (vuelven la versión y el estado anteriores) y se retiran los ficheros confirmados y los temporales; la retención corre al final y su fallo llega como aviso, sin revertir lo publicado (probado con fallos inyectados en ambos puntos)
- Corregido: `registrar_version` rechaza con error claro un id de versión ya registrado en el plano o que, normalizado, colisione con otra versión del mismo origen («A-1» y «a_1»)
- Corregido: filas con clave repetida dentro de una versión se rechazan al construir `VersionAEscribir`, antes de escribir el destino, con mensaje que nombra las claves
- Corregido: sobrante `return self` en `EscrituraCsv._preparar` (tipo `-> None`)
- Impacto en comportamiento: B20 debe publicar cada ingesta con `publicar_version` y detectar cambios contra `EstadoFila`; P13 queda parcial (parte atómica probada aquí): B20 completa la igualdad de conteos nueva/cambiada/eliminada. Sin SQL fuera de `almacenamiento`
- Atlas actualizado: generado · subsistemas/almacenamiento.md (nueva) · INDEX.md · INTERFACES.md (API-almacenamiento-repositorio, API-almacenamiento-publicar-version, INTF-almacenamiento-destino) · CONTRATOS.md (4 contratos) · LIMITACIONES.md (2 limitaciones)

## Notas

<!-- Diario breve con fecha: qué avancé · qué bloquea · qué sigue. -->

- 2026-09-21 · Nueva en la migración.
- 2026-09-22 · Hallazgo 6 de la revisión de B02: la PoC interpolaba el nombre del origen en identificadores SQL y construía `NOT IN` con un parámetro por clave; B21 debe normalizar identificadores y usar una estrategia que no dependa del límite de variables de SQLite.
- 2026-09-22 · Hallazgo menor de la ronda 2 de B02: la lectura concurrente sin bloqueos sostiene la elección para la PoC, pero la ventana medida no aísla el efecto de WAL frente a `journal_mode=DELETE`; si B21 compara ambos modos, debe medir específicamente el bloqueo durante el commit.
- 2026-09-23 · Implementado el subsistema completo (8 ficheros, 18 pruebas de integración, `make verificar test` verde). Decisiones que el Validador debe mirar: (1) el id de versión lo aporta quien orquesta y es único en todo el plano de control: es el mismo en `version_datos.id`, `_version` de las filas, `estado_fila.version_id` y el fichero `versiones/<id>.csv`; (2) el histórico del destino `sqlite_interna` vive en la tabla `datos_<origen>__historico` y la retención borra por `_version` (sin parámetro por clave, probado con 40 000 filas, por encima del límite de variables); (3) las ubicaciones físicas (tabla y carpeta) derivan del nombre del origen normalizado, así que renombrar un origen cambiaría su ubicación: B21 no ofrece renombrado; (4) sin `versiones_max` ni en origen ni en configuración global se lanza `ValueError` (NFR6: nada en duro). No se midió WAL frente a DELETE (nota del 2026-09-22): no hay comparativa en esta tarjeta. Sigue: revisión.
- 2026-09-23 · Ronda 1 resuelta: los 6 hallazgos, sin tocar las rondas previas. (1) `crear_origen` rechaza un nombre cuya forma normalizada ya existe —comprobación e INSERT atómicos en la misma transacción—; aislamiento probado publicando orígenes parecidos en sqlite (tablas distintas) y csv (carpetas distintas). (2) Metacolumnas por lista explícita `_COLUMNAS_META` en `destino.py`; «2023» probado en dos publicaciones. Garantía comprobable de que la fuente no puede ocupar las reservadas: `normalizar_identificador` hace `strip("_")`, así que nunca devuelve un nombre empezando por «_» salvo que la fuente empiece por dígito («2023»→«_2023», que no es meta); el guard de colisión en `columnas_de` queda como red de seguridad por si la normalización cambia. (3) Nuevo orden CSV: temporales → COMMIT del plano → renombrado (`versiones/` primero, `vigente.csv` al final, que es lo que hace visible la versión); si el renombrado falla tras el COMMIT, `Repositorio.revertir_publicacion` restaura versión y estado previos y `EscrituraCsv.deshacer` retira ficheros confirmados y temporales pendientes (el fallo inyectado destapó que los temporales quedaban: corregido); retención después del renombrado y best-effort: su fallo llega como aviso «retención incompleta», nunca revierte. Ventana residual documentada: un corte del proceso entre COMMIT y renombrado deja plano v2 con CSV v1 hasta la siguiente publicación. (4) Hecho. (5) `registrar_version` rechaza ids duplicados en el plano y colisiones al normalizar dentro del mismo origen; B20 con uuid hace la colisión imposible, la validación es el cinturón. (6) Claves repetidas validadas en `VersionAEscribir.__post_init__` con las claves en el mensaje. Aviso consultivo del atlas: `repositorio.py` 446 líneas (> 400); partirlo en esta ronda habría removido el diff que se re-revisa, se propone como limpieza aparte. `make verificar test` verde: 36 pruebas, cobertura 97 %.
  ⏱ proceso: 80 min · 📖 leídos: ESTADO, tarjeta B21 (brief y ronda 1), src/ingesta/almacenamiento completo, tests/integracion, Makefile/kit.mk · ⚠️ fricción: el strip("_") de la normalización hacía inviable el rechazo tal cual lo pedía el hallazgo 2; la prueba se reescribió como garantía comprobable
