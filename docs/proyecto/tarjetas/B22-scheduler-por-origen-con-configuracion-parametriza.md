# B22 — Scheduler por origen con configuración parametrizable

ESTADO: Hecho
TIPO: funcionalidad
FASE: F01
PRIORIDAD: 7
CUBRE: O1, NFR6
PRUEBAS: P09
RESPONSABLE: Desarrollador
MODELO: GLM 5.3 Flash
CREADA: 2026-09-21
INICIO: 2026-09-24
CIERRE: 2026-09-24
RAMA: feat/B22-scheduler-por-origen
BLOQUEO: —
APROBADO: PO · 2026-09-24
VERSION: v0.0.1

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

- **Objetivo:** Programar la ingesta independiente de cada origen activo según su frecuencia, respetando los límites de `Configuracion`
- **Contexto:** depende de B19, B20 y B21; integra los conectores disponibles de B09 y B13 mediante una factoría inyectada, sin depender de sus clases concretas · SUB-nucleo, SUB-config y SUB-almacenamiento · API-nucleo-ejecutar-ingesta · D2 · APScheduler 3.x con trabajos persistidos en la SQLite interna · `definicion-tecnica.md` §Arquitectura y §Modelo de datos (`Origen.programacion_activa`, `Origen.frecuencia`, `Configuracion.frecuencia_minima/frecuencia_maxima`) · NFR6 · P09. El catálogo de orígenes es la fuente de verdad y el arranque reconcilia el job store contra él
- **Ficheros:** `src/ingesta/nucleo/programador.py`; `src/ingesta/config/` (tipos, lectura y validación de límites, sin SQL); `src/ingesta/almacenamiento/_catalogo.py` y `repositorio.py` si hacen falta consultas/actualización de programación; `src/ingesta/almacenamiento/migraciones.py` solo para el job store o esquema nuevo, nunca para editar una migración aplicada; `pyproject.toml` y `uv.lock` si el job store persistente requiere el extra SQLAlchemy de APScheduler; `tests/unit/test_configuracion.py`; `tests/unit/test_programador.py`; `tests/integracion/test_programador.py`; `docs/atlas/subsistemas/nucleo.md`; nueva `docs/atlas/subsistemas/config.md`; `docs/atlas/subsistemas/almacenamiento.md`; `docs/atlas/INTERFACES.md`; `docs/atlas/CONTRATOS.md`; `docs/atlas/DEPENDENCIAS.md`; `docs/atlas/generado/`
- **Criterios de aceptación:**
  1. la frecuencia canónica de `Origen.frecuencia`, `frecuencia_minima` y `frecuencia_maxima` es un intervalo entero positivo expresado en segundos como texto decimal; `config` lo convierte a un tipo de dominio y rechaza ausentes, booleanos, decimales, cero, negativos y `minimo > maximo` con errores que nombran la clave. No hay valores por defecto ni límites en duro
  2. crear o modificar la programación valida primero el intervalo contra los límites vigentes, inclusivos, y confirma el estado del origen y su trabajo de forma recuperable: si falla el job store, el catálogo no anuncia una programación que no pueda reconciliarse; se documenta el orden/compensación entre ambas persistencias
  3. cada origen con `programacion_activa=true` tiene exactamente un trabajo persistido con id estable derivado exclusivamente de `origen_id` (`ingesta:<id>`); crear, cambiar frecuencia, pausar, reactivar o eliminar un origen crea/reemplaza, reprograma, retira, restaura o elimina el trabajo de manera idempotente y sin duplicados
  4. al arrancar, antes de aceptar disparos, el programador registra sus dependencias de ejecución y reconcilia el job store con todos los orígenes: crea ausentes, actualiza frecuencias distintas y elimina huérfanos/inactivos. Reiniciar sobre la misma SQLite conserva la próxima ejecución cuando la definición no cambió y no ejecuta dos veces por el mero reinicio
  5. los trabajos persistidos usan una función invocable por ruta de importación y argumentos serializables primitivos (como `origen_id`), nunca `Repositorio`, conexiones, clientes HTTP, fuentes ni cierres; la composición reconstruye/inyecta repositorio, factoría de fuentes y destinos en cada proceso antes de iniciar el scheduler
  6. al vencer un trabajo se resuelve el origen vigente, su conector y su destino y se invoca exactamente una vez `ejecutar_ingesta(..., tipo="programada")`; `max_instances=1` por origen evita solapamientos y los vencimientos acumulados se coalescen en una ejecución, sin prometer recuperación exactamente-una-vez ante caída del proceso
  7. una ingesta que termina en `error` o una excepción al resolver un origen no elimina su trabajo ni cancela/retrasa los demás; el error queda registrado como `Ejecucion` cuando ya existe origen y puede abrirse la ejecución, y los fallos previos se comunican por el mecanismo de eventos/log de APScheduler sin secretos
  8. P09 prueba que cambiar `frecuencia_minima`, `frecuencia_maxima` y `tamano_maximo_fuente` en `Configuracion` cambia el rechazo/aceptación y el límite inyectado en `FuenteArchivo` sin tocar código; se verifican ambos extremos inclusivos y valores inmediatamente fuera
  9. la lógica de sincronización y disparo depende de puertos inyectables para scheduler y reloj: los tests avanzan un reloj falso y disparan jobs determinísticamente, sin `sleep`; una prueba de integración separada abre, cierra y reabre el job store SQLite real para comprobar persistencia, reconciliación, unicidad y aislamiento
