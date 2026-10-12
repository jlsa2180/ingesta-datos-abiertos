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
- **Contexto:** depende de la nota B14, de la categoría de estructura de B52 y de las categorías seguras de error de B56. SUB-nucleo §CHANGE-MAP «Cambiar la sincronización o el disparo de trabajos»; SUB-catalogo §`calcular_estado_origen`; SUB-almacenamiento §CHANGE-MAP de consultas/migraciones; SUB-web §CHANGE-MAP «Nueva ruta o cambio de una existente»; API-nucleo-programador, INTF-catalogo-origenes, INTF-catalogo-ejecuciones y CONTRACT-programacion-persistente. `definicion-tecnica.md` §Modelo de datos (`estado_salud`, `ultimo_error`); R8 exige distinguir un anfitrión dormido de una fuente sana.
- **Ficheros:** `src/ingesta/catalogo/origenes.py` y puerto de salud si procede, `src/ingesta/almacenamiento/{repositorio,migraciones}.py` solo si falta evidencia persistida, `src/ingesta/nucleo/programador.py`, `src/ingesta/web/{app.py,plantillas/origenes_lista.html}`, `src/ingesta/config/{limites.py,i18n/es.py,i18n/en.py}`, `src/ingesta/composicion.py`, pruebas unitarias/integración/e2e de catálogo, programación y web; atlas afectado.
- **Criterios de aceptación:**
  1. La vista de orígenes indica última ejecución, resultado, último error y cadencia esperada de cada origen activo. Distingue `nunca_ejecutado`, saludable, fallo, pausado y retraso de ejecución, sin convertir una ausencia de ejecuciones en éxito.
  2. Un ciclo omitido o retrasado más allá de un umbral configurable queda visible tras reiniciar la aplicación; la lectura no depende de memoria ni logs. El umbral viene de `Configuracion` (NFR6), y la comprobación usa reloj inyectable.
  3. Un fallo estructural de B52 se distingue de un fallo HTTP o de configuración; el error mostrado es seguro, legible en español e inglés y enlaza al historial real, sin inventar resultados de ejecuciones abiertas.
  4. P17 cubre fallo, retraso/misfire, recuperación, pausa y reinicio; P10 sigue en verde.
- **No-objetivos:** no publicar ni enviar alertas (B54), no reprogramar automáticamente un origen fallido ni convertir la web básica en el panel avanzado de F04.
- **Cómo probar:** pruebas del puerto de salud, `uv run pytest tests/unit/test_programador.py tests/integracion/test_programador_persistente.py tests/e2e/test_historial.py tests/integracion/test_web.py tests/unit/test_i18n.py`; `make verificar test`.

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
