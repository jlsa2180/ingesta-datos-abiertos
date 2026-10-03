# B39 — Componentes de interfaz reutilizables en las pantallas existentes

ESTADO: Backlog
TIPO: funcionalidad
FASE: F04
PRIORIDAD: 18
CUBRE: O2, NFR2
PRUEBAS: P05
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

- **Objetivo:** extraer los componentes reutilizables del plan (`plan-interfaz.md` §4.2) como
  macros Jinja2 y aplicarlos a las 7 plantillas existentes, para que los estados nunca se
  comuniquen solo con color.
- **Contexto:** plan-interfaz.md §4.2 (componentes y estados), §6 (criterios por pantalla) y
  §3.3 (columna «cambios» del historial) · B08 (prompt: «el estado NUNCA se comunica solo con
  color») · SUB-web (CHANGE-MAP: «texto visible nuevo o cambiado») · API-config-i18n · NFR2 ·
  `PuertoEjecuciones.listar` ya entrega `filas_nuevas/cambiadas/eliminadas` (existente).
  Diferida por el PO de F01 a F04 el 2026-10-03; no inicia el wizard ni cambia pantallas funcionales.
- **Ficheros:** nuevo `src/ingesta/web/plantillas/_componentes.html`, las 7 plantillas de
  `src/ingesta/web/plantillas/` (solo presentación), `src/ingesta/config/i18n/es.py` + `en.py`.
- **Criterios de aceptación:**
  1. macros para: insignia de estado del origen (icono + texto + color para
     `nunca_ejecutado/ok/ok_con_cambios/error/pausado`), insignia de resultado de ejecución
     (icono + texto + color para `ok/ok_sin_cambios/ok_con_cambios/error/en_curso`, **con
     `ok_sin_cambios` incluido**), mensaje (info/éxito/error/vacío con
     `role="status"`/`role="alert"`), campo de formulario (label + ayuda + error con
     `aria-describedby`) y botón (primario/secundario/peligro);
  2. las 7 plantillas usan las macros; los vacíos (`origenes_vacio`, `carpetas_vacias`) ofrecen
     la siguiente acción; el error del alta enfoca el primer campo inválido (plan §6.2);
  3. `ejecuciones_lista.html` muestra la columna «cambios» (nuevas/cambiadas/eliminadas) con los
     conteos que `PuertoEjecuciones.listar` ya entrega (plan §3.3): presentación sobre dato
     existente, sin tocar el puerto;
  4. `carpeta_eliminar.html` conserva su patrón de confirmación (afectados antes,
     `confirmar=si`), solo con la presentación nueva;
  5. ningún cambio de rutas, endpoints, puertos ni comportamiento; pruebas web existentes en
     verde sin cambiar aserciones funcionales;
  6. toda cadena nueva vía `t(clave)` en los dos catálogos; P05 en verde.
- **No-objetivos:** pantallas nuevas, tarjetas resumen, filtros, acciones por fila (B40, B46,
  B47); wizard; JavaScript; tocar `app.py` o `rutas_carpetas.py` salvo import de macros si
  hiciera falta.
- **Cómo probar:** `make test` + checklist manual del plan §6 en las cuatro pantallas existentes
  (foco, tabulación, estados con icono+texto) en 1200/1024/640 px.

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

- 2026-10-03 · Decisión del PO: diferir B39 de F01 a F04. No se inicia ni se descarta; los componentes reutilizables quedan preparados para la fase de interfaz.
