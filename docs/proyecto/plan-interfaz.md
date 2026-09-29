# Plan de la interfaz final

> **Tarjeta:** B18 (F01) · **Fecha:** 2026-09-29 · **Estado:** en revisión
> **Cubre:** O2, NFR2 · **Pruebas:** P03, P05 · **Ejecución futura de la aceptación:** B34 (F04)
> **Qué es:** el plan ejecutable que convierte la web real entregada por B16/B23/B24 y el boceto
> de B08 en cortes pequeños de implementación hacia la interfaz final de F04.
> **Qué no es:** no implementa ni rediseña nada; no cambia rutas, plantillas, CSS, puertos ni
> catálogos i18n; no ejecuta ni aprueba P03; no adelanta el wizard dentro de F01 (§9 y §10).

## 1. Baseline verificable: la web real de B16/B23/B24

Todo lo que aquí se declara «existente» está confirmado contra el código en `origin/main`
(`ec34019`) el 2026-09-29: rutas en `src/ingesta/web/app.py` y `rutas_carpetas.py`, plantillas en
`src/ingesta/web/plantillas/` y fichas SUB-web/SUB-config del atlas. Nada de lo que el código no
demuestre se presenta como disponible.

### 1.1 Superficie real hoy

| Ruta (método) | Plantilla | Qué entrega (verificado) |
|---|---|---|
| `GET /origenes?idioma=&carpeta=` | `origenes_lista.html` | árbol de carpetas navegable, breadcrumb, subcarpetas y orígenes directos con nombre, tipo, destino, estado y enlace al historial; formularios en línea para crear/renombrar/mover/eliminar carpeta y mover origen; vacío con `carpetas_vacias` / `origenes_vacio` (B16/B23) |
| `GET /origenes/nuevo` | `origenes_nuevo.html` | formulario de alta manual: nombre, descripción, tipo (select), URL, configuración de extracción (JSON), clave, política de versiones, tipo de destino, carpeta de destino (B23) |
| `POST /origenes` | `origenes_nuevo.html` | alta por `PuertoOrigenes.dar_de_alta`; inválida re-renderiza con los valores tecleados y `400`; válida despacha la primera ingesta y `303` (B23) |
| `POST /carpetas` · `POST /carpetas/{id}/renombrar` · `POST /carpetas/{id}/mover` | `origenes_lista.html` | crear, renombrar y mover carpetas por `PuertoCarpetas`; `303` y estado releído del catálogo (B16) |
| `GET/POST /carpetas/{id}/eliminar` | `carpeta_eliminar.html` | confirmación con afectados directos ANTES; sin `confirmar=si` es `400`; nunca borra orígenes (B16) |
| `POST /origenes/{id}/mover` | `origenes_lista.html` | mover un origen a cualquier carpeta o a la raíz (B16) |
| `GET /origenes/{id}/ejecuciones?filtro=` | `ejecuciones_lista.html` | historial completo del origen, en curso incluido, filtro cerrado (`ok`, `ok_sin_cambios`, `ok_con_cambios`, `error`, `en_curso`); filtro desconocido `400` legible (B24) |
| `GET /origenes/{id}/ejecuciones/{eid}` | `ejecucion_detalle.html` | detalle de una ejecución con lo persistido por B20; en curso muestra «no aplica», sin inventar datos (B24) |
| errores `400`/`404` | `error.html` | página legible con enlace de retorno (`error_no_encontrado`, códigos i18n por error) |

Estados derivados del origen ya presentes en el listado: `nunca_ejecutado`, `ok`,
`ok_con_cambios`, `error`, `pausado` (`calcular_estado_origen`, texto traducido, sin icono).

### 1.2 Base técnica y límites de la baseline

- **Stack (D4):** FastAPI + Jinja2, HTML servido por el servidor; **sin JavaScript, sin SPA, sin
  build y sin ficheros estáticos**: hoy no existe ni un byte de CSS (`layout.html` no tiene
  `<style>` ni `<link>`, no hay `StaticFiles`, no hay clases CSS) — la web actual es HTML puro.
- **i18n (NFR2):** toda cadena visible pasa por `t(clave)` con `config.i18n` (API-config-i18n);
  `es.py` y `en.py` tienen exactamente 103 claves cada uno, vigilado por `test_i18n.py` (P05).
  El idioma se elige por parámetro `?idioma=es|en`; no hay selector visible en la cabecera.
