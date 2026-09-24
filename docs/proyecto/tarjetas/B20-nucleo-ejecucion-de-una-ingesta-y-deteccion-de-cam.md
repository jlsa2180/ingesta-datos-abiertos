# B20 — Núcleo: ejecución de una ingesta y detección de cambios por hash

ESTADO: En curso
TIPO: funcionalidad
FASE: F01
PRIORIDAD: 4
CUBRE: CE2, NFR4
PRUEBAS: P01, P12, P13
RESPONSABLE: Desarrollador
MODELO: GLM 5.3 Flash
CREADA: 2026-09-21
INICIO: 2026-09-23
CIERRE: —
RAMA: feat/B20-nucleo-ingesta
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

- **Objetivo:** Ejecutar la ingesta de un origen y calcular qué filas son nuevas, cambiadas o eliminadas por hash
- **Contexto:** depende de B19 y B21 · SUB-nucleo · D5, D11 · ADR-0005 · entidades `Ejecucion`, `VersionDatos`, `EstadoFila` · usa las interfaces de B21; `nucleo` no toca SQL ni HTTP
- **Ficheros:** src/ingesta/nucleo/ejecutor.py, src/ingesta/nucleo/cambios.py, tests/unit/test_hash.py, tests/e2e/test_cambio_detectado.py
- **Criterios de aceptación:**
  1. los campos de la clave se leen de `Origen.clave`, nunca de una constante global; con clave configurada, la clave canónica se obtiene de esos campos y el hash de fila del contenido normalizado; sin clave, el hash de fila actúa como clave y no existe la categoría «cambiada»; P12 cubre determinismo, orden declarado y cambio de celda con Hypothesis
  2. una ejecución termina exactamente en `ok_sin_cambios`, `ok_con_cambios` o `error`; registra totales de filas nuevas, cambiadas y eliminadas, y no publica conteos parciales en caso de error; una entrada vacía aplica explícitamente la política acordada (error registrado o todas las filas anteriores como eliminadas) y las claves duplicadas se rechazan y registran, sin colapsarlas en silencio
  3. compara con `EstadoFila` en el plano de control y obtiene los mismos conteos para `sqlite_interna` y `csv`; una segunda entrada controlada contiene al menos una fila de cada categoría (P01 y completa P13)
  4. coordina la confirmación definida por B21: solo publica `VersionDatos` y el nuevo `EstadoFila` después de confirmar el destino; ante fallo conserva la versión anterior y registra `error`
  5. `solo_ultima` conserva una versión vigente y `historico` delega la retención en B21; el hash de archivo queda registrado en ambas políticas
- **No-objetivos:** no scheduler (B22); no conectores reales ni HTTP (usa una `Fuente` falsa); no implementar persistencia
- **Cómo probar:** `make test` con P01, P12 y la igualdad de conteos de P13; todos los datos de entrada son fixtures locales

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

- 2026-09-21 · Nueva en la migración: alcance de F01 sin tarjeta en v1.0.
- 2026-09-22 · Hallazgo 4 de la revisión de B02: la PoC guardaba `origen.clave`, pero calculaba con una constante global; B20 debe leer siempre la clave configurada en `Origen`.
- 2026-09-22 · Hallazgo 5 de la revisión de B02: una entrada vacía provocaba `IndexError` antes de registrar la ejecución y las claves duplicadas se colapsaban silenciosamente; B20 debe definir la política de vacío y registrar el rechazo de duplicados.
