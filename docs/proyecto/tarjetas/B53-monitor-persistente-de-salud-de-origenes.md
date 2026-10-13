# B53 — Monitor persistente de salud de orígenes

ESTADO: Backlog
TIPO: funcionalidad
FASE: F02
PRIORIDAD: 50
CUBRE: CE2, NFR7, R1, R8
PRUEBAS: P17, P10
RESPONSABLE: Desarrollador
MODELO: —
CREADA: 2026-10-03
INICIO: —
CIERRE: —
RAMA: —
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
APROBADO: PO · AAAA-MM-DD   (SOLO el PO, en un commit suyo: make verificar comprueba el autor.
             El Validador no aprueba: da VISTO BUENO en §Revisión)
VERSION: la rellena `make release`
-->

## Brief

- **Objetivo:** Mostrar una salud fiable por origen, incluidos fallos y ejecuciones programadas omitidas, a partir de evidencia persistida.
- **Contexto:** depende de B14, B52 y B56, ya Hechas. SUB-catalogo §`calcular_estado_origen`; SUB-nucleo §CHANGE-MAP «Cambiar la sincronización o el disparo de trabajos»; SUB-almacenamiento §CHANGE-MAP de consultas (no de migraciones para este alcance); SUB-web §CHANGE-MAP «Nueva ruta o cambio de una existente»; API-nucleo-programador, INTF-catalogo-origenes, INTF-catalogo-ejecuciones y CONTRACT-programacion-persistente. El código actual ya persiste `origen.creado_en`, `programacion_activa` y `frecuencia`; cada ejecución conserva inicio, fin, resultado y `detalle_error`; `job_programado` conserva la próxima ejecución. `RepositorioOrigenes` solo expone hoy el estado resumido de la última ejecución completada. Falta derivar/exponer última ejecución, error seguro, cadencia y retraso. `definicion-tecnica.md` §Modelo de datos (`estado_salud`, `ultimo_error`) y R8 exigen distinguir un anfitrión dormido de una fuente sana.
- **Ficheros:** `src/ingesta/catalogo/{origenes,ejecuciones,__init__}.py`; `src/ingesta/almacenamiento/{puerto_origenes,puerto_ejecuciones,repositorio}.py` solo para ampliar consultas sobre evidencia existente (**sin migración prevista**); `src/ingesta/config/{limites,__init__,i18n/es,i18n/en}.py`; `src/ingesta/web/{app.py,plantillas/origenes_lista.html}`; `src/ingesta/composicion.py` solo si el puerto necesita reloj/configuración inyectados; pruebas `tests/unit/test_catalogo_origenes.py`, `tests/unit/test_configuracion.py`, `tests/integracion/{test_puerto_ejecuciones,test_web}.py` y `tests/e2e/test_historial.py`; atlas afectado. `nucleo/programador.py` se inspecciona para respetar su contrato, pero no se modifica salvo que una prueba demuestre que la evidencia persistida es insuficiente; en ese caso, detener y consultar antes de añadir migración.
- **Criterios de aceptación:**
  1. La vista de orígenes indica inicio y resultado de la última ejecución completada, último error, frecuencia configurada y cadencia esperada. Distingue `nunca_ejecutado`, `ok`, `ok_con_cambios`, `error`, `pausado` y `retrasado`; una ejecución abierta no sustituye ni completa la última evidencia y la ausencia de ejecuciones nunca equivale a éxito.
  2. Se adopta D1 de `estudio-changedetection.md` §6: para un origen activo, el retraso se deriva con reloj inyectable de la evidencia persistida (última ejecución completada; `creado_en` si nunca se ejecutó), la frecuencia del origen y una clave nueva `umbral_retraso_segundos` de `Configuracion`. Es distinta de `misfire_gracia_segundos`, que solo gobierna el margen del disparo de APScheduler. El estado se reproduce tras cerrar y reabrir la aplicación, sin memoria ni logs y sin migración nueva; si la evidencia actual no basta, la implementación se detiene y solicita al PO una tarjeta de migración.
  3. Se adopta como contrato de F02 el prefijo exacto `ErrorEstructura:` al inicio de `detalle_error`, generado por `_cerrar_en_error` a partir de `ErrorEstructura`; B53 y B54 lo consumen con `startswith("ErrorEstructura:")`, nunca por subcadenas. Renombrar la clase o cambiar ese formato exige actualizar el contrato y sus consumidores. Una tabla que conserva la cabecera y pierde todas las filas **no** cuenta como cambio de estructura: conserva el error genérico de entrada vacía y no recibe esa categoría.
  4. Antes de presentar `detalle_error`, la capa de catálogo produce un texto seguro: elimina usuario/contraseña y query/fragmento de toda URL, incluida una URL incrustada en el mensaje, sin modificar la evidencia persistida. Una prueba usa un error realista de `json_api` con `?token=secreto` y demuestra que ni `token` ni `secreto` aparecen en HTML, mientras se conserva una causa legible en español e inglés y el enlace al historial real.
  5. P17 cubre fallo HTTP, fallo estructural por prefijo, entrada vacía no estructural, retraso/misfire, recuperación, pausa y reinicio con reloj controlado; P10 sigue en verde.
