# Subsistema: config

ID: SUB-config
RUTA: src/ingesta/config/
ESTADO: produccion
RESPONSABILIDAD: límites y umbrales de producto leídos y validados de la entidad Configuracion (NFR6), sin valores en duro; catálogos i18n es/en y resolución de idioma (NFR2, B23); desde B25, credenciales locales cifradas de forma autenticada (NFR5): serialización canónica, sobre versionado y clave explícita de INGESTA_CLAVE_CIFRADO. Desde B53, `umbral_retraso_segundos` (`leer_umbral_retraso`, `entero_positivo`): gracia ADICIONAL a la cadencia antes de ver retrasado un origen activo — clave de salud propia, distinta de `misfire_gracia_segundos`, que solo gobierna el margen del disparo de APScheduler.
DEPENDE-DE: ninguno (stdlib; el lector de claves de `Configuracion` se inyecta), DEP-cryptography (solo `secretos.py`: AES-256-GCM de PyCA)
USADO-POR: nucleo (programador B22), fuentes (los límites `tamano_maximo_fuente` y `rate_limit_default_por_dominio` llegan inyectados a sus conectores, B13/B50), almacenamiento lo consulta para `versiones_max` y usa `secretos` al guardar/leer credenciales (B25), composición (`clave_cifrados` lee la variable del entorno, B25; la composición lee los límites al arrancar y arma la `CortesiaPorDominio` compartida, B50), web (B23 consume `i18n.texto`/`resolver_idioma` para toda cadena visible; nunca `almacenamiento`)
PROBADO-POR: tests/unit/test_configuracion.py (P09), tests/unit/test_i18n.py (P05), tests/integracion/test_seguridad.py (P08, B25)
DOCS: definicion-tecnica.md §Modelo de datos (Configuracion) y §Configuración, NFR2, NFR5, NFR6, plan-pruebas.md (P05, P08, P09)
RIESGO: medio
VERIFICADO: 2026-10-13

## Objetivo y límites

Convierte los valores de `Configuracion` (texto en el plano de control) en tipos de dominio
validados y rechaza lo que no vale **nombrando la clave** del error. Las claves que lee hoy:
`frecuencia_minima`, `frecuencia_maxima` (segundos, límites inclusivos de programación),
`tamano_maximo_fuente` (bytes, límite de los conectores de archivo), `misfire_gracia_segundos`
(margen de retraso tolerado por el scheduler), desde B50 `rate_limit_default_por_dominio`
(peticiones máximas por segundo que hereda todo origen sin `cortesia.rate_limit` propio; la
composición la inyecta en la `CortesiaPorDominio` compartida por los conectores) y, desde B51,
las de la política común de reintentos: `reintentos_default` (intentos ADICIONALES que hereda
todo origen sin `cortesia.reintentos` propio; cero es válido) y `reintento_base_segundos`,
`reintento_tope_segundos` y `reintento_presupuesto_segundos` (base, tope y presupuesto total
del backoff, en segundos). Las consume la política de reintentos de `fuentes`
(`_reintentos.py`); desde B56 la composición las siembra en un plano nuevo, las lee al
construir la app y arma con ellas la única `PoliticaReintentos` que inyecta a los cuatro
conectores.

Desde B23 también posee los **catálogos i18n** (NFR2): `i18n/es.py` e `i18n/en.py` son
diccionarios plano clave→texto con exactamente las mismas claves; `i18n.texto(idioma, clave)`
resuelve un texto y `i18n.resolver_idioma(solicitado)` aplica la regla determinista (el
idioma pedido si está soportado, si no `IDIOMA_POR_DEFECTO` = `"es"`) — nunca lanza por un
idioma desconocido o ausente.