- **No-objetivos:** no cola concurrente, reparto entre procesos, ejecución distribuida, elección de líder ni garantía exactamente-una-vez tras una caída (F03); no implementar conectores nuevos ni la lógica de ingesta de B20; no UI; no cron arbitrario ni zonas horarias por origen (solo intervalos); no fijar frecuencias, tamaños, `misfire_grace_time` u otros umbrales de producto en duro; no migrar a APScheduler 4
- **Cómo probar:** `make test` completo; `tests/unit/test_configuracion.py` para P09 y parsing/límites; `tests/unit/test_programador.py` con scheduler/reloj falsos, sin esperas; `tests/integracion/test_programador.py` reinicia sobre una SQLite temporal y comprueba jobs estables, reconciliación, pausa/reactivación, cambio de frecuencia, huérfanos, coalescencia, `max_instances=1`, despacho `tipo="programada"` y aislamiento de fallos; `make verificar` para contratos, dependencias y atlas

## Revisión

<!-- Plantilla C (la rellena el Validador). Una ronda = un bloque; si hay CAMBIOS, la siguiente ronda AÑADE otro bloque
     debajo (no se borra el anterior): así se mide el retrabajo. -->

```
Ronda 1 · Revisor: Validador · Claude Sonnet 5   Modo: completa   Commit/rama revisada: 1f026bc · feat/B22-scheduler-por-origen (main...HEAD)
Verificación: make verificar test → verde (0 errores, 4 avisos ajenos a B22; atlas OK; 277 pruebas, cobertura 97 %; sin `sleep` en las pruebas de B22)
Criterios de la tarjeta: falta parte del 8 (los demás cumplidos: 1-7 y 9)
  1 ✓ config/limites.py rechaza ausentes, bool, decimales, 0, negativos, minimo>maximo nombrando la clave; sin defaults.
  2 ✓ valida antes de escribir; catálogo→job store con compensación (probada en programar y pausar); orden documentado.
  3 ✓ id `ingesta:<origen_id>`, replace_existing, ajuste idempotente. Eliminar origen: no existe API en Repositorio; lo cubre la reconciliación de huérfanos (nota para B23).
  4 ✓ start(paused) → sincronizar → resume; los trabajos sin cambio conservan próxima ejecución (probado con SQLite real reabierta).
  5 ✓ func por ruta + kwargs primitivos (`clave_dependencias`, `origen_id`); comprobado tras reconstruir desde el store.
  6 ✓ max_instances=1, coalesce=True y misfire de Configuracion comprobados sobre el trabajo real; despacho `tipo="programada"` una vez.
  7 ✓ fallo de factoría → Ejecucion `error` vía FuentePerezosa; origen inexistente sube al scheduler; el trabajo no se retira.
  8 ✗ ver hallazgo 1.
  9 ✓ puertos inyectables y reloj falso; integración con store SQLite real, abierto/cerrado/reabierto.
Checklist de lineamientos: ✓ 1-8 (arquitectura respetada: SQL solo en almacenamiento, `nucleo` sin SQL/HTTP; migración 3 nueva sin editar las aplicadas; pickle solo de primitivos)
Hallazgos:
 1. (BLOQUEANTE) Criterio 8 / P09 no probado para `tamano_maximo_fuente`: `test_tamano_maximo_fuente_cambia_el_limite_inyectado_en_fuente_archivo`
    (tests/unit/test_configuracion.py) solo compara el atributo privado `fuente._tamano_maximo` con el valor leído; no comprueba
    que FuenteArchivo acepte un tamaño igual al límite y rechace límite+1, ni que al cambiar la clave cambie ese rechazo/aceptación.
    El criterio pide «cambia el rechazo/aceptación» y «ambos extremos inclusivos y valores inmediatamente fuera»; para la frecuencia sí
    está (test_lee_los_dos_limites…). Añadir una prueba de comportamiento sin red (fixture o fichero local) de FuenteArchivo con
    límite N: N bytes → acepta, N+1 → rechaza, y tras cambiar la clave a otro valor el corte se mueve.
 2. (menor) La prueba de coalescencia en test_programador.py es tautológica: `TrabajosFalsos.disparar` coalesce por construcción.
    El criterio 6 queda cubierto por la aserción `job.coalesce is True` sobre el trabajo real; conviene retirar o renombrar la
    prueba fake para que no aparente cubrir coalescencia.
 3. (menor) trabajos.py al 88 %: sin probar `update_job`, `remove_all_jobs` ni la limpieza de trabajos irrecuperables (borra filas;
    merece una prueba con un `estado` corrupto en `job_programado`).
 4. (menor) `Programador.iniciar`: si `sincronizar` lanza (p. ej. `frecuencia_minima` ausente, NFR6), el puerto ya quedó arrancado
    en pausa y no se cierra. Cerrar en el `except` y relanzar.
 5. (menor) `_compensar` puede enmascarar la excepción original si la propia restauración falla; usar `raise … from` / registrar ambas.
 6. (menor) La clave `misfire_gracia_segundos` es nueva en Configuracion y no figura en `definicion-tecnica.md` §Modelo de datos
    (fichero no editable por el Desarrollador: nota para el Coordinador/PO). Sin cambio en B22.
 7. (nota para B23) La composición debe leer `leer_misfire_gracia`/`leer_tamano_maximo_fuente`, registrar dependencias y elegir
    cuándo se crea el AlmacenTrabajosSQLite; y decidir si `ejecutar_ingesta_programada` debe omitir orígenes pausados en carrera.
Veredicto: CAMBIOS
```

