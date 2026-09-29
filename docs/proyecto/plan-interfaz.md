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
- **Nota de despliegue local (no arquitectónica):** todas las pantallas se sirven por uvicorn en
  el puerto TCP 8000 por defecto (`make run` → `uvicorn ingesta.composicion:app`), solo en local.
  Es un dato de despliegue, no de arquitectura: en el resto de este plan, «puerto» significa
  siempre el `Protocol` (puerto arquitectónico) que consume `web`, nunca un número TCP.
- **Regla de dependencias vigente (SUB-web, confirmada en código y por prueba):** `web` solo
  depende de `catalogo`, `nucleo`, `config` y la librería de presentación; jamás de
  `almacenamiento`, SQL, `fuentes` ni HTTP saliente (`make atlas-check` y `test_web.py` lo
  vigilan). **El plan la conserva sin excepciones (§5.2).**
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
  qué anotar y dónde se registran los hallazgos (Notas de este plan y tarjetas hijas). El
  recorrido inmediato cubre **solo las pantallas existentes** (§1.1); el del wizard espera al
  primer corte del wizard en F04 (tras B41), porque el wizard todavía no existe. Si el PO decide
  observar la instalación P11 de B37, será **exclusivamente con `GET`** y sabiendo que esa
  instancia forma parte de una aceptación activa (B37): la decisión y su riesgo sobre la
  evidencia son del PO. B34 convierte el recorrido en la aceptación formal P03 con participante
  externo.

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
| 5 · Programación y política | La política de versiones (`solo_ultima`/`historico`) ya se pide en el alta; **la frecuencia no se pide en la web** (el programador B22 la toma de la configuración del origen) | **adaptar** | frecuencia con límites de `Configuracion` (B43); rate, timeout y reintentos no tienen hoy clave ni contrato de persistencia: su futura configuración es de B45 |
| 6 · Resumen y «Guardar y activar» | No existe resumen; el alta válida redirige al listado | **nuevo** | paso de resumen + confirmación (B43) |

El wizard completo es trabajo de **F04** (roadmap); ninguna tarjeta hija lo inicia en F01 (§9).

### 3.2 Pantallas del MVP

| Pantalla B08 | Capacidad | Clase |
|---|---|---|
| Panel | Listado de orígenes filtrado por carpeta, árbol, breadcrumb, crear/renombrar/mover/eliminar carpeta, mover origen, alta, enlace al historial | **existente** (§1.1) |
| Panel | Menú contextual por carpeta (hoy: formularios en línea por fila) | **adaptar** (presentación; B39) |
| Panel | Tarjetas de resumen (total, activas, con error) | **nuevo** (B40; `PuertoOrigenes.resumen`, propuesto) |
| Panel | Filtros por tipo/salud y buscador | **nuevo** (B40; `PuertoOrigenes.listar` con filtros, firma propuesta) |
| Panel | Columnas «última ejecución» y «próxima ejecución» | **nuevo** (B40; última por `PuertoEjecuciones`, existente; próxima exige `PuertoProgramacion`, propuesto de B46) |
| Panel | Acciones por fila: ejecutar ahora y pausar/reanudar | **nuevo** (B46; `PuertoDespacho` existente + `PuertoProgramacion`, propuesto) |
| Panel | Acciones por fila: editar y eliminar origen (con confirmación) | **nuevo** (B47; `PuertoOrigenes.editar`/`eliminar`, propuestos) |
| Panel | Barra de límite del plan («12 de 20 fuentes») | **fuera de alcance** (ligado a licencias, ADR-0004/B17/F06; decisión del PO, PI-D4) |
| Wizard | Pasos 1–6 | ver §3.1 (B41–B43, F04) |
| Detalle | Historial del origen y detalle de ejecución con filtro y 400/404 legibles | **existente** (B24) |
| Detalle | Ficha del origen (descripción, campos mapeados, programación, salud) | **nuevo** (B44) |
| Detalle | Acciones del origen: exportar su configuración (JSON) | **nuevo** (B44; exportar usa el bundle de B15 solo lectura). «Ejecutar ahora» **no** es alcance de B44: si la ficha lo menciona, únicamente enlaza o reutiliza la capacidad entregada por B46, sin implementarla en B44 |
| Detalle | Editar/eliminar origen | **nuevo** (B47, con confirmación; hoy no hay edición ni borrado) |
| Configuración | Pantalla de configuración (ruta, plantilla, formulario) | **nuevo**: no existe ni la ruta (B45) |
| Configuración | Parámetros generales editables (frecuencia mín./máx., tamaño, timeout, reintentos) | **nuevo** (B45): `Configuracion` hoy se lee y valida (NFR6) pero no hay escritura desde la web; timeout, reintentos y el límite de peticiones por dominio exigen claves nuevas que B45 incorpora (§3.3) |
| Configuración | Selector de idioma de la interfaz | **adaptar**: la resolución existe (`?idioma=`), falta hacerlo visible en la cabecera (B38) |
| Configuración | Importar/exportar configuración de orígenes (JSON) | **nuevo** en la web: el puerto existe (`PuertoBundle`, B15) pero B15 excluyó expresamente la interfaz; incluirla en B45 o en una tarjeta aparte es decisión del PO (PI-D2) |
| Configuración | Exportar/importar en XML | **fuera de alcance**: B15 excluyó expresamente XML; el bundle es JSON; revivirlo exigiría una decisión nueva del PO, sin tarjeta aquí |
| Configuración | Licencia (edición, límite de fuentes) | **fuera de alcance** (F06/B17; §10) |
| Transversal | Sistema visual: CSS, tokens, estados con icono+texto+color, foco visible | **nuevo** (hoy no hay CSS; B38–B39) |
| Transversal | Selector de idioma visible + navegación Panel/Configuración en la cabecera | **adaptar** (B38) |

