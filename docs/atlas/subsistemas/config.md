# Subsistema: config

ID: SUB-config
RUTA: src/ingesta/config/
ESTADO: produccion
RESPONSABILIDAD: límites y umbrales de producto leídos y validados de la entidad Configuracion (NFR6), sin valores en duro; catálogos i18n es/en y resolución de idioma (NFR2, B23)
DEPENDE-DE: ninguno (stdlib; el lector de claves de `Configuracion` se inyecta)
USADO-POR: nucleo (programador B22), fuentes (el límite `tamano_maximo_fuente` llega inyectado a sus conectores, B13), almacenamiento lo consulta para `versiones_max`, web (B23 consume `i18n.texto`/`resolver_idioma` para toda cadena visible; nunca `almacenamiento`)
PROBADO-POR: tests/unit/test_configuracion.py (P09), tests/unit/test_i18n.py (P05)
DOCS: definicion-tecnica.md §Modelo de datos (Configuracion) y §Configuración, NFR2, NFR6, plan-pruebas.md (P05, P09)
RIESGO: medio
VERIFICADO: 2026-09-27

## Objetivo y límites

Convierte los valores de `Configuracion` (texto en el plano de control) en tipos de dominio
validados y rechaza lo que no vale **nombrando la clave** del error. Las claves que lee hoy:
`frecuencia_minima`, `frecuencia_maxima` (segundos, límites inclusivos de programación),
`tamano_maximo_fuente` (bytes, límite de los conectores de archivo) y `misfire_gracia_segundos`
(margen de retraso tolerado por el scheduler).

Desde B23 también posee los **catálogos i18n** (NFR2): `i18n/es.py` e `i18n/en.py` son
diccionarios plano clave→texto con exactamente las mismas claves; `i18n.texto(idioma, clave)`
resuelve un texto y `i18n.resolver_idioma(solicitado)` aplica la regla determinista (el
idioma pedido si está soportado, si no `IDIOMA_POR_DEFECTO` = `"es"`) — nunca lanza por un
idioma desconocido o ausente.

**No hace:** SQL (recibe un lector de claves, p. ej. `Repositorio.configuracion`: quien la usa
inyecta el puerto); valores por defecto de negocio (una clave de `Configuracion` ausente es un
error que la nombra); negociación de idioma por cabecera HTTP (la regla es explícita por
parámetro, no `Accept-Language`); preferencias de usuario persistidas (`tema`, etc.: fuera de
alcance de F01).

## Ficheros por papel

Detalle completo: `awk -F '\t' '$2=="config"' docs/atlas/generado/ARCHIVOS.tsv`

| Papel | Ficheros |
|---|---|
| Fachada (`__all__`) | `__init__.py` |
| Tipos, lectura y validación de límites | `limites.py` (`ErrorConfiguracion`, `LimitesFrecuencia`, `entero_positivo`, `frecuencia_canonica`, `leer_*`, `validar_intervalo_frecuencia`) |
| Catálogos i18n (B23) | `i18n/es.py`, `i18n/en.py` (`TEXTOS`), `i18n/__init__.py` (`texto`, `catalogo`, `resolver_idioma`, `ErrorTextoNoTraducido`, `IDIOMA_POR_DEFECTO`, `IDIOMAS_DISPONIBLES`) |

## Interfaces que expone

| ID | Nombre | Ficha |
|---|---|---|
| API-config-limites | lectura y validación de límites | [INTERFACES.md](../INTERFACES.md) |
| API-config-i18n | catálogos y resolución de idioma | [INTERFACES.md](../INTERFACES.md) |

## CHANGE-MAP

