# B20 — Núcleo: ejecución de una ingesta y detección de cambios por hash

ESTADO: Listo
TIPO: funcionalidad
FASE: F01
PRIORIDAD: 4
CUBRE: CE2, NFR4
PRUEBAS: P01, P12
RESPONSABLE: Desarrollador
MODELO: —
CREADA: 2026-09-21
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
APROBADO: PO · AAAA-MM-DD   (lo escribe el PO en un commit suyo: make verificar comprueba el autor)
VERSION: la rellena `make release`
-->

## Brief

- **Objetivo:** Ejecutar la ingesta de un origen y calcular qué filas son nuevas, cambiadas o eliminadas por hash
- **Contexto:** SUB-nucleo · D5, D11 · ADR-0005 · entidades Ejecucion, VersionDatos, EstadoFila · regla: nucleo no toca SQL ni HTTP
- **Ficheros:** src/ingesta/nucleo/ejecutor.py, src/ingesta/nucleo/cambios.py, tests/unit/test_hash.py, tests/e2e/test_cambio_detectado.py
- **Criterios de aceptación:**
  1. clave de fila configurable por origen (sin clave: el hash es la clave y solo se detectan nuevas/eliminadas); hash de archivo y de fila; invariantes con hypothesis (P12)
  2. una ejecución produce resultado ok_sin_cambios / ok_con_cambios / error con conteo de filas
  3. compara contra `EstadoFila` (plano de control), sea cual sea el destino del origen; respeta la política de versiones
  4. la ingesta es transaccional junto con B21
- **No-objetivos:** no scheduler (B22); no conectores reales (usa uno falso)
- **Cómo probar:** make test (P01, P12)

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
