# B18 — Plan de la interfaz final

ESTADO: Hecho
TIPO: docs
FASE: F01
PRIORIDAD: 14
CUBRE: O2, NFR2
PRUEBAS: P03, P05
RESPONSABLE: PO + Desarrollador
MODELO: GLM 5.3 Flash
CREADA: 2026-09-18
INICIO: 2026-09-29
CIERRE: 2026-09-29
RAMA: docs/B18-ejecutar-plan-interfaz
BLOQUEO: —
APROBADO: PO · 2026-09-29
VERSION: v0.4.0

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

```text
Ronda 2 · Revisor: Validador · Claude (Validador)   Modo: ligera (docs)   Commit/rama revisada: e8c4ee6 · docs/B18-ejecutar-plan-interfaz (correcciones 96cd88b..e8c4ee6; coherencia contra el diff completo ec34019..e8c4ee6)
Verificación: reproducido en /Users/joseluis/Proyectos/ingesta-b18: `make tablero` sin diff; `CI=1 make verificar` → 0 errores, 2 avisos preexistentes (diarios 27 y 28/09), ATLAS OK. Coinciden con lo comunicado. El diff completo toca solo 13 ficheros de docs/ (backlog, plan, B18, B38–B47): cero cambios en src/, tests, plantillas, CSS, endpoints, i18n, scripts, atlas, B25, B26, B34, B37 ni plan-pruebas (P03 sigue «pendiente»). No se tocó el checkout principal ni B37. Contraste con código: PuertoOrigenes (`listar`, `dar_de_alta`), PuertoEjecuciones (`listar`, `detalle`), PuertoCarpetas (8 métodos), PuertoDespacho (`despachar(origen_id, *, tipo="manual") -> bool`) y PuertoBundle (`exportar`, `vista_previa`, `importar`) coinciden con lo que el plan da por «existente»; `Programador` (nucleo) tiene `pausar`/`reactivar`, base real para PuertoProgramacion.
Cierre de la ronda 1: 1 CERRADO (8000 solo como nota en plan:46, :194, :236; matriz y §5.1 con Protocol por capacidad, existente/propuesto, quién define y quién implementa; web solo consume puertos, §5.2), con el matiz del hallazgo 2 de esta ronda · 2 CERRADO en estructura (B40 lectura, B46 ejecutar/pausar con PuertoProgramacion, B47 editar/eliminar con PuertoOrigenes.editar/eliminar; las tres en Backlog sin INICIO/RAMA/APROBADO; prioridades 54/55/56 tras el wizard 51-53; B47 depende de B43; B40 y B46 sin dependencia del wizard), con residuos en el hallazgo 1 · 3 CERRADO (§3.3 clasifica los seis puntos; «cambios» del historial como adaptar/B39, no como existente) · 4 CERRADO (solo indicador nativo del navegador; estados persistidos tras 303; ninguna hija promete «Guardando…»/aria-busy) · 5 CERRADO (`ok_sin_cambios` en insignia de resultado, en B39 crit. 1 y separado de la insignia del origen, coherente con origenes.py:21 que lo pliega a `ok`) · 6 CERRADO (§6.1-§6.3 por pantalla y ancho, foco con `autofocus` + `tabindex="-1"`, el ancla solo desplaza, R/M en cada fila) · 7 CERRADO (sin CLI en F01, sin tarjeta CLI, coherente con B15) · 8 CERRADO (recorrido inmediato solo de pantallas existentes; wizard tras B41; B37 solo GET y bajo decisión del PO; recomendación en instancia propia; P03 pendiente en B34) · 9 CERRADO (PI-D1…PI-D5; misma ruta `src/ingesta/web/plantillas/static/estilos.css` → `/static/estilos.css` en plan:378, :412 y B38:43-49; hatchling empaqueta `src/ingesta` completo).
Criterios de la tarjeta: 1-6 cumplidos; 7 solo en parte (hallazgos 1 y 3); 8 solo en parte (hallazgo 4: trazabilidad)
Checklist de lineamientos: ✓ 1-8 salvo hallazgo en 1 (criterios) y 5 (diseño/deuda) por los puntos siguientes
Hallazgos:
1. (menor) Solapamiento de alcance B44/B46 y B40 mal rotulada. plan-interfaz.md:115 asigna a B44 «Acciones del origen: ejecutar ahora, exportar su configuración», pero el alcance de B44 (criterios 1-6 y No-objetivos) solo incluye exportar, y «ejecutar ahora» es de B46 (plan:202, :383). Además el título de B40 sigue siendo «Panel ampliado: resumen, filtros y acciones por fila» (B40-…md:1; backlog.md:39, generado) cuando su alcance ya no incluye acciones. Criterio incumplido: tarjetas con alcances pequeños y sin solapamiento (criterio 7; petición de la ronda 2, punto 2). Corrección: en plan:115 quitar «ejecutar ahora» de B44 (o declarar que solo enlaza a la acción de B46) y retitular B40 (p. ej. «Panel ampliado: resumen, filtros, búsqueda y columnas»), regenerando el tablero.
2. (menor) El catálogo §5.1 omite una capacidad que la matriz sí usa. plan:208 y B44 dependen de `PuertoOrigenes.detalle` (propuesto), pero §5.1 (plan:218-233, «14 capacidades») no la lista: la fila 14 solo cubre `PuertoBundle`. Criterio incumplido: cada capacidad con puerto declarado y tarjetas hijas coherentes (petición de la ronda 2, punto 1). Corrección: añadir la fila «Ficha de origen · PuertoOrigenes · detalle(origen_id) · propuesto · catalogo · almacenamiento · B44».
3. (menor) B43 contradice la asignación del «límite de peticiones por dominio». plan:137 (§3.3) y B45 lo sitúan como clave nueva en B45 (prioridad 58), pero B43:47 incluye «rate» en las opciones avanzadas del paso 5 (prioridad 53) y declara que no crea métodos ni claves nuevas; el desarrollador de B43 no tendría clave de la que leer el valor por defecto ni dónde persistirlo (hoy `Configuracion` solo tiene `frecuencia_*`, `tamano_maximo_fuente` y `misfire_gracia_segundos`, plan:137). Corrección: quitar «rate» de B43 (y comprobar lo mismo para timeout/reintentos) o mover ese hueco a B45 de forma explícita, con su dependencia.
4. (menor) Trazabilidad incompleta. plan:427 (fila O2) lista solo B41–B43 y B34, aunque B39, B40, B44, B45, B46 y B47 declaran `CUBRE: O2`; las filas NFR2 y P05 (plan:428-430) sí incluyen B38–B47. Criterio incumplido: la matriz B08/O2/NFR2/P03/P05 debe incluir B38–B47 (revisión transversal). Corrección: ampliar la fila O2 con B39–B47 (o justificar cuáles no) y dejar P03 → B34 con B41–B43 como precondición.
Nota para B34: su «Depende de» aún no nombra B41–B43; no se modificó B34 y el plan la fija como responsable de P03 (correcto).
Sin bloqueantes: ningún hallazgo impide entender el plan ni cambia una decisión; los cuatro son ajustes documentales de una sola pasada. B37 intacta, sin observaciones.
Veredicto: CAMBIOS
```

