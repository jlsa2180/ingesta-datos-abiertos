# B22 — Scheduler por origen con configuración parametrizable

ESTADO: Backlog
TIPO: funcionalidad
FASE: F01
PRIORIDAD: 7
CUBRE: O1, NFR6
PRUEBAS: P09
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

- **Objetivo:** Programar la ingesta independiente de cada origen activo según su frecuencia, respetando los límites de `Configuracion`
- **Contexto:** depende de B19, B20 y B21 · SUB-nucleo · D2 · APScheduler con trabajos persistidos en la SQLite interna · `definicion-tecnica.md` §Modelo de datos (`Origen.programacion`, `Configuracion.frecuencia_minima/frecuencia_maxima`) · NFR6
- **Ficheros:** src/ingesta/nucleo/programador.py, src/ingesta/config/, tests/unit/test_configuracion.py, tests/integracion/test_programador.py
- **Criterios de aceptación:**
  1. cada origen activo tiene exactamente un trabajo persistido; crear, cambiar frecuencia, pausar, reactivar o eliminar un origen crea, reemplaza, pausa, restaura o elimina su trabajo sin duplicados
  2. una frecuencia fuera de `frecuencia_minima` y `frecuencia_maxima` se rechaza con error de dominio; cambiar esos valores en `Configuracion` cambia el comportamiento sin tocar código (P09)
  3. al vencer un trabajo se invoca una vez el ejecutor de B20 para ese origen; reiniciar el proceso recupera los trabajos persistidos sin duplicar la ejecución
  4. las pruebas usan reloj inyectado y avance controlado, sin `sleep`; verifican los dos límites inclusivos y valores justo fuera de ellos
  5. una excepción de un origen registra su ejecución como error y no cancela ni retrasa los trabajos de los demás
- **No-objetivos:** no cola concurrente, reparto entre procesos ni recuperación distribuida (F03); no implementar la lógica de ingesta de B20; no fijar frecuencias en duro
- **Cómo probar:** `make test` con P09 y `tests/integracion/test_programador.py`; reiniciar el scheduler sobre una SQLite temporal y comprobar recuperación, unicidad y aislamiento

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

- 2026-09-21 · Nueva en la migración.
