# B43 — Wizard pasos 5 y 6: programacion, politica y resumen final

ESTADO: Backlog
TIPO: funcionalidad
FASE: F04
PRIORIDAD: 53
CUBRE: O2, NFR2, NFR6
PRUEBAS: P05, P09
RESPONSABLE: Desarrollador
MODELO: —
CREADA: 2026-09-29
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
APROBADO: PO · AAAA-MM-DD   (SOLO el PO, en un commit suyo: make verificar comprueba el autor.
             El Validador no aprueba: da VISTO BUENO en §Revisión)
VERSION: la rellena `make release`
-->

## Brief

- **Objetivo:** cerrar el wizard de B08 con los pasos 5 y 6: programación y política con límites
  de `Configuracion`, resumen final y «Guardar y activar».
- **Contexto:** plan-interfaz.md §3.1 (pasos 5–6), §5 (matriz, Wizard 5–6) y §3.3 (fila nueva
  resaltada) · B08 (pasos 5–6) · API-config-limites (`frecuencia_minima`/`frecuencia_maxima`,
  validación que nombra la clave) · recurrencia: la sincronización del programador de B22 la
  toma de la configuración del origen (existente; esta tarjeta no crea métodos nuevos) ·
  INTF-catalogo-origenes (`dar_de_alta` + `PuertoDespacho.despachar`, existentes, como el alta
  actual) · B42 (anterior). Trabajo propio de F04; al cerrarlo, el wizard está completo para
  B34/P03.
- **Ficheros:** `src/ingesta/web/app.py` (rutas `/origenes/asistente/5` y `/6`),
  `plantillas/asistente_paso5.html` + `asistente_paso6.html` (nuevas), `config/i18n/*`.
- **Criterios de aceptación:**
  1. paso 5: frecuencia entre los límites vigentes con mensaje que nombra el límite; política
     de versiones por radio; sin bloque de «opciones avanzadas»: rate, timeout y reintentos no
     tienen hoy clave de `Configuracion` ni contrato de persistencia y su futura configuración
     está asignada a B45 (pantalla de configuración), no aquí;
  2. paso 6: resumen completo de lo elegido en los 6 pasos; «Guardar y activar» persiste por
     `PuertoOrigenes` y despacha la primera ingesta por `PuertoDespacho` (existentes) sin
     bloquear la respuesta; la recurrencia queda programada por la sincronización del
     programador de B22; vuelve al panel con la fila del origen nuevo resaltada (marcada en la
     URL, sin JavaScript, plan §3.3);
  3. cancelar en cualquier paso descarta la sesión del wizard sin escribir nada;
  4. toda fecha/campo se conserva al volver atrás; errores con foco al primer campo inválido;
  5. i18n es/en completo; estados con icono + texto + color;
  6. e2e del flujo completo de 6 pasos (feliz + errores por paso) con dobles de puertos.
- **No-objetivos:** editar orígenes ya creados (B47); pantallas nuevas ajenas al wizard;
  fuentes reales en pruebas.
- **Cómo probar:** `make test` (e2e nueva + P05 + P09 para los límites) + `make atlas-check`;
  recorrido manual §8.2; entrada del wizard listo para B34.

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