```text
Ronda 3 · Revisor: Validador · Claude (Validador)   Modo: ligera (docs)   Commit/rama revisada: 77422e1 · docs/B18-ejecutar-plan-interfaz (correcciones c942700..77422e1; coherencia contra el diff completo main...77422e1)
Verificación: reproducido en /Users/joseluis/Proyectos/ingesta-b18: `make tablero` sin diff; `CI=1 make verificar` → 0 errores, 2 avisos preexistentes (diarios 27 y 28/09), ATLAS OK. Coinciden con lo comunicado. El diff completo toca solo 13 ficheros de docs/ (backlog, plan, B18, B38–B47): cero cambios en src/, tests, plantillas, CSS, endpoints ni i18n; B25, B26, B34 y B37 no aparecen en el diff. No se ha operado sobre el checkout principal de B37.
Cierre de la ronda 2:
1. CERRADO. Plan:115 deja en B44 solo «exportar su configuración (JSON)» y aclara que «ejecutar ahora» únicamente se enlaza o reutiliza desde B46; B44 No-objetivos (B44:55-56) repite lo mismo; B46 es la única con ejecutar/pausar/reanudar (plan:202, :227, :384) y B47 la única con editar/eliminar (plan:203, :228-229, :386). B40 se titula «Panel ampliado: resumen, filtros, búsqueda y columnas» (B40:1) y backlog.md:39 lo refleja tras `make tablero` (sin diff); B40 no tiene acciones por fila en el alcance (solo la nota histórica de B40:37 y No-objetivos B40:63 que las remiten a B46/B47). El nombre de fichero histórico de B40 no genera contradicción funcional.
2. CERRADO. §5.1 fila 11 «Ficha o detalle del origen · PuertoOrigenes · detalle(origen_id) · propuesto · catalogo · almacenamiento · B44» (plan:230); la tabla pasa a 15 filas contiguas (1-15) y las referencias se actualizan: B41→12, B42→13, B44→11 y 15, B45→14 (verificadas). La matriz (plan:208), §5.1, §5.2 y B44 usan el mismo `PuertoOrigenes.detalle`, sin segundo puerto para la misma lectura; web solo consume el puerto público. Las menciones «14 capacidades» que quedan están únicamente en los apuntes históricos de rondas anteriores de esta tarjeta.
3. CERRADO. B43 (Objetivo y criterio 1) ya no ofrece opciones avanzadas; el plan (§3.1 fila 5, matriz Wizard 5–6, §9 fila 5) elimina el `details`/avanzado. No inventa claves ni persistencia; rate, timeout y reintentos quedan asignados a B45 (plan:118, :137, :388; B45:48-49). B43 depende solo de B42 y usa contratos existentes (límites de `Configuracion`, `PuertoOrigenes.dar_de_alta`, `PuertoDespacho`), por lo que es implementable sin B45.
4. CERRADO. Fila O2 (plan:428) cubre B39–B47 con desglose bajo la tabla (plan:436-445) que explica la contribución de cada una; B34 sigue ejecutando P03 y B41–B43 figuran como precondición funcional; NFR2 y P05 siguen trazadas a B38–B47; B38 no declara O2 y el desglose lo dice expresamente. Todas las tarjetas con `CUBRE: O2` (B39–B47) aparecen justificadas.
Revisión transversal: los nueve hallazgos de la ronda 1 siguen cerrados (sin regresiones: puerto público por capacidad, B40 dividida en B40/B46/B47, PI-D*, ruta del CSS, `ok_sin_cambios`, espera nativa, §6 por pantalla, CLI y recorrido sin tocar B37). B38–B47 permanecen en Backlog, con INICIO/RAMA/APROBADO en «—» y prioridades y dependencias sin cambios (B43←B42, B44←B39, B47←B43, B46←B39 con F03, B40←B46 solo por la columna). P03 sigue «pendiente» (plan-pruebas.md:41). B18 permanece En revisión (ni Hecho ni APROBADO). No aparecen contradicciones nuevas entre plan y tarjetas.
Criterios de la tarjeta: 1-8 cumplidos
Checklist de lineamientos: ✓ 1-8
Hallazgos: ninguno bloqueante ni menor.
Observación (no bloqueante, sin acción requerida en B18): el título de B44 y la fila 9 de plan §9 conservan «…y acciones» aunque la única acción es exportar; el alcance está claramente acotado en el cuerpo, en No-objetivos y en plan:115. Puede afinarse al preparar el DoR de B44.
Nota para B34: su «Depende de» aún no nombra B41–B43; se enlazará al preparar su DoR (no se ha modificado B34).
Veredicto: VISTO BUENO
```