- **Semántica HTML actual:** `lang` dinámico, `header`/`nav`/`main`, tablas con `thead`/`tbody`,
  `label for=` en el alta, `role="alert"` en el error del alta. **No hay** `fieldset`, atributos
  `aria-*` adicionales, ni estilos: foco, contraste y responsive no están trabajados.
- **Puerto público:** todas las pantallas se sirven por uvicorn en el puerto 8000 por defecto
  (`make run` → `uvicorn ingesta.composicion:app`), solo en local. Ninguna pantalla nueva
  necesitará otro puerto.
- **Regla de dependencias vigente (SUB-web, confirmada en código y por prueba):** `web` solo
  depende de `catalogo`, `nucleo`, `config` y la librería de presentación; jamás de
  `almacenamiento`, SQL, `fuentes` ni HTTP saliente (`make atlas-check` y `test_web.py` lo
  vigilan). **El plan la conserva sin excepciones (§6.2).**
- **Fuera de la web hoy (explícito):** wizard, descubrimiento guiado, vista previa, mapeo visual,
  edición/borrado de orígenes, ejecutar ahora, pausar/reanudar, búsqueda, filtros, contadores
  agregados, exportar/importar desde la web, pantalla de configuración. SUB-web los lista como
  «no hace»; aquí se clasifican (§3), no se dan por existentes.

## 2. Recorrido del PO: evidencia disponible y limitación declarada

El esqueleto estático externo previsto por B08 **no está versionado ni disponible** (el boceto
mismo lo sitúa «fuera de este portafolio» y no hay evidencia de que se generara). Tampoco existe
en el histórico registro de un recorrido del PO con hallazgos fechados —ni sobre el prototipo ni
sobre la web real—; las entregas de B16/B23/B24 se validaron con pruebas automatizadas (e2e) y
revisión documental, no con un recorrido de usabilidad registrado.

**Decisión de esta tarjeta (limitación declarada, no oculta):**

- La baseline del plan es la **web real (código verificado, §1) más el boceto B08**
  (`prompt-esqueleto-ui.md`). Ninguna fricción de usuario se presenta como hallazgo observado.
- **No se realizó ninguna prueba con persona no técnica** y no se marca P03 como pasa. P03 sigue
  `pendiente` en el plan de pruebas y su ejecución es de **B34** (§8).
- El recorrido del PO queda **preparado, no ejecutado**: el guion de §8.2 define qué recorrer,
  qué anotar y dónde se registran los hallazgos (Notas de este plan y tarjetas hijas). Puede
  ejecutarse sobre la web real de la instalación P11 de B37 en cualquier momento **sin tocar esa
  instalación** (solo `GET`, lectura), y de nuevo sobre cada corte de F04; B34 lo convierte en
  la aceptación formal P03 con participante externo.

## 3. Contraste con B08: clasificación capacidad a capacidad

Clases: **existente** (el código ya lo demuestra, §1) · **adaptar** (base presente, falta parte
acordada con B08) · **nuevo** (no existe nada) · **fuera de alcance** (otra fase o decisión del
PO; no se planifica aquí).

### 3.1 Wizard «registrar origen», paso a paso

| Paso B08 | Estado real hoy | Clase | Hueco a cubrir (tarjeta §9) |
|---|---|---|---|
| 1 · Origen: pegar URL + nombre, tipo detectado confirmable, carpeta organizativa destino | El alta manual pide URL, nombre y tipo **a mano** (select); no detecta el tipo; no ofrece carpeta organizativa del árbol de B16 ni «+ Nueva carpeta» en línea | **adaptar** | detección de tipo y selector de carpeta (B41) |
| 2 · Recurso: descubrir y elegir recurso | No existe descubrimiento desde la web (los conectores B09/B10/B12/B13 no exponen ese paso como pantalla; CKAN descubre recursos dentro de su extracción, no como elección del usuario) | **nuevo** | puerto de descubrimiento + pantalla (B41) |
| 3 · Vista previa: primeros N registros | No existe ninguna previsualización en la web | **nuevo** | puerto de vista previa + pantalla (B42) |
| 4 · Mapeo de campos (visible, descripción, tipo, incluir) | No existe en la web; el modelo de datos ya tiene campos mapeados (B15 los serializa), pero sin pantalla | **nuevo** | pantalla sobre datos ya modelados (B42) |
| 5 · Programación y política | La política de versiones (`solo_ultima`/`historico`) ya se pide en el alta; **la frecuencia no se pide en la web** (el programador B22 la toma de la configuración del origen) | **adaptar** | frecuencia con límites de `Configuracion` + avanzado colapsado (B43) |
| 6 · Resumen y «Guardar y activar» | No existe resumen; el alta válida redirige al listado | **nuevo** | paso de resumen + confirmación (B43) |