### 3.3 Capacidades de B08 clasificadas tras la ronda 1 de revisión

Añadido de la ronda 1 del Validador: ninguna de estas capacidades se da por existente sin
código que lo demuestre.

| Pantalla B08 | Capacidad | Clase | Justificación verificable (tarjeta) |
|---|---|---|---|
| Panel | Barra lateral con «Todas las fuentes» en la raíz del árbol | **adaptar** | el árbol de carpetas ya existe (§1.1); falta la entrada raíz «Todas las fuentes», un enlace a `GET /origenes` sin filtro: presentación sin ruta nueva (B38) |
| Panel | Columna «política de versiones» en el listado | **nuevo** | `ResumenOrigen` solo expone `nombre, tipo, destino_tipo, estado, carpeta_id`: mostrar la política exige ampliar `PuertoOrigenes.listar` (B40) |
| Detalle | Columna «cambios» (nuevas/cambiadas/eliminadas) en el listado del historial | **adaptar** | los conteos se muestran hoy **solo en `ejecucion_detalle.html`**: `ejecuciones_lista.html` no tiene esa columna. El dato ya llega por `PuertoEjecuciones.listar` (`filas_nuevas/cambiadas/eliminadas`), así que la columna es presentación sobre dato existente (B39) |
| Wizard 6 | Fila nueva resaltada en el panel tras «Guardar y activar» | **nuevo** | el alta actual vuelve al listado sin marcar nada; el resaltado llega con el retorno del wizard, marcado en la URL (sin JavaScript) (B43) |
| Configuración | Límite de peticiones por dominio | **nuevo** | `Configuracion` hoy solo tiene `frecuencia_minima/maxima`, `tamano_maximo_fuente` y `misfire_gracia_segundos`: exige clave nueva y escritura validada (B45) |
| Configuración | Exportar/importar en XML | **fuera de alcance** | B15 excluyó expresamente XML (no-objetivo literal de su tarjeta); el bundle es JSON; revivirlo es una decisión nueva del PO, sin tarjeta aquí |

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
sin JS. **Estados de espera sin JavaScript, con precisión:** durante una petición el único
indicador es el nativo del navegador (sin «Guardando…», sin «comprobando…», sin `aria-busy`:
sin JS nada puede cambiar la página entre que se envía el formulario y que llega la respuesta).
Lo que sí puede mostrar la página servida es el estado **persistido** que el servidor conoce
tras completarse la petición (303 → GET): una ejecución `en_curso`, un origen `pausado` o la
fila recién creada. El wizard es siempre una petición por paso.

| Componente | Variantes | normal | foco | deshabilitado | error | vacío | espera |
|---|---|---|---|---|---|---|---|
| Botón | primario / secundario / peligro | texto con contraste | `outline` visible 2 px | `disabled` + texto de ayuda del motivo; nunca solo atenuación | — | — | no aplicable sin JS: durante la petición solo hay indicador nativo del navegador; tras el 303 la página recargada refleja el estado persistido |
| Campo de formulario | texto / select / textarea / fecha | `label for` + ayuda | borde y `outline` | `disabled` o `aria-disabled` + motivo | borde error + icono ⚠ + mensaje ligado con `aria-describedby`, foco al primer campo con error | — | — |
| Insignia de estado del origen (salud) | nunca_ejecutado / ok / ok_con_cambios / error / pausado | icono (— / ✓ / ± / ✗ / ⏸) + texto traducido + color | enlace al historial si lo rodea | — | — | — | `pausado` y demás estados persistentes: siempre texto, nunca solo animación |
| Insignia de resultado de ejecución | ok / ok_sin_cambios / ok_con_cambios / error / en_curso | icono (✓ / = / ± / ✗ / ⏳) + texto traducido + color, con `ok_sin_cambios` incluido | enlace al detalle si lo rodea | — | — | — | `en_curso`: estado persistido que el servidor conoce, presentado con texto «en curso», no como animación |
| Mensaje/aviso | info / éxito / error / vacío | `role="status"` / `role="alert"`, icono + texto | — | — | variante error con acción propuesta | variante vacío: explica qué es la lista y ofrece el siguiente paso («Registrar origen») | — |
| Confirmación destructiva | eliminar carpeta / origen | patrón de la página `carpeta_eliminar.html` (afectados ANTES, `confirmar=si` obligatorio) | `autofocus` en el encabezado `h2` de la confirmación (con `tabindex="-1"`); el botón de peligro queda como siguiente tab stop | — | `400` legible si falta confirmación | — | — |
| Tabla | datos / historial | `thead`/`tbody`, `th scope`, subtítulo con conteo | celdas de acción enfocables | — | fila con insignia error (icono+texto) | mensaje vacío con acción | — |
| Tarjeta resumen | total / activas / con error | cifra grande + etiqueta i18n | enlace al listado filtrado | — | — | valor «0» normal, no error | — |
| Pasos del wizard | lista ordenada 1–6 | `ol` con paso actual marcado con texto «Paso X de 6» + icono | enlace «saltar al paso» no requerido (flujo lineal) | pasos futuros no enfocables | paso inválido: mensaje arriba + foco al primer error | — | sin indicador propio durante la petición (solo el navegador); cada paso muestra el estado del borrador ya persistido en el servidor |
| Navegación | cabecera / breadcrumb | enlaces con estado de página actual en texto (no solo color) | `outline` | — | — | — | — |

Regla transversal de i18n para el sistema visual: **cada componente nuevo añade sus claves a
`es.py` y `en.py` a la vez** (P05 falla si no); ningún componente trae texto propio en la macro
fuera de `t()`.