## Cambios

<!-- Lo que irá al CHANGELOG al publicar (make release). Tipos: Añadido, Cambiado, Corregido, Eliminado, Seguridad.
     Si no hay nada visible para el usuario, escribe "- sin cambios visibles". -->

- Corregido (ronda 2): `docs/proyecto/plan-interfaz.md` — «ejecutar ahora» fuera del alcance de
  B44 (queda en ficha, campos mapeados y exportación JSON; la acción es exclusiva de B46 y la
  ficha solo puede enlazarla/reutilizarla) y B40 retitulada «Panel ampliado: resumen, filtros,
  búsqueda y columnas»; catálogo §5.1 con la nueva capacidad «Ficha o detalle del origen»
  (`PuertoOrigenes.detalle(origen_id)`, propuesto, `catalogo`/`almacenamiento`, B44) como fila 11
  — de 14 a 15 capacidades, con renumeración y referencias actualizadas (B41→12, B42→13,
  B44→11 y 15); B43 sin bloque de opciones avanzadas (rate, timeout y reintentos no tienen clave
  ni contrato de persistencia hoy: su futura configuración queda asignada a B45, que ya los prevé
  en su DoR); trazabilidad O2 ampliada a B39–B47 más B34 con desglose de contribución y la
  exclusión explícita de B38 (solo NFR2).
