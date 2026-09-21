# Boceto de interfaz + prompt para el esqueleto estático — B08

> **Fecha:** 2026-09-18 · **Estado:** aprobado (continúa en B18) · **Ámbito:** proyecto (documento opcional, migrado del portafolio v1.0)
> Fecha: 2026-09-18 · **Estado: En revisión** — pendiente: generar el esqueleto con otra IA, recorrerlo como usuario no técnico y validar el flujo.
> **Qué es**: el paso a paso de pantallas del MVP (web local) y un prompt listo para pegar en otra IA para que genere un **esqueleto en duro (prototipo estático, sin backend)** solo para validar la interfaz. El prototipo se desarrolla **fuera de este portafolio** (regla: aquí no se desarrolla).

## Flujo "registrar origen" — paso a paso (el corazón del producto)

1. **Paso 1 — Origen**: pegar URL + nombre; el sistema detecta el tipo (API / CKAN / Socrata / fichero / página web) y lo muestra confirmable. Carpeta de destino seleccionable (opcional; raíz por defecto, con opción "+ Nueva carpeta").
2. **Paso 2 — Recurso**: descubrir recursos accesibles desde esa URL (endpoint, dataset CKAN, fichero, tabla) y elegir uno.
3. **Paso 3 — Vista previa**: mostrar los primeros N registros en tabla, para confirmar que es lo esperado.
4. **Paso 4 — Mapeo de campos**: para cada campo detectado → nombre visible, descripción opcional, tipo sugerido; permitir renombrar y desmarcar.
5. **Paso 5 — Programación y política**: frecuencia (cada X min/horas/diaria/semanal, dentro de límites configurados), política de versiones (solo última vs histórico) y, colapsado como "avanzado", cortesía (rate, timeout, reintentos).
6. **Paso 6 — Resumen y confirmación**: "Guardar y activar".

## Pantallas del MVP

1. **Panel**: barra lateral con árbol de carpetas y subcarpetas ("Todas las fuentes" en la raíz; crear/renombrar/eliminar carpeta) + resumen (total, activas, con error, "12 de 20 fuentes" según plan) + lista de orígenes filtrada por carpeta (nombre, tipo, última ejecución, próxima, salud, política de versiones) + filtros/buscador + acciones por fila (ejecutar ahora, pausar, editar, mover a carpeta, eliminar) + botón "Registrar origen".
2. **Asistente de registro** (el wizard de arriba).
3. **Detalle de origen**: ficha (descripción, campos mapeados, programación, salud) + historial de ejecuciones (fecha, resultado, duración, cambios: nuevas/cambiadas/eliminadas).
4. **Configuración**: parámetros generales editables (límites de frecuencia, tamaño máximo, timeout, reintentos — nada en duro), idioma, licencia (edición, límite de fuentes), importar/exportar configuración de orígenes (JSON/XML).

---

## Prompt para otra IA (copiar todo lo que hay dentro del bloque)

