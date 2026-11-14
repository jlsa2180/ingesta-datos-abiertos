# Subsistema: catalogo

ID: SUB-catalogo
RUTA: src/ingesta/catalogo/
ESTADO: produccion
RESPONSABILIDAD: puertos y tipos públicos del catálogo (el historial de rutas de extracción, el alta/listado de orígenes de B23 y, desde B53, el cálculo puro de su salud persistente —con la base temporal correcta del retraso desde B60—, la consulta del historial de ejecuciones de B24, la organización de orígenes en carpetas de B16, desde B15 el modelo, la validación y la serialización del bundle de exportación/importación de configuración y, desde B54, el DTO, las categorías cerradas y el puerto del núcleo persistente de avisos de fallo y recuperación, cuya vigilancia de cadencia vive aquí desde B60) que `fuentes` y `web` consumen sin conocer SQL ni persistencia
DEPENDE-DE: stdlib `dataclasses`/`datetime`/`decimal`/`json`/`typing`/`unicodedata`/`urllib.parse`; en anotaciones (solo TYPE_CHECKING) los registros de `almacenamiento.modelos`
USADO-POR: almacenamiento (implementa `PuertoRutasExtraccion`, `PuertoOrigenes`, `PuertoEjecuciones`, `PuertoCarpetas`, desde B15 `PuertoBundle` y desde B54 `PuertoAvisos` sobre el plano de control), fuentes/B09 (consume `PuertoRutasExtraccion`), web/B23-B24-B16-B61 (consume `PuertoOrigenes`, `PuertoEjecuciones`, `PuertoCarpetas` y desde B61 `PuertoAvisos` con sus DTO/constantes; nunca `almacenamiento`)
PROBADO-POR: tests/integracion/test_historial_rutas.py (puerto e historial), tests/integracion/test_puerto_ejecuciones.py (puerto de ejecuciones, B24), tests/unit/test_catalogo_carpetas.py e tests/integracion/test_puerto_carpetas.py (puerto de carpetas, B16), tests/unit/test_catalogo_bundle.py (reglas puras del bundle, B15) e tests/integracion/test_bundle.py (exportar/previsualizar/importar, B15), tests/unit/test_fachada_repositorio.py (superficie de la implementación), tests/unit/test_catalogo_origenes.py (reglas puras de `origenes.py`), tests/unit/test_catalogo_avisos.py (reglas puras de avisos, B54) e tests/integracion/test_puerto_avisos.py (B54, SQLite real), tests/integracion/test_web.py
DOCS: definicion-tecnica.md §Arquitectura y §Modelo de datos (`Campo`, `Carpeta`, `Origen`, regla del bundle), ADR-0003, D3, D7, D11, estudio-changedetection.md §5-6 (D2), CONTRACT-historial-rutas-atomico, CONTRACT-carpetas-eliminacion-conserva, CONTRACT-bundle-traslado-configuracion, CONTRACT-error-estructura
RIESGO: medio
VERIFICADO: 2026-10-26

## Objetivo y límites

