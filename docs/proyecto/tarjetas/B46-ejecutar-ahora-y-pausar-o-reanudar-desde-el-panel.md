# B46 — Ejecutar ahora y pausar o reanudar desde el panel

ESTADO: Backlog
TIPO: funcionalidad
FASE: F04
PRIORIDAD: 54
CUBRE: O2, NFR2
PRUEBAS: P05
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

- **Objetivo:** añadir al panel las acciones por fila «ejecutar ahora» y «pausar/reanudar»,
  creando el puerto público de programación *`PuertoProgramacion`* (propuesto) en `nucleo`.
- **Contexto:** plan-interfaz.md §5 (matriz, fila Panel: ejecutar ahora y pausar/reanudar) y
  §5.1 (capacidades 6, 7 y 8) · decisión PI-D3 del plan (corte tras el wizard; técnicamente
  independiente de él) · B08 (pantalla 1, acciones por fila) · `PuertoDespacho.despachar`
  (existente en `src/ingesta/nucleo/despachador.py`) · programador de B22 (`pausar`,
  `reactivar`, sincronización) con B36 recién endurecido (F03 debe estar cerrada) · componentes
  de B39 · INTF-catalogo-origenes. Trabajo propio de F04.
- **Depende de:** B39 (componentes) · F03 cerrada (plan de pruebas). No depende del wizard
  (B41–B43): actúa sobre orígenes ya existentes.
- **Ficheros:** `src/ingesta/nucleo/` (nuevo `Protocol PuertoProgramacion` con
  *`proxima_ejecucion`*, *`pausar`*, *`reanudar`*; implementación en el programador),
  `src/ingesta/web/app.py` (*`POST /origenes/{id}/ejecutar`, `POST /origenes/{id}/pausa`,
  `POST /origenes/{id}/reanudar`*, propuesta), `plantillas/origenes_lista.html`,
  `src/ingesta/composicion.py` (inyección), `config/i18n/*`.
- **Criterios de aceptación:**
  1. *`PuertoProgramacion`* (propuesto, `Protocol` en `nucleo`): `proxima_ejecucion(origen_id)`,
     `pausar(origen_id)`, `reanudar(origen_id)`; lo implementa el programador de B22 y `web` lo
     recibe inyectado, sin tocar `almacenamiento` ni SQL;
  2. ejecutar ahora usa `PuertoDespacho.despachar(origen_id, tipo="manual")` (existente) y nunca
     bloquea la respuesta: `303` al panel; segundo clic mientras está en curso → rechazo legible;
  3. pausar/reanudar refleja su resultado en la insignia del listado (`pausado`/estado anterior)
     y deja la programación coherente al reanudar (sin ejecución perdida ni doble);
  4. la página tras el 303 muestra el estado persistido real (`en_curso`, `pausado`); sin
     JavaScript no se promete ningún indicador durante la petición (plan §4.2);
  5. insignias y mensajes con icono + texto + color; i18n es/en completo (P05);
  6. criterios del plan §6 para el panel en verde (lo automático en pruebas, lo manual en Notas).
- **No-objetivos:** resumen, filtros, búsqueda y columnas (B40); editar/eliminar origen (B47);
  wizard (B41–B43); límite del plan personal (PI-D4, fuera de alcance); credenciales (B25);
  paginación; cambiar el comportamiento interno del scheduler de B22/B36 más allá de exponerlo.
- **Cómo probar:** e2e nueva con dobles de `PuertoProgramacion` y `PuertoDespacho` (feliz, ya en
  curso, pausar y reanudar) + P05 + `make atlas-check`; `make lint test` en verde.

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
