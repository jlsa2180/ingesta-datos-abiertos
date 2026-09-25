# B10 — Conector: CKAN con descubrimiento de recursos

ESTADO: En curso
TIPO: funcionalidad
FASE: F01
PRIORIDAD: 8
CUBRE: O1
PRUEBAS: P11
RESPONSABLE: Desarrollador
MODELO: GLM 5.3 Flash
CREADA: 2026-09-16
INICIO: 2026-09-24
CIERRE: —
RAMA: feat/B10-conector-ckan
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

- **Objetivo:** Dada la URL de un portal CKAN, descubrir datasets y recursos y ejecutar la ingesta declarativa de un recurso CSV/XLSX elegido por identidad estable
- **Contexto:** depende de B19, B20, B30 y B13; reutiliza de B09 el contrato de configuración validada antes de HTTP, errores de red/respuesta y contexto auditado, y de B13 toda la descarga, límite de tamaño y lectura CSV/XLSX · SUB-fuentes · INTF-nucleo-fuente e INTF-catalogo-rutas-extraccion · CONTRACT-json-api-declarativa como patrón y CONTRACT-archivo-declarativa como contrato delegado · inventario #2 HDX (CKAN verificado; diferenciador) · contribuye a P11, que ya puede programarlo mediante B22
- **Ficheros:** `src/ingesta/fuentes/ckan.py`; configuración privada CKAN bajo `src/ingesta/fuentes/`; `src/ingesta/fuentes/__init__.py`; `tests/integracion/test_ckan.py`; `tests/e2e/test_ingesta_ckan.py`; `tests/fixtures/hdx/` (respuestas CKAN y recurso pequeño, con procedencia en README); `docs/atlas/subsistemas/fuentes.md`; `docs/atlas/INTERFACES.md`; `docs/atlas/CONTRATOS.md`; `docs/atlas/LIMITACIONES.md` si queda una limitación CKAN; `docs/atlas/generado/`
- **Criterios de aceptación:**
  1. la API de descubrimiento recibe URL base `http|https` sin endpoint `/api/3/action`, consulta no vacía y límite entero positivo aportado por el llamador; construye `GET <base>/api/3/action/package_search` con `q` y `rows`, usando `httpx` y timeout de cortesía inyectables. Configuración inválida falla antes del primer HTTP
  2. valida el sobre CKAN completo (`success is true`, `result.count` entero, `result.results` lista) y devuelve registros inmutables de dataset/recurso con ids, nombres/títulos, formato, URL y un indicador de compatibilidad; conserva los recursos no compatibles para mostrarlos, pero solo `CSV` y `XLSX` (mayúsculas/minúsculas y MIME/formatos habituales documentados) pueden seleccionarse para ingesta
  3. la configuración persistible del origen `ckan` identifica el dataset y el recurso por `dataset_id` y `resource_id`, nunca por posición, título ni URL volátil; incluye bajo una sección de archivo las opciones declarativas que acepta B13 (cabecera, codificación/separador o hoja y mapeo). Se valida completa antes de consultar CKAN
  4. en cada `leer`, `FuenteCkan` llama a `package_show?id=<dataset_id>`, exige el dataset solicitado y localiza exactamente `resource_id`; recurso ausente, duplicado, sin URL absoluta o con formato no soportado produce un error propio claro antes de descargar datos. Una URL cambiada para el mismo id se usa en esa ejecución sin reconfigurar el origen
  5. tras resolver el recurso, construye la vista `archivo_csv|archivo_excel` del mismo origen y delega en `FuenteArchivo` con el mismo cliente HTTP, puerto de catálogo, actor/motivación/origen del cambio, timeout y `tamano_maximo_fuente` inyectado; no duplica parser, streaming, temporales, normalización ni entrega de campos de B13
  6. `FuenteCkan` satisface estructuralmente `Fuente.leer`; entrega exactamente los registros canónicos de B13 y el mapeo auditado por INTF-catalogo-rutas-extraccion, preservando `nombre_visible`/`incluido` y sin importar `almacenamiento` ni `sqlite3`
  7. errores HTTP no 2xx, timeout, JSON malformado, `success=false`, resultado incompleto y respuesta con tipos incorrectos se traducen a la jerarquía de errores de `fuentes`, conservando la causa útil sin incluir cuerpos completos, credenciales ni URLs con secretos
  8. las pruebas de integración usan `respx` y fixtures versionadas de HDX para: descubrimiento con recursos compatibles/no compatibles; configuración inválida sin HTTP; selección estable aunque cambie el orden; URL actualizada; recurso ausente/duplicado; formatos CSV/XLSX; sobre CKAN y fallos HTTP/red; y verifican que la descarga/parseo se delega en B13, incluido el límite de tamaño
  9. un e2e con SQLite temporal descubre una fixture HDX, elige un CSV, ejecuta `ejecutar_ingesta`, comprueba filas y tipos en el destino y el historial auditado del mapeo; un segundo ciclo con recurso actualizado produce los conteos de cambio esperados. Ninguna prueba llama a red real ni declara P11 completa por sí sola
- **No-objetivos:** no autenticación ni API keys CKAN; no crear/editar datasets; no CKAN DataStore (`datastore_search`), descarga ZIP, SHP, GeoJSON u otros formatos; no elegir automáticamente «el mejor» recurso ni resolver enlaces de landing pages; no paginar todo el portal (el descubrimiento devuelve hasta el límite explícito); no duplicar el conector genérico de B09 ni el parser/descargador de B13; no UI; no regrabar fixtures desde HDX sin permiso del PO
- **Cómo probar:** `make test` completo; en particular `tests/integracion/test_ckan.py` con `respx` y fixtures HDX, y `tests/e2e/test_ingesta_ckan.py` con repositorio/destino temporales; comprobar que `FuenteArchivo` recibe el recurso resuelto, el límite y el contexto auditado; `make verificar` debe confirmar contratos, atlas, dependencias y ausencia de red real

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

- 2026-09-24 · Preparada en Listo. Dependencias confirmadas: B13 es la única vía de descarga/parseo del recurso; B30 aporta auditoría; B09 aporta convenciones, no una capa HTTP a reutilizar. El `resource_id` es la identidad estable y `package_show` resuelve su URL vigente en cada ejecución.
  ⏱ proceso: 15 min · 📖 leídos: ESTADO, B10, SUB-fuentes, interfaces, contratos de B09/B13, P11, inventario #2, fixture HDX y dependencias · ⚠️ fricción: el brief original no distinguía descubrimiento de ejecución ni fijaba una identidad estable del recurso
