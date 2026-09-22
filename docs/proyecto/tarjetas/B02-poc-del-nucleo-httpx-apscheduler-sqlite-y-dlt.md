# B02 — PoC del núcleo: httpx + APScheduler + SQLite (y dlt)

ESTADO: Listo
TIPO: tecnica
FASE: F00
PRIORIDAD: 1
CUBRE: R4
PRUEBAS: —
RESPONSABLE: Desarrollador
MODELO: —
CREADA: 2026-09-16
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

- **Objetivo:** Confirmar (o re-abrir) ADR-0001/0002/0003 con media jornada de prueba antes del primer commit de producto
- **Contexto:** D1, D2, D3, D11 · ADR-0001..0003 y ADR-0005 (propuesta) · analisis-mercado.md DM1
- **Ficheros:** rama `poc/B02-nucleo` (nunca se fusiona): `poc/`
- **Criterios de aceptación:**
  1. 2–3 ingestas simuladas, una contra un portal CKAN real (HDX)
  2. comparación httpx-puro vs `dlt` para un mismo conector API: esfuerzo, código resultante y encaje con la interfaz `Fuente`
  3. veredicto escrito en §Notas: ¿las decisiones aguantan? Si `dlt` gana o algo no aguanta → ADR nuevo antes de F01
  4. ADR-0005: un origen con destino `sqlite_interna` y otro con destino `csv`, con clave configurada, detectando filas nuevas, cambiadas y eliminadas contra `EstadoFila`; el veredicto dice si el ADR-0005 aguanta
  5. confirmar las columnas 'por verificar' de las 5 fuentes MVP en inventario-fuentes.md
- **No-objetivos:** no crear estructura de producto (eso es B19); no fusionar la rama poc
- **Cómo probar:** ejecutar los scripts de la PoC y adjuntar su salida resumida en §Notas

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