## 5. Matriz pantalla → objetivo → plantilla → endpoint → puerto arquitectónico → componente → estados

Plantillas y endpoints en *cursiva/«propuesta»* no existen aún: son el diseño objetivo de las
tarjetas F04, no capacidad actual (§3). **La columna «Puerto arquitectónico» es el `Protocol`
que consume `web` con sus métodos**, no un número TCP: el 8000 de uvicorn es solo una nota de
despliegue local (§1.2). Cada fila distingue métodos existentes de propuestos; el catálogo §5.1
declara para cada capacidad quién define el puerto y quién implementa el adaptador.

| Pantalla | Objetivo del usuario | Plantilla | Endpoint | Puerto arquitectónico y métodos | Componentes | Estados a cubrir |
|---|---|---|---|---|---|---|
| Panel | ver y organizar orígenes por carpeta, detectar problemas | `origenes_lista.html` (existente) | `GET /origenes` (existente) | `PuertoOrigenes.listar` (existente) · `PuertoCarpetas.arbol/contenido/crear/renombrar/mover/eliminar/mover_origen` (existente) | navegación, breadcrumb, árbol, tabla, insignia de estado, acciones | vacío (`origenes_vacio`), éxito tras POST (`303`), error (`400` carpetas), espera: indicador nativo del navegador y estado persistido tras el 303 |
| Panel: resumen y lectura | valorar el estado global y localizar orígenes | *`origenes_lista.html` ampliado* (propuesta B40) | *`GET /origenes` con parámetros de resumen, filtros y búsqueda* (propuesta) | *`PuertoOrigenes.resumen`* (propuesto) · *`PuertoOrigenes.listar(tipo=, salud=, texto=)`* (firma propuesta) · `PuertoEjecuciones.listar` (existente, columna «última ejecución») · *`PuertoProgramacion.proxima_ejecucion`* (propuesto, de B46) | tarjetas resumen, filtros, buscador, columnas informativas | vacío (0 orígenes), sin resultados de búsqueda, éxito, error de filtro, espera: indicador nativo del navegador |
| Panel: ejecutar ahora y pausar/reanudar | lanzar o detener la actividad de un origen sin salir del panel | *`origenes_lista.html` ampliado* (propuesta B46) | *`POST /origenes/{id}/ejecutar`, `POST /origenes/{id}/pausa`, `POST /origenes/{id}/reanudar`* (propuesta) | `PuertoDespacho.despachar` (existente) · *`PuertoProgramacion.pausar/reanudar`* (propuesto: define `nucleo`, implementa su programador) | botones de acción por fila, insignia | éxito (303 → panel), origen ya en curso (rechazo legible), espera: nativa del navegador; `en_curso`/`pausado` persistidos tras el 303 |
| Panel: editar y eliminar origen | corregir o retirar un origen con seguridad | *`origen_editar.html`, `origen_eliminar.html`* (propuesta B47) | *`GET/POST /origenes/{id}/editar`, `GET/POST /origenes/{id}/eliminar`* (propuesta) | *`PuertoOrigenes.editar`/`eliminar`* (propuestos: define `catalogo`, implementa `almacenamiento`) | formulario de edición, confirmación destructiva (patrón `carpeta_eliminar.html`) | error de validación con repoblado y foco, confirmación obligatoria (`400` si falta), éxito (303), `404` |
| Wizard 1–2 | registrar una URL y elegir recurso sin saber nada del conector | *`asistente_paso1.html`, `asistente_paso2.html`* (propuesta B41) | *`GET/POST /origenes/asistente/1`, `/2`* (propuesta) | *`PuertoDescubrimiento.descubrir`* (propuesto: tipa `catalogo`, implementa `fuentes`) · `PuertoCarpetas.arbol` (existente, carpeta destino) | pasos, campo URL grande, radio-lista de recursos, selector de carpeta | error de URL inaccesible, vacío («no encontró nada → probar otra URL»), espera: indicador nativo del navegador, foco tras error (§6.2) |
| Wizard 3–4 | confirmar que son los datos esperados y nombrar los campos | *`asistente_paso3.html`, `asistente_paso4.html`* (propuesta B42) | *`GET/POST /origenes/asistente/3`, `/4`* (propuesta) | *`PuertoVistaPrevia.previsualizar`* (propuesto: tipa `catalogo`, implementa `fuentes`) · DTO de campos mapeados del catálogo (existente) | tabla de vista previa, campos de mapeo, checkbox incluir | vacío (0 filas), error (tipos no reconocidos), espera: indicador nativo del navegador, foco tras cambio de paso (§6.2) |
| Wizard 5–6 | programar sin entender términos técnicos y confirmar | *`asistente_paso5.html`, `asistente_paso6.html`* (propuesta B43) | *`GET/POST /origenes/asistente/5`, `/6`* (propuesta) | API-config-limites (existente) · `PuertoOrigenes.dar_de_alta` + `PuertoDespacho.despachar` (existentes) · la recurrencia resulta de la configuración del origen que el programador de B22 sincroniza (existente, sin método nuevo) | radios frecuencia, radios política, resumen | error fuera de límites de `Configuracion`, vacío en resumen parcial, espera: indicador nativo del navegador, éxito → panel con fila nueva resaltada |
| Detalle | entender la salud y el historial de un origen | `ejecuciones_lista.html` + `ejecucion_detalle.html` (existente, B24) | `GET /origenes/{id}/ejecuciones[/{eid}]` (existente) | `PuertoEjecuciones.listar/detalle` (existente) | ficha (*propuesta B44*), tabla historial, insignia de resultado, filtro | vacío (sin ejecuciones), `en_curso` («no aplica»), error (insignia + detalle), `400` filtro, `404` uniforme |
| Detalle: ficha/acciones | ver la ficha completa y exportar | *`origen_detalle.html`* (propuesta B44) | *`GET /origenes/{id}`; exportar JSON* (propuesta) | *`PuertoOrigenes.detalle`* (propuesto: define `catalogo`, implementa `almacenamiento`) · `PuertoBundle.exportar` (existente) | ficha, tabla campos mapeados, acciones | vacío (sin campos mapeados), espera: indicador nativo del navegador, éxito de exportación |
| Configuración | ajustar límites e idioma; trasladar orígenes | *`configuracion.html`* (propuesta B45) | *`GET/POST /configuracion`* (propuesta) | API-config-limites/i18n (existente; escritura validada *propuesta* en `config`) · `PuertoBundle.exportar/vista_previa/importar` (existente, si PI-D2-a) | formulario con valores actuales, selector idioma, importar/exportar | error de valor fuera de rango, éxito, espera: indicador nativo del navegador, confirmación de importación |

