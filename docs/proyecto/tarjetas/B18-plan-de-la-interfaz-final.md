# B18 — Plan de la interfaz final

ESTADO: En revisión
TIPO: docs
FASE: F01
PRIORIDAD: 14
CUBRE: O2, NFR2
PRUEBAS: P03, P05
RESPONSABLE: PO + Desarrollador
MODELO: GLM 5.3 Flash
CREADA: 2026-09-18
INICIO: 2026-09-29
CIERRE: —
RAMA: docs/B18-ejecutar-plan-interfaz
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

- **Objetivo:** convertir el boceto de B08 y la web real ya entregada en un plan ejecutable de la
  interfaz final, con cortes pequeños de implementación que conduzcan a P03 sin adelantar el wizard
  dentro de F01.
- **Contexto:** B08 y `prompt-esqueleto-ui.md` (flujo objetivo de seis pasos y cuatro pantallas) ·
  web real entregada por B23, B24 y B16 · bundle de B15 · SUB-web y SUB-config · D4 (FastAPI +
  Jinja2, sin build), D7 y D8 · API-web-crear-app, API-web-rutas-origenes,
  API-web-rutas-ejecuciones y API-web-rutas-carpetas · API-config-i18n · O2, NFR2 y P03/P05 ·
  B34 ejecutará la aceptación P03 en F04. B37 puede continuar en paralelo: esta tarjeta no toca su
  instalación, proceso, configuración ni evidencia.
- **Ficheros:** `docs/proyecto/plan-interfaz.md`; tarjetas de implementación creadas con
  `make tarjeta` y regenerados del tablero mediante el kit.
- **Criterios de aceptación:**
  1. El plan parte de un inventario verificable de la interfaz existente: rutas, plantillas,
     componentes y estados ya cubiertos por B16/B23/B24, y los contrasta con cada pantalla y paso
     del flujo objetivo de B08. Distingue explícitamente `existente`, `adaptar`, `nuevo` y `fuera de
     alcance`; no presenta como disponible ninguna capacidad que el código actual no tenga.
  2. Define un sistema visual básico reutilizable para Jinja2/HTML/CSS sin build: estructura de
     página, navegación, tipografía, espaciado, colores/tokens, formularios, tablas, tarjetas,
     indicadores de estado, mensajes y confirmaciones. Cada componente incluye sus variantes y
     estados (`normal`, foco, deshabilitado, error y vacío cuando proceda), y el estado nunca se
     comunica solo mediante color.
  3. Incluye una matriz completa pantalla → objetivo del usuario → plantilla Jinja2 → endpoint →
     puerto público necesario → componente → estados de carga/espera, vacío, éxito y error. La
     matriz cubre panel, wizard de seis pasos, detalle de origen y configuración; separa lo ya
     existente de las ampliaciones futuras y conserva que `web` solo dependa de `catalogo`,
     `nucleo` y `config`, nunca de SQL, almacenamiento ni conectores.
  4. Para cada pantalla documenta criterios verificables de i18n, accesibilidad y responsive:
     claves equivalentes es/en sin texto visible en duro, etiquetas y errores asociados a campos,
     orden de tabulación y foco tras error/cambio de paso, navegación por teclado, encabezados y
     tablas semánticos, contraste y texto alternativo al color, y comportamiento concreto en
     escritorio, portátil y ancho estrecho. Señala qué puede automatizar P05 y qué exige revisión
     manual.
  5. El plan incorpora los hallazgos de un recorrido del flujo por el PO sobre un prototipo o sobre
     la interfaz real disponible. Registra fecha, recorrido, fricciones y decisiones. Si no existe
     el esqueleto externo de B08, se usa la web real más el boceto como baseline y se deja explícita
     esa limitación; no se inventa una validación con persona no técnica ni se marca P03 como pasa.
  6. Define un protocolo futuro de aceptación alineado con P03/CE3: perfil de participante no
     técnico, tarea y fuente de prueba, inicio/fin del cronómetro, ayudas permitidas, abandono,
     errores observables y evidencia sin datos personales. Enlaza B34 como responsable de ejecutar
     la prueba, sin sustituirla ni adelantar su veredicto.
  7. Descompone la implementación en tarjetas pequeñas, ordenadas por dependencias y valor, con
     alcance, criterio de salida, subsistemas/puertos afectados y prueba mínima. Las tarjetas se
     crean con los IDs libres que entregue el kit, quedan en Backlog y aparecen en el tablero; el
     plan diferencia claramente qué corresponde a F04 y qué deuda o preparación puede resolverse
     antes. No inicia ninguna tarjeta ni rebasa el WIP.
  8. Incluye una tabla de decisiones pendientes para el PO (alternativas, impacto y recomendación),
     y una matriz de trazabilidad B08/O2/NFR2/P03/P05 → sección del plan → futura tarjeta. La
     revisión puede comprobar que no se introducen SPA, framework frontend, build, llamadas de red
     desde la presentación ni cambios funcionales en la web.
