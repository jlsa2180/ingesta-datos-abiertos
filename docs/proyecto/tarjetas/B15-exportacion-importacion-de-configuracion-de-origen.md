# B15 — Exportación/importación de configuración de orígenes

ESTADO: Backlog
TIPO: funcionalidad
FASE: F01
PRIORIDAD: 13
CUBRE: O2
PRUEBAS: —
RESPONSABLE: Desarrollador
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

- **Objetivo:** Exportar e importar la configuración de orígenes para migrar entre instalaciones/ediciones sin recrear nada
- **Contexto:** SUB-catalogo · definicion-tecnica.md §Modelo de datos (Reglas: bundle)
- **Ficheros:** src/ingesta/catalogo/bundle.py, tests/integracion/test_bundle.py
- **Criterios de aceptación:**
  1. exportar: orígenes elegidos → bundle JSON con schema_version, destinos (sin credenciales), carpetas, orígenes, campos, programación, política de versiones y cortesía; sin datos ingeridos
  2. importar: vista previa con detección de duplicados → confirmar
  3. la estructura de carpetas se conserva
  4. probado exportando de una instalación e importando en otra limpia
- **No-objetivos:** XML queda opcional (no en esta tarjeta)
- **Cómo probar:** make test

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
