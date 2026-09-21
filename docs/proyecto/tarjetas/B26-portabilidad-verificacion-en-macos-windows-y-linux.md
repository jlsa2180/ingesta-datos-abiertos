# B26 — Portabilidad: verificación en macOS, Windows y Linux

ESTADO: Backlog
TIPO: tecnica
FASE: F01
PRIORIDAD: 16
CUBRE: NFR1
PRUEBAS: P04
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

- **Objetivo:** Asegurar que la app se instala y ejecuta una ingesta igual en macOS, Windows y Linux
- **Contexto:** NFR1 · plan-pruebas.md §6 paso 2 · rutas y ficheros con pathlib, sin supuestos de SO
- **Ficheros:** docs/proyecto/plan-pruebas.md (resultado), ajustes donde aparezcan
- **Criterios de aceptación:**
  1. guion de instalación limpia en los 3 SO ejecutado y registrado
  2. una ingesta de fixture pasa en los 3 SO
  3. las diferencias encontradas se corrigen o quedan como defecto
- **No-objetivos:** no empaquetado como app de escritorio
- **Cómo probar:** guion §6 paso 2 (P04)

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

- 2026-09-21 · Nueva en la migración: `make verificar` detectó que NFR sin tarjeta tenía caso obligatorio en F01.
