# B07 — Modelo de datos del catálogo

ESTADO: Hecho
TIPO: docs
FASE: F00
PRIORIDAD: 94
CUBRE: O3
PRUEBAS: —
RESPONSABLE: Coordinador + Desarrollador
MODELO: no registrado (migrado del portafolio v1.0)
CREADA: 2026-09-16
INICIO: 2026-09-16
CIERRE: 2026-09-18
RAMA: —
BLOQUEO: —
APROBADO: PO · 2026-09-21 (ratifica v1.0)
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

- **Objetivo:** Cerrar el modelo de datos base del catálogo
- **Contexto:** definicion-tecnica.md §Modelo de datos
- **Ficheros:** docs/proyecto/definicion-tecnica.md
- **Criterios de aceptación:**
  1. 6 entidades con sus reglas (versiones, licencia, exportación, parametrización)
- **No-objetivos:** —
- **Cómo probar:** revisión del documento

## Revisión

<!-- Plantilla C (la rellena el Validador). Una ronda = un bloque; si hay CAMBIOS, la siguiente ronda AÑADE otro bloque
     debajo (no se borra el anterior): así se mide el retrabajo. -->

```
Ronda 1 · Revisor: no registrado (migrado del portafolio v1.0; el backlog v1.0 la da por Hecho)
Verificación: make verificar test → verde | rojo
Criterios de la tarjeta: cumplidos | falta X
Checklist de lineamientos: ✓ 1-8 | hallazgo en N
Hallazgos: 1. (BLOQUEANTE|menor) … | Ninguno
Veredicto: APROBADO
```

## Cambios

<!-- Lo que irá al CHANGELOG al publicar (make release). Tipos: Añadido, Cambiado, Corregido, Eliminado, Seguridad.
     Si no hay nada visible para el usuario, escribe "- sin cambios visibles". -->

- sin cambios visibles (documentación de Fase 0)
- Impacto en comportamiento: ninguno
- Atlas actualizado: ninguno

## Notas

<!-- Diario breve con fecha: qué avancé · qué bloquea · qué sigue. -->

- 2026-09-21 · Modelo vivo (acuerdo con el PO): antes de cada cambio se pide propuesta al Validador y se documenta en la definición técnica.
