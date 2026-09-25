# Subsistema: config

ID: SUB-config
RUTA: src/ingesta/config/
ESTADO: produccion
RESPONSABILIDAD: límites y umbrales de producto leídos y validados de la entidad Configuracion (NFR6), sin valores en duro; i18n (NFR2) llega en su tarjeta
DEPENDE-DE: ninguno (stdlib; el lector de claves se inyecta)
USADO-POR: nucleo (programador B22), fuentes (el límite `tamano_maximo_fuente` llega inyectado a sus conectores, B13), almacenamiento lo consulta para `versiones_max`
PROBADO-POR: tests/unit/test_configuracion.py (P09)
DOCS: definicion-tecnica.md §Modelo de datos (Configuracion) y §Configuración, NFR6, plan-pruebas.md (P09)
RIESGO: medio
VERIFICADO: 2026-09-24

## Objetivo y límites

Convierte los valores de `Configuracion` (texto en el plano de control) en tipos de dominio
validados y rechaza lo que no vale **nombrando la clave** del error. Las claves que lee hoy:
`frecuencia_minima`, `frecuencia_maxima` (segundos, límites inclusivos de programación),
`tamano_maximo_fuente` (bytes, límite de los conectores de archivo) y `misfire_gracia_segundos`
(margen de retraso tolerado por el scheduler).

**No hace:** SQL (recibe un lector de claves, p. ej. `Repositorio.configuracion`: quien la usa
inyecta el puerto); valores por defecto (una clave ausente es un error que la nombra); textos de
UI (i18n, NFR2, tarjeta propia); preferencias de usuario (`idioma`, `tema`: llegan con la web).

## Ficheros por papel

Detalle completo: `awk -F '\t' '$2=="config"' docs/atlas/generado/ARCHIVOS.tsv`

| Papel | Ficheros |
|---|---|
| Fachada (`__all__`) | `__init__.py` |
| Tipos, lectura y validación de límites | `limites.py` (`ErrorConfiguracion`, `LimitesFrecuencia`, `entero_positivo`, `frecuencia_canonica`, `leer_*`, `validar_intervalo_frecuencia`) |

## Interfaces que expone

| ID | Nombre | Ficha |
|---|---|---|
| API-config-limites | lectura y validación de límites | [INTERFACES.md](../INTERFACES.md) |

## CHANGE-MAP

| Tipo de cambio | Ficheros a inspeccionar | Pruebas mínimas | Contratos / flujos afectados | Riesgos |
|---|---|---|---|---|
| Clave de Configuracion nueva | `limites.py` (constante + `leer_…`) | test_configuracion (P09) | NFR6 | valor en duro en otro subsistema |
| Cambiar la forma canónica del intervalo | `limites.py` (`entero_positivo`, `frecuencia_canonica`) | test_configuracion + test_programador | CONTRACT-programacion-persistente | frecuencias ya guardadas dejan de cuadrar |
| Añadir un límite con unidades distintas | `limites.py` | test_configuracion | NFR6 | reutilizar `entero_positivo` con otro semántica sin nombrar la unidad |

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

## Limitaciones conocidas

LIMIT-config-solo-limites: este subsistema solo cubre límites y umbrales; los textos i18n (NFR2)
y las preferencias de usuario llegan con sus tarjetas (detalle en
[LIMITACIONES.md](../LIMITACIONES.md)).