### 5.1 Catálogo de puertos por capacidad

Cada capacidad que exige la interfaz final con el puerto que la cubre. «Existente» = el
`Protocol` ya está en el código verificado (§1); «propuesto» = se creará en la tarjeta indicada
y no existe hoy. `web` consume siempre el puerto; quien implementa el adaptador queda fuera de
la web (regla §5.2).

| # | Capacidad | Puerto | Método | Estado | Lo define | Adaptador (quién lo implementa) | Tarjeta |
|---|---|---|---|---|---|---|---|
| 1 | Listado y alta de orígenes | `PuertoOrigenes` | `listar` · `dar_de_alta` | existente | `catalogo` | `almacenamiento` | ya entregado (B23) |
| 2 | Organización en carpetas | `PuertoCarpetas` | `arbol` · `carpeta` · `contenido` · `crear` · `renombrar` · `mover` · `eliminar` · `mover_origen` | existente | `catalogo` | `almacenamiento` | ya entregado (B16) |
| 3 | Historial de ejecuciones | `PuertoEjecuciones` | `listar` · `detalle` | existente | `catalogo` | `almacenamiento` | ya entregado (B24) |
| 4 | Resumen del panel | `PuertoOrigenes` | *`resumen`* (conteos: total, activas, con error) | propuesto | `catalogo` | `almacenamiento` | B40 |
| 5 | Búsqueda y filtros | `PuertoOrigenes` | *`listar(tipo=, salud=, texto=)`* (firma ampliada) | propuesto | `catalogo` | `almacenamiento` | B40 |
| 6 | Próxima ejecución | *`PuertoProgramacion`* | *`proxima_ejecucion(origen_id)`* | propuesto | `nucleo` | programador de B22 | B46 (crea el puerto) · B40 (columna) |
| 7 | Ejecutar ahora | `PuertoDespacho` | `despachar(origen_id, tipo="manual")` | existente | `nucleo` | `Despachador` (`nucleo`) | B46 (acción web) |
| 8 | Pausar y reanudar | *`PuertoProgramacion`* | *`pausar(origen_id)`* · *`reanudar(origen_id)`* | propuesto | `nucleo` | programador de B22 | B46 |
| 9 | Editar origen | `PuertoOrigenes` | *`editar(origen_id, cambios)`* | propuesto | `catalogo` | `almacenamiento` | B47 |
| 10 | Eliminar origen | `PuertoOrigenes` | *`eliminar(origen_id)`* | propuesto | `catalogo` | `almacenamiento` | B47 |
| 11 | Ficha o detalle del origen | `PuertoOrigenes` | *`detalle(origen_id)`* | propuesto | `catalogo` | `almacenamiento` | B44 |
| 12 | Descubrimiento de recursos | *`PuertoDescubrimiento`* | *`descubrir(url, tipo)`* | propuesto | `catalogo` (DTOs) | `fuentes` | B41 |
| 13 | Vista previa | *`PuertoVistaPrevia`* | *`previsualizar(...)`* | propuesto | `catalogo` (DTOs) | `fuentes` | B42 |
| 14 | Configuración | API-config-limites/i18n (`config`) | lectura `existente` · escritura validada *propuesta* | mixto | `config` | `config` (dependencia de `web` a `config` permitida por la regla §5.2) | B45 |
| 15 | Exportación/importación desde la interfaz | `PuertoBundle` | `exportar` · `vista_previa` · `importar` | existente (B15) | `catalogo` | `almacenamiento` (`RepositorioBundle`) | B44 (exportar un origen) · B45 (traslado, si PI-D2-a) |

Nota de despliegue (no arquitectura): todo lo anterior se sirve desde un único proceso uvicorn
en el puerto TCP 8000 en local (`make run`); ninguna capacidad necesita otro puerto de red.

### 5.2 Regla de dependencias conservada

Para **todas** las pantallas, existentes y propuestas: `web` depende solo de `catalogo`,
`nucleo` y `config` (más FastAPI/Jinja2). Queda prohibido importar `almacenamiento`, `sqlite3`,
`fuentes` o `httpx` desde `web`: los datos llegan por puertos inyectados que la raíz de
composición conecta con implementaciones reales — existentes: `PuertoOrigenes`,
`PuertoEjecuciones`, `PuertoCarpetas`, `PuertoDespacho`, `PuertoBundle`; propuestos:
`PuertoProgramacion` (nucleo), `PuertoDescubrimiento` y `PuertoVistaPrevia` (tipados en
`catalogo`, implementados por `fuentes`). `make atlas-check` y `test_web.py` (AST) siguen siendo
la barrera. La presentación nunca llama a HTTP saliente ni a la red: toda «espera» es una
petición al servidor local.