Desde B25 también posee el **servicio de credenciales cifradas** (NFR5): `secretos.py`
serializa credenciales de forma canónica y estricta (JSON con claves ordenadas y separadores
compactos; claves de texto y únicas a cualquier profundidad, sin NaN/Infinity, sin estructuras
circulares o demasiado profundas) y las cifra de forma autenticada (AES-256-GCM) en un sobre
con versión de formato y nonce aleatorio; la clave
llega SIEMPRE explícita (`leer_clave_cifrados` la valida desde el entorno dado: 64 caracteres
hexadecimales) y el descifrado falla cerrado ante clave ausente o mal formada, clave distinta,
valor alterado, un opaco que no es la forma canónica exacta de base64url (caracteres ajenos al
alfabeto, alias con «+»/«/» o relleno alterado), formato/versión desconocidos, NaN/Infinity,
claves repetidas o anidación extrema en el contenido autenticado, o un contenido autenticado
que no es un objeto JSON canónico, con errores estables que no incluyen material
secreto. No hay derivación desde contraseñas, ni valor por defecto, ni rotación/recuperación.

**No hace:** SQL (recibe un lector de claves, p. ej. `Repositorio.configuracion`: quien la usa
inyecta el puerto); valores por defecto de negocio (una clave de `Configuracion` ausente es un
error que la nombra); negociación de idioma por cabecera HTTP (la regla es explícita por
parámetro, no `Accept-Language`); preferencias de usuario persistidas (`tema`, etc.: fuera de
alcance de F01); HTTP ni lectura del entorno por su cuenta en `secretos` (la composición le
pasa `os.environ` o el entorno que quiera); llavero del sistema, KMS ni cifrado de la SQLite
completa (no-objetivos de B25).

## Ficheros por papel

Detalle completo: `awk -F '\t' '$2=="config"' docs/atlas/generado/ARCHIVOS.tsv`

| Papel | Ficheros |
|---|---|
| Fachada (`__all__`) | `__init__.py` |
| Tipos, lectura y validación de límites | `limites.py` (`ErrorConfiguracion`, `LimitesFrecuencia`, `entero_positivo`, `entero_no_negativo`, `numero_positivo`, `frecuencia_canonica`, `leer_*`, `validar_intervalo_frecuencia`) |
| Catálogos i18n (B23) | `i18n/es.py`, `i18n/en.py` (`TEXTOS`), `i18n/__init__.py` (`texto`, `catalogo`, `resolver_idioma`, `ErrorTextoNoTraducido`, `IDIOMA_POR_DEFECTO`, `IDIOMAS_DISPONIBLES`) |
| Credenciales cifradas (B25) | `secretos.py` (`VARIABLE_CLAVE_CIFRADO`, `VERSION_FORMATO`, `ErrorSecretos`, `ErrorClaveCifrados`, `ErrorCredencial`, `generar_clave`, `leer_clave_cifrados`, `cifrar_credenciales`, `descifrar_credenciales`) |

## Interfaces que expone

| ID | Nombre | Ficha |
|---|---|---|
| API-config-limites | lectura y validación de límites | [INTERFACES.md](../INTERFACES.md) |
| API-config-i18n | catálogos y resolución de idioma | [INTERFACES.md](../INTERFACES.md) |
| API-config-secretos | credenciales cifradas locales | [INTERFACES.md](../INTERFACES.md) |

## CHANGE-MAP

| Tipo de cambio | Ficheros a inspeccionar | Pruebas mínimas | Contratos / flujos afectados | Riesgos |
|---|---|---|---|---|
| Clave de Configuracion nueva | `limites.py` (constante + `leer_…`) | test_configuracion (P09) | NFR6 | valor en duro en otro subsistema |
| Cambiar la forma canónica del intervalo | `limites.py` (`entero_positivo`, `frecuencia_canonica`) | test_configuracion + test_programador | CONTRACT-programacion-persistente | frecuencias ya guardadas dejan de cuadrar |
| Añadir un límite con unidades distintas | `limites.py` | test_configuracion | NFR6 | reutilizar `entero_positivo` con otro semántica sin nombrar la unidad |
| Texto de UI nuevo o cambiado | `i18n/es.py` + `i18n/en.py` (misma clave en ambos) | test_i18n (P05) | P05 | clave solo en un idioma, plantilla con texto en duro |
| Gestión de credenciales de un origen (B25) | `secretos.py` + `__init__.py` (fachada) + `composicion.py` (`clave_cifrados`) + `almacenamiento/repositorio.py` (guardar/leer) | test_seguridad (P08) | CONTRACT-credenciales-locales, CONTRACT-sin-texto-claro-ni-telemetria | subir VERSION_FORMATO sin soportar la anterior, filtrar material en un mensaje, clave por defecto o derivada, cifrado propio |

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
- **Un límite con unidades no enteras usa su propio validador:** `numero_positivo` admite
  enteros y decimales canónicos (p. ej. `rate_limit_default_por_dominio` en peticiones/segundo,
  "0.5") y rechaza booleanos, cero, negativos, NaN/Infinity y texto no canónico nombrando la
  clave y su unidad. CONFIRMADO EN CÓDIGO (`limites.py`), CONFIRMADO POR PRUEBA (P09, B50).