El wizard completo es trabajo de **F04** (roadmap); ninguna tarjeta hija lo inicia en F01 (§9).

### 3.2 Pantallas del MVP

| Pantalla B08 | Capacidad | Clase |
|---|---|---|
| Panel | Listado de orígenes filtrado por carpeta, árbol, breadcrumb, crear/renombrar/mover/eliminar carpeta, mover origen, alta, enlace al historial | **existente** (§1.1) |
| Panel | Menú contextual por carpeta (hoy: formularios en línea por fila) | **adaptar** (presentación; B39) |
| Panel | Tarjetas de resumen (total, activas, con error, «12 de 20») | **nuevo** (B40) |
| Panel | Filtros por tipo/salud y buscador | **nuevo** (B40) |
| Panel | Columnas «última ejecución» y «próxima ejecución» | **nuevo** (B40; próxima exige exponer la programación del scheduler B22 por un puerto) |
| Panel | Acciones por fila: ejecutar ahora, pausar/reanudar, editar, eliminar origen (con confirmación) | **nuevo** (B40; hoy solo «mover» e «historial») |
| Panel | Barra de límite del plan («12 de 20 fuentes») | **fuera de alcance** (ligado a licencias, ADR-0004/B17/F06; decisión del PO, §10) |
| Wizard | Pasos 1–6 | ver §3.1 (B41–B43, F04) |
| Detalle | Historial del origen y detalle de ejecución con filtro y 400/404 legibles | **existente** (B24) |
| Detalle | Ficha del origen (descripción, campos mapeados, programación, salud) | **nuevo** (B44) |
| Detalle | Acciones del origen: ejecutar ahora, exportar su configuración (JSON) | **nuevo** (B44; exportar usa el bundle de B15 solo lectura) |
| Detalle | Editar/eliminar origen | **nuevo** (B40, con confirmación; hoy no hay edición ni borrado) |
| Configuración | Pantalla de configuración (ruta, plantilla, formulario) | **nuevo**: no existe ni la ruta (B45) |
| Configuración | Parámetros generales editables (frecuencia mín./máx., tamaño, timeout, reintentos) | **nuevo**: `Configuracion` hoy se lee y valida (NFR6) pero no hay escritura desde la web |
| Configuración | Selector de idioma de la interfaz | **adaptar**: la resolución existe (`?idioma=`), falta hacerlo visible en la cabecera (B38) |
| Configuración | Importar/exportar configuración de orígenes | **nuevo** en la web: el puerto bundle existe (B15) pero B15 excluyó expresamente la interfaz; web o CLI es decisión del PO (§10, B45) |
| Configuración | Licencia (edición, límite de fuentes) | **fuera de alcance** (F06/B17; §10) |
| Transversal | Sistema visual: CSS, tokens, estados con icono+texto+color, foco visible | **nuevo** (hoy no hay CSS; B38–B39) |
| Transversal | Selector de idioma visible + navegación Panel/Configuración en la cabecera | **adaptar** (B38) |

## 4. Sistema visual básico reutilizable (Jinja2 + HTML + CSS, sin build)

Restricciones arquitectónicas (D4, invariantes que ninguna tarjeta hija puede romper): **sin
JavaScript, sin SPA, sin framework frontend, sin proceso de build**; CSS plano servido por
FastAPI; todos los textos vía `t(clave)`; el estado **nunca se comunica solo con color** (siempre
icono + texto + color, y en formularios siempre `aria-describedby`/mensaje explícito).

### 4.1 Tokens y estructura

| Token | Valor propuesto (CSS custom properties) | Uso |
|---|---|---|
| `--color-texto` | gris casi negro (`#1a1a1a`) sobre blanco `#ffffff` | contraste ≥ 7:1 |
| `--color-secundario` | gris medio (`#555555`) | textos de ayuda; ≥ 4.5:1 |
| `--color-exito` / `--color-error` / `--color-aviso` / `--color-info` | verdes/rojos/ámbar/azul con pareja de texto legible (definirse en B38 con medición) | siempre acompañados de icono y texto |
| `--color-borde`, `--color-fondo`, `--color-fondo-alterno` | grises suaves | tablas y tarjetas |
| `--espacio-1..4` | 4 / 8 / 16 / 32 px | espaciado único |
| `--radio`, `--ancho-maximo` | 4 px · 960 px | tarjetas y ancho de lectura |
| Tipografía | pila del sistema (`system-ui`), base 16 px, escala 1.25 (h1→small) | sin webfonts (sin red) |

