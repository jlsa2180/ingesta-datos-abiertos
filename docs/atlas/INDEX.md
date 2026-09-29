# Atlas de código — entrada principal

> **Fecha:** 2026-09-21 · **Estado:** vivo · **Ámbito:** código del proyecto

Sirve para que una IA o una persona encuentre **dónde está cada cosa, qué tocar y qué probar** sin cargar el repositorio. **Nunca se lee entero**: se entra por aquí, se localiza el subsistema y se abren solo la ficha, las filas y los ficheros implicados.

## Qué es automático y qué es manual

| Parte | Quién la mantiene | Contenido |
|---|---|---|
| `generado/` | `make atlas` (script). **No se edita a mano** | Inventario de archivos, símbolos, dependencias internas, pruebas y resumen. El CI falla si está desactualizado |
| [subsistemas/](subsistemas/) | Quien cambie el código, en la misma rama | Una ficha por subsistema: responsabilidad, límites, interfaces, **CHANGE-MAP** y riesgos |
| [INTERFACES.md](INTERFACES.md) | ídem | APIs públicas, interfaces extensibles, endpoints, eventos y esquemas |
| [FLUJOS.md](FLUJOS.md) | ídem | Flujos de extremo a extremo |
| [CONTRATOS.md](CONTRATOS.md) | ídem | Invariantes que no se pueden romper |
| [DEPENDENCIAS.md](DEPENDENCIAS.md) | ídem | Dependencias externas (paquetes, servicios) y reglas entre subsistemas |
| [LIMITACIONES.md](LIMITACIONES.md) | ídem | Limitaciones y deuda técnica con evidencia |
| `docs/proyecto/historico/FNN/cambios.md` | `make cierre-fase` (generado) | Por fase: commits y ficheros tocados por cada tarjeta. Durante la fase: `make atlas-cambios` |

La regla: lo que se puede deducir del código lo genera la máquina; lo que exige juicio (por qué, límites, riesgos, qué probar) lo escribe una persona o una IA.

## 1. Subsistemas

| Subsistema | Ficha | Resumen de una línea | Riesgo |
|---|---|---|---|
| fuentes | [subsistemas/fuentes.md](subsistemas/fuentes.md) | conectores: json_api (B09); interfaz `Fuente`; ckan, socrata, archivo y tabla_html pendientes | alto |
| nucleo | [subsistemas/nucleo.md](subsistemas/nucleo.md) | ejecutor, scheduler por origen (B22), detección de cambios por hash, salud | alto |
| almacenamiento | [subsistemas/almacenamiento.md](subsistemas/almacenamiento.md) | interfaz `Repositorio` + SQLite (WAL) + export CSV; único que toca SQL | alto |
| catalogo | [subsistemas/catalogo.md](subsistemas/catalogo.md) | puertos y tipos públicos del catálogo: historial de rutas de extracción (B30), alta/listado de orígenes (B23), consulta de ejecuciones (B24) y carpetas/subcarpetas (B16); bundle de exportación pendiente | medio |
| web | [subsistemas/web.md](subsistemas/web.md) | FastAPI + Jinja2: alta y listado de orígenes en es/en con árbol de carpetas (B16), primera ingesta no bloqueante (B23), historial y detalle de ejecuciones (B24) | medio |
| config | [subsistemas/config.md](subsistemas/config.md) | límites y umbrales de `Configuracion` validados (NFR6, B22); i18n (NFR2, B23) | medio |

Fichas nuevas: desde [_plantilla.md](subsistemas/_plantilla.md), en la tarjeta que crea el subsistema.

(Debe coincidir con `atlas.config.json` §subsistemas.)

## 2. Si quieres cambiar X, lee Y

| Quiero… | Ficha / sección | Luego abre |
|---|---|---|
| Cambiar una regla de negocio | `subsistemas/dominio.md` §CHANGE-MAP | los ficheros de la fila |
| Añadir un endpoint / comando | `INTERFACES.md` + ficha del subsistema | … |
| Tocar persistencia o migraciones | `CONTRATOS.md` + ficha de adaptadores | … |
| Añadir una dependencia externa | `DEPENDENCIAS.md` + lineamientos §Dependencias | — |

## 3. Consultas rápidas (copiar y pegar)

