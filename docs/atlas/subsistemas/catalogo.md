# Subsistema: catalogo

ID: SUB-catalogo
RUTA: src/ingesta/catalogo/
ESTADO: produccion
RESPONSABILIDAD: puertos y tipos públicos del catálogo (hoy, el historial de rutas de extracción) que `fuentes` consume sin conocer SQL ni persistencia
DEPENDE-DE: stdlib `dataclasses`/`datetime`/`typing`; en anotaciones (solo TYPE_CHECKING) los registros de `almacenamiento.modelos`
USADO-POR: almacenamiento (implementa `PuertoRutasExtraccion` sobre el plano de control), fuentes/B09 (consumirá el puerto), web/B23
PROBADO-POR: tests/integracion/test_historial_rutas.py (puerto e historial), tests/unit/test_fachada_repositorio.py (superficie de la implementación)
DOCS: definicion-tecnica.md §Arquitectura y §Modelo de datos (`Campo`), ADR-0003, D11, CONTRACT-historial-rutas-atomico
RIESGO: medio
VERIFICADO: 2026-09-24

## Objetivo y límites

Posee los **puertos** del catálogo: tipos inmutables y protocolos que otros subsistemas
consumen o implementan sin acoplarse a la persistencia. Hoy: el historial auditable de
`Campo.ruta_extraccion` (INTF-catalogo-rutas-extraccion).

**No hace:** no toca SQL ni conexiones (eso es `almacenamiento`); no persiste nada; no
implementa conectores ni ingesta; no valida permisos ni autentica actores (el actor es
texto que el llamador declara). El modelo de datos relacional sigue en
`almacenamiento/modelos.py`; moverlo aquí sería una tarjeta propia.

## Ficheros por papel

Detalle completo: `awk -F '\t' '$2=="catalogo"' docs/atlas/generado/ARCHIVOS.tsv`

| Papel | Ficheros |
|---|---|
| Puerto y tipos del historial de rutas | `rutas.py` (`PuertoRutasExtraccion`, `EventoRutaExtraccion`, `validar_contexto_cambio`, `ORIGENES_CAMBIO`) |
| Fachada pública | `__init__.py` (reexporta lo anterior) |

## Interfaces que expone

| ID | Nombre | Ficha |
|---|---|---|
| INTF-catalogo-rutas-extraccion | `PuertoRutasExtraccion` | [INTERFACES.md](../INTERFACES.md) |

## CHANGE-MAP

| Tipo de cambio | Ficheros a inspeccionar | Pruebas mínimas | Contratos / flujos afectados | Riesgos |
|---|---|---|---|---|
| Nuevo puerto o tipo público | `rutas.py` + `__init__.py`; su implementación en `almacenamiento` | test_historial_rutas + test_fachada_repositorio | CONTRACT-historial-rutas-atomico | romper a `fuentes`, que solo puede importar aquí |
| Cambiar la validación del contexto | `rutas.py` (`validar_contexto_cambio`) | test_historial_rutas::test_cambio_con_actor_motivacion_u_origen_incompletos… | CONTRACT-historial-rutas-atomico | aceptar eventos incompletos o rechazar cambios legítimos |
| Añadir un atributo al evento | `rutas.py` (`EventoRutaExtraccion`) + migración nueva en `almacenamiento/migraciones.py` | test_historial_rutas completo | CONTRACT-esquema-versionado | editar la tabla sin migración |

## Reglas locales

- El puerto es **independiente de la persistencia en tiempo de ejecución**: `rutas.py` no
  importa `sqlite3` ni `almacenamiento`; la única referencia a `almacenamiento.modelos`
  está bajo `TYPE_CHECKING` para anotar los registros que devuelven los métodos
  (CONFIRMADO EN CÓDIGO, `src/ingesta/catalogo/rutas.py:9`; visible como arista
  `catalogo → almacenamiento` en el RESUMEN, marcada permitida).
- `EventoRutaExtraccion` es un registro **congelado**: la consulta devuelve tipos
  inmutables, nunca filas SQL (CONFIRMADO EN CÓDIGO, `rutas.py:15` (`desde_fila`),
  CONFIRMADO POR PRUEBA `test_historial_rutas.py::test_los_eventos_consultados_son_registros_inmutables`).
- `validar_contexto_cambio` se ejecuta **antes de escribir**: actor no vacío,
  `origen_cambio` en `ORIGENES_CAMBIO` y motivación obligatoria salvo en el alta
  automática (`origen_cambio="sistema"`), que la permite vacía (CONFIRMADO EN CÓDIGO,
  `rutas.py` `validar_contexto_cambio`; CONFIRMADO POR PRUEBA en test_historial_rutas).
- B09 pasa el contexto de cambio **sin reinterpretarlo**: importación usa
  `origen_cambio="importacion"` con actor y motivación del importador; el
  descubrimiento automático usa actor y origen `sistema` con motivación opcional. La
  autenticación del actor queda fuera de alcance (DECLARADO EN DOCUMENTACIÓN, B30 §Brief).
- B09 llama a las operaciones auditadas **por separado**: cada llamada a
  `crear_campo` o `cambiar_ruta_extraccion` abre y cierra su propia transacción
  (`BEGIN IMMEDIATE`, que no anida), así que B09 no debe envolverlas en otra
  `transaccion()` propia ni combinar varias en un mismo bloque: una importación de
  mapeo es una secuencia de operaciones auditadas, cada una atómica por sí misma
  (DECLARADO EN DOCUMENTACIÓN, CONTRACT-historial-rutas-atomico y la ficha de
  INTF-catalogo-rutas-extraccion).

## Limitaciones conocidas

LIMIT-catalogo-modelo-en-almacenamiento: los registros del modelo (Origen, Campo, …)
viven hoy en `almacenamiento/modelos.py`; el puerto solo los nombra en anotaciones.
Moverlos aquí exige una tarjeta de refactor propia (no bloquea a B09).