## 6. Criterios verificables por pantalla (i18n, a11y, responsive)

Criterios que cada tarjeta hija debe cumplir y el Validador puede comprobar. R:
**automatizable** (por P05 o por la prueba e2e de la tarjeta, sobre el HTML servido) · M:
**requiere revisión manual** (cada fila dice cómo se observa o mide). Lo que es igual en las
cuatro pantallas se declara común por decisión (§6.1); lo que cambia por pantalla, en §6.3.

### 6.1 Criterios comunes a las cuatro pantallas

| Criterio | Cómo se observa o mide | R/M |
|---|---|---|
| Español e inglés completos (`?idioma=es|en`; caída a `es`) | P05: `test_i18n.py` (mismas claves es/en; toda clave usada existe) | **R** |
| Sin texto visible en duro: todo `t(clave)` | P05 escanea las plantillas (ya lo hace hoy) | **R** |
| Etiquetas asociadas (`label for`) y errores por campo con `aria-describedby` | la prueba de la tarjeta comprueba en el HTML servido la presencia de `for`/`id`/`aria-describedby`; que el mensaje se entienda se revisa en el recorrido §8.2 | **R** + **M** |
| Errores repueblan los valores tecleados | e2e: POST inválido → `400` y el HTML conservado contiene el valor enviado | **R** |
| Semántica HTML: un solo `h1`, jerarquía con sentido, `th scope`, `main`/`nav` (y `ol` de pasos en el wizard) | comprobación textual del HTML en la prueba de la tarjeta; que la jerarquía tenga sentido, revisión manual | **R** + **M** |
| Estado nunca solo color: icono + texto siempre en insignias y mensajes | la prueba comprueba en el HTML que cada insignia/mensaje trae icono y texto; cómo lo percibe una persona con daltonismo, revisión manual | **R** + **M** |
| Contraste de texto ≥ 4.5:1 (≥ 3:1 texto grande) | medición con herramienta de contraste sobre los tokens finales de B38 en cada pantalla | **M** |
| Navegación y operación 100 % por teclado, con orden de tabulación lógico (cabecera → contenido → acciones) | recorrido manual: tabular desde la carga y anotar el orden real; Playwright en F04 si llega | **M** |

Nota: la antigua fila «alternativa al color en impresión» se retira en esta corrección: no hay
estilos de impresión definidos y el criterio no era observable. La alternativa al color queda
cubierta por el criterio «icono + texto» anterior, verificable en el HTML.

### 6.2 Foco tras error, cambio de paso y confirmación

Sin JavaScript el foco lo fija el servidor al renderizar, y el único mecanismo HTML nativo es
`autofocus` (el navegador lo honra al cargar la página). **Un fragmento/ancla en la URL solo
desplaza el scroll: por sí solo no mueve el foco del teclado.** Cuando el elemento destino no es
enfocable de serie (un encabezado), se declara además `tabindex="-1"`.

| Momento | Elemento que recibe el foco | Mecanismo sin JS | R/M |
|---|---|---|---|
| Error de validación (alta, edición, configuración y pasos del wizard) | el primer campo inválido del formulario | el servidor re-renderiza la página con `autofocus` en ese campo | **R**: la prueba comprueba que la respuesta `400` lleva `autofocus` en el primer campo con error · **M**: foco real en navegador |
| Cambio de paso del wizard | el encabezado `h2` del paso recién cargado | el paso se sirve con `autofocus` en ese `h2`, que lleva `tabindex="-1"` | ídem |
| Confirmación destructiva (eliminar carpeta u origen) | el encabezado `h2` de la página de confirmación (decisión deliberada: el foco no arranca en el botón de peligro) | `autofocus` + `tabindex="-1"` en ese `h2` | ídem |

### 6.3 Responsive por pantalla y ancho

Anchos de referencia: **escritorio ≥ 1200 px**, **portátil ~1024 px**, **estrecho ≤ 640 px**.
Sin JS lo observable son decisiones de maquetación en HTML/CSS plano (media queries): la
estructura DOM que las hace posibles es automatizable en la prueba de cada tarjeta; el
comportamiento visual en cada ancho se recorre a mano (§8.2).

| Pantalla | Escritorio ≥ 1200 | Portátil ~1024 | Estrecho ≤ 640 | R/M |
|---|---|---|---|---|
| Panel | árbol de carpetas lateral visible; tabla con todas sus columnas (nombre, tipo, destino, estado y las que lleguen: última/próxima ejecución, política de versiones); resumen en fila de tarjetas sobre la tabla; acciones por fila en la última columna | mismas columnas con fechas abreviadas (ninguna columna se oculta); árbol más estrecho | la tabla pasa a bloques (una tarjeta por origen con etiqueta + valor); el árbol colapsa con `details` y queda antes del listado; acciones apiladas bajo cada bloque; orden del contenido: cabecera → selector de idioma → resumen → árbol → listado | **R**: estructura (bloques, `details`) en la prueba · **M**: recorrido en los tres anchos |
| Wizard | una columna centrada al ancho máximo de lectura; `ol` de pasos arriba; radios en columna; tabla de vista previa completa | idéntico: el ancho máximo (~960 px) ya domina | el `ol` se sustituye por el texto «Paso X de 6»; la tabla de vista previa se desplaza en horizontal dentro de su bloque sin romper la página; formulario a una columna | ídem |
| Detalle | ficha del origen arriba (`dl`) y tabla de historial debajo con sus columnas (inicio, duración, resultado y, con B39, conteos de cambios) | idéntico con fechas abreviadas | bloques por ejecución (o desplazamiento horizontal de la tabla dentro de su bloque); ficha `dl` apilada | ídem |
| Configuración | formulario en dos columnas de grupos (límites · idioma y traslado) | dos columnas o una según el ancho real: decisión visible del CSS | una columna, en orden: límites → idioma → traslado → guardar | ídem |

