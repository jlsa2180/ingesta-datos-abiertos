# B32 — Validar CE1 con diez fuentes reales durante cuatro semanas

ESTADO: Backlog
TIPO: funcionalidad
FASE: F03
PRIORIDAD: 43
CUBRE: CE1, O1
PRUEBAS: P02
RESPONSABLE: PO + Desarrollador
MODELO: —
CREADA: 2026-09-27
INICIO: —
CIERRE: —
RAMA: docs/B32-cobertura-ce-nfr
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
APROBADO: PO · AAAA-MM-DD   (SOLO el PO, en un commit suyo: make verificar comprueba el autor.
             El Validador no aprueba: da VISTO BUENO en §Revisión)
VERSION: la rellena `make release`
-->

## Brief

- **Objetivo:** Demostrar CE1 manteniendo diez fuentes reales de los tres tipos de acceso en ingesta programada durante cuatro semanas consecutivas sin intervención manual.
- **Contexto:** F03 del roadmap · `SUB-nucleo` (CHANGE-MAP: sincronización y disparo de trabajos) · `SUB-almacenamiento` (plano de control e historial) · `API-nucleo-programador` · `API-nucleo-ejecutar-ingesta` · `CONTRACT-programacion-persistente` · `docs/proyecto/plan-pruebas.md` §§6 y P02. Depende del cierre de F02 y de que el historial/estado operativo permita distinguir una intervención manual de una ejecución programada.
- **Ficheros:** `docs/proyecto/aceptacion/P02.md`, `docs/proyecto/plan-pruebas.md`; solo si falta evidencia consultable, los ficheros que indiquen las filas de CHANGE-MAP de `SUB-nucleo` y `SUB-almacenamiento` y sus pruebas correspondientes.
- **Criterios de aceptación:**
  1. el guion identifica diez fuentes abiertas reales y reproducibles, con al menos una API, un fichero publicado y una tabla HTML, sin datos personales ni credenciales privadas;
  2. cada fuente queda registrada con programación activa y el documento conserva identificador, tipo, URL pública, fecha de alta, frecuencia y responsable de observación;
  3. durante 28 días consecutivos cada origen deja historial de ejecuciones programadas; una pausa, reprogramación, relanzamiento manual o corrección de configuración reinicia la ventana de ese origen y queda registrada;
  4. al final de la ventana, una consulta reproducible demuestra para los diez orígenes ejecuciones programadas, resultado y cambios, y ausencia de intervención manual; se adjuntan fechas y conteos, no datos ingeridos completos;
  5. fallos transitorios recuperados automáticamente no invalidan CE1; cualquier acción humana necesaria para restablecer una fuente sí lo invalida y el resultado se declara `NO CUMPLE` con causa;
  6. `docs/proyecto/aceptacion/P02.md` contiene prerrequisitos, pasos, criterio de reinicio, tabla de evidencias y veredicto `CUMPLE`/`NO CUMPLE`; P02 solo pasa con cuatro semanas completas de evidencia.
- **No-objetivos:** no simular las cuatro semanas, no modificar fuentes de terceros, no grabar fixtures sin permiso del PO, no declarar CE1 cumplido con menos de diez fuentes o sin los tres tipos, no rediseñar scheduler/monitor ni resolver B03.
- **Cómo probar:** ejecutar el guion P02 de `docs/proyecto/aceptacion/P02.md` sobre una instalación de aceptación; verificar al inicio los diez orígenes y, tras 28 días, repetir la consulta de historial y contrastar cada fila con los criterios 3–5. `make verificar test` debe seguir verde.

## Revisión

<!-- Plantilla C (la rellena el Validador). Una ronda = un bloque; si hay CAMBIOS, la siguiente ronda AÑADE otro bloque
     debajo (no se borra el anterior): así se mide el retrabajo. -->

```text
Ronda 1 · Revisor: <rol · quién>   Modo: ligera | completa   Commit/rama revisada: …
Verificación: make verificar test → verde | rojo
Criterios de la tarjeta: cumplidos | falta X
Checklist de lineamientos: ✓ 1-8 | hallazgo en N
Hallazgos: 1. (BLOQUEANTE|menor) … | Ninguno
Veredicto: pendiente | VISTO BUENO | CAMBIOS   (el Validador nunca escribe APROBADO: eso es del PO)
```

## Cambios

<!-- Lo que irá al CHANGELOG al publicar (make release). Tipos: Añadido, Cambiado, Corregido, Eliminado, Seguridad.
     Si no hay nada visible para el usuario, escribe "- sin cambios visibles". -->

- Añadido: …
- Impacto en comportamiento: …
- Atlas actualizado: generado · subsistemas/… · INTERFACES API-… · CONTRATOS … · ninguno

## Notas

<!-- Diario breve con fecha: qué avancé · qué bloquea · qué sigue. -->

- 2026-09-27 · Cobertura nueva: ninguna tarjeta existente ejecutaba P02; B22 aporta la programación y B24 el historial, pero no prueban diez fuentes reales durante cuatro semanas. Prioridad 43 propuesta; la decide el PO.
