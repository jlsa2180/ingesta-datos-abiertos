# B36 — Robustecer composición y cierre del programador

ESTADO: En curso
TIPO: tecnica
FASE: F01
PRIORIDAD: 12
CUBRE: —
PRUEBAS: —
RESPONSABLE: Desarrollador
MODELO: GLM 5.3 Flash
CREADA: 2026-09-27
INICIO: 2026-09-28
CIERRE: —
RAMA: fix/B36-cierre-composicion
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

- **Objetivo:** Cubrir automáticamente la raíz de composición real y hacer determinista el cierre del programador para que APScheduler no consulte un `AlmacenTrabajosSQLite` ya cerrado, dejando explícita la compatibilidad de `TestClient` con Starlette/httpx.
- **Contexto:** deuda menor trasladada de los hallazgos 2-4 de la ronda 1 de B23 y confirmada sin regresión en su ronda 2 · B22 introdujo el programador y el job store persistente; B23 añadió `ingesta.composicion`, cuyo camino real quedó sin cobertura automatizada · SUB-nucleo, SUB-almacenamiento y SUB-web · CHANGE-MAP de SUB-nucleo «Cambiar la sincronización o el disparo de trabajos», CHANGE-MAP de SUB-almacenamiento «Job store del scheduler» y FLOW-web-alta-origen · API-nucleo-programador, INTF-nucleo-trabajos, API-web-crear-app y CONTRACT-programacion-persistente · `definicion-tecnica.md` §Arquitectura, §Dependencias y §Pruebas · `LIMIT-nucleo-programador-hilo-unico` explica por qué la prueba de la composición no puede suponer que el `Programador` real funciona bajo `TestClient` sin adaptar antes la propiedad de sus conexiones · la `StarletteDeprecationWarning` procede de la cadena de pruebas FastAPI/Starlette/httpx y se tratará como criterio explícito de compatibilidad/versionado: esta tarjeta no obliga a actualizar dependencias para silenciarla
- **Ficheros:** `src/ingesta/composicion.py`; `src/ingesta/nucleo/programador.py`; `src/ingesta/almacenamiento/trabajos.py`; `tests/integracion/test_composicion.py` (nuevo); `tests/integracion/test_programador_persistente.py`; pruebas unitarias del programador si la solución cambia `PuertoTrabajos`; `pyproject.toml` y `uv.lock` solo si una investigación documentada demuestra una combinación compatible soportada y la actualización es necesaria; `docs/atlas/subsistemas/nucleo.md`; `docs/atlas/subsistemas/almacenamiento.md`; `docs/atlas/subsistemas/web.md` solo si cambia su frontera; `docs/atlas/INTERFACES.md`; `docs/atlas/CONTRATOS.md`; `docs/atlas/DEPENDENCIAS.md`; `docs/atlas/LIMITACIONES.md`; `docs/atlas/generado/`
- **Criterios de aceptación:**
  1. existe una prueba automatizada de `ingesta.composicion.construir_app` con una base de datos y directorio temporales que ejercita el montaje real de puertos, un alta válida, el listado persistido y el cierre completo, sin tráfico de red ni escritura fuera del temporal
  2. la prueba de composición no oculta `LIMIT-nucleo-programador-hilo-unico`: o bien adapta la propiedad/creación de la conexión del `Programador` para que la composición real sea segura bajo el hilo de ciclo de vida de `TestClient`, o bien inyecta únicamente el ciclo de vida del programador con un doble y documenta por qué; en ambos casos el ensamblado real restante y el orden de cierre se ejercitan, y la cobertura de `src/ingesta/composicion.py` deja de ser 0 %
  3. el cierre tiene un orden único y documentado: deja de aceptar nuevas ingestas, termina de forma definida las ya aceptadas, detiene y espera al scheduler antes de cerrar su job store y, por último, cierra el repositorio del plano de control; las operaciones repetidas de cierre son seguras o su precondición queda explícita y probada
  4. una prueba determinista reproduce la ventana heredada de B22 y demuestra su corrección: coordina el hilo del scheduler y `AlmacenTrabajosSQLite` mediante eventos/barreras o dobles controlados, nunca con `sleep`, y falla si aparece `Error getting due jobs from job store 'default': Cannot operate on a closed database` o cualquier acceso al almacén tras `shutdown`
  5. `TrabajosApscheduler.close`, `Programador.cerrar` y `AlmacenTrabajosSQLite.shutdown` respetan el protocolo de cierre de APScheduler 3.x sin cerrar la conexión del job store mientras su bucle pueda seguir consultándola; el cierre no pierde ni duplica trabajos persistidos y no deja hilos del scheduler vivos al terminar la prueba
  6. el arranque, reconciliación y disparo existentes conservan CONTRACT-programacion-persistente: un trabajo por origen activo, próxima ejecución persistida, `max_instances=1`, coalescencia y dependencias no serializadas; las pruebas existentes de B22 siguen verdes
  7. se identifica y documenta la combinación bloqueada de FastAPI, Starlette y httpx que emite `StarletteDeprecationWarning`, con referencia al punto que la origina. La decisión de esta tarjeta es seguirla como compatibilidad de la cadena de pruebas: no se actualizan dependencias solo para silenciarla; una prueba o configuración de pytest permite exclusivamente esa advertencia conocida con coincidencia precisa y hará visible un cambio o una advertencia nueva. Solo puede eliminarse dentro de B36 si la matriz soportada y el lock demuestran una sustitución directa, sin migración lateral ni degradación de cobertura
  8. ninguna prueba usa una fuente real ni esperas temporales; al terminar no quedan hilos, conexiones SQLite ni ejecutores abiertos, y `make verificar test secretos` queda verde sin nuevas advertencias no registradas