```
Corrección tras ronda 1 · Desarrollador · Claude Sonnet 5   (rama feat/B22-scheduler-por-origen)
 1. Corregido: tests/unit/test_configuracion.py prueba ahora el comportamiento de FuenteArchivo sin red (respx): N bytes acepta,
    N+1 lanza ErrorTamano, y al cambiar `tamano_maximo_fuente` en Configuracion el corte se mueve (1025 pasa a aceptarse; 2049 se rechaza).
 2. Corregido: la prueba con TrabajosFalsos ya no dice cubrir la coalescencia; el criterio 6 la cubre `job.coalesce is True` sobre el trabajo real.
 3. Corregido: prueba de integración de `update_job`, `remove_all_jobs` y borrado de trabajos irrecuperables (estado corrupto).
 4. Corregido: `Programador.iniciar` cierra el puerto si la reconciliación falla y relanza el error (con prueba).
 5. Corregido: `_compensar` registra su propio fallo y deja subir el error original del job store (con prueba).
 6. No aplicado (corresponde al Coordinador): `misfire_gracia_segundos` en definicion-tecnica.md §Modelo de datos.
 7. Nota para B23: leer `leer_misfire_gracia`/`leer_tamano_maximo_fuente`, registrar dependencias, crear el AlmacenTrabajosSQLite y decidir
    si `ejecutar_ingesta_programada` omite orígenes pausados en carrera.
```