Posee los **puertos** del catálogo: tipos inmutables y protocolos que otros subsistemas
consumen o implementan sin acoplarse a la persistencia. Hoy: el historial auditable de
`Campo.ruta_extraccion` (INTF-catalogo-rutas-extraccion), el alta/listado de orígenes que
usa `web` (INTF-catalogo-origenes, B23) y la consulta del historial de ejecuciones de un
origen (INTF-catalogo-ejecuciones, B24): DTO congelados, filtro cerrado de resultados y
`KeyError` uniforme para todo lo que la web responde 404.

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
| Puerto y tipos de alta/listado de orígenes (B23; `salud()` desde B57) | `origenes.py` (`PuertoOrigenes`, `SolicitudAltaOrigen`, `SolicitudDestino`, `ResumenOrigen`, `ErrorAltaOrigen`, `calcular_estado_origen`, `validar_configuracion_extraccion`, `TIPOS_ORIGEN_DISPONIBLES`, `TIPOS_DESTINO_DISPONIBLES`, `ESTADOS_ORIGEN`) |
| Salud persistente de orígenes (B53) y su saneado de presentación (B57) | `origenes.py` (`SaludOrigen`, `calcular_salud`, `cadencia_segundos`, `detalle_error_seguro`, `es_error_estructural`, `PREFIJO_ERROR_ESTRUCTURA`, `ESTADOS_SALUD`) |
| Puerto y tipos de consulta de ejecuciones (B24) | `ejecuciones.py` (`PuertoEjecuciones`, `EjecucionConsulta`, `ErrorFiltroEjecucion`, `validar_filtro_ejecucion`, `FILTROS_EJECUCION`, `FILTRO_EN_CURSO`, `RESULTADOS_FILTRO`) |
| Puerto y tipos de carpetas (B16) | `carpetas.py` (`PuertoCarpetas`, `CarpetaConsulta`, `NodoCarpeta`, `ContenidoCarpeta`, `ResumenEliminacion`, `ErrorCarpeta`, `forma_canonica_carpeta`, `validar_nombre_carpeta`, `forma_ciclo`, `construir_arbol`, `buscar_nodo`, `camino_hasta`) |
| Modelo, puerto y serialización del bundle (B15) | `bundle.py` (`PuertoBundle`, `BundleDatos`/`BundleDestino`/`BundleCarpeta`/`BundleOrigen`/`BundleCampo`, `VistaPreviaBundle` con `AltaPrevista`/`ReutilizacionPrevista`/`ConflictoBundle`, `ResumenImportacion`, `ErrorBundle`, `bundle_a_dict`, `serializar_bundle`, `cortesia_exportable`, `exigir_url_sin_credenciales`, constantes `SCHEMA_VERSION`, `TIPOS_*_BUNDLE`, `DECISION_SIN_CONFLICTOS`); `_bundle_esquema.py` (validación completa: `bundle_de_texto`, `bundle_de_dict`) y `_bundle_tipos.py` (validadores escalares), privados |
| Núcleo persistente de avisos (B54; vigilancia de retrasos B60) | `avisos.py` (`PuertoAvisos`, `Notificador`, `AvisoConsulta`, `ErrorAviso`, `validar_categoria`, `categoria_de_fallo`, `entregar_pendientes`, `vigilar_retrasos`, `CATEGORIAS_AVISO`, `ESTADOS_ENTREGA`) |
| Fachada pública | `__init__.py` (reexporta lo anterior) |

## Interfaces que expone

| ID | Nombre | Ficha |
|---|---|---|
| INTF-catalogo-rutas-extraccion | `PuertoRutasExtraccion` | [INTERFACES.md](../INTERFACES.md) |
| INTF-catalogo-origenes | `PuertoOrigenes` | [INTERFACES.md](../INTERFACES.md) |
| INTF-catalogo-ejecuciones | `PuertoEjecuciones` | [INTERFACES.md](../INTERFACES.md) |
| INTF-catalogo-carpetas | `PuertoCarpetas` | [INTERFACES.md](../INTERFACES.md) |
| INTF-catalogo-bundle | `PuertoBundle` | [INTERFACES.md](../INTERFACES.md) |
| INTF-catalogo-avisos | `PuertoAvisos` / `Notificador` | [INTERFACES.md](../INTERFACES.md) |

## CHANGE-MAP

| Tipo de cambio | Ficheros a inspeccionar | Pruebas mínimas | Contratos / flujos afectados | Riesgos |
|---|---|---|---|---|
| Nuevo puerto o tipo público | `rutas.py`, `origenes.py`, `ejecuciones.py`, `carpetas.py` o `bundle.py` + `__init__.py`; su implementación en `almacenamiento` | test_historial_rutas / test_catalogo_origenes / test_puerto_ejecuciones / test_catalogo_carpetas / test_catalogo_bundle + test_fachada_repositorio | CONTRACT-historial-rutas-atomico, CONTRACT-carpetas-eliminacion-conserva, CONTRACT-bundle-traslado-configuracion | romper a `fuentes` o `web`, que solo pueden importar aquí |
| Cambiar el orden o la forma canónica de las carpetas | `carpetas.py` (`construir_arbol`, `_clave_orden`, `forma_canonica_carpeta`) | test_catalogo_carpetas + test_puerto_carpetas | CONTRACT-carpetas-eliminacion-conserva | un orden no determinista o una colisión que deje de detectarse |
| Cambiar tipos de conector u destinos disponibles en el alta | `origenes.py` (`TIPOS_ORIGEN_DISPONIBLES`, `TIPOS_DESTINO_DISPONIBLES`) | test_catalogo_origenes + test_web | FLOW-web-alta-origen | ofrecer un tipo sin conector real o exponer `bd_externa` antes de F03 |
| Cambiar la derivación del estado de un origen | `origenes.py` (`calcular_estado_origen`) y, desde B53, `calcular_salud` | test_catalogo_origenes | CONTRACT-error-estructura (prefijo `ErrorEstructura:`) | un estado que no está en `ESTADOS_ORIGEN`/`ESTADOS_SALUD` o que no cuadra con `definicion-tecnica.md` |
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
- `calcular_salud` (B53) es la derivación completa de la salud, también función pura,
  con reloj (`ahora`) y umbral (`umbral_retraso_segundos` de `Configuracion`, que lee
  el puerto de `almacenamiento`) inyectados y solo evidencia primitiva persistida.
  Estados de `ESTADOS_SALUD` con precedencia `pausado` → `retrasado` — activo con
  `retraso > cadencia + umbral`, D1 del estudio — → resultado de la última completada
  → `nunca_ejecutado`: la ausencia de ejecuciones nunca equivale a éxito y una
  evidencia sin `resultado` (una ejecución abierta) no completa ni sustituye a la
  anterior. La base del retraso (B60) es la evidencia MÁS RECIENTE entre la
  `iniciada` de la última completada y el inicio de la programación vigente
  (`inicio_programacion`, que el `PuertoTrabajos` acredita del trabajo: consciente,
  o `ValueError` que no oculta el error de contrato); solo sin ninguna de las dos vuelve
  a `creado_en`. Así una reactivación
  tras pausa larga o la activación tardía de un origen creado en pausa no aparecen
  retrasadas antes de vencer la nueva ejecución esperada más el umbral (hallazgo 1 de
  B53 cerrado). Desde B57 el listado web presenta `SaludOrigen.estado` (los seis
  estados) y `calcular_estado_origen` sigue disponible con sus cinco.
  `SaludOrigen.error_estructural` sale solo del prefijo
  exacto `ErrorEstructura:` (CONTRACT-error-estructura); la entrada vacía no lo es.
  CONFIRMADO EN CÓDIGO (`origenes.py` `calcular_salud`), CONFIRMADO POR PRUEBA
  (test_catalogo_origenes.py; integración en test_web.py con SQLite real).