| Tipo de cambio | Ficheros a inspeccionar | Pruebas mínimas | Contratos / flujos afectados | Riesgos |
|---|---|---|---|---|
| Clave de Configuracion nueva | `limites.py` (constante + `leer_…`) | test_configuracion (P09) | NFR6 | valor en duro en otro subsistema |
| Cambiar la forma canónica del intervalo | `limites.py` (`entero_positivo`, `frecuencia_canonica`) | test_configuracion + test_programador | CONTRACT-programacion-persistente | frecuencias ya guardadas dejan de cuadrar |
| Añadir un límite con unidades distintas | `limites.py` | test_configuracion | NFR6 | reutilizar `entero_positivo` con otro semántica sin nombrar la unidad |
| Texto de UI nuevo o cambiado | `i18n/es.py` + `i18n/en.py` (misma clave en ambos) | test_i18n (P05) | P05 | clave solo en un idioma, plantilla con texto en duro |

## Reglas locales

- **Forma canónica de un intervalo:** entero positivo en segundos como **texto decimal ASCII**
  (`"3600"`); se rechazan ausentes, booleanos, decimales (`"3600.0"`, `3.5`), cero, negativos y
  no decimales (`"1h"`, `" 60"`, dígitos no ASCII) con un error que nombra la clave.
  CONFIRMADO EN CÓDIGO (`limites.py` `entero_positivo`), CONFIRMADO POR PRUEBA
  (test_configuracion.py::test_rechaza_ausentes_booleanos_decimales_cero_negativos_y_no_decimales).
- `bool` se comprueba **antes** que `int` (en Python `True` es un entero): un booleano nunca pasa
  por positivo. CONFIRMADO EN CÓDIGO (`limites.py`), CONFIRMADO POR PRUEBA (P09, mismos casos).
- Los límites de frecuencia son **inclusivos por ambos extremos** y `minimo > maximo` se rechaza
  nombrando las dos claves. CONFIRMADO EN CÓDIGO (`limites.py` `validar_intervalo_frecuencia`,
  `leer_limites_frecuencia`), CONFIRMADO POR PRUEBA (P09: extremos exactos aceptados, un segundo
  fuera rechazado).
- **Sin valores por defecto ni en duro:** una clave ausente o mal formada es `ErrorConfiguracion`
  (subclase de `ValueError`) que nombra la clave; quien llama decide si eso detiene el arranque o
  descarta el origen (así lo hace el programador, SUB-nucleo). CONFIRMADO EN CÓDIGO
  (`limites.py`), CONFIRMADO POR PRUEBA (test_configuracion.py::test_rechaza_claves_ausentes_…).
- **Sin SQL:** el acceso a `Configuracion` es un callable inyectado; el subsistema no importa
  `almacenamiento` ni `sqlite3`. CONFIRMADO EN CÓDIGO (imports de `limites.py`).
- **i18n con las mismas claves en los dos idiomas:** `es.TEXTOS` y `en.TEXTOS` deben tener
  exactamente el mismo conjunto de claves; ninguna plantilla de `web` escribe un texto
  visible fuera de `t(clave)`. CONFIRMADO POR PRUEBA (`test_i18n.py`,
  `test_es_y_en_tienen_exactamente_las_mismas_claves`,
  `test_la_plantilla_no_tiene_texto_visible_en_duro_fuera_de_t`).
- **Resolución de idioma determinista, sin negociación implícita:** `resolver_idioma`
  nunca lanza; un idioma ausente o no soportado cae siempre a `IDIOMA_POR_DEFECTO`
  (`"es"`). CONFIRMADO EN CÓDIGO (`i18n/__init__.py`), CONFIRMADO POR PRUEBA
  (`test_i18n.py::test_resolver_idioma_desconocido_o_ausente_cae_al_por_defecto`).

## Limitaciones conocidas

LIMIT-config-i18n-sin-negociacion-http: la resolución de idioma no lee `Accept-Language`
ni cookies de preferencia; solo el parámetro explícito `idioma` de la petición, con
`"es"` de fallback. Ampliarla (negociación de cabecera, preferencia persistida) es una
tarjeta futura si el PO la pide (detalle en [LIMITACIONES.md](../LIMITACIONES.md)).