- **No-objetivos:** implementar o rediseñar pantallas; modificar HTML/CSS/Jinja2, rutas, puertos,
  i18n o código de producto; ejecutar o aprobar P03; probar con una persona externa; generar una
  SPA, adoptar un framework/build frontend; adelantar el wizard de F04; tocar B37 o preparar
  B25/B26.
- **Cómo probar:** revisión documental contra B08, la web/atlas actuales, O2/NFR2 y P03/P05;
  comprobar enlaces y trazabilidad; verificar que las tarjetas hijas usan IDs del kit, tienen
  dependencias explícitas y permanecen en Backlog; `make tablero verificar` en verde. No requiere
  red ni cambios en la instalación de aceptación de B37.

## Revisión

<!-- Plantilla C (la rellena el Validador). Una ronda = un bloque; si hay CAMBIOS, la siguiente ronda AÑADE otro bloque
     debajo (no se borra el anterior): así se mide el retrabajo. -->

```text
Ronda 1 · Revisor: Validador · Claude (Validador)   Modo: ligera (docs)   Commit/rama revisada: 3ec204a · docs/B18-ejecutar-plan-interfaz (diff ec34019..3ec204a, solo docs/)
Verificación: make tablero (sin diff) + CI=1 make verificar → verde, reproducido en el worktree de B18: 0 errores, 2 avisos preexistentes (diarios 27 y 28/09), ATLAS OK. Baseline contrastada con el código: 11 endpoints, 7 plantillas, 103 claves es/en, cero CSS/JS/StaticFiles, regla de dependencias vigilada por tests/integracion/test_web.py (AST). El plan tiene 324 líneas; B38–B45 están en Backlog, sin INICIO/RAMA/APROBADO, F01 (B38-B39) y F04 (B40-B45), prioridades 17, 18, 50-55 (< B34=60). El diff no toca src/, tests/, plantillas, CSS, i18n, B25, B26, B34 ni B37; commits con identidad «Desarrollador». No se tocó el checkout principal ni B37.
Criterios de la tarjeta: falta 3 (hallazgo 1), 7 (hallazgo 2) y 1, 2, 4 y 6 solo en parte (hallazgos 3-6, 8-9); 5, 6 y 8 cumplidos con la limitación declarada (§2, §8, §10-§11)
Checklist de lineamientos: ✓ 1-8 salvo hallazgo en 1 (criterios) y 5 (diseño/deuda)
Hallazgos:
1. (BLOQUEANTE) La columna «Puerto» de la matriz §5 es el puerto TCP 8000 en las ocho filas, no el puerto público necesario (Protocol de catalogo/nucleo/config) que exige el criterio 3. plan-interfaz.md:172-181 (los puertos solo aparecen en genérico en §5.1, :188-189). Ningún endpoint propuesto (`POST /origenes/{id}/ejecutar`, `/pausa`, `GET/POST /origenes/{id}/eliminar`, `GET/POST /configuracion`, exportar JSON) dice por qué puerto pasa; PuertoOrigenes solo tiene `listar` y `dar_de_alta` (src/ingesta/catalogo/origenes.py:97-99), así que editar/eliminar/pausar/resumen exigen métodos o puertos nuevos que el plan no identifica. Corrección: sustituir la columna por el puerto real por fila (existente: PuertoOrigenes, PuertoEjecuciones, PuertoCarpetas, PuertoDespacho; propuesto: nombre del puerto/método nuevo y subsistema que lo implementa) y dejar el 8000 como nota; añadir a cada tarjeta afectada los puertos nuevos.
2. (BLOQUEANTE) B40 no es de alcance pequeño ni de dependencias coherentes: junta resumen, filtros, buscador, ejecutar ahora, pausar/reanudar, editar, eliminar con confirmación, dos columnas y un puerto de programación (tarjetas/B40-…md, criterios 1-6; plan §9 fila 3), y editar/eliminar origen no tienen puerto (hallazgo 1). Además §9 la ordena antes del wizard (prioridad 50 frente a B41-B43 = 51-53) mientras §10-D3 recomienda «B40 tras B41-B43». Criterio 7 y DoR. Corrección: trocear B40 (p. ej. resumen+filtros/buscador · ejecutar y pausa con puerto de programación · editar/eliminar con sus métodos de catálogo), y alinear prioridades y §9 con la recomendación de D3.
3. (menor) Contraste con B08 incompleto (criterio 1: «cada capacidad»). Historial: §3.2 y §5 lo dan por «existente» pero ejecuciones_lista.html:24-29 no tiene la columna «cambios» (nuevas/cambiadas/eliminadas) que pide B08; solo está en el detalle. Sin clasificar: columna «política de versiones» del panel, «límite de peticiones por dominio» en configuración, exportar/importar en XML, «nueva fila resaltada» tras Guardar y activar, barra lateral con «Todas las fuentes». Corrección: añadir esas filas con clase (adaptar/nuevo/fuera de alcance) y tarjeta.
4. (menor) Estados de espera no realizables como se describen (criterio 2, sin JS ni SPA): «Guardando…» vía `aria-busy` «al recargar» y «comprobando…» en la respuesta del paso (plan :152, :159) aparecen cuando la petición ya terminó. Corrección: declarar que sin JS la espera es el indicador nativo del navegador y, cuando aplique, el estado persistido `en_curso` tras 303; retirar los textos que no se pueden mostrar durante la espera.
5. (menor) La insignia de estado (plan :154; B39 criterio 1) omite `ok_sin_cambios`, que el historial ya renderiza (ejecuciones_lista.html:39 con `estado_ok_sin_cambios`, es.py:19) y es filtro válido. Criterio 2 (ningún estado solo con color). Corrección: añadirlo a las variantes de insignia y al criterio de B39.
6. (menor) §6 (criterio 4) es una única tabla con «sí» idéntico para las cuatro pantallas y comportamiento concreto solo a ≤640 px; no se define qué cambia en «portátil ~1024» y «Alternativa al color en responsive y en impresión de errores» no es verificable; el foco tras error/paso «con fragmento/ancla» no garantiza foco real sin `tabindex`/`autofocus`. Corrección: criterios por pantalla con valor observable (p. ej. columnas visibles por ancho, elemento que recibe el foco) o declarar explícitamente cuáles son iguales.
7. (menor) §10-D2 recomienda «CLI en F01», pero el repositorio no tiene CLI (B15 excluyó web y CLI, tarjetas/B15-…md:87) y no se creó tarjeta CLI; B45 la menciona como futura. La recomendación introduce alcance de F01 sin tarjeta ni impacto declarado. Corrección: declarar que exige una tarjeta nueva (y crearla en Backlog si el PO la quiere) o retirar la recomendación.
8. (menor) §8.2 y §10-D5(a) proponen recorrer «panel → wizard de 6 pasos» sobre la instalación P11 de B37, donde el wizard no existe, e interactuar con la instancia que B37 está validando. Corrección: limitar el recorrido inmediato a las pantallas existentes, y dejar el del wizard para el primer corte de F04; avisar de que el uso de esa instalación es decisión del PO por su efecto sobre la evidencia de B37.
9. (menor) Colisión de identificadores: el plan usa «D1-D5» para sus decisiones y «D4» para FastAPI+Jinja2 (definicion-tecnica.md:13) en :36, :311 y :295; el siguiente D libre del kit es D12. Además B38 sitúa la hoja en `plantillas/static/estilos.css` y el plan en `static/estilos.css` (§10-D1). Corrección: prefijar las decisiones (p. ej. «PI-D1») y unificar la ruta.
Nota para B34: su sección «Depende de» aún no nombra B41-B43; basta con enlazarlas al preparar su DoR (no se ha modificado B34 y el plan sí la fija como responsable de P03).
Veredicto: CAMBIOS
```