- `detalle_error_seguro` (B57) es el saneado de PRESENTACIÓN del último error y vive
  aquí para que ningún consumidor cuelgue un secreto: de toda URL http(s) incrustada
  en el mensaje quita usuario/contraseña y query/fragmento
  (`https://u:p@host/a?token=s#x` → `https://host/a`) y conserva el resto del mensaje
  legible; la evidencia persistida no se toca (el detalle histórico de B24 queda tal
  cual lo escribió el ejecutor). Y `cadencia_segundos` acepta solo la misma forma
  decimal canónica que el programador (`entero_positivo`/`_DECIMAL`): `+60`, `" 60"`,
  `6_0` y dígitos no ASCII no derivan cadencia (criterio 3 de B57). CONFIRMADO EN
  CÓDIGO (`origenes.py`), CONFIRMADO POR PRUEBA (test_catalogo_origenes.py; el token
  de `json_api` no aparece en el HTML de test_web.py).

- `PuertoEjecuciones` (B24) entrega `EjecucionConsulta` congelados con **exactamente** lo
  que el ejecutor (B20) escribió en `Ejecucion`: ni recalcula conteos ni resultados, ni
  inventa fin o duración para una ejecución abierta (`resultado` nulo ⇒ el resto también
  nulo). El filtro es un **conjunto cerrado** (`FILTROS_EJECUCION`); `validar_filtro_ejecucion`
  rechaza cualquier otro valor con `ErrorFiltroEjecucion` (código i18n estable, sin texto
  por idioma) antes de tocar la base, de modo que nunca se convierte en SQL libre. Todo lo
  que la web responde 404 —origen inexistente, ejecución inexistente o ejecución de otro
  origen— sale del puerto como el **mismo `KeyError`**: ningún consumidor puede distinguir
  los tres casos, así la consulta no revela ejecuciones ajenas (CONFIRMADO EN CÓDIGO,
  `ejecuciones.py` `validar_filtro_ejecucion`, docstring de `PuertoEjecuciones`;
  CONFIRMADO POR PRUEBA, `test_puerto_ejecuciones.py`).

- `PuertoCarpetas` (B16) entrega y recibe solo DTO congelados (`CarpetaConsulta`,
  `NodoCarpeta` con el subárbol anidado, `ContenidoCarpeta`, `ResumenEliminacion`), nunca
  `CarpetaRegistro` de `almacenamiento`. Las reglas puras viven aquí y se prueban sin
  base: la forma canónica que choca entre hermanas (espacios colapsados + casefold: «
  DATOS » y «datos» son la misma carpeta; en padres distintos no chocan), la detección de
  ciclos (mover a sí misma o a un descendiente) y el árbol determinista (hermanas sin
  diacríticos + casefold + nombre exacto de desempate; construcción iterativa: la
  profundidad ilimitada no depende del límite de recursión). Todo lo que la web responde
  404 (carpeta, origen o padre inexistente) sale como `KeyError`; lo inválido, como
  `ErrorCarpeta` con código i18n, siempre antes de escribir nada. `ResumenOrigen` (B23)
  ganó `carpeta_id` (opcional, `None` = raíz) para que la web agrupe sin un segundo
  puerto. CONFIRMADO EN CÓDIGO (`carpetas.py`), CONFIRMADO POR PRUEBA
  (test_catalogo_carpetas.py, test_puerto_carpetas.py).