```text
Actúa como desarrollador frontend senior. Genera un PROTOTIPO ESTÁTICO de interfaz (esqueleto en duro, sin backend) para validar la UX de un producto antes de implementarlo. No hay que conectar nada real: todos los datos son de ejemplo.

CONTEXTO DEL PRODUCTO
"Ingesta de datos abiertos": una aplicación local (web en localhost) donde un usuario NO TÉCNICO registra fuentes de datos abiertos (APIs públicas, portales CKAN/Socrata, ficheros CSV/Excel y tablas HTML para scraping), programa su ingesta automática y consulta su catálogo e historial de cambios. Regla de oro de la UX: nunca debe necesitar conocimientos técnicos.

REQUISITOS TÉCNICOS DEL PROTOTIPO
- HTML + CSS + JS vanilla. Sin frameworks, sin build, sin llamadas de red. Corre abriendo index.html en el navegador.
- Datos de ejemplo en ficheros /data/*.json cargados con fetch (o embebidos si el navegador bloquea file://; en ese caso indicar cómo levantar un servidor estático mínimo).
- MULTIIDIOMA obligatorio: todos los textos de la UI viven en /i18n/es.json y /i18n/en.json, con selector de idioma en el header. Ningún texto en duro en el HTML.
- Multiplataforma: navegadores modernos (Chrome/Firefox/Safari/Edge). Responsive básico (escritorio y portátil).
- Accesibilidad: HTML semántico, labels, foco visible, contraste; el estado NUNCA se comunica solo con color (icono + texto + color).
- Estructura: index.html (panel), registrar.html (wizard), detalle.html (origen), configuracion.html, /css/styles.css, /js/*.js, /data/*.json, /i18n/*.json, README.md breve de cómo abrirlo.

PANTALLA 1 — PANEL
- Cabecera: logo-texto, navegación (Panel, Configuración), selector de idioma.
- Barra lateral izquierda: árbol de carpetas y subcarpetas con "Todas las fuentes" en la raíz; menú contextual por carpeta (nueva subcarpeta, renombrar, eliminar — eliminar una carpeta reubica sus orígenes, nunca los borra); la tabla filtra por la carpeta seleccionada.
- Tarjetas de resumen: total de fuentes, activas, con error, y "12 de 20 fuentes" (plan personal, límite 20; la barra se acerca a ámbar al acercarse al límite).
- Tabla de orígenes con columnas: nombre, tipo (icono + texto: API / CKAN / Socrata / Fichero CSV / Fichero Excel / Tabla HTML), última ejecución, próxima ejecución, salud (verde ok / ámbar pausado / rojo error / gris nunca ejecutado, SIEMPRE con icono y texto), política de versiones (Última versión / Histórico).
- Filtros por tipo y salud, buscador por nombre.
- Acciones por fila: ejecutar ahora, pausar/reanudar, editar, eliminar (con confirmación).
- Botón principal: "Registrar origen" → lleva al wizard.

PANTALLA 2 — ASISTENTE "REGISTRAR ORIGEN" (wizard de 6 pasos, indicador de progreso, botones Atrás/Siguiente/Cancelar)
- Paso 1 · Origen: campo grande "Pega la URL de la fuente" + nombre; al pegar, mostrar tipo detectado (ej.: "Parece un portal CKAN") confirmable con dropdown si quiere cambiarlo. Dropdown de "Carpeta de destino" (árbol de carpetas, raíz por defecto, opción "+ Nueva carpeta").
- Paso 2 · Recurso: lista de recursos encontrados (ej.: para CKAN, datasets con sus recursos CSV/XLSX; para API, endpoints) con radio-buttons; opción "no encontró nada → probar otra URL".
- Paso 3 · Vista previa: tabla con los primeros 10 registros de ejemplo + "N filas detectadas".
- Paso 4 · Mapeo de campos: por cada campo detectado (nombre técnico), editable: nombre visible, descripción opcional, tipo sugerido (texto/número/fecha), checkbox "incluir".
- Paso 5 · Programación y política: frecuencia (cada X minutos / horas / diaria / semanal, con inputs), política de versiones (radio: "Solo la última versión" / "Histórico completo"), y sección colapsable "Opciones avanzadas" (límite de peticiones, timeout, reintentos) con valores por defecto ya rellenados.
- Paso 6 · Resumen: ficha de todo lo configurado + botón "Guardar y activar" → vuelve al Panel con la nueva fila resaltada.

PANTALLA 3 — DETALLE DE ORIGEN
- Ficha: nombre, tipo, URL, descripción, programación, política de versiones, salud actual.
- Campos mapeados (tabla: técnico, visible, tipo, incluido).
- Historial de ejecuciones (tabla): fecha, resultado (ok / sin cambios / con cambios / error, con icono+texto), duración, cambios (nuevas / cambiadas / eliminadas), botón "Ejecutar ahora".
- Botón exportar la configuración de este origen (JSON).

PANTALLA 4 — CONFIGURACIÓN
- Parámetros generales (inputs editables con valores por defecto): frecuencia mínima y máxima, tamaño máximo por fuente, timeout por defecto, reintentos por defecto, límite de peticiones por dominio. Nota visible: "Estos límites se pueden ajustar; nada está fijo".
- Idioma de la interfaz.
- Licencia: edición (Personal / Empresarial), límite de fuentes, conteo actual ("12 de 20").
- Importar / exportar configuración de orígenes: exportar (elegir orígenes, formato JSON o XML, descargar) e importar (subir fichero, vista previa de conflictos, confirmar).

DATOS DE EJEMPLO (creíbles, del dominio)
- Organización con 3–4 carpetas y subcarpetas (p. ej. "Economía", "Clima", "Salud/Urgencias") con los orígenes repartidos.
- Un origen API JSON (ej.: "Población por país — Banco Mundial"), uno CKAN ("Datasets de salud — HDX"), uno Socrata, un fichero CSV ("Emisiones CO2 — Our World in Data"), una tabla HTML ("PIB por país — Wikipedia"). ~12 orígenes en total con distintos estados de salud, y varias ejecuciones en el historial con cambios plausibles (filas nuevas/cambiadas/eliminadas).

CRITERIO DE ACEPTACIÓN
Una persona no técnica puede recorrer el flujo completo (panel → registrar origen en 6 pasos → ver su historial) sin tocar código ni entender términos técnicos; todos los textos cambian de idioma con el selector; ningún dato es real.
```

## Tras generar el esqueleto

1. Recorrerlo tú (PO) como usuario no técnico, sin leer código.
2. Anotar fricciones ("aquí no entendí qué hacer") — esas son las verdaderas especificaciones de UX.
3. Validar contra los criterios de éxito del charter (registrar un origen en ≤ 15 min).
4. Con los hallazgos, preparar el **plan de la interfaz final** (tarjeta **B18**): componentes reutilizables, sistema visual básico, mapeo a plantillas Jinja2 y orden de implementación.
5. El prototipo vive fuera del portafolio; sus hallazgos se anotan aquí como comentarios.
