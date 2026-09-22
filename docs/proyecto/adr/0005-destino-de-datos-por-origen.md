# ADR-0005 — Destino de datos por origen

> **Fecha:** 2026-09-22 · **Estado:** aceptada · **Ámbito:** proyecto
> **Decide:** PO · **Propone:** Claude (asistente), a partir de la decisión del PO del 2026-09-22 · **Relacionado:** ADR-0003 (la amplía), D3, D11, NFR4, NFR5, NFR6, CE2, B02, B20, B21, B23, B15, B27

## Contexto

ADR-0003 recoge que el PO quiere guardar los datos en **SQLite interna, CSV o una base de datos externa**, pero lo resolvió con un único almacén (SQLite) más exportación CSV, y dejó la BD externa para F03. El 2026-09-22 el PO precisa que **cada origen debe ir a su propio destino**, elegido por el usuario.

Además, el modelo de datos describe los metadatos (Origen, Ejecucion, VersionDatos…), pero no **cómo se guardan las filas ingeridas**. Falta decidir:
- qué identifica una fila (necesario para contar filas *cambiadas*, CE2);
- dónde viven los hashes para detectar cambios;
- qué pasa si la fuente cambia de columnas;
- cuánto historial se conserva.

## Opciones consideradas

| Opción | Pros | Contras |
|---|---|---|
| A. Almacén único (SQLite) + exportación CSV (ADR-0003 tal cual) | Simple; un solo sitio donde mirar | No cumple la decisión del PO: el usuario no elige destino |
| B. Destino por origen; **metadatos, hashes y detección de cambios siempre en la SQLite interna**; los datos se escriben en el destino elegido | Cumple al PO; la detección de cambios funciona igual con cualquier destino (un CSV no se puede consultar ni actualizar bien); el catálogo y la salud siguen centralizados | Hay que mantener dos planos (control y datos) y escribir un "escritor" por tipo de destino |
| C. Destino por origen con todo (metadatos incluidos) en cada destino | Cada destino autocontenido | Catálogo repartido; la detección de cambios sobre CSV es lenta y frágil; salud e historial imposibles de consultar juntos |

## Decisión

**Opción B.** Cada origen tiene un **Destino** elegido por el usuario (por defecto, la SQLite interna). La SQLite interna es siempre el **plano de control**: catálogo, ejecuciones, versiones y el **estado de filas** (clave + hash) con el que se detectan los cambios. El destino es el **plano de datos**: allí se escriben las filas vigentes y, si la política del origen es `historico`, sus versiones.

Detalles propuestos:

| Tema | Propuesta |
|---|---|
| Tipos de destino | `sqlite_interna` (por defecto, siempre existe) · `csv` (una carpeta) · `bd_externa` (conexión local o remota; **F03**) |
| Entidad `Destino` | Se define una vez y la comparten varios orígenes (una BD externa con sus credenciales cifradas, NFR5). Forma parte del bundle de exportación (B15), sin credenciales |
| Clave de fila | `clave` configurable por origen (lista de campos, p. ej. país + año). Sin clave: la clave es el hash de la fila, solo se detectan filas nuevas o eliminadas, y la UI lo avisa |
| Detección de cambios | Contra `EstadoFila(origen_id, clave, hash, version_id)` en la SQLite interna, sea cual sea el destino |
| Destino SQLite | Una tabla por origen (`datos_<origen>`) con columnas reales (consultable por el usuario) + `_clave`, `_hash`, `_version` |
| Destino CSV | `<carpeta>/<origen>/vigente.csv`; si la política es `historico`, también `versiones/<version>.csv` |
| Transacción (NFR4) | SQLite y BD externa: transacción. CSV: escritura en fichero temporal y renombrado atómico. El `EstadoFila` solo se confirma si el destino confirmó |
| Cambio de columnas | Columna nueva: se añade (NULL en filas antiguas). Columna desaparecida: se conserva con NULL. En ambos casos, aviso en la ejecución |
| Retención | `versiones_max` global en `Configuracion`, sobreescribible por origen (NFR6) |
| Exportación CSV | Sigue disponible para cualquier origen, sea cual sea su destino (a través de DuckDB) |
| Destino caído | La ejecución termina en `error` y el origen se marca en la salud; el fallo no afecta a otros orígenes (NFR4) |

## Consecuencias

- **Se gana:** el usuario decide dónde viven sus datos (requisito del PO), y la detección de cambios, la salud y el historial funcionan igual para todos los destinos.
- **Se pierde:** algo de complejidad. Hay dos planos (control y datos) y un escritor por tipo de destino tras la interfaz `Destino`.
- **Cambia el modelo de datos:** entidades `Destino` y `EstadoFila`; campos `Origen.destino_id`, `Origen.clave` y `Origen.versiones_max`. Ver definicion-tecnica.md §Modelo de datos.
- **Cambian las tarjetas:**
  - B21 pasa a ser *plano de control + destino `sqlite_interna` + destino `csv`*.
  - B20 compara contra `EstadoFila`.
  - B23 incluye la elección de destino.
  - B15 incluye los destinos en el bundle.
  - Nueva B27: destino `bd_externa` (F03).
- **Validación:** la PoC B02 debe probar un origen con destino `sqlite_interna` y otro con destino `csv`, con clave y detección de filas cambiadas.
- **Re-evaluar** en la prueba de carga de F03 (P06), junto con ADR-0003.

## Historial

| Fecha | Estado | Nota |
|---|---|---|
| 2026-09-22 | propuesta | Decisión de fondo del PO ("cada origen va a su destino"); detalles propuestos por el asistente, pendientes de aceptación |
| 2026-09-22 | aceptada | Aceptada por el PO ("los cambios futuros irán en nuevos ADR") |