Separación explícita: **P05 automatiza i18n y ausencia de texto en duro** (ya verdes hoy para la
web existente y extensibles por tarjeta); la **prueba de integración/e2e de cada tarjeta
automatiza** códigos HTTP, repoblado, presencia de `autofocus`/`aria-*` y estructura DOM;
**quedan en revisión manual** el foco real en navegador, el orden de tabulación, la claridad de
los mensajes, el contraste medido, la percepción del color y el comportamiento visual en los
tres anchos (hasta que F04 añada e2e de UI con Playwright según el plan de pruebas, §5 fase
F04).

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

Mismo circuito que §8.1 pero autoadministrado por el PO, en dos momentos separados:

1. **Recorrido inmediato: solo pantallas existentes** (§1.1): panel/listado, alta manual,
   historial, detalle de ejecución y páginas de error, en es y en, en 1200/1024/640 px. El
   wizard no existe todavía y **no puede recorrerse**: su recorrido se hará sobre el primer
   corte del wizard en F04 (tras B41), no antes.
2. **Recorrido del wizard:** cuando B41 entregue los pasos 1–2, y de nuevo con cada corte, sobre
   la instancia de desarrollo que corresponda.

Sobre dónde ejecutar el momento 1, decide el PO (PI-D5): una instancia local propia (`make run`
con datos de prueba) es la opción sin riesgo; si prefiere observar la instalación P11 de B37,
será **exclusivamente con peticiones `GET`** (lectura, sin formularios) y sabiendo que esa
instancia forma parte de una aceptación activa: cualquier uso puede contaminar la evidencia de
B37, y esa responsabilidad es del PO, no de este plan. En ambos casos se anota por pantalla:
fecha · pantalla · fricción · decisión (implementar / posponer / descartar), en las Notas de
este plan o en una tarjeta. El prototipo externo de B08 no existe: esta limitación está
declarada en §2 y no se suple con evidencia creada a propósito. **P03 sigue pendiente y su
aceptación es de B34 (§8.1): nada de esto la adelanta.**

## 9. Descomposición en tarjetas (creadas, en Backlog)

Ordenadas por dependencia y valor. Las dos primeras son **preparación/deuda dentro de F01** (no
adelantan el wizard: solo sistema visual sobre las pantallas ya entregadas); las ocho restantes
son **trabajo propio de F04**. Los IDs provienen de `make ids`; ninguna está iniciada; el WIP no
cambia (siguen en Backlog). Tras la ronda 1, el antiguo B40 se dividió en tres cortes pequeños:
**B40** (lectura del panel: resumen, filtros, búsqueda y columnas informativas), **B46**
(ejecutar ahora y pausar/reanudar, con el puerto público de programación) y **B47** (editar y
eliminar origen con confirmación destructiva).