Estructura de página única en `layout.html`: `header` (título, navegación Panel/Configuración,
selector es/en) · `main` (contenido por plantilla) · ancho máximo centrado. El foco de teclado es
siempre visible (`outline` propio, nunca `outline: none`).

### 4.2 Componentes y sus estados

Todos los componentes se materializan como **macros Jinja2** (`_componentes.html`) + clases CSS;
sin JS. Estado de espera sin JS = indicador textual del propio servidor (páginas de recarga tras
POST, `aria-busy` en navegación por pasos); no hay spinners animados por ahora, y el wizard es
siempre una petición por paso.

| Componente | Variantes | normal | foco | deshabilitado | error | vacío | espera |
|---|---|---|---|---|---|---|---|
| Botón | primario / secundario / peligro | texto con contraste | `outline` visible 2 px | `disabled` + texto de ayuda del motivo; nunca solo atenuación | — | — | texto fijo «Guardando…» vía `aria-busy` al recargar |
| Campo de formulario | texto / select / textarea / fecha | `label for` + ayuda | borde y `outline` | `disabled` o `aria-disabled` + motivo | borde error + icono ⚠ + mensaje ligado con `aria-describedby`, foco al primer campo con error | — | — |
| Insignia de estado (salud) | ok / ok_con_cambios / error / pausado / nunca_ejecutado / en_curso | icono (✓ / ± / ✗ / ⏸ / — / ⏳) + texto traducido + color | enlace al historial si lo rodea | — | — | — | `en_curso` con texto «en curso» y no solo animación |
| Mensaje/aviso | info / éxito / error / vacío | `role="status"` / `role="alert"`, icono + texto | — | — | variante error con acción propuesta | variante vacío: explica qué es la lista y ofrece el siguiente paso («Registrar origen») | — |
| Confirmación destructiva | eliminar carpeta / origen | patrón de la página `carpeta_eliminar.html` (afectados ANTES, `confirmar=si` obligatorio) | foco al botón peligro | — | `400` legible si falta confirmación | — | — |
| Tabla | datos / historial | `thead`/`tbody`, `th scope`, subtítulo con conteo | celdas de acción enfocables | — | fila con insignia error (icono+texto) | mensaje vacío con acción | — |
| Tarjeta resumen | total / activas / con error / plan | cifra grande + etiqueta i18n | enlace al listado filtrado | — | — | valor «0» normal, no error | — |
| Pasos del wizard | lista ordenada 1–6 | `ol` con paso actual marcado con texto «Paso X de 6» + icono | enlace «saltar al paso» no requerido (flujo lineal) | pasos futuros no enfocables | paso inválido: mensaje arriba + foco al primer error | — | «comprobando…» en la respuesta del paso |
| Navegación | cabecera / breadcrumb | enlaces con estado de página actual en texto (no solo color) | `outline` | — | — | — | — |

Regla transversal de i18n para el sistema visual: **cada componente nuevo añade sus claves a
`es.py` y `en.py` a la vez** (P05 falla si no); ningún componente trae texto propio en la macro
fuera de `t()`.

## 5. Matriz pantalla → objetivo → plantilla → endpoint → puerto → componente → estados

Plantillas y endpoints en **cursiva/«propuesta»** no existen aún: son el diseño objetivo de las
tarjetas F04, no capacidad actual (§3). Puerto público en todos los casos: **8000** (loopback,
`make run`); ninguna pantalla necesita otro.

