# B61 — Sección web de avisos y P18

ESTADO: Backlog
TIPO: funcionalidad
FASE: F02
PRIORIDAD: 67
CUBRE: CE2, NFR2, NFR5, NFR7, R1, R8
PRUEBAS: P18, P08, P10
RESPONSABLE: Desarrollador
MODELO: —
CREADA: 2026-10-14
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

- **Objetivo:** Presentar los avisos persistidos de forma segura en la web local y acreditar P18 completo de extremo a extremo.
- **Contexto:** depende de B58 y B60. Recoge los criterios 3 y 6 del B58 original. Adopta D3 de B14: el canal de F02 es la entidad persistida más su web local, sin red ni dependencias nuevas. SUB-web §CHANGE-MAP «Nueva ruta o cambio de una existente» y «Texto visible nuevo o cambiado»; SUB-catalogo §salud y saneado; SUB-config §CHANGE-MAP de i18n; INTF-catalogo-avisos, API-web-rutas-origenes, API-web-rutas-ejecuciones, CONTRACT-error-estructura y CONTRACT-sin-texto-claro-ni-telemetria. B57 ya aplica `detalle_error_seguro` al listado de orígenes y al historial/detalle de ejecuciones. B58 aporta las transiciones por resultado e aislamiento de fallos; B60 aporta la base temporal y las transiciones de `retraso`.
- **Ficheros:** firma y rutas de `src/ingesta/web/app.py`; nueva plantilla de avisos y navegación correspondiente; textos de `src/ingesta/config/i18n/{es,en}.py`; composición con `PuertoAvisos` inyectado; `tests/integracion/test_{web,seguridad}.py`, `tests/unit/test_i18n.py` y pruebas e2e de P18 con fixture HTML alterada y reloj controlado; atlas web, catálogo, config e interfaces/contratos afectados.
- **Criterios de aceptación:**
  1. La sección web local, montada por `crear_app` con `PuertoAvisos` inyectado, ofrece rutas y plantilla para pendientes e historial persistido, incluida la ausencia de avisos, y sobrevive al reinicio.
  2. Cada `ejecucion_id` existente enlaza al detalle de `GET /origenes/{origen_id}/ejecuciones/{ejecucion_id}`; una evidencia ausente o perteneciente a otro origen responde 404 sin revelar esa pertenencia.
  3. Todo texto visible nuevo usa los catálogos i18n es/en y todo detalle pasa de nuevo por `detalle_error_seguro` al presentarse. HTML, DTO y enlaces no exponen credenciales, URL con secretos ni filas de datos; P08 y P10 siguen en verde.
  4. P18, con fixture HTML alterada y reloj controlado, prueba de extremo a extremo `fallo`, `rotura_estructural` y `retraso`; deduplicación durante la misma transición; recuperación con cierre único; reactivación tras pausa larga; activación tardía; aislamiento ante persistencia de avisos bloqueada; y persistencia tras reiniciar.
- **No-objetivos:** no redefinir las reglas de disparo ni el aislamiento de B58; no redefinir la referencia temporal o vigilancia de B60; no cambiar la entidad, migración o semántica de B54; no añadir notificación de escritorio, webhook, correo, cola, proceso externo, red, dependencia, reaviso, purga, silenciamiento ni tope/cadencia de entrega; no sustituir el panel avanzado de F04 ni cerrar automáticamente un origen.
- **Cómo probar:** integración web en es/en para pendientes, historial, ausencia, enlaces válidos y 404 cruzado; regresiones de saneado y reinicio; P18 e2e con fixture alterada, reloj controlado, SQLite real y dobles que bloqueen persistencia; `uv run pytest tests/integracion/test_web.py tests/integracion/test_seguridad.py tests/unit/test_i18n.py tests/e2e/test_ingesta_tabla_html.py tests/e2e/test_historial.py`; `make verificar test`, con P08 y P10 en verde.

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

- 2026-10-14 · Creada por decisión del PO al aceptar el corte de B58. Depende de B58 y B60,
  conserva la presentación segura y P18 completo, y queda en Backlog con prioridad 67.
- 2026-10-26 · Observaciones trasladadas de la ronda 1 de B58, sin cambiar los criterios:
  `NotificadorSilencioso` marca el aviso como `entregado` sin producir salida alguna, por
  lo que la web NO puede presentar `estado_entrega` como «visto por el usuario». Además,
  los hallazgos 1 y 2 detectaron combinaciones parametrizadas que podían pasar en vacío
  porque el hilo o el doble absorbían la excepción o el método roto no era alcanzado;
  B61/P18 debe afirmar explícitamente que cada método que se rompe fue invocado.
- 2026-10-26 · Nota trasladada del hallazgo 4 de la ronda 1 de B60, sin cambiar los
  criterios: la vigilancia solo corre al pedir `salud()`; por tanto, el aviso `retraso`
  se abre al mirar el panel y no exactamente al cruzar el umbral. B61/P18 debe presentar
  y acreditar esta semántica de la vista local.
