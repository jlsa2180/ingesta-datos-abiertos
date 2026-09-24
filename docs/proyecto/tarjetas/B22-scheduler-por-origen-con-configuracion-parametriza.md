# B22 — Scheduler por origen con configuración parametrizable

ESTADO: En curso
TIPO: funcionalidad
FASE: F01
PRIORIDAD: 7
CUBRE: O1, NFR6
PRUEBAS: P09
RESPONSABLE: Desarrollador
MODELO: GLM 5.3 Flash
CREADA: 2026-09-21
INICIO: 2026-09-24
CIERRE: —
RAMA: feat/B22-scheduler-por-origen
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
Ronda 1 · Revisor: <rol · quién>   Modo: ligera | completa   Commit/rama revisada: …
Verificación: make verificar test → verde | rojo
Criterios de la tarjeta: cumplidos | falta X
Checklist de lineamientos: ✓ 1-8 | hallazgo en N
Hallazgos: 1. (BLOQUEANTE|menor) … | Ninguno
Veredicto: pendiente
```

## Cambios

<!-- Lo que irá al CHANGELOG al publicar (make release). Tipos: Añadido, Cambiado, Corregido, Eliminado, Seguridad.
     Si no hay nada visible para el usuario, escribe "- sin cambios visibles". -->

- Añadido: …
- Impacto en comportamiento: …
- Atlas actualizado: generado · subsistemas/… · INTERFACES API-… · CONTRATOS … · ninguno

## Notas

<!-- Diario breve con fecha: qué avancé · qué bloquea · qué sigue. -->

- 2026-09-21 · Nueva en la migración.
- 2026-09-24 · Preparada en Listo tras B13. La persistencia del job no puede serializar conexiones ni conectores: el job guarda solo identidad estable y la composición del proceso aporta las dependencias antes de arrancar.
  ⏱ proceso: 15 min · 📖 leídos: ESTADO, B22, definición técnica (scheduler/modelo), P09, SUB-nucleo, SUB-fuentes, API-nucleo-ejecutar-ingesta, configuración y modelos actuales · ⚠️ fricción: APScheduler persistente no debe pickle-ar objetos con conexiones; el brief ahora exige un entrypoint importable con argumentos primitivos