| Pantalla | Objetivo del usuario | Plantilla | Endpoint | Puerto | Componentes | Estados a cubrir |
|---|---|---|---|---|---|---|
| Panel | ver y organizar orígenes por carpeta, detectar problemas | `origenes_lista.html` (existente) | `GET /origenes` (existente) | 8000 | navegación, breadcrumb, árbol, tabla, insignia de estado, acciones | vacío (`origenes_vacio`), éxito tras POST (`303`), error (`400` carpetas), espera (recarga) |
| Panel: resumen/acciones | valorar el estado global y actuar por fila | *`origenes_lista.html` ampliado* (propuesta B40) | *`GET /origenes` ampliado; `POST /origenes/{id}/ejecutar`, `POST /origenes/{id}/pausa`, `GET/POST /origenes/{id}/eliminar`* (propuesta) | 8000 | tarjetas resumen, filtros, buscador, acciones por fila | vacío (0 orígenes), éxito, error por fila, espera («ejecutando…»), confirmación de borrado |
| Wizard 1–2 | registrar una URL y elegir recurso sin saber nada del conector | *`asistente_paso1.html`, `asistente_paso2.html`* (propuesta B41) | *`GET/POST /origenes/asistente/1`, `/2`* (propuesta) | 8000 | pasos, campo URL grande, radio-lista de recursos, selector de carpeta | error de URL inaccesible, vacío («no encontró nada → probar otra URL»), espera del descubrimiento, foco tras error |
| Wizard 3–4 | confirmar que son los datos esperados y nombrar los campos | *`asistente_paso3.html`, `asistente_paso4.html`* (propuesta B42) | *`GET/POST /origenes/asistente/3`, `/4`* (propuesta) | 8000 | tabla de vista previa, campos de mapeo, checkbox incluir | vacío (0 filas), error (tipos no reconocidos), espera de la vista previa, foco tras cambio de paso |
| Wizard 5–6 | programar sin entender términos técnicos y confirmar | *`asistente_paso5.html`, `asistente_paso6.html`* (propuesta B43) | *`GET/POST /origenes/asistente/5`, `/6`* (propuesta) | 8000 | radios frecuencia, radios política, avanzado colapsado (`details`), resumen | error fuera de límites de `Configuracion`, vacío en resumen parcial, espera al guardar, éxito → panel |
| Detalle | entender la salud y el historial de un origen | `ejecuciones_lista.html` + `ejecucion_detalle.html` (existente, B24) | `GET /origenes/{id}/ejecuciones[/{eid}]` (existente) | 8000 | ficha (propuesta B44), tabla historial, insignia, filtro | vacío (sin ejecuciones), `en_curso` («no aplica»), error (insignia + detalle), `400` filtro, `404` uniforme |
| Detalle: ficha/acciones | ver la ficha completa y actuar | *`origen_detalle.html`* (propuesta B44) | *`GET /origenes/{id}`; exportar JSON* (propuesta) | 8000 | ficha, tabla campos mapeados, acciones | vacío (sin campos mapeados), espera, éxito de exportación |
| Configuración | ajustar límites e idioma; trasladar orígenes | *`configuracion.html`* (propuesta B45) | *`GET/POST /configuracion`* (propuesta) | 8000 | formulario con valores actuales, selector idioma, importar/exportar | error de valor fuera de rango, éxito, espera de importación, confirmación de importación |

### 5.1 Regla de dependencias conservada

Para **todas** las pantallas, existentes y propuestas: `web` depende solo de `catalogo`,
`nucleo` y `config` (más FastAPI/Jinja2). Queda prohibido importar `almacenamiento`, `sqlite3`,
`fuentes` o `httpx` desde `web`: los datos llegan por puertos inyectados (`PuertoOrigenes`,
`PuertoEjecuciones`, `PuertoCarpetas`, `PuertoDespacho`, futuros `PuertoDescubrimiento`,
`PuertoVistaPrevia`, puertos de programación y `PuertoBundle`) que la raíz de composición conecta
con implementaciones reales. `make atlas-check` y `test_web.py` (AST) siguen siendo la barrera.
La presentación nunca llama a HTTP saliente ni a la red: toda «espera» es una petición al
servidor local.

## 6. Criterios verificables por pantalla (i18n, a11y, responsive)

Criterios que cada tarjeta hija debe cumplir y el Validador puede comprobar. R: **automatizable
por P05** (o por la prueba de la tarjeta) · M: **requiere revisión manual**.

