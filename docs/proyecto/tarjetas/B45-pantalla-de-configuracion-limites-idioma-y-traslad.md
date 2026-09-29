# B45 — Pantalla de configuracion: limites, idioma y traslado de origenes

ESTADO: Backlog
TIPO: funcionalidad
FASE: F04
PRIORIDAD: 58
CUBRE: NFR6, NFR2, O2
PRUEBAS: P09, P05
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

- **Objetivo:** crear la pantalla de configuración de B08: parámetros generales editables con
  validación, idioma de la interfaz y traslado de orígenes (importar/exportar bundle), según la
  decisión PI-D2 del plan.
- **Contexto:** plan-interfaz.md §3.2/§3.3 (configuración), §5 (matriz) y §10-PI-D2/PI-D4 · B08
  (pantalla 4) · API-config-limites (lectura y validación que nombra la clave; hoy no hay
  escritura) · API-config-i18n · INTF-catalogo-bundle (`PuertoBundle`: exportar, vista previa,
  importar atómica — la interfaz fue excluida expresamente de B15) · componentes de B39.
  Trabajo propio de F04.
- **Ficheros:** `src/ingesta/web/app.py` (rutas `GET/POST /configuracion`),
  `plantillas/configuracion.html` (nueva), `src/ingesta/config/` (escritura validada de
  `Configuracion`), `config/i18n/*`.
- **Criterios de aceptación:**
  1. formulario con los parámetros que existan como claves de `Configuracion` (hoy:
     `frecuencia_minima`, `frecuencia_maxima`, `tamano_maximo_fuente`,
     `misfire_gracia_segundos`) y los nuevos que el PO apruebe — B08 pide también timeout por
     defecto, reintentos por defecto y «límite de peticiones por dominio» (§3.3: exige clave
     nueva) —, con nota visible de que se pueden ajustar; toda escritura pasa por la validación
     de `config` que nombra la clave; valor fuera de rango: 400 con error por campo y foco
     (plan §6.2);
  2. selector de idioma persistente por parámetro (misma regla determinista, sin
     `Accept-Language`);
  3. si el PO aprueba PI-D2-a: exportar (elegir orígenes, descargar JSON) e importar (subir,
     vista previa de conflictos, confirmar) por `PuertoBundle`, con sus estados de la matriz
     (conflicto, versión no soportada, JSON inválido); si aprueba PI-D2-b, esta tarjeta queda
     con límites + idioma y el traslado pasa a la tarjeta aparte que el PO cree entonces
     (ninguna tarjeta de CLI existe ni se crea desde B18);
  4. licencia y límite de fuentes: fuera de alcance (PI-D4);
  5. i18n es/en completo; criterios del plan §6 para configuración;
  6. e2e: lectura, escritura válida, escritura inválida (400 que nombra la clave), y (si
     PI-D2-a) import/export con doble de `PuertoBundle`.
- **No-objetivos:** credenciales (B25); edición empresarial (B17/F06); tocar el esquema del
  plano de control.
- **Cómo probar:** `make test` (e2e nueva + P05 + P09) + `make atlas-check`; recorrido manual
  §8.2.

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
