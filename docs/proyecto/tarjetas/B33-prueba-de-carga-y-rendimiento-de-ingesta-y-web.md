# B33 — Prueba de carga y rendimiento de ingesta y web

ESTADO: Backlog
TIPO: tecnica
FASE: F03
PRIORIDAD: 42
CUBRE: NFR3
PRUEBAS: P06
RESPONSABLE: Desarrollador
MODELO: —
CREADA: 2026-09-27
INICIO: —
CIERRE: —
RAMA: docs/B32-cobertura-ce-nfr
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

- **Objetivo:** Automatizar P06 y demostrar que una ingesta estándar de 50 MB termina en cinco minutos, la web responde en 200 ms con cien orígenes y las ingestas no bloquean la interfaz.
- **Contexto:** F03 del roadmap · `SUB-nucleo` (CHANGE-MAP: sincronización/disparo y estados finales) · `SUB-almacenamiento` (CHANGE-MAP: escritura de datos) · futura `SUB-web` creada por B23 · `API-nucleo-ejecutar-ingesta` · `API-nucleo-programador` · `API-almacenamiento-publicar-version` · `CONTRACT-programacion-persistente` y `CONTRACT-publicacion-atomica` · NFR3/P06. Depende de B23 y del cierre de F02; su resultado alimenta la decisión condicional B03.
- **Ficheros:** `tests/carga/test_rendimiento.py`, `tests/fixtures/carga/`, `Makefile`, `docs/proyecto/aceptacion/P06.md`, `docs/proyecto/plan-pruebas.md`; atlas de `web` y filas CHANGE-MAP afectadas si la medición obliga a cambiar producto.
- **Criterios de aceptación:**
  1. `make carga` prepara datos sintéticos deterministas y sin red externa, ejecuta las tres mediciones de P06 y devuelve código distinto de cero si incumple cualquier umbral;
  2. una ingesta representativa de exactamente 50 MB se completa en ≤ 5 min, midiendo desde el inicio de la extracción hasta la ejecución cerrada y la versión confirmada;
  3. con 100 orígenes persistidos, los endpoints de listado y detalle definidos por B23/B24 tienen p95 ≤ 200 ms tras calentamiento, con al menos 30 muestras por endpoint;
  4. mientras una ingesta controlada permanece en curso, una petición web de lectura completa dentro del mismo umbral y puede atenderse otra acción; la prueba usa barreras/eventos, nunca `sleep` como sincronización;
  5. una carga complementaria de ~200 orígenes simulados registra tiempo total, p95 web, consumo máximo de memoria, entorno y versión; el resultado queda en `docs/proyecto/aceptacion/P06.md` y decide con evidencia si se activa B03;
  6. fixtures, volúmenes, repeticiones y umbrales auxiliares son configurables; los límites de producto permanecen en `Configuracion` y los artefactos pesados no se versionan.
- **No-objetivos:** no optimizar antes de medir, no sustituir APScheduler dentro de esta tarjeta, no cubrir bases externas de B27, no usar fuentes reales ni comparar hardware distinto como si fuera la misma serie.
- **Cómo probar:** en el entorno de referencia documentado ejecutar `make carga`; confirmar las tres puertas de P06, repetir una segunda vez para descartar calentamiento accidental y ejecutar `make verificar test`. Si P06 descubre un incumplimiento, conservar el informe y abrir una tarjeta de corrección; B03 solo se activa si el límite corresponde al scheduler.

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

- 2026-09-27 · Cobertura nueva: B03 y B27 citaban P06, pero ninguna define ni ejecuta sus tres umbrales; B03 es solo una respuesta condicional y B27 prueba otro destino. Prioridad 42 propuesta; la decide el PO.