| Criterio | Panel | Wizard | Detalle | Configuración | R/M |
|---|---|---|---|---|---|
| Español e inglés completos (`?idioma=es|en`; caída a `es`) | sí | sí | sí | sí | **R**: P05 (`test_i18n.py`: mismas claves; claves usadas por las plantillas existen) |
| Sin texto visible en duro: todo `t(clave)` | sí | sí | sí | sí | **R**: P05 escanea las plantillas (ya lo hace hoy) |
| Etiquetas asociadas (`label for`) y errores por campo con `aria-describedby` | sí | sí | n/a | sí | **R**: presencia de `for`/`id`/`aria-describedby` en la prueba de la tarjeta · **M**: que el mensaje se entienda |
| Errores repueblan los valores tecleados y enfocan el primer error | sí (hoy repuebla) | sí | n/a | sí | **R**: e2e (400 + valor conservado) · **M**: foco real en navegador |
| Orden de tabulación lógico (formulario → acciones) | sí | sí | sí | sí | **M** (recorrido §8.2; Playwright en F04) |
| Foco visible tras error y tras cambio de paso del wizard | sí | sí | n/a | sí | **M** (sin JS, el foco lo fija el servidor con fragmento/ancla) |
| Navegación y operación 100 % por teclado | sí | sí | sí | sí | **M** |
| Semántica HTML: un `h1`, jerarquía, `th scope`, `ol` de pasos, `main`/`nav` | sí | sí | sí | sí | **R**: comprobación textual en pruebas · **M**: jerarquía correcta |
| Contraste de texto ≥ 4.5:1 (≥ 3:1 texto grande) | sí | sí | sí | sí | **M**: medición con herramienta sobre la paleta final de B38 |
| Estado nunca solo color: icono + texto siempre | sí | sí | sí | sí | **R**: la insignia exigible por plantilla/macro · **M**: percepción de color (cómo lo ve una persona con daltonismo) |
| Responsive: escritorio ≥ 1200 px, portátil ~1024, estrecho ≤ 640 (tablas → bloques, árbol colapsa) | sí | sí | sí | sí | **M**: recorrido en los tres anchos (§8.2) |
| Alternativa al color en responsive y en impresión de errores | sí | sí | sí | sí | **M** |

Separación explícita: **P05 automatiza i18n y ausencia de texto en duro** (ya verdes hoy para la
web existente y extensibles por tarjeta); la **prueba de integración/e2e de cada tarjeta
automatiza** códigos HTTP, repoblado y claves; **quedan en revisión manual** foco, orden de
tabulación, claridad de mensajes, contraste medido, percepción del color y responsive (hasta que
F04 añada e2e de UI con Playwright según el plan de pruebas, §5 fase F04).

## 7. Qué valida P05 y qué exige revisión manual (resumen operativo)

- **Automático (P05 + pruebas de tarjeta):** igualdad de claves es/en; toda clave usada existe;
  ninguna plantilla con texto visible fuera de `t()`; reglas de dependencias (`make atlas-check`,
  AST); códigos 400/404/303; repoblado de formularios; conjunto cerrado de filtros.
- **Manual (checklist por pantalla, §6):** foco y orden de tabulación; contraste medido; estados
  comunicados con icono+texto; vacíos con siguiente acción; textos comprensibles para no
  técnicos; comportamiento en 1200/1024/640 px. Este checklist es el guion del recorrido §8.2.

## 8. Protocolo futuro de aceptación P03/CE3 (lo ejecuta B34)

Alineado con CE3 («persona no técnica registra un origen en ≤ 15 min solo con la documentación»),
O2 y el caso P03 (aceptación, F04). **Este plan no lo ejecuta ni adelanta veredicto.**

### 8.1 Diseño del protocolo

- **Perfil del participante:** persona adulta sin experiencia con APIs, CKAN ni este proyecto;
  ajena al equipo; una sola persona por sesión; consentimiento informal registrado sin datos
  personales (B34, criterio 5).
- **Fuente de prueba:** un origen público, estable y sin credenciales (candidato: un CSV
  publicado; alternativa: portal CKAN), con documentación mínima de una página.
- **Tarea:** desde el panel, registrar la fuente, dejarla programada y ver su historial con una
  ejecución correcta.
- **Cronómetro:** inicia al entregar la documentación; termina cuando el origen queda guardado,
  programado y con primera previsualización o ingesta correcta. Límite: 15 min (CE3).
- **Ayudas permitidas:** únicamente la documentación entregada. **Invalidan la sesión:** ayuda
  verbal, manipulación de la interfaz por el observador, editar configuración a mano, consultar
  documentación no entregada (B34, criterio 4).
- **Abandono:** si la persona desiste o supera 15 min, la sesión registra el punto exacto de
  fricción y termina sin veredicto favorable.
- **Errores observables:** cada «aquí no entendí qué hacer», retroceso o reintento se anota con
  pantalla, idioma y segundo de ocurrencia; se convierten en tarjetas (B34, criterio 6).
- **Evidencia:** `docs/proyecto/aceptacion/P03.md` con perfil anonimizado, entorno/versión,
  tiempos por etapa, errores, intervenciones y veredicto `CUMPLE`/`NO CUMPLE`; sin datos
  personales ni capturas identificables.

### 8.2 Recorrido del PO (preparado; sin hallazgos inventados)