- Corregido (ronda 1): `docs/proyecto/plan-interfaz.md` — matriz §5 con puertos
  arquitectónicos (Protocol) por fila y catálogo §5.1 de puertos por capacidad (el TCP 8000
  queda como nota de despliegue); B40 dividido en B40 (lectura del panel), B46 (ejecutar/
  pausar/reanudar con `PuertoProgramacion` propuesto) y B47 (editar/eliminar con
  confirmación), prioridades 54–58 tras el wizard según PI-D3; contraste B08 completado (§3.3:
  columna de cambios, política de versiones, límite por dominio, XML, fila resaltada, «Todas
  las fuentes»); estados de espera precisos sin JavaScript; `ok_sin_cambios` en insignias y
  B39; criterios a11y/responsive observables con mecanismo de foco explícito (§6); retirada la
  recomendación de CLI en F01 (PI-D2); recorrido §8.2 solo sobre pantallas existentes y sin
  wizard sobre B37; decisiones internas renombradas PI-D1…PI-D5 y ruta CSS única
  (`src/ingesta/web/plantillas/static/estilos.css` → `/static/estilos.css`) en el plan y B38.
- Añadido: `docs/proyecto/plan-interfaz.md` — plan de la interfaz final: inventario verificable
  de la web de B16/B23/B24, contraste con B08 (existente/adaptar/nuevo/fuera de alcance),
  sistema visual sin build (§4), matriz pantalla→plantilla→endpoint→puerto→componente→estados
  (§5), criterios verificables por pantalla con separación P05/revisión manual (§6-7), protocolo
  P03/CE3 enlazado a B34 (§8), recorrido del PO preparado con la limitación declarada (§2),
  decisiones pendientes (§10) y trazabilidad (§11).
- Añadido: tarjetas hijas B38–B45 en Backlog con DoR completo (B38–B39 deuda/preparación de F01;
  B40–B45 trabajo de F04; ninguna iniciada ni autorizada). Tras la ronda 1: B46 y B47 nuevas
  (también en Backlog, con DoR) y B40–B45 actualizadas.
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
- 2026-09-29 · Corrección de la ronda 2 (4/4 hallazgos menores), misma rama y worktree; B37 y el
  checkout principal intactos (ninguna petición a la P11). (1) «Ejecutar ahora» retirado del
  alcance de B44 en plan §3.2 y añadido a sus no-objetivos: B44 cubre ficha, campos mapeados y
  exportación JSON; ejecutar ahora y pausar/reanudar son exclusivos de B46 y la ficha solo puede
  enlazar/reutilizar esa capacidad; B40 retitulada «Panel ampliado: resumen, filtros, búsqueda y
  columnas» (conserva su nombre de fichero: el kit no ofrece renombrado seguro; título interno y
  tablero correctos). (2) Catálogo §5.1 añade «Ficha o detalle del origen»
  (`PuertoOrigenes.detalle(origen_id)`, propuesto, `catalogo`/`almacenamiento`, B44) como fila 11,
  junto a los demás métodos de `PuertoOrigenes`: de 14 a 15 capacidades, filas 11-14 renumeradas a
  12-15 y referencias actualizadas (B41→12, B42→13, B44→11 y 15; B40/B46/B47 sin cambio). (3) B43
  sin rate/timeout/reintentos: objetivo y criterio 1 limitados a frecuencia (límites de
  `Configuracion`) y política de versiones; el bloque «avanzado» se elimina por completo porque no
  queda ninguna opción soportada y persistible con contratos existentes; la futura configuración
  de esas tres opciones queda asignada explícitamente a B45 en §3.1, §3.2 y §9 (B45 ya las prevé
  en su DoR: no se amplía; sin claves, métodos ni tarjetas nuevas). (4) Fila O2 de §11 ampliada a
  B39-B47 más B34 (aceptación final) con desglose de contribución por tarjeta; B38 excluida de
  forma explícita y justificada (`CUBRE: NFR2`; trazada en las filas NFR2 y P05). Coherencia
  verificada: B46 único responsable de ejecutar ahora y pausar/reanudar; B47 único de
  editar/eliminar; B44 sin acciones de B46/B47; B38-B47 en Backlog sin INICIO/RAMA/APROBADO;
  prioridades y dependencias intactas; B25/B26/B34/B37 sin tocar; sin cambios en src/, tests,
  plantillas, CSS, endpoints ni i18n. Verificación: `make tablero` + `CI=1 make verificar` →
  0 errores, 2 avisos preexistentes de diarios (27-28/09, ajenos a B18). Siguiente: Validador
  (ronda 3).
  ⏱ proceso: 40 min · 📖 leídos: ronda 2 de B18, plan-interfaz completo, B40/B41/B42/B43/B44/B45,
  ficha de rol Desarrollador, ESTADO · ⚠️ fricción: el kit no tiene mecanismo de renombrado de
  tarjetas, así que B40 conserva en el nombre del fichero el título antiguo mientras el título
  interno y el tablero quedan ya correctos