| Orden | Tarjeta (prioridad propuesta) | Fase | Alcance mínimo | Criterio de salida | Subsistemas/puertos afectados | Prueba mínima | Depende |
|---|---|---|---|---|---|---|---|
| 1 | B38 Sistema visual base sin build: tokens y estructura (17) | F01 (deuda) | hoja CSS única en la ruta acordada (PI-D1: `src/ingesta/web/plantillas/static/estilos.css`, servida en `/static/estilos.css`) + tokens §4.1 + estructura de página + selector de idioma visible es/en + entrada «Todas las fuentes» + foco visible; sin cambiar rutas ni comportamiento | la web existente se ve con la hoja nueva, verde en P05 y en el portero | web (`layout.html`, CSS), config (claves i18n nuevas) | P05 + pruebas web existentes en verde | — |
| 2 | B39 Componentes reutilizables en las pantallas existentes (18) | F01 (deuda) | macros §4.2 aplicadas a las 7 plantillas: insignias de origen y de resultado (con `ok_sin_cambios`), mensajes de vacío con acción, campos con error asociado, confirmación destructiva; columna «cambios» en el historial con los conteos que `PuertoEjecuciones.listar` ya entrega | pantallas actuales con componentes §4.2; sin cambios de rutas/puertos | web (plantillas, `_componentes.html`), config (i18n) | P05 + pruebas web existentes en verde | B38 |
| 3 | B41 Wizard pasos 1–2: origen y descubrimiento de recursos (51) | F04 | paso 1 con detección de tipo confirmable y carpeta destino; paso 2 con lista de recursos por *`PuertoDescubrimiento.descubrir`* (propuesto: tipa `catalogo`, implementa `fuentes`) | pasos 1–2 de la matriz §5 con sus estados | web, catalogo (DTOs de descubrimiento), fuentes (adaptador), config | e2e del par de pasos con doble de descubrimiento + P05 | B39 |
| 4 | B42 Wizard pasos 3–4: vista previa y mapeo (52) | F04 | vista previa de N registros por *`PuertoVistaPrevia.previsualizar`* (propuesto); mapeo de campos con nombre visible, tipo e «incluir» | pasos 3–4 de la matriz §5 con sus estados | web, catalogo (DTO de campos ya existente), fuentes (adaptador), config | e2e de los dos pasos + P05 | B41 |
| 5 | B43 Wizard pasos 5–6: programación, política y resumen (53) | F04 | frecuencia dentro de `frecuencia_minima/maxima`, política de versiones, resumen y «Guardar y activar» con alta final por `PuertoOrigenes` + `PuertoDespacho` (existentes); fila nueva resaltada en el panel (sin opciones avanzadas: rate, timeout y reintentos no tienen contrato hoy y quedan en B45) | wizard completo usable sin ayuda (recorrido §8.2 en verde de fricciones graves) | web, catalogo, nucleo (`PuertoDespacho` existente; sincronización B22), config (límites e i18n) | e2e del flujo completo de 6 pasos + P05 | B42 |
| 6 | B46 Ejecutar ahora y pausar/reanudar desde el panel (54) | F04 | crea *`PuertoProgramacion`* (propuesto: `proxima_ejecucion`, `pausar`, `reanudar`; define `nucleo`, implementa su programador) y las acciones por fila: ejecutar ahora por `PuertoDespacho` (existente) | las tres acciones cumplen la matriz §5 con sus estados | web, nucleo (puerto y programador), config (i18n) | e2e de las acciones con dobles de puertos + P05 | B39; requiere F03 cerrada (toca el scheduler de B22/B36) |
| 7 | B40 Panel ampliado: resumen, filtros, búsqueda y columnas (55) | F04 | tarjetas de resumen por *`PuertoOrigenes.resumen`* (propuesto); filtros tipo/salud y buscador por *`listar` ampliada* (propuesto); columnas «última ejecución» (`PuertoEjecuciones`, existente) y «próxima ejecución» (*`PuertoProgramacion.proxima_ejecucion`*, de B46) | el panel de lectura cumple la matriz §5 y el checklist §6 | web, catalogo (lecturas), nucleo (solo lectura del puerto de B46), config (i18n) | e2e de resumen, filtros y columnas con dobles + P05 | B39 y B46 |
| 8 | B47 Editar y eliminar origen con confirmación (56) | F04 | *`PuertoOrigenes.editar`/`eliminar`* (propuestos: define `catalogo`, implementa `almacenamiento`); formularios de edición que reutilizan los campos del wizard; confirmación destructiva con patrón `carpeta_eliminar.html` | editar y eliminar cumplen la matriz §5 y el checklist §6 | web, catalogo, almacenamiento (detrás del puerto), config (i18n) | e2e de edición, eliminación y confirmación + P05 | B43 (reutiliza el flujo del wizard), B40 y B46 (misma pantalla) |
| 9 | B44 Detalle de origen: ficha, campos y acciones (57) | F04 | ficha del origen por *`PuertoOrigenes.detalle`* (propuesto), exportar su configuración JSON por `PuertoBundle` (existente, sin credenciales), integración con el historial existente | la ficha cumple la matriz §5 y el checklist §6 | web, catalogo, config | e2e de ficha y exportación + P05 | B39 |
| 10 | B45 Pantalla de configuración: límites, idioma y traslado (58) | F04 | ver/editar parámetros de `Configuracion` con validación nombrando la clave (incluido decidir el «límite de peticiones por dominio», §3.3); selector de idioma persistente por petición; importar/exportar bundle por `PuertoBundle` (existente; si el PO elige PI-D2-a) | la pantalla cumple la matriz §5 y el checklist §6 | web, config (API-config-limites, API-config-i18n), catalogo (`PuertoBundle`), almacenamiento solo detrás del puerto | e2e de lectura/escritura con doble + P05 | B39 |

**Independencia y orden (PI-D3):** B41–B43 (el wizard, flujo de registro) van primero por la
recomendación PI-D3: el valor siguiente es que una persona no técnica pueda registrar un origen.
De los cortes del panel, **solo B47 necesita el flujo construido por el wizard** (reutiliza sus
formularios para editar), y por eso depende de B43. **B40, B46, B44 y B45 son técnicamente
independientes del wizard** (lecturas sobre puertos y acciones sobre orígenes ya existentes) y
podrían ejecutarse antes si el PO reordena prioridades sin romper dependencias; la prioridad
propuesta los mantiene después del wizard siguiendo PI-D3. B46 exige F03 cerrada (toca el
scheduler); B40 depende de B46 únicamente por la columna «próxima ejecución».

Notas de alcance: B40, B44–B47 no se autorizan ni inician desde B18; entran al tablero en
Backlog y su prioridad la fija el PO. El wizard (B41–B43) es indivisible de F04: ninguna parte
se ejecuta en F01. El traslado del bundle por interfaz queda en la decisión PI-D2 (B45 u otra
tarjeta a crear si el PO lo decide): **este plan no crea ninguna tarjeta de CLI** — B15 excluyó
expresamente web y CLI, no existe CLI en el repositorio y ninguna decisión aprobada la exige.

## 10. Decisiones pendientes para el PO

Las decisiones internas de este plan usan el prefijo **PI-** (PI-D1…PI-D5) para no colisionar
con las decisiones técnicas del proyecto (D1–D11 ya usadas; la siguiente D libre del kit es la
D12): ningún identificador global del kit se consume para decisiones de este documento.

