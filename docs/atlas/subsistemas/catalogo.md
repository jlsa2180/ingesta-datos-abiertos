# Subsistema: catalogo

ID: SUB-catalogo
RUTA: src/ingesta/catalogo/
ESTADO: produccion
RESPONSABILIDAD: puertos y tipos públicos del catálogo (el historial de rutas de extracción y, desde B23, el alta/listado de orígenes) que `fuentes` y `web` consumen sin conocer SQL ni persistencia
DEPENDE-DE: stdlib `dataclasses`/`datetime`/`json`/`typing`; en anotaciones (solo TYPE_CHECKING) los registros de `almacenamiento.modelos`
USADO-POR: almacenamiento (implementa `PuertoRutasExtraccion` y `PuertoOrigenes` sobre el plano de control), fuentes/B09 (consume `PuertoRutasExtraccion`), web/B23 (consume `PuertoOrigenes` y sus DTO/constantes; nunca `almacenamiento`)
PROBADO-POR: tests/integracion/test_historial_rutas.py (puerto e historial), tests/unit/test_fachada_repositorio.py (superficie de la implementación), tests/unit/test_catalogo_origenes.py (reglas puras de `origenes.py`), tests/integracion/test_web.py
DOCS: definicion-tecnica.md §Arquitectura y §Modelo de datos (`Campo`, `Origen`), ADR-0003, D4, D11, CONTRACT-historial-rutas-atomico
RIESGO: medio
VERIFICADO: 2026-09-27

## Objetivo y límites

Posee los **puertos** del catálogo: tipos inmutables y protocolos que otros subsistemas
consumen o implementan sin acoplarse a la persistencia. Hoy: el historial auditable de
`Campo.ruta_extraccion` (INTF-catalogo-rutas-extraccion) y el alta/listado de orígenes que
usa `web` (INTF-catalogo-origenes, B23): DTO de solicitud y resumen, la derivación pura del
estado de salud y la validación de la configuración de extracción (JSON bien formado, tipo
de conector conocido).

**No hace:** no toca SQL ni conexiones (eso es `almacenamiento`); no persiste nada; no
implementa conectores ni ingesta; no valida permisos ni autentica actores (el actor es
texto que el llamador declara); no decide qué conector real usar para un tipo (esa factoría
vive en la composición, que sí puede importar `fuentes`). El modelo de datos relacional
sigue en `almacenamiento/modelos.py`; moverlo aquí sería una tarjeta propia.

## Ficheros por papel

Detalle completo: `awk -F '\t' '$2=="catalogo"' docs/atlas/generado/ARCHIVOS.tsv`

| Papel | Ficheros |
|---|---|
| Puerto y tipos del historial de rutas | `rutas.py` (`PuertoRutasExtraccion`, `EventoRutaExtraccion`, `validar_contexto_cambio`, `ORIGENES_CAMBIO`) |
| Puerto y tipos de alta/listado de orígenes (B23) | `origenes.py` (`PuertoOrigenes`, `SolicitudAltaOrigen`, `SolicitudDestino`, `ResumenOrigen`, `ErrorAltaOrigen`, `calcular_estado_origen`, `validar_configuracion_extraccion`, `TIPOS_ORIGEN_DISPONIBLES`, `TIPOS_DESTINO_DISPONIBLES`, `ESTADOS_ORIGEN`) |
| Fachada pública | `__init__.py` (reexporta lo anterior) |

## Interfaces que expone

| ID | Nombre | Ficha |
|---|---|---|
| INTF-catalogo-rutas-extraccion | `PuertoRutasExtraccion` | [INTERFACES.md](../INTERFACES.md) |
| INTF-catalogo-origenes | `PuertoOrigenes` | [INTERFACES.md](../INTERFACES.md) |

## CHANGE-MAP

| Tipo de cambio | Ficheros a inspeccionar | Pruebas mínimas | Contratos / flujos afectados | Riesgos |
|---|---|---|---|---|
| Nuevo puerto o tipo público | `rutas.py` u `origenes.py` + `__init__.py`; su implementación en `almacenamiento` | test_historial_rutas / test_catalogo_origenes + test_fachada_repositorio | CONTRACT-historial-rutas-atomico | romper a `fuentes` o `web`, que solo pueden importar aquí |
| Cambiar tipos de conector u destinos disponibles en el alta | `origenes.py` (`TIPOS_ORIGEN_DISPONIBLES`, `TIPOS_DESTINO_DISPONIBLES`) | test_catalogo_origenes + test_web | FLOW-web-alta-origen | ofrecer un tipo sin conector real o exponer `bd_externa` antes de F03 |
| Cambiar la derivación del estado de un origen | `origenes.py` (`calcular_estado_origen`) | test_catalogo_origenes | — | un estado que no está en `ESTADOS_ORIGEN` o que no cuadra con `definicion-tecnica.md` |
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

- `PuertoOrigenes` (B23) entrega y recibe solo DTO inmutables (`SolicitudAltaOrigen`,
  `SolicitudDestino`, `ResumenOrigen`), nunca `OrigenRegistro`/`DestinoRegistro` de
  `almacenamiento`: es lo que le permite a `web` importar `catalogo` sin tocar SQL.
  `dar_de_alta` valida tipo de conector y JSON de configuración **antes** de escribir
  nada (CONFIRMADO EN CÓDIGO, `origenes.py` `ErrorAltaOrigen`,
  `validar_configuracion_extraccion`; CONFIRMADO POR PRUEBA, `test_catalogo_origenes.py`).
- `TIPOS_ORIGEN_DISPONIBLES` es un subconjunto deliberado de
  `almacenamiento.modelos.TIPOS_FUENTE`: solo los tipos con conector real en `fuentes`
  (`json_api`, `ckan`, `archivo_csv`, `archivo_excel`, `tabla_html`); `socrata` queda
  fuera hasta que tenga conector propio. `TIPOS_DESTINO_DISPONIBLES` nunca incluye
  `bd_externa` (F03) (DECLARADO EN DOCUMENTACIÓN, tarjeta B23 criterio 6).
- `calcular_estado_origen` es una función pura (sin `Repositorio` ni tipos de
  `almacenamiento`): recibe primitivos (`programacion_activa`, `frecuencia`,
  `resultado_ultima_ejecucion`) y traduce a los cinco estados de
  `definicion-tecnica.md` (`nunca_ejecutado`, `ok`, `ok_con_cambios`, `error`,
  `pausado`). CONFIRMADO POR PRUEBA (`test_catalogo_origenes.py`).

## Limitaciones conocidas

LIMIT-catalogo-modelo-en-almacenamiento: los registros del modelo (Origen, Campo, …)
viven hoy en `almacenamiento/modelos.py`; el puerto solo los nombra en anotaciones.
Moverlos aquí exige una tarjeta de refactor propia (no bloquea a B09).