- **Cero válido solo donde el dominio lo dice (B51):** los recuentos cuyo cero significa
  «ninguno» (`reintentos_default`: cero reintentos adicionales) usan `entero_no_negativo`;
  mismos rechazos que `entero_positivo` (booleanos, decimales, negativos, no canónico) salvo
  el cero. Las duraciones del backoff (`reintento_base_segundos`, `reintento_tope_segundos`,
  `reintento_presupuesto_segundos`) son `numero_positivo` en segundos. CONFIRMADO EN CÓDIGO
  (`limites.py`), CONFIRMADO POR PRUEBA (test_configuracion.py, B51).
- **Umbral de salud, no de disparo (B53):** `umbral_retraso_segundos` es
  `entero_positivo` en segundos y decide — con reloj aparte, sobre evidencia persistida —
  cuándo la cadencia de un origen activo venció (`retraso > cadencia + umbral`); es
  deliberadamente OTRA clave frente a `misfire_gracia_segundos` (margen del disparo de
  APScheduler): cambiar uno no mueve el otro. La siembra la hace la composición, como el
  resto de claves. CONFIRMADO EN CÓDIGO (`limites.py` `leer_umbral_retraso`),
  CONFIRMADO POR PRUEBA (test_configuracion.py, B53; test_composicion.py, semilla).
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
- **Credenciales: clave explícita y cifrado autenticado versionado (B25):** `secretos`
  no lee entorno por su cuenta (recibe el mapeo o nada) ni toca SQL/HTTP; la clave es
  AES-256 en hexadecimal exacto (64 caracteres) o `ErrorClaveCifrados` — sin valor por
  defecto ni derivación desde contraseñas; el sobre es `credencial.v1:<base64url>` en
  su forma canónica exacta (recodificar el cuerpo debe devolverlo: se rechazan alias
  «+»/«/» y rellenos no canónicos)
  con byte de versión + nonce de 96 bits + GCM (dos cifrados del mismo valor difieren);
  descifrar falla cerrado (`ErrorCredencial` con código estable: `credencial_formato`,
  `credencial_version`, `credencial_autenticacion`) ante formato/versión desconocidos,
  clave distinta o valor alterado, NaN/Infinity, claves repetidas o JSON demasiado
  profundo en el contenido autenticado, y ningún mensaje incluye clave, credencial,
  token o cifrado completo. CONFIRMADO EN CÓDIGO (`secretos.py`), CONFIRMADO POR PRUEBA
  (test_seguridad.py: redondeo, dos cifrados distintos, clave ausente/mal formada/
  equivocada, valor alterado, forma canónica, NaN/claves repetidas/profundidad,
  formato y versión, errores sin material).

## Limitaciones conocidas

LIMIT-config-i18n-sin-negociacion-http: la resolución de idioma no lee `Accept-Language`
ni cookies de preferencia; solo el parámetro explícito `idioma` de la petición, con
`"es"` de fallback. Ampliarla (negociación de cabecera, preferencia persistida) es una
tarjeta futura si el PO la pide (detalle en [LIMITACIONES.md](../LIMITACIONES.md)).
