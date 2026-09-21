# B18 — Plan de la interfaz final

ESTADO: Backlog
TIPO: docs
FASE: F01
PRIORIDAD: 14
CUBRE: O2, NFR2
PRUEBAS: —
RESPONSABLE: PO + Desarrollador
MODELO: —
CREADA: 2026-09-18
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

- **Objetivo:** Plan de diseño e implementación de la interfaz real (FastAPI + Jinja2) a partir del esqueleto estático y del recorrido del PO
- **Contexto:** prompt-esqueleto-ui.md · D4 · B08
- **Ficheros:** docs/proyecto/plan-interfaz.md
- **Criterios de aceptación:**
  1. inventario de componentes reutilizables y sistema visual básico
  2. mapeo pantalla → plantillas Jinja2 + endpoints, con estados de carga, vacío y error
  3. i18n, accesibilidad y responsive verificados por pantalla
  4. orden de implementación integrado en el tablero
- **No-objetivos:** no implementar pantallas
- **Cómo probar:** revisión del plan; prerrequisito: esqueleto generado y recorrido por el PO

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