## Cambios

<!-- Lo que irá al CHANGELOG al publicar (make release). Tipos: Añadido, Cambiado, Corregido, Eliminado, Seguridad.
     Si no hay nada visible para el usuario, escribe "- sin cambios visibles". -->

- Añadido: `docs/proyecto/plan-interfaz.md` — plan de la interfaz final: inventario verificable
  de la web de B16/B23/B24, contraste con B08 (existente/adaptar/nuevo/fuera de alcance),
  sistema visual sin build (§4), matriz pantalla→plantilla→endpoint→puerto→componente→estados
  (§5), criterios verificables por pantalla con separación P05/revisión manual (§6-7), protocolo
  P03/CE3 enlazado a B34 (§8), recorrido del PO preparado con la limitación declarada (§2),
  decisiones pendientes (§10) y trazabilidad (§11).
- Añadido: tarjetas hijas B38–B45 en Backlog con DoR completo (B38–B39 deuda/preparación de F01;
  B40–B45 trabajo de F04; ninguna iniciada ni autorizada).
- Impacto en comportamiento: ninguno (tarjeta exclusivamente documental; sin cambios en código,
  plantillas, CSS, rutas, puertos ni catálogos i18n; B37 y su instalación P11 intactos).
- Atlas actualizado: ninguno (no hay cambios de código que inventariar).

