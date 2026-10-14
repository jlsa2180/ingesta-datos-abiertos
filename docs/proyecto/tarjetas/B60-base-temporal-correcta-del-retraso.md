# B60 — Base temporal correcta del retraso

ESTADO: Backlog
TIPO: funcionalidad
FASE: F02
PRIORIDAD: 66
CUBRE: CE2, NFR7, R8
PRUEBAS: P18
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

- **Objetivo:** Corregir la base temporal del retraso y generar sus transiciones de aviso desde la vigilancia de cadencia, sin falsos retrasos tras programar o reactivar.
- **Contexto:** depende de B54 y es independiente de B58. Recoge el criterio 4 y la parte temporal del criterio 6 del B58 original. SUB-nucleo §CHANGE-MAP de programación; SUB-catalogo §salud; API-nucleo-programador, INTF-nucleo-trabajos, INTF-catalogo-avisos y CONTRACT-programacion-persistente. B53 calcula hoy el retraso desde la última ejecución completada o `creado_en`, pero `Programador.programar()` —también usado por `reactivar()`— crea o reemplaza el trabajo desde ahora. `PuertoTrabajos` expone `intervalo()` e `ids()`; `TrabajosApscheduler` puede leer `Job.next_run_time`, respaldado por `job_programado.proxima_ejecucion`. Como el disparo de `retraso` depende de esta vigilancia de cadencia, esta tarjeta registra y recupera esa categoría; B61 prueba su recorrido junto con `fallo` y `rotura_estructural`.
- **Ficheros:** `src/ingesta/nucleo/{programador,trabajos}.py`; `src/ingesta/catalogo/origenes.py` y el consumidor que derive la salud; `src/ingesta/almacenamiento/trabajos.py` solo para exponer mediante el adaptador la próxima ejecución ya persistida; ensamblado del puerto de avisos si corresponde; `tests/unit/test_{catalogo_origenes,programador}.py`, `tests/integracion/test_programador_persistente.py` y pruebas de las transiciones de `retraso`; atlas de núcleo, catálogo, almacenamiento e interfaces/contratos afectados.
- **Criterios de aceptación:**
  1. `PuertoTrabajos` gana una consulta por id que devuelve `Job.next_run_time` como `datetime | None`; `TrabajosApscheduler` la obtiene a través de APScheduler, sin SQL, y la persistencia sigue en `job_programado.proxima_ejecucion`.
  2. La referencia de `calcular_salud` nunca es anterior al último cambio efectivo de programación tras `programar()` o `reactivar()` y se deriva de la próxima ejecución (por ejemplo, próxima menos cadencia). Una reactivación tras una pausa superior a cadencia + umbral y la activación tardía de un origen creado en pausa no aparecen `retrasado` antes de vencer la nueva ejecución esperada.
  3. Reiniciar sin cambiar el trabajo conserva la referencia y la misma evaluación temporal. No se añade migración; si la evidencia disponible no basta respetando los puertos, el Desarrollador se detiene y consulta al PO antes de ampliar el diseño.
  4. La vigilancia abre un único aviso `retraso` al cruzar el umbral, lo deduplica mientras persiste la misma transición y lo cierra una sola vez al recuperar la cadencia. Pruebas con reloj controlado cubren reactivación tras pausa larga, activación tardía y reinicio; B61 incorpora estos casos al P18 completo.
- **No-objetivos:** no cambiar el disparo de avisos por resultado de ingesta ni su aislamiento (B58); no crear la sección web ni completar P18 (B61); no añadir SQL fuera de almacenamiento, migración, canal externo, dependencia, reaviso, purga o silenciamiento; no cambiar cadencias o umbrales de `Configuracion`.
- **Cómo probar:** reloj controlado sobre programación, reactivación y salud; integración de `TrabajosApscheduler` con persistencia y reinicio; transiciones deduplicadas y recuperación de `retraso`; `uv run pytest tests/unit/test_catalogo_origenes.py tests/unit/test_programador.py tests/integracion/test_programador_persistente.py tests/integracion/test_puerto_avisos.py`; `make verificar test`. La parte temporal queda incorporada a P18 en B61.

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

- 2026-10-14 · Creada por decisión del PO al aceptar el corte de B58. Depende de B54, es
  independiente de B58 y queda en Backlog con prioridad 66.
