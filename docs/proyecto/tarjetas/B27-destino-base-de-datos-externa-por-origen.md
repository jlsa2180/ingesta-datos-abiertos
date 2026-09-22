# B27 — Destino base de datos externa por origen

ESTADO: Backlog
TIPO: funcionalidad
FASE: F03
PRIORIDAD: 40
CUBRE: O1
PRUEBAS: P06
RESPONSABLE: Desarrollador
MODELO: —
CREADA: 2026-09-22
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

- **Objetivo:** Permitir que un origen escriba sus datos en una base de datos externa (local o remota) elegida por el usuario
- **Contexto:** SUB-almacenamiento · D11 · ADR-0005 · interfaz `Destino` (ya existe desde B21) · NFR5 (credenciales)
- **Ficheros:** src/ingesta/almacenamiento/destinos/bd_externa.py, tests/integracion/test_destino_bd_externa.py
- **Criterios de aceptación:**
  1. ADR previo: qué motores se soportan primero (p. ej. PostgreSQL) y con qué librería
  2. destino `bd_externa` con conexión y credenciales cifradas; escritura transaccional como los demás destinos
  3. si la BD no responde: ejecución en `error`, salud del origen en rojo, sin afectar a otros orígenes
  4. probado contra una BD de prueba local (contenedor o fichero), nunca contra una remota en `make test`
- **No-objetivos:** no migrar datos entre destinos (tarjeta aparte si hace falta)
- **Cómo probar:** make test + prueba de carga P06 con parte de los orígenes en BD externa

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

- 2026-09-22 · Creada por ADR-0005 (decisión del PO: cada origen va a su destino).