- **No-objetivos:** no añadir funcionalidad visible a la web, conectores, programación ni catálogo; no implementar edición, borrado, wizard ni más rutas; no migrar a APScheduler 4; no cambiar la garantía de ejecución aproximadamente una vez ni introducir ejecución distribuida; no resolver otras limitaciones de B23 como el destino CSV huérfano; no actualizar FastAPI, Starlette, httpx u otras dependencias a ciegas ni ampliar la tarjeta a una renovación general; no implementar B35 ni cambiar su prioridad/estado; no usar red real ni `sleep` en las pruebas
- **Cómo probar:** ejecutar la nueva prueba de composición sobre `tmp_path`, con conectores/datos locales, verificando alta, redirección/listado, persistencia y cierre sin recursos vivos; ejecutar la sonda sincronizada de carrera de cierre varias veces sin pausas y capturar logs para prohibir accesos al job store cerrado; ejecutar las pruebas unitarias/integración del programador persistente y comprobar que un reinicio conserva un único trabajo y su próxima ejecución; ejecutar la prueba focalizada de compatibilidad de `TestClient` y revisar las versiones efectivas del lock; finalmente ejecutar `make verificar test secretos` (PRUEBAS: —, mantiene P05/P09 y no crea ni completa un caso P nuevo del plan)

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
     Si no hay nada visible para el usuario, escribe "- sin cambios visibles". -->

- Añadido: …
- Impacto en comportamiento: …
- Atlas actualizado: generado · subsistemas/… · INTERFACES API-… · CONTRATOS … · ninguno

## Notas

<!-- Diario breve con fecha: qué avancé · qué bloquea · qué sigue. -->

- 2026-09-27 · DoR completado a partir de la deuda menor trasladada por las dos rondas de B23. Queda Listo: B22 y B23 ya están Hecho, no tiene dependencias pendientes y el WIP pasa a 2/5 junto con B35. Prioridad 12 propuesta, inmediatamente después de B35 (11), porque elimina una carrera real de cierre y cubre el entrypoint de producción sin desplazar el ajuste de seguridad ya preparado. La advertencia Starlette/httpx queda deliberadamente como criterio de compatibilidad/versionado, no como autorización para actualizar dependencias sin evidencia. Sigue: ratificación de prioridad y autorización del PO al Desarrollador.
  ⏱ proceso: 14 min · 📖 leídos: ESTADO, rol Coordinador, B23 rondas 1/2 y notas, B22, plan de pruebas P05/P09, definición técnica, atlas INDEX/SUB-nucleo/SUB-almacenamiento/SUB-web/INTERFACES/CONTRATOS/DEPENDENCIAS/LIMITACIONES, `composicion.py`, `programador.py`, `trabajos.py`, `pyproject.toml` y versiones del lock · ⚠️ fricción: `TestClient` cambia el hilo del ciclo de vida y no puede usarse como si reprodujera uvicorn; la tarjeta exige declarar qué parte es real y qué parte es doble, además de una sonda determinista separada para la carrera
- 2026-09-27 · El PO ratifica la prioridad 12 y ordena que B36 se implemente después de B35. Permanece Listo hasta completar o relevar B35.
