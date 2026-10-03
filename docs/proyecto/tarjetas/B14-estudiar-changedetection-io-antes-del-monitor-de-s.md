# B14 — Estudiar changedetection.io antes del monitor de salud

ESTADO: En curso
TIPO: docs
FASE: F02
PRIORIDAD: 10
CUBRE: CE2, R1
PRUEBAS: —
RESPONSABLE: Coordinador + Desarrollador
MODELO: GLM 5.3 Flash (IA, agente Desarrollador)
CREADA: 2026-09-18
INICIO: 2026-10-03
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

- **Objetivo:** Decidir qué patrones de changedetection.io sirven al monitor de salud y las alertas locales de F02.
- **Contexto:** `analisis-mercado.md` DM3; SUB-nucleo §CHANGE-MAP «Cambiar estados finales o conteos»; SUB-catalogo §`calcular_estado_origen`; API-nucleo-ejecutar-ingesta, INTF-catalogo-origenes y CONTRACT-cambios-por-hash. El hash ya opera por fila; B53/B54 usarán esta nota antes de implementar.
- **Ficheros:** nota breve nueva bajo `docs/proyecto/` (o propuesta de ADR si la decisión cambia una interfaz de largo plazo); referencia desde esta tarjeta.
- **Criterios de aceptación:**
  1. Comparar detección, historial de salud, deduplicación y recuperación de avisos con la ingesta local por fila; separar ideas reutilizables de las inaplicables.
  2. Recomendar un canal de aviso local verificable sin revisar logs, sin salida de red por defecto, y especificar qué pasa al reiniciar, repetir el mismo fallo y recuperarse.
  3. Dejar decisiones y preguntas para B53/B54 con referencias concretas al atlas y a CE2/NFR5/NFR7; no presentar una hipótesis como función existente.
- **No-objetivos:** no implementar monitor, conectores ni avisos; no asumir que changedetection.io persiste o compara filas como este producto.
- **Cómo probar:** revisión de la nota contra los tres criterios y las interfaces citadas; `make verificar test`.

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

- 2026-10-03 · Brief completado para F02. Orden propuesto: antes de B53/B54; la prioridad final corresponde al PO.
