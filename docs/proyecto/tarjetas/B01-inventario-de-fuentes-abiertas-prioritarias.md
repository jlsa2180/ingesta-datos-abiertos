# B01 — Inventario de fuentes abiertas prioritarias

ESTADO: Hecho
TIPO: docs
FASE: F00
PRIORIDAD: 90
CUBRE: O1
PRUEBAS: —
RESPONSABLE: PO + Coordinador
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

- **Objetivo:** Inventariar 10–20 fuentes abiertas reales con su tipo de acceso
- **Contexto:** inventario-fuentes.md
- **Ficheros:** docs/proyecto/inventario-fuentes.md
- **Criterios de aceptación:**
  1. ≥ 10 fuentes con tipo de acceso identificado
  2. cobertura de los 3 tipos de ingesta
  3. 5 candidatas MVP validadas por el PO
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

- 2026-09-21 · Entregado: 17 fuentes, 4 APIs verificadas en vivo, 5 candidatas MVP validadas por el PO (World Bank API, HDX CKAN, NYC Socrata, OWID CSV, Wikipedia tabla HTML). Las columnas 'por verificar' se completan en B02 y F01 sin reabrir esta tarjeta.