```bash
# ¿Dónde está un símbolo?
rg -n '^Pedido\t' docs/atlas/generado/SIMBOLOS.tsv
# ¿Qué ficheros tiene un subsistema? (col. 2)
awk -F '\t' '$2=="dominio" {print $1, "—", $5}' docs/atlas/generado/ARCHIVOS.tsv
# ¿Quién usa este fichero? (consumidores)
awk -F '\t' '$2=="src/dominio/pedido.py" {print $1}' docs/atlas/generado/DEPENDENCIAS-INTERNAS.tsv
# ¿De qué depende este fichero?
awk -F '\t' '$1=="src/dominio/pedido.py" {print $2}' docs/atlas/generado/DEPENDENCIAS-INTERNAS.tsv
# ¿Qué pruebas cubren este fichero?
awk -F '\t' '$3=="src/dominio/pedido.py" {print $1}' docs/atlas/generado/PRUEBAS.tsv
# Metadatos de las fichas
rg -n '^RIESGO: alto' docs/atlas/subsistemas
rg -n 'API-|INTF-|FLOW-|CONTRACT-|LIMIT-' docs/atlas --glob '!generado/**'
# ¿Qué he cambiado, agrupado por subsistema?
make atlas-cambios
```

## Convenciones

### IDs estables

| Prefijo | Qué | Dónde vive |
|---|---|---|
| `SUB-<nombre>` | Subsistema | `subsistemas/<nombre>.md` |
| `API-<sub>-<nombre>` | API pública (función, endpoint, comando, evento) | `INTERFACES.md` |
| `INTF-<sub>-<nombre>` | Interfaz o punto de extensión (se implementa) | `INTERFACES.md` |
| `FLOW-<nombre>` | Flujo de extremo a extremo | `FLUJOS.md` |
| `CONTRACT-<nombre>` | Invariante o contrato | `CONTRATOS.md` |
| `LIMIT-<nombre>` | Limitación o deuda | `LIMITACIONES.md` |
| `DEP-<nombre>` | Dependencia externa | `DEPENDENCIAS.md` |

Un ID nunca se reutiliza. Si algo se retira, se marca `ESTADO: retirado` y se enlaza su reemplazo.

### Claves de metadatos (una por línea, sin traducir ni variar)

`ID:` · `RUTA:` · `ESTADO:` (produccion / experimental / retirado) · `RESPONSABILIDAD:` · `DEPENDE-DE:` · `USADO-POR:` · `PROBADO-POR:` · `DOCS:` · `RIESGO:` (alto / medio / bajo: riesgo de romper algo al modificarlo) · `VERIFICADO:` AAAA-MM-DD

Valores especiales: `desconocido` (no confirmado) · `ninguno` (verificado y vacío) · `no-aplica`.

### Etiquetas de evidencia

Una afirmación relevante del atlas lleva su origen:

`CONFIRMADO EN CÓDIGO` (con `ruta:línea`) · `CONFIRMADO POR PRUEBA` · `DECLARADO EN DOCUMENTACIÓN` · `INFERENCIA` · `NO CONFIRMADO` · `FUTURO, NO IMPLEMENTADO`

Nada se describe como existente si no se puede confirmar en el código.

## Mantenimiento

| Cuándo | Qué se hace |
|---|---|
| Cada tarjeta que toca código | `make atlas` (regenera `generado/`) + actualizar la ficha o las secciones afectadas + anotarlo en §Cambios de la tarjeta |
| Nuevo fichero de código | Primera línea: comentario de una frase con su responsabilidad (aparece en `ARCHIVOS.tsv`) |
| Nuevo subsistema | Añadir glob en `atlas.config.json`, crear su ficha desde `subsistemas/_plantilla.md` y añadir una fila en §1 |
| Cierre de fase | Revisar `VERIFICADO:` de las fichas tocadas; `make cierre-fase` genera `historico/FNN/cambios.md` |

`make verificar` (que incluye `make atlas-check`) falla si `generado/` está desactualizado, si hay ficheros sin subsistema, si se viola una dependencia prohibida, si una ficha cita una `RUTA:` inexistente o si hay IDs duplicados.

**Tamaño:** ningún fichero del atlas supera ~250 líneas; ningún fichero de código supera `max_lineas_fichero` (400 por defecto, aviso en `make verificar`). Si crece, se parte.