```
Ronda 2 · Revisor: Validador · Claude Sonnet 5   Modo: completa   Commit revisado: 64058be · feat/B22-scheduler-por-origen (diff 38ff9bc..64058be)
Verificación: make verificar test → verde (exit 0; 0 errores, 4 avisos ajenos a B22; atlas OK; 280 pruebas, cobertura 97 %)
Criterios de la tarjeta: 1-9 cumplidos (el 8 queda cerrado con el hallazgo 1 de la ronda 1)
Ronda 1, punto por punto:
 1 ✓ (era BLOQUEANTE) test_tamano_maximo_fuente_de_configuracion_mueve_el_corte_de_fuente_archivo prueba comportamiento real de FuenteArchivo
    con respx (sin red): N bytes acepta, N+1 lanza ErrorTamano; al cambiar solo la clave a 2048 se acepta 1025 y 2048 y se rechaza 2049.
    Ya no toca atributos privados. Reproducido: pasa.
 2 ✓ La prueba con TrabajosFalsos ya no afirma cubrir coalescencia; el criterio 6 se apoya en `job.coalesce is True` del trabajo real.
 3 ✓ Nueva prueba de integración: update_job (vía job.modify), limpieza de estado corrupto (fila borrada) y remove_all_jobs; trabajos.py 97 %.
 4 ✓ iniciar() cierra el puerto y relanza si la reconciliación falla; prueba con frecuencia_minima ausente (iniciado/reanudado False).
 5 ✓ _compensar registra su propio fallo y deja subir el error original del job store; prueba con caplog.
 6 Sin cambio, correcto: nota para el Coordinador (misfire_gracia_segundos en definicion-tecnica.md §Modelo de datos).
 7 Sin cambio: nota para B23.
Checklist de lineamientos: ✓ 1-8 (el diff solo toca nucleo/programador.py, pruebas y tarjeta; reglas de arquitectura intactas)
Hallazgos nuevos: ninguno.
Veredicto: VISTO BUENO
```

## Cambios

<!-- Lo que irá al CHANGELOG al publicar (make release). Tipos: Añadido, Cambiado, Corregido, Eliminado, Seguridad.
     Si no hay nada visible para el usuario, escribe "- sin cambios visibles". -->

- Añadido: subsistema `config` (`src/ingesta/config/limites.py`): convierte los valores de la entidad `Configuracion` a tipos de dominio y valida la forma canónica de los intervalos —entero positivo en segundos como texto decimal— rechazando ausentes, booleanos, decimales, cero, negativos y `frecuencia_minima > frecuencia_maxima` con errores que nombran la clave; lee `frecuencia_minima`, `frecuencia_maxima`, `tamano_maximo_fuente` y la nueva `misfire_gracia_segundos`, sin valores por defecto ni límites en duro (NFR6, P09).
- Añadido: `Programador` (`src/ingesta/nucleo/programador.py`): programación por origen con exactamente un trabajo persistido por origen activo e id estable `ingesta:<origen_id>`; reconciliación completa contra el catálogo al arrancar (crea ausentes, reprograma frecuencias distintas, retira huérfanos e inactivos, descarta los no reconciliables sin bloquear al resto), arranque en pausa → reconcilia → reanuda (los disparos solo se aceptan con el store ya reconciliado), conservación de la próxima ejecución de los trabajos sin cambio (un reinicio no ejecuta dos veces), API `programar`/`pausar`/`reactivar` que validan límites inclusivos antes de tocar el catálogo y compensan si el job store falla, y `PuertoTrabajos` inyectable (adaptador `TrabajosApscheduler` con `max_instances=1`, coalescencia y `misfire_gracia` de `Configuracion`).
- Añadido: `AlmacenTrabajosSQLite` (`src/ingesta/almacenamiento/trabajos.py`): job store de APScheduler 3.x sobre la SQLite interna (tabla `job_programado`, migración 3 nueva; sin dependencia SQLAlchemy), con conexión y cerrojo propios para el hilo del scheduler y limpieza de trabajos irrecuperables.
- Añadido: `ejecutar_ingesta_programada` (punto de entrada persistido: función por ruta de importación y argumentos primitivos `clave_dependencias`+`origen_id`), con registro en proceso de `DependenciasEjecucion` (repositorio + factoría de fuentes inyectadas): el job store nunca serializa conexiones ni conectores; un fallo de ingesta queda como `Ejecucion` en `error` (tipo `programada`) y no elimina el trabajo ni afecta a otros orígenes.
- Añadido: `Repositorio.origenes()` (listado para reconciliar) y `Repositorio.cambiar_programacion()` (persistencia de `programacion_activa`/`frecuencia`); dependencia DEP-apscheduler documentada (ya estaba en pyproject, sin extra SQLAlchemy); pruebas `tests/unit/test_configuracion.py` (P09), `tests/unit/test_programador.py` y `tests/integracion/test_programador_persistente.py` (scheduler y reloj falsos y store SQLite real, sin `sleep`).
- Impacto en comportamiento: los orígenes con `programacion_activa=true` y `frecuencia` canónica (p. ej. `"3600"`) se ingestan periódicamente con `tipo="programada"` al arrancar el proceso con el scheduler compuesto; las frecuencias de texto no numérico que hubiera en BD quedan sin programar (descartadas con motivo en el resumen) hasta corregirse. P11 sigue pendiente de aceptación manual.
- Atlas actualizado: generado · subsistemas/nucleo.md · subsistemas/config.md (nueva) · subsistemas/almacenamiento.md · INTERFACES (API-nucleo-programador, API-config-limites, INTF-nucleo-trabajos, API-almacenamiento-repositorio, API-nucleo-ejecutar-ingesta) · CONTRATOS (CONTRACT-programacion-persistente) · DEPENDENCIAS (DEP-apscheduler y reglas internas) · INDEX · FLUJOS