Mismo circuito que §8.1 pero autoadministrado por el PO sobre la web real (hoy la instalación P11
de B37, en solo lectura y sin tocarla; después, cada corte de F04): recorrer panel → wizard de 6
pasos → detalle → configuración en es y en, en 1200/1024/640 px, anotando por pantalla las
fricciones del checklist §7 y registrándolas como: fecha · pantalla · fricción · decisión
(implementar / posponer / descartar) en las Notas de este plan o en una tarjeta. El prototipo
externo de B08 no existe: esta limitación está declarada en §2 y no se suple con evidencia
creada a propósito.

## 9. Descomposición en tarjetas (creadas, en Backlog)

Ordenadas por dependencia y valor; las dos primeras son **preparación/deuda dentro de F01** (no
adelantan el wizard: solo sistema visual sobre las pantallas ya entregadas); las seis siguientes
son **trabajo propio de F04**. Los IDs provienen de `make ids`; ninguna está iniciada; el WIP no
cambia (siguen en Backlog).

| Orden | Tarjeta | Fase | Alcance mínimo | Criterio de salida | Subsistemas/puertos afectados | Prueba mínima | Depende |
|---|---|---|---|---|---|---|---|
| 1 | B38 Sistema visual base sin build: tokens y estructura | F01 (deuda) | hoja CSS única + tokens §4.1 + estructura de página + selector de idioma visible es/en + foco visible; sin cambiar rutas ni comportamiento | la web existente se ve con la hoja nueva, verde en P05 y en el portero | web (`layout.html`, CSS), config (claves i18n nuevas) | P05 + pruebas web existentes en verde | — |
| 2 | B39 Componentes reutilizables en las pantallas existentes | F01 (deuda) | macros §4.2 aplicadas a las 7 plantillas: insignias de estado con icono+texto, mensajes de vacío con acción, campos con error asociado, confirmación destructiva | pantallas actuales con componentes §4.2; sin cambios de rutas/puertos | web (plantillas, `_componentes.html`), config (i18n) | P05 + pruebas web existentes en verde | B38 |
| 3 | B40 Panel ampliado: resumen, filtros y acciones | F04 | tarjetas resumen, filtros tipo/salud, buscador, ejecutar ahora, pausar/reanudar, editar y eliminar origen con confirmación, columnas de última/próxima ejecución | el panel cumple la matriz §5 y el checklist §6 | web, catalogo (lecturas), nucleo (despacho/programación por puertos), config (i18n) | e2e de acciones y filtros + P05 | B39 |
| 4 | B41 Wizard pasos 1–2: origen y descubrimiento de recursos | F04 | paso 1 con detección de tipo confirmable y carpeta destino; paso 2 con lista de recursos por `PuertoDescubrimiento` nuevo | pasos 1–2 de la matriz §5 con sus estados | web, fuentes→catalogo (nuevo puerto de descubrimiento), nucleo, config | e2e del par de pasos con doble de descubrimiento + P05 | B39 |
| 5 | B42 Wizard pasos 3–4: vista previa y mapeo | F04 | vista previa de N registros por `PuertoVistaPrevia`; mapeo de campos con nombre visible, tipo e «incluir» | pasos 3–4 de la matriz §5 con sus estados | web, catalogo (DTO de campos ya existente), nucleo, config | e2e de los dos pasos + P05 | B41 |
| 6 | B43 Wizard pasos 5–6: programación, política y resumen | F04 | frecuencia dentro de `frecuencia_minima/maxima`, política de versiones, avanzado colapsado, resumen y «Guardar y activar» con alta final por `PuertoOrigenes` | wizard completo usable sin ayuda (recorrido §8.2 en verde de fricciones graves) | web, catalogo, nucleo (programación), config (límites e i18n) | e2e del flujo completo de 6 pasos + P05 | B42 |
| 7 | B44 Detalle de origen: ficha, campos y acciones | F04 | ficha del origen (descripción, campos mapeados, programación, salud), exportar su configuración JSON, integración con el historial existente | la ficha cumple la matriz §5 y el checklist §6 | web, catalogo, config | e2e de ficha y exportación + P05 | B39 |
| 8 | B45 Pantalla de configuración: límites, idioma y traslado | F04 | ver/editar parámetros de `Configuracion` con validación nombrando la clave; selector de idioma persistente por petición; importar/exportar bundle por `PuertoBundle` (si el PO elige web, §10) | la pantalla cumple la matriz §5 y el checklist §6 | web, config (API-config-limites, API-config-i18n), catalogo (`PuertoBundle`), almacenamiento solo detrás del puerto | e2e de lectura/escritura con doble + P05 | B39 |

