# B58 — Disparo y presentación de avisos

ESTADO: Backlog
TIPO: funcionalidad
FASE: F02
PRIORIDAD: 65
CUBRE: CE2, NFR5, NFR7, R1, R8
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

- **Objetivo:** Disparar el núcleo de avisos de B54 desde las ingestas manuales y programadas, corregir la base del retraso y presentar pendientes e historial en la web local con evidencia saneada.
- **Contexto:** segunda mitad del corte de B54 aceptado por el PO el 2026-10-14; depende de B54 y permanece en Backlog hasta que esté Hecha. Adopta D3 de B14: el único canal de F02 es la entidad persistida más su web local, sin red ni dependencias nuevas. SUB-nucleo §CHANGE-MAP de ejecución y programación; SUB-web §CHANGE-MAP «Nueva ruta o cambio de una existente» y «Texto visible nuevo o cambiado»; SUB-catalogo §salud y saneado; API-nucleo-ejecutar-ingesta, API-nucleo-programador, INTF-nucleo-trabajos, CONTRACT-programacion-persistente, CONTRACT-error-estructura y CONTRACT-sin-texto-claro-ni-telemetria. B53 calcula hoy el retraso desde la última ejecución completada o `creado_en`, mientras `programar()`/`reactivar()` reemplazan el trabajo desde ahora; una pausa larga puede producir un retraso falso. B57 aporta `detalle_error_seguro`, que debe usarse antes de presentar cualquier error.
- **Ficheros:** `src/ingesta/nucleo/{ejecutor,programador,trabajos}.py`; adaptador de trabajos en `src/ingesta/almacenamiento/trabajos.py` solo para exponer por el puerto la próxima ejecución ya persistida; consumo del puerto/DTO de B54 y ensamblado en `src/ingesta/composicion.py`; rutas y plantillas de avisos en `src/ingesta/web/`; textos en `src/ingesta/config/i18n/{es,en}.py`; pruebas unitarias del programador, integración de ejecutor/programador/web y `tests/e2e/test_ingesta_tabla_html.py`/`test_historial.py`; atlas afectado. No se prevé migración: se reutiliza `job_programado.proxima_ejecucion`.
- **Criterios de aceptación:**
  1. Se dispara la transición de aviso de B54 tanto desde `ejecutar_ingesta` como desde `ejecutar_ingesta_programada`, sin duplicar la regla entre ambos caminos: `fallo`, `rotura_estructural` solo cuando `detalle_error.startswith("ErrorEstructura:")`, `retraso` y recuperación llegan al repositorio persistente. Fallar la entrega modelada no cambia una ingesta correcta a `error`, y una recuperación cierra una sola vez el aviso abierto.
  2. La sección web local muestra avisos pendientes e historial persistido, sobrevive al reinicio y enlaza la evidencia de ejecución. Todo texto visible nuevo usa los catálogos i18n es/en y todo `detalle_error` pasa por `detalle_error_seguro`; ni HTML, DTO de presentación ni enlace exponen credenciales, URL con secretos o filas de datos.
  3. La base temporal que alimenta `retrasado` y sus avisos nunca es anterior al último cambio efectivo de programación. Tras `programar()` o `reactivar()`, se deriva de `job_programado.proxima_ejecucion` expuesta por `PuertoTrabajos` (por ejemplo, próxima ejecución menos cadencia), de modo que una reactivación tras una pausa superior a cadencia + umbral y la activación tardía de un origen creado en pausa no avisan antes de vencer su nueva ejecución esperada. No se añade migración; si la evidencia existente no basta o no puede exponerse respetando los puertos actuales, el Desarrollador se detiene y consulta al PO antes de añadir estado o una migración.
  4. P18, con fixture HTML roto y reloj controlado, prueba de extremo a extremo detección, las tres categorías, deduplicación durante la misma transición, recuperación con cierre único, reactivación tras pausa larga, activación tardía y persistencia tras reiniciar. P08 y P10 siguen en verde.
- **No-objetivos:** no cambiar la entidad, migración ni semántica de deduplicación/entrega de B54 salvo un defecto demostrado; no añadir notificación de escritorio, webhook, correo, cola, proceso externo, red, dependencia, reaviso, purga o silenciamiento; no crear una migración para la corrección temporal sin detenerse y consultar al PO; no sustituir el panel avanzado de F04 ni cerrar automáticamente un origen.
- **Cómo probar:** `uv run pytest tests/unit/test_programador.py tests/integracion/test_programador_persistente.py tests/integracion/test_web.py tests/e2e/test_ingesta_tabla_html.py tests/e2e/test_historial.py tests/integracion/test_seguridad.py tests/unit/test_i18n.py`; ejecutar P18 con fixture rota, reloj y reinicio reales de SQLite, comprobar ambos idiomas y `detalle_error_seguro`; `make verificar test` y confirmar P08/P10 en verde.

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

- 2026-10-14 · Creada por decisión del PO al aceptar el corte de B54. Depende de B54 y
  permanece en Backlog; pasará a Listo cuando B54 esté Hecha.
