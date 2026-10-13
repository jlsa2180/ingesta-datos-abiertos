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
- **Contexto:** depende de B14 (canal recomendado), B53 (núcleo de salud) y B57 (presentación segura). SUB-nucleo §CHANGE-MAP de estados y programación; SUB-catalogo §`calcular_estado_origen`; SUB-web §CHANGE-MAP «Nueva ruta o cambio de una existente»; SUB-almacenamiento §CHANGE-MAP de migraciones; CONTRACT-programacion-persistente y CONTRACT-sin-texto-claro-ni-telemetria. CE2 requiere alerta si falla; NFR5 prohíbe envío de datos por defecto.
- **Ficheros:** nuevo puerto/evento de avisos en `src/ingesta/catalogo/` o `src/ingesta/nucleo/`, implementación persistente en `src/ingesta/almacenamiento/`, disparo en `src/ingesta/nucleo/{ejecutor,programador}.py`, presentación en `src/ingesta/web/`, textos en `src/ingesta/config/i18n/{es,en}.py`, ensamblado en `src/ingesta/composicion.py`, pruebas de integración/e2e; atlas afectado. El canal concreto se fija al incorporar la conclusión de B14 al brief antes de pasar a Listo.
- **Criterios de aceptación:**
  1. El primer fallo, la rotura estructural y el retraso de cadencia generan un aviso persistente por origen con categoría, hora y enlace a la evidencia; repetir el mismo estado no produce una avalancha. La recuperación genera un cierre o aviso de recuperación una sola vez.
  2. El usuario recibe el aviso por el canal local elegido tras B14 sin consultar logs; la web permite ver avisos pendientes y su historial tras reiniciar. Si se habilita algún canal saliente, requiere configuración y consentimiento explícitos y viene desactivado por defecto.
  3. Fallar la entrega del aviso no convierte una ingesta correcta en `error`, ni impide guardar el aviso para reintento de entrega; no se filtran credenciales, URL con secretos ni filas de datos.
  4. P18 ejercita con fixture HTML roto la detección, aviso, deduplicación, recuperación y reinicio; P08/P10 siguen en verde.
- **No-objetivos:** no elegir proveedor de correo/servicio remoto por defecto, no sustituir la pantalla avanzada de F04 ni cerrar automáticamente el origen.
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