Notas de alcance: B40–B45 no se autorizan ni inician desde B18; entran al tablero en Backlog y
su prioridad la fija el PO. El wizard (B41–B43) es indivisible de F04: ninguna parte se ejecuta
en F01. B45 puede adelantarse como CLI (decisión §10-D2) sin tocar la web.

## 10. Decisiones pendientes para el PO

| # | Decisión | Alternativas | Impacto | Recomendación |
|---|---|---|---|---|
| D1 | Cómo servir el CSS sin build | (a) `StaticFiles` de FastAPI con `static/estilos.css`; (b) bloque `<style>` inline en `layout.html` | (a) cacheable y un solo fichero, pero toca `app.py` (una línea, sin comportamiento); (b) cero cambios en código Python, pero inline en cada página y sin caché | **(a)**: es el modo estándar de FastAPI, sigue sin build ni JS, y el AST de `test_web.py` no se afecta |
| D2 | Traslado de orígenes (bundle de B15): ¿web o CLI primero? | (a) incluirlo en B45 (web, F04); (b) CLI de F01 antes, web después | (a) coherente con «todo desde la web» de CE3, pero retrasa el traslado hasta F04; (b) da traslado temprano sin esperar F04, como insinuó B15 («no-web en F01»), pero no lo valida un no técnico | **(b) CLI en F01 + web en F04**: desbloquea B15 ya y B45 queda solo con límites/idioma |
| D3 | ¿Exponer «próxima ejecución» y pausa del scheduler por un puerto nuevo? | (a) puerto de programación en `nucleo` consumido por `web`; (b) aplazar la columna y la pausa a después del wizard | (a) completa el panel de B08, añade superficie al scheduler B36 (riesgo conocido); (b) menos valor inmediato, cero riesgo en el scheduler | **(a) pero después del wizard**: B40 tras B41–B43 si el PO prefiere valor de registro primero |
| D4 | ¿Límite del plan personal («12 de 20») visible en F04? | (a) tarjeta propia pequeña tras B40; (b) fuera de alcance (con licencias, F06) | (a) cumplimiento visible del límite sin modelo de licencias; (b) evita adelantar decisión comercial | **(b)**: con licencias (ADR-0004/B17, F06); mientras tanto, las tarjetas de resumen muestran totales sin límite |
| D5 | Momento del recorrido del PO (§8.2) | (a) sobre la instalación P11 de B37 (solo lectura); (b) esperar al primer corte visual (tras B39) | (a) fricciones de flujo ya, sin tocar la instalación; (b) fricciones de sistema visual también | **(a) ahora y (b) después**: ambos, sin modificar B37 |

## 11. Trazabilidad

| Origen | Sección del plan | Tarjeta futura |
|---|---|---|
| B08 flujo wizard pasos 1–6 | §3.1 | B41, B42, B43 |
| B08 panel | §3.2 | B40 |
| B08 detalle de origen | §3.2 | B44 |
| B08 configuración | §3.2 | B45 |
| B08 accesibilidad/i18n del prompt («el estado NUNCA solo con color») | §4.2, §6 | B38, B39 |
| O2 (registrar en ≤ 15 min sin conocimientos técnicos) | §3.1, §8 | B41–B43, B34 |
| NFR2 (es/en, nada en duro) | §1.2, §4.2, §6 | B38–B45 (todas), P05 |
| P03 (aceptación de usabilidad) | §8 | B34 (ejecución) |
| P05 (i18n automático) | §6, §7 | B38–B45 (prueba mínima en todas) |
| D4 (FastAPI+Jinja2, sin build) | §1.2, §4 | B38 (CSS sin build), todas (sin JS/SPA) |
| D7 (carpetas jerárquicas) | §1.1, §3.2 | ya existente; B41 la reutiliza en el wizard |
| D8 (ediciones) | §3.2 (fuera de alcance licencia) | fuera de alcance (B17/F06) |

## 12. Limitaciones y no-objetivos de este plan

- El prototipo externo de B08 no está disponible (§2); la baseline es código + boceto. Ninguna
  fricción de usuario se declara aquí como observada.
- No se ejecutó ni se aprueba P03; queda `pendiente` y es de B34. No se probó con ninguna persona
  externa.
- Las plantillas, endpoints y puertos marcados «propuesta» son diseño objetivo: su existencia
  real llegará con sus tarjetas, no antes.
- Este plan no modifica código, plantillas, CSS, rutas, puertos, catálogos i18n, ni la
  instalación P11 de B37 (que sigue en el checkout principal, intacta).