## Notas

<!-- Diario breve con fecha: qué avancé · qué bloquea · qué sigue. -->

- 2026-09-21 · Nueva en la migración.
- 2026-09-24 · Preparada en Listo tras B13. La persistencia del job no puede serializar conexiones ni conectores: el job guarda solo identidad estable y la composición del proceso aporta las dependencias antes de arrancar.
  ⏱ proceso: 15 min · 📖 leídos: ESTADO, B22, definición técnica (scheduler/modelo), P09, SUB-nucleo, SUB-fuentes, API-nucleo-ejecutar-ingesta, configuración y modelos actuales · ⚠️ fricción: APScheduler persistente no debe pickle-ar objetos con conexiones; el brief ahora exige un entrypoint importable con argumentos primitivos
- 2026-09-24 · Implementada la tarjeta completa. Decisiones: job store propio (`AlmacenTrabajosSQLite` sobre la tabla `job_programado` de la migración 3) en lugar del extra SQLAlchemy de APScheduler — evita una dependencia nueva y mantiene el SQL solo en `almacenamiento`; el arranque hace `start(paused=True)` → reconcilia → `resume()`, así ningún disparo se acepta antes de reconciliar; compensación catálogo→store con restauración del estado previo. El test de integración se llama `test_programador_persistente.py` (no `test_programador.py` como decía el brief): pytest no admite dos ficheros con el mismo basename sin paquetizar `tests/`. Siguiente: B23 (web) compone el scheduler real y registra las dependencias al arrancar.
  ⏱ proceso: 95 min · 📖 leídos: B22, SUB-nucleo, SUB-almacenamiento, INTERFACES, CONTRATOS, DEPENDENCIAS, definición técnica §Arquitectura/§Modelo de datos, plan-pruebas P09, fuente del job store de APScheduler, código de ejecutor/repositorio/_catalogo/migraciones · ⚠️ fricción: APScheduler solo escribe en el store con el scheduler iniciado (las altas previas quedan pendientes); el nombre duplicado de ficheros de prueba obligó a renombrar el de integración
- 2026-09-24 · Retomada tras la ronda 1 (CAMBIOS): corregidos el bloqueante 1 y los menores 2-5; el 6 queda para el Coordinador y el 7 es nota para B23. De vuelta En revisión.
  ⏱ proceso: 25 min · 📖 leídos: B22 (ronda 1), programador.py, trabajos.py, archivo.py, test_archivo.py · ⚠️ fricción: ninguna