| # | Decisión | Alternativas | Impacto | Recomendación |
|---|---|---|---|---|
| PI-D1 | Cómo servir el CSS sin build y con qué ruta | (a) `StaticFiles` de FastAPI: fichero `src/ingesta/web/plantillas/static/estilos.css` servido en la URL `/static/estilos.css` (montaje junto a las plantillas del paquete); (b) bloque `<style>` inline en `layout.html` | (a) cacheable, un solo fichero y ruta única documentada en el plan y B38; toca `app.py` (una línea de montaje, sin comportamiento); (b) cero cambios en Python, pero inline en cada página y sin caché | **(a)**: modo estándar de FastAPI, sin build ni JS, el AST de `test_web.py` no se afecta y la ruta dentro del paquete se distribuye igual que las plantillas. Ruta única acordada para el plan y B38 |
| PI-D2 | Traslado de orígenes (bundle de B15) por interfaz: ¿en B45 o en tarjeta aparte? | (a) incluirlo en B45 (web, F04); (b) tarjeta separada aún sin crear, a petición del PO cuando toque | (a) coherente con «todo desde la web» de CE3 y una sola pantalla de configuración; (b) mantiene B45 pequeña a costa de otra tarjeta | **(a)** en B45. *La antigua recomendación de una CLI en F01 se retira*: B15 excluyó expresamente web y CLI, no existe CLI en el repositorio y ninguna decisión aprobada la exige; si algún día el PO quiere otra vía de traslado, creará su tarjeta entonces |
| PI-D3 | Puerto público de programación y orden de los cortes del panel | (a) crear *`PuertoProgramacion`* en `nucleo` (consumido por `web`) y trocear el panel en B46/B40/B47; (b) aplazar columna «próxima ejecución» y pausa a después del wizard | (a) completa el panel de B08 y añade superficie al scheduler B36 (riesgo conocido); (b) menos valor inmediato, cero riesgo en el scheduler | **(a), con el wizard primero**: solo B47 depende del flujo del wizard; B40/B46/B44/B45 son independientes y el PO puede adelantarlas sin romper dependencias, pero la prioridad propuesta mantiene el registro primero (§9) |
| PI-D4 | ¿Límite del plan personal («12 de 20») visible en F04? | (a) tarjeta propia pequeña tras los cortes del panel; (b) fuera de alcance (con licencias, F06) | (a) cumplimiento visible del límite sin modelo de licencias; (b) evita adelantar decisión comercial | **(b)**: con licencias (ADR-0004/B17, F06); mientras tanto, las tarjetas de resumen muestran totales sin límite |
| PI-D5 | Momento y lugar del recorrido del PO (§8.2) | (a) recorrido inmediato **solo de las pantallas existentes**, en instancia local propia (sin riesgo) o —decisión del PO— en la P11 de B37 con peticiones exclusivamente `GET`, asumiendo que es una aceptación activa; (b) recorrido del wizard cuando exista su primer corte (tras B41) | (a) fricciones de lo ya construido ya; sobre B37, riesgo de contaminar la evidencia de la validación en curso; (b) fricciones del wizard en cuanto exista | **(a) en instancia propia, y (b) cuando el wizard exista**: nunca se recorre un wizard sobre B37, porque allí no existe; si el PO opta por observar la P11, será solo `GET` y bajo su responsabilidad |

## 11. Trazabilidad

| Origen | Sección del plan | Tarjeta futura |
|---|---|---|
| B08 flujo wizard pasos 1–6 | §3.1 | B41, B42, B43 |
| B08 panel | §3.2, §3.3 | B40 (lectura), B46 (ejecutar/pausa), B47 (editar/eliminar) |
| B08 detalle de origen | §3.2, §3.3 | B44; B39 (columna «cambios» del historial) |
| B08 configuración | §3.2, §3.3 | B45 |
| B08 accesibilidad/i18n del prompt («el estado NUNCA solo con color») | §4.2, §6 | B38, B39 |
| O2 (registrar en ≤ 15 min sin conocimientos técnicos) | §3.1–§3.3, §5, §8, §9 | B39–B47 (desglose bajo la tabla) · B34 (ejecuta la aceptación P03 sobre el flujo completo) |
| NFR2 (es/en, nada en duro) | §1.2, §4.2, §6 | B38–B47 (todas), P05 |
| P03 (aceptación de usabilidad) | §8 | B34 (ejecución) |
| P05 (i18n automático) | §6, §7 | B38–B47 (prueba mínima en todas) |
| D4 (FastAPI+Jinja2, sin build) | §1.2, §4 | B38 (CSS sin build), todas (sin JS/SPA) |
| D7 (carpetas jerárquicas) | §1.1, §3.2 | ya existente; B41 la reutiliza en el wizard |
| D8 (ediciones) | §3.2 (fuera de alcance licencia) | fuera de alcance (B17/F06) |

Desglose de la fila O2 — contribución de cada tarjeta que declara `CUBRE: O2` y está justificada:
**B39** componentes reutilizables e historial legible, precondición visual de todo el flujo ·
**B40** panel de lectura (resumen, filtros, búsqueda y columnas) para valorar y localizar orígenes
sin herramientas técnicas · **B41–B43** wizard completo, precondición funcional del registro
guiado (pasos 1–6 con «Guardar y activar») · **B44** ficha del origen: entender qué se registró ·
**B45** configuración de límites e idioma sin editar ficheros a mano · **B46** ejecutar ahora y
pausar/reanudar desde el panel · **B47** editar y eliminar orígenes para corregir errores sin
herramientas técnicas · **B34** ejecuta la aceptación formal P03 sobre el flujo completo (fila
P03). **B38 no figura en O2 y no se omite en silencio**: no declara ese objetivo (su `CUBRE` es
NFR2, sistema visual transversal) y su contribución queda trazada en las filas NFR2 y P05.

## 12. Limitaciones y no-objetivos de este plan

- El prototipo externo de B08 no está disponible (§2); la baseline es código + boceto. Ninguna
  fricción de usuario se declara aquí como observada.
- No se ejecutó ni se aprueba P03; queda `pendiente` y es de B34. No se probó con ninguna persona
  externa.
- Las plantillas, endpoints y puertos marcados «propuesta» son diseño objetivo: su existencia
  real llegará con sus tarjetas, no antes.
- Este plan no modifica código, plantillas, CSS, rutas, puertos, catálogos i18n, ni la
  instalación P11 de B37 (que sigue en el checkout principal, intacta).