- 2026-09-29 · Corrección de la ronda 1 (9/9 hallazgos), misma rama y worktree; B37 y el
  checkout principal intactos (ninguna petición a la P11). (1) Matriz §5 reescrita con el puerto
  arquitectónico por fila (existente o propuesto, quién lo define y quién implementa el
  adaptador) y catálogo §5.1 de 14 capacidades; el 8000 queda solo como nota de despliegue. (2)
  B40 reducida a lectura del panel; creadas con el kit B46 (ejecutar/pausar/reanudar +
  `PuertoProgramacion` propuesto) y B47 (editar/eliminar + métodos de catálogo + confirmación
  destructiva), ambas en Backlog con DoR; prioridades 51-53 (wizard), 54 (B46), 55 (B40), 56
  (B47), 57 (B44), 58 (B45); §9 explica qué cortes son independientes del wizard (B40/B46/B44/
  B45) y cuál depende de él (B47). (3) §3.3 clasifica columna de cambios (adaptar→B39, con la
  advertencia de que hoy los conteos están solo en el detalle), política de versiones
  (nuevo→B40), límite de peticiones por dominio (nuevo→B45), XML (fuera de alcance), fila
  resaltada (nuevo→B43) y «Todas las fuentes» (adaptar→B38). (4) §4.2 sin «Guardando…» ni
  «comprobando…»: sin JS solo hay indicador nativo del navegador; tras el 303 se muestra estado
  persistido (`en_curso`, `pausado`). (5) `ok_sin_cambios` en la insignia de resultado de
  ejecución (§4.2 y B39), separada de la insignia de estado del origen. (6) §6 reescrito:
  criterios comunes con forma de observación, foco tras error/paso/confirmación con mecanismo
  explícito (`autofocus`, `tabindex="-1"`; el ancla solo desplaza) y responsive por pantalla y
  ancho; retirada la fila de «alternativa al color en impresión». (7) Retirada la recomendación
  de CLI en F01 (PI-D2); sin tarjeta CLI. (8) §8.2/PI-D5: recorrido inmediato solo de pantallas
  existentes; la P11 de B37 solo con GET y bajo decisión y riesgo del PO; el wizard espera a su
  primer corte (B41); P03 sigue pendiente, de B34. (9) Decisiones internas PI-D1…PI-D5 (sin
  consumir la D12 del kit) y ruta CSS única `src/ingesta/web/plantillas/static/estilos.css` →
  `/static/estilos.css` en el plan y B38. Las decisiones del diario anterior (D1…D5) pasan a
  llamarse PI-D1…PI-D5. Verificación: `make tablero` + `CI=1 make verificar` → 0 errores,
  2 avisos preexistentes de diarios (27-28/09, ajenos a B18), ATLAS OK. Las hijas siguen en
  Backlog, sin INICIO/RAMA/APROBADO; B34 no se ha tocado. Siguiente: Validador (ronda 2).
  ⏱ proceso: 110 min · 📖 leídos: ronda 1 de B18, plan-interfaz completo, B38-B47, ficha de rol
  Desarrollador, puertos en código (origenes, ejecuciones, carpetas, despachador, bundle,
  programador), claves de config, prompt-esqueleto-ui (B08), B15 (no-objetivos), plan-pruebas
  P09/P10 · ⚠️ fricción: `nueva-tarjeta --help` creó una tarjeta basura (B46-help) que hubo que
  borrar con su regeneración de tablero; el kit no distingue opciones de título