- `PuertoBundle` (B15) traslada **solo configuración exportable**: `schema_version` 1 +
  destinos sin credenciales (el interno únicamente como tipo lógico, `configuracion={}`) +
  árbol de carpetas + orígenes con descripción, tipo, URL, configuración de extracción,
  programación, política de versiones, cortesía (solo `rate_limit`/`timeout`/`reintentos`),
  clave, `versiones_max` y organización + campos con nombre técnico/visible, descripción,
  tipo, inclusión y ruta. Jamás `credenciales_ref`, ejecuciones, versiones, `EstadoFila`,
  salud, fechas operativas ni una URL con usuario/contraseña (`exigir_url_sin_credenciales`
  la rechaza al exportar y al importar). El JSON es UTF-8 determinista
  (`sort_keys`, separadores fijos, salto final) con orden canónico **semántico** (por
  nombre; id solo de desempate), de modo que dos instalaciones con la misma configuración
  exportan listas comparables. CONFIRMADO EN CÓDIGO (`bundle.py`,
  `_bundle_esquema.py`), CONFIRMADO POR PRUEBA (test_catalogo_bundle.py,
  test_bundle.py).
- La validación del esquema 1 es **una pasada completa y antes de escribir**:
  versión (entera == 1), estructura de claves cerradas, tipos estrictos (bool no es
  entero), valores cerrados (tipos de `TIPOS_*_BUNDLE`, `politica_versiones`,
  cortesía, frecuencia decimal positiva), ids no duplicados y pareja única de campos,
  referencias sin colgar (campo→origen, origen→destino, carpeta→padre, origen→carpeta),
  árbol de carpetas sin ciclos ni hermanas ambiguas. Todo defecto sale como
  `ErrorBundle` (`ValueError`) con código estable (`bundle_error_*`) y deja la
  instalación intacta. CONFIRMADO EN CÓDIGO (`_bundle_esquema.py`, `_bundle_tipos.py`),
  CONFIRMADO POR PRUEBA (test_catalogo_bundle.py).
- Los módulos del bundle **no importan HTTP ni scheduler** (ni `httpx`, ni
  `apscheduler`, ni `nucleo`/`fuentes`/`web`): la vista previa no puede hacer peticiones
  ni programar trabajos ni siquiera por accidente. CONFIRMADO POR PRUEBA
  (test_catalogo_bundle.py::test_los_modulos_del_bundle_no_hablan_http_ni_programan_trabajos).

- `PuertoAvisos` (B54) es el núcleo persistente de avisos, solo el modelo: las categorías
  son el conjunto cerrado `CATEGORIAS_AVISO` —la recuperación NO es una cuarta categoría:
  cierra una vez el aviso abierto y queda registrada— y `categoria_de_fallo` deriva
  `rotura_estructural` SOLO del prefijo exacto `ErrorEstructura:` (reutiliza
  `es_error_estructural`; la entrada vacía es `fallo` genérico). `entregar_pendientes`
  modela la entrega reintentable con un `Notificador` inyectado (desde B58 la composición
  inyecta el real, `NotificadorSilencioso`): el fallo del canal NO se propaga, se
  registra como intento fallido en la misma persistencia del aviso. Desde B58 el
  disparo vive en `nucleo` (`disparar_avisos`, API-nucleo-disparar-avisos), no en este
  puerto; desde B60 la VIGILANCIA de cadencia vive aquí (`vigilar_retrasos`): traduce la
  salud YA calculada a transiciones de `retraso` —abre/absorbe mientras `retrasado`,
  cierra una vez al dejar de serlo: ejecución a tiempo, reprogramación y pausa
  incluidas— y entrega pendientes, con el mismo aislamiento de B58 (jamás lanza ni
  impide devolver la salud); la invoca `RepositorioOrigenes.salud()` tras cerrar su
  conexión. Desde B61 la web presenta la entidad (`GET /avisos`, API-web-rutas-avisos)
  con el MISMO `RepositorioAvisos` que inyecta la composición. CONFIRMADO EN CÓDIGO
  (`avisos.py`), CONFIRMADO POR PRUEBA (test_catalogo_avisos.py; test_puerto_avisos.py
  con SQLite real; test_web.py y test_avisos.py en la presentación de B61).

## Limitaciones conocidas

LIMIT-catalogo-modelo-en-almacenamiento: los registros del modelo (Origen, Campo, …)
viven hoy en `almacenamiento/modelos.py`; el puerto solo los nombra en anotaciones.
Moverlos aquí exige una tarjeta de refactor propia (no bloquea a B09).
