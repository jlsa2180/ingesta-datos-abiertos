# B44 — Detalle de origen: ficha, campos mapeados y acciones

ESTADO: Backlog
TIPO: funcionalidad
FASE: F04
PRIORIDAD: 57
CUBRE: O2, NFR7, NFR2
PRUEBAS: P05, P10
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

- **Objetivo:** añadir la ficha del detalle de origen de B08 (descripción, campos mapeados,
  programación, salud) con exportación de su configuración, integrada con el historial de B24.
- **Contexto:** plan-interfaz.md §3.2 (detalle), §5 (matriz, Detalle: ficha/acciones) y §5.1
  (capacidades 11 y 15) · B08 (pantalla 3) · SUB-web (el historial y el detalle de ejecución ya
  existen: esta tarjeta añade la ficha del origen, no toca lo de B24) · INTF-catalogo-origenes
  (*`PuertoOrigenes.detalle(origen_id)`* propuesto para la lectura completa del origen: define
  `catalogo`, implementa `almacenamiento`) · INTF-catalogo-bundle (`PuertoBundle.exportar`,
  existente desde B15, solo lectura y sin credenciales) · componentes de B39. Trabajo propio de
  F04.
- **Ficheros:** `src/ingesta/web/app.py` (ruta `GET /origenes/{id}` + exportación),
  `plantillas/origen_detalle.html` (nueva), `src/ingesta/catalogo/origenes.py` (método
  *`detalle`* propuesto) y su implementación en `almacenamiento/`, `config/i18n/*`.
- **Criterios de aceptación:**
  1. ficha con nombre, tipo, URL, descripción, programación, política y salud actual (insignia
     icono+texto+color) con enlace al historial existente;
  2. tabla de campos mapeados (técnico, visible, tipo, incluido); vacío si el origen no tiene;
  3. exportar la configuración del origen como descarga JSON sin credenciales (por
     `PuertoBundle.exportar`, existente, jamás secretos);
  4. origen inexistente: 404 legible uniforme como el resto de la web;
  5. i18n es/en completo; criterios del plan §6 para detalle;
  6. e2e: ficha completa, origen sin campos, 404, exportación sin secretos.
- **No-objetivos:** ejecutar ahora y pausar/reanudar (B46: si la ficha los enlaza, únicamente
  reutiliza la capacidad de B46, no los implementa); editar o eliminar el origen (B47);
  modificar el historial de B24; paginar o borrar ejecuciones.
- **Cómo probar:** `make test` (e2e nueva + P05 + P10 en verde) + `make atlas-check`;
  recorrido manual §8.2.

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
