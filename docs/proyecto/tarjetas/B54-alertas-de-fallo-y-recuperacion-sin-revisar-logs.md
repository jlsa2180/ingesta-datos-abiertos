# B54 — Alertas de fallo y recuperación sin revisar logs

ESTADO: Backlog
TIPO: funcionalidad
FASE: F02
PRIORIDAD: 60
CUBRE: CE2, NFR5, NFR7, R1, R8
PRUEBAS: P18, P08, P10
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

- **Objetivo:** Avisar una vez de cada fallo o retraso relevante de un origen y de su recuperación, con evidencia consultable sin leer logs.
- **Contexto:** depende de B14 (estudio), B53 (núcleo de salud, Hecha) y B57 (presentación segura). SUB-nucleo §CHANGE-MAP de estados y programación; SUB-catalogo §`calcular_salud`; SUB-web §CHANGE-MAP «Nueva ruta o cambio de una existente»; SUB-almacenamiento §CHANGE-MAP de migraciones; INTF-catalogo-origenes, API-nucleo-programador, CONTRACT-programacion-persistente, CONTRACT-error-estructura y CONTRACT-sin-texto-claro-ni-telemetria. CE2 requiere alerta si falla; NFR5 prohíbe envío de datos por defecto. Tras B53, `SaludOrigen` y `RepositorioOrigenes.salud()` ya aportan salud persistente, `umbral_retraso_segundos` gobierna el retraso y `ErrorEstructura:` es el prefijo contractual. Sin embargo, `programar()`/`reactivar()` reemplazan el trabajo y calculan su próxima ejecución desde ahora, mientras B53 toma como referencia la última ejecución completada o `creado_en`: una reactivación tras una pausa larga produciría un `retrasado` y un aviso falsos si B54 no corrige la base.
- **Ficheros:** nuevo puerto y DTO de avisos en `src/ingesta/catalogo/`; implementación persistente y migración propia en `src/ingesta/almacenamiento/`; acceso de solo lectura a la próxima ejecución de `job_programado` y disparo en `src/ingesta/nucleo/{ejecutor,programador}.py`; presentación en `src/ingesta/web/`, textos en `src/ingesta/config/i18n/{es,en}.py`, ensamblado en `src/ingesta/composicion.py`, pruebas unitarias, de integración y e2e; atlas afectado. Para corregir la base de retraso se reutiliza la evidencia persistida de `job_programado.proxima_ejecucion` y no se prevé migración adicional a la propia de avisos; si esa evidencia no basta o no puede exponerse respetando los puertos actuales, la implementación se detiene y consulta al PO antes de añadir estado o una migración.
- **Criterios de aceptación:**
  1. Se adopta D2 de `estudio-changedetection.md` §6: el aviso es una entidad persistente y un puerto nuevo, con deduplicación por transición. Las categorías cerradas son `fallo`, `rotura_estructural` y `retraso`; la recuperación cierra una vez el aviso abierto y queda registrada, no es una cuarta categoría independiente. Un aviso abierto absorbe repeticiones actualizando última ocurrencia y contador; no hay reaviso mientras continúe abierto. La rotura estructural se reconoce solo con `detalle_error.startswith("ErrorEstructura:")` y la entrada vacía sigue siendo `fallo` genérico.
  2. Se adopta D3: el único canal de F02 es la entidad persistida en el plano de control y su sección web de pendientes e historial, local y sin red. Sobrevive al reinicio y enlaza la evidencia saneada de B57. Notificación de escritorio, webhook, correo y otros canales secundarios quedan fuera hasta una decisión y tarjeta posteriores; no se añade dependencia, excepción de red ni consentimiento que no se use.
  3. La base temporal que alimenta el estado `retrasado` y sus avisos nunca es anterior al último cambio efectivo de programación. Tras `programar()` o `reactivar()`, se deriva de la próxima ejecución persistida en `job_programado` (por ejemplo, próxima ejecución menos cadencia), de modo que un origen reactivado después de una pausa superior a cadencia + umbral no abre un aviso antes de vencer su nueva ejecución esperada. Se prueba tanto una reactivación tras pausa larga como la activación tardía de un origen creado en pausa. No se añade una migración para esta corrección si la evidencia existente basta; si no basta, el Desarrollador se detiene y consulta al PO.
  4. Se resuelven las preguntas 1–3, 5 y 6 de B14 así: un aviso abierto basta hasta recuperación, sin umbral de reaviso; la entidad conserva su historial sin política de purga propia en F02 y enlaza las ejecuciones como evidencia; el silenciado por origen o carpeta queda para fases posteriores; las únicas categorías son las del criterio 1; y el estado de entrega/reintento vive en la misma persistencia del aviso, sin cola ni migración separadas. Como F02 no incorpora canal secundario, el reintento queda modelado y probado con un notificador falso, sin proceso ni salida externa reales.
  5. Fallar la entrega del aviso no convierte una ingesta correcta en `error`, no pierde el aviso pendiente ni impide reintentar; no se filtran credenciales, URL con secretos ni filas de datos.
  6. P18 ejercita con fixture HTML roto la detección, categorías, deduplicación, recuperación, reactivación tras pausa larga y reinicio; P08/P10 siguen en verde.
- **No-objetivos:** no añadir reavisos, retención configurable, silenciamiento ni canales secundarios; no elegir proveedor de correo/servicio remoto, no sustituir la pantalla avanzada de F04 ni cerrar automáticamente el origen.
- **Cómo probar:** pruebas con notificador falso, `uv run pytest tests/e2e/test_ingesta_tabla_html.py tests/e2e/test_historial.py tests/integracion/test_seguridad.py tests/unit/test_i18n.py`; `make verificar test`.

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

- 2026-10-03 · En Backlog hasta incorporar la nota B14 y completar B53. Prioridad propuesta, pendiente del PO.
- 2026-10-13 · El corte de salud añade B57 como dependencia para reutilizar la presentación saneada antes de construir los avisos.
- 2026-10-13 · DoR revisada contra B53 fusionada. Incorporados el hallazgo 1 de su revisión y D2/D3 más las preguntas 1–3, 5 y 6 de B14. Sigue en Backlog hasta que B57 esté Hecha; la corrección de reactivación debe reutilizar `job_programado.proxima_ejecucion` sin migración adicional o detenerse y consultar al PO.
- 2026-10-14 · Dependencias satisfechas (B14, B53 y B57 están Hechas) y brief contrastado
  con `main`. Ya existen `SaludOrigen`, `calcular_salud`, `es_error_estructural` por
  `startswith(PREFIJO_ERROR_ESTRUCTURA)`, `detalle_error_seguro`, la migración versionada,
  `job_programado.proxima_ejecucion`, `PuertoTrabajos`, los disparos de
  `ejecutar_ingesta`/`ejecutar_ingesta_programada` y la composición web. No existen aún la
  entidad/DTO/puerto de avisos, su migración y repositorio, la consulta de próxima ejecución
  por el puerto, la deduplicación/cierre, el estado de entrega, los disparos de avisos, las
  rutas/plantillas/i18n ni P18. El alcance cruza tres flujos y no cabe con margen en una
  sesión de Desarrollador GLM 5.3 Flash —ni razonablemente en GLM 5.3 grande— de 45 min;
  permanece en Backlog hasta que el PO decida el corte propuesto en el relevo.