- **No-objetivos:** no publicar ni enviar alertas (B54); no resolver D2/D3 ni las preguntas 1-3 y 5-6 de B14, que pertenecen al modelo/canal de avisos de B54; no reprogramar automáticamente un origen fallido; no convertir la web básica en el panel avanzado de F04; no guardar una columna de categoría ni modificar el detalle histórico persistido.
- **Cómo probar:** `uv run pytest tests/unit/test_catalogo_origenes.py tests/unit/test_configuracion.py tests/integracion/test_puerto_ejecuciones.py tests/integracion/test_web.py tests/e2e/test_historial.py`; `make verificar test`.

## Revisión

<!-- Plantilla C (la rellena el Validador). Una ronda = un bloque; si hay CAMBIOS, la siguiente ronda AÑADE otro bloque
     debajo (no se borra el anterior): así se mide el retrabajo. -->

```text
Ronda 1 · Revisor: <rol · quién>   Modo: ligera | completa   Commit/rama revisada: …
Verificación: make verificar test → verde | rojo
Criterios de la tarjeta: cumplidos | falta X
Checklist de lineamientos: ✓ 1-8 | hallazgo en N
Hallazgos: 1. (BLOQUEANTE|menor) … | Ninguno
Veredicto: pendiente | VISTO BUENO | CAMBIOS   (el Validador nunca escribe APROBADO: eso es del PO)
```

## Cambios

<!-- Lo que irá al CHANGELOG al publicar (make release). Tipos: Añadido, Cambiado, Corregido, Eliminado, Seguridad.
     Si no hay nada visible para el usuario, escribe "- sin cambios visibles".
     Una entrada puede ocupar varios renglones: sangra los de continuación; terminan en la siguiente viñeta,
     encabezado o línea en blanco (make release y make fe-erratas los leen completos). -->

- Añadido: …
- Impacto en comportamiento: …
- Atlas actualizado: generado · subsistemas/… · INTERFACES API-… · CONTRATOS … · ninguno

## Notas

<!-- Diario breve con fecha: qué avancé · qué bloquea · qué sigue. -->

- 2026-10-03 · En Backlog hasta cerrar B14 y concretar su decisión sobre monitor. Prioridad propuesta, pendiente del PO.
- 2026-10-12 · El corte de B51 añade B56 como dependencia para disponer de categorías seguras de error antes de construir la salud persistente.
- 2026-10-13 · Contraste con `main`: no se prevé migración. Ya existen la programación y fecha de alta del origen, el historial de ejecuciones con error y el trabajo con próxima ejecución; falta el DTO/cálculo de salud, el umbral, el saneado y la presentación. Decisiones incorporadas: D1 se adopta con clave propia; `ErrorEstructura:` es señal contractual por prefijo exacto; una tabla sin filas no es rotura estructural; la URL/query se sanea al presentar, con prueba de token. D2/D3 y las preguntas de avisos quedan para B54.
- 2026-10-13 · **Estimación:** el alcance cruza catálogo, almacenamiento, configuración, web/i18n, composición, atlas y P17; no cabe con margen en una sesión de Desarrollador GLM 5.3 Flash de 45 min. Se deja en Backlog para que el PO decida este corte: (1) conservar B53 para el núcleo de salud —DTO y cálculo puro, clave `umbral_retraso_segundos`, ampliación de `RepositorioOrigenes` sobre datos existentes, reloj/configuración inyectados y pruebas unitarias/integración, sin web—; (2) crear con el siguiente ID de `make ids` una tarjeta dependiente de B53 para presentación segura —saneado de URL/query, web, i18n es/en, composición y P17 e2e/reinicio—. La primera tocaría `catalogo/origenes.py`, `almacenamiento/puerto_origenes.py`, `config/{limites,__init__}.py`, composición solo para inyección y sus pruebas; la segunda, `catalogo/ejecuciones.py` si aloja el saneado, `web/{app.py,plantillas/origenes_lista.html}`, i18n, composición y pruebas web/e2e. Ambas actualizan atlas; la segunda depende de la primera y B54 depende de ambas.