## Notas

<!-- Diario breve con fecha: qué avancé · qué bloquea · qué sigue. -->

- 2026-09-29 · DoR completado para ejecutarse en paralelo con B37: la baseline será el código real
  de B16/B23/B24 más el boceto B08; el prototipo externo no está versionado y su ausencia debe
  declararse, no suplirse con evidencia inventada. Prioridad 14 propuesta: B37 sigue siendo camino
  crítico; B18 adelanta planificación sin competir por la instalación real. B25 y B26 continúan
  después (prioridades 15 y 16) y son necesarias para P08 y P04 antes de cerrar F01. La prioridad
  final y la autorización corresponden al PO.
  ⏱ proceso: 25 min · 📖 leídos: ESTADO, panel, B18/B08/B37, roadmap F01/F04, P03/P04/P05/P08/P11, charter O2/CE3/NFR2, riesgos, D4/D7/D8 y atlas web/config · ⚠️ fricción: el esqueleto estático de B08 vive fuera del repositorio y no hay evidencia versionada de su recorrido; B18 deberá usar la web real y declarar esa limitación
- 2026-09-29 · Ejecutada en worktree separado (`/Users/joseluis/Proyectos/ingesta-b18`,
  `origin/main` `ec34019`, rama `docs/B18-ejecutar-plan-interfaz`); B37 y el checkout principal
  intactos. Baseline verificada en código: 11 endpoints, 7 plantillas, 103 claves i18n por
  idioma, cero CSS/JS/StaticFiles. El plan declara la limitación de §2: ni prototipo externo ni
  recorrido previo del PO con hallazgos; nada inventado; P03 sigue pendiente y es de B34. El
  recorrido del PO queda con guion (§8.2) y dos momentos propuestos (§10-D5), sin tocar la
  instalación P11. Decisiones para el PO: D1 (StaticFiles vs inline), D2 (traslado web/CLI),
  D3 (puerto de programación), D4 (límite del plan), D5 (momento del recorrido). Siguiente:
  Validador → PO (aprobación) → B38/B39 cuando el PO las autorice.
  ⏱ proceso: 95 min · 📖 leídos: AGENTS/AGENTS.proyecto, rol Desarrollador, ESTADO, B18/B08/B34/B37, prompt-esqueleto-ui, roadmap F01/F04, charter O2/CE3/NFR2, plan-pruebas P03/P05/P09/P10, D4/D7/D8, SUB-web/SUB-config, INTERFACES (API-web-*, API-config-i18n), código de web/config/catalogo · ⚠️ fricción: el gancho pre-commit exige el tablero regenerado dentro del mismo commit de las tarjetas nuevas (resuelto añadiendo backlog.md al commit)
