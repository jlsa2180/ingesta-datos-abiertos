# B21 — Almacenamiento: plano de control SQLite + destinos por origen (SQLite interna y CSV)

ESTADO: En curso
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

## Cambios

<!-- Lo que irá al CHANGELOG al publicar (make release). Tipos: Añadido, Cambiado, Corregido, Eliminado, Seguridad.
     Si no hay nada visible para el usuario, escribe "- sin cambios visibles". -->

- Añadido: …
- Impacto en comportamiento: …
- Atlas actualizado: generado · subsistemas/… · INTERFACES API-… · CONTRATOS … · ninguno

## Notas

<!-- Diario breve con fecha: qué avancé · qué bloquea · qué sigue. -->

- 2026-09-21 · Nueva en la migración.
- 2026-09-22 · Hallazgo 6 de la revisión de B02: la PoC interpolaba el nombre del origen en identificadores SQL y construía `NOT IN` con un parámetro por clave; B21 debe normalizar identificadores y usar una estrategia que no dependa del límite de variables de SQLite.
- 2026-09-22 · Hallazgo menor de la ronda 2 de B02: la lectura concurrente sin bloqueos sostiene la elección para la PoC, pero la ventana medida no aísla el efecto de WAL frente a `journal_mode=DELETE`; si B21 compara ambos modos, debe medir específicamente el bloqueo durante el commit.
