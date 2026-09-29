# B40 — Panel ampliado: resumen, filtros, búsqueda y columnas

ESTADO: Backlog
TIPO: funcionalidad
FASE: F04
PRIORIDAD: 55
CUBRE: O2, NFR2
PRUEBAS: P05, P10
RESPONSABLE: Desarrollador
MODELO: —
CREADA: 2026-09-29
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

- **Objetivo:** completar la **lectura** del panel hacia el boceto B08: tarjetas de resumen,
  filtros por tipo y salud, buscador por nombre y columnas informativas (última y próxima
  ejecución), todo consumido por puertos de consulta y sin JavaScript. *(Tras la ronda 1, las
  acciones por fila se separaron en B46 —ejecutar/pausar— y B47 —editar/eliminar—.)*
- **Contexto:** plan-interfaz.md §3.2/§3.3 (panel), §5 (matriz, fila Panel: resumen y lectura) y
  §5.1 (capacidades 4, 5 y 6) · decisión PI-D3 (técnicamente independiente del wizard; su
  prioridad propuesta lo coloca tras B41–B43 y B46) · B08 (pantalla 1) · SUB-web («no hace»:
  contadores, búsqueda — esta tarjeta los añade) · `PuertoEjecuciones.listar` (existente) ·
  *`PuertoOrigenes.resumen`* y *`listar(tipo=, salud=, texto=)`* (propuestos: define `catalogo`,
  implementa `almacenamiento`) · *`PuertoProgramacion.proxima_ejecucion`* (propuesto, creado por
  B46) · componentes de B39. Trabajo propio de F04; requiere F03 cerrada según el plan de pruebas.
- **Depende de:** B39 (componentes) y B46 (columna «próxima ejecución»; el resto es
  independiente de B46). No depende del wizard (B41–B43).
- **Ficheros:** `src/ingesta/web/app.py` (`GET /origenes` ampliado con parámetros), 
  `plantillas/origenes_lista.html`, `src/ingesta/catalogo/origenes.py` (firma de `listar`
  ampliada + DTO de resumen), `src/ingesta/almacenamiento/` (implementación), `config/i18n/*`.
- **Criterios de aceptación:**
  1. tarjetas de resumen (total, activas, con error) calculadas por *`PuertoOrigenes.resumen`*
     (propuesto), nunca en la plantilla ni con SQL;
  2. filtros por tipo y salud más buscador por nombre funcionan por parámetros de URL
     (enlazables, sin JavaScript) vía *`PuertoOrigenes.listar`* ampliada (propuesta);
  3. columna «última ejecución» por `PuertoEjecuciones` (existente) y columna «próxima
     ejecución» por *`PuertoProgramacion.proxima_ejecucion`* (de B46); la columna «política de
     versiones» (§3.3) exige exponer el dato en `listar` y se decide aquí con el PO;
  4. sin resultados de búsqueda y 0 orígenes son estados vacíos con acción, no errores;
  5. insignias y mensajes siempre con icono + texto + color (incluida `ok_sin_cambios` donde
     aplique como resultado de ejecución); i18n es/en completo (P05);
  6. criterios de plan-interfaz.md §6 para el panel en verde (lo automático en pruebas, lo
     manual registrado en las Notas).
- **No-objetivos:** ejecutar ahora y pausar/reanudar (B46); editar y eliminar origen (B47);
  wizard (B41–B43); límite del plan personal (PI-D4, fuera de alcance); credenciales (B25);
  paginación.
- **Cómo probar:** e2e nueva de resumen, filtros, búsqueda y columnas (dobles de puertos) + P05
  + `make atlas-check`.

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
