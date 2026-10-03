# B49 — mantenimiento: corregir notas de v0.4.0 y soporte de cambios multilinea del kit

ESTADO: Hecho
TIPO: tecnica
FASE: F01
PRIORIDAD: 10
CUBRE: —
PRUEBAS: —
RESPONSABLE: Desarrollador
MODELO: GLM 5.3 Flash
CREADA: 2026-10-03
INICIO: 2026-10-03
CIERRE: 2026-10-03
RAMA: feat/B49-fe-erratas-v040
BLOQUEO: —
APROBADO: PO · 2026-10-03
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

- **Objetivo:** Corregir de forma auditable las notas publicadas de `v0.4.0` mediante una fe de
  erratas generada por el kit y evitar que futuras releases trunquen las entradas multilínea de
  §Cambios, sin reescribir el commit `599e8cf` ni mover o sustituir la etiqueta anotada `v0.4.0`
- **Contexto:** mantenimiento de trazabilidad, sin cambio de producto ·
  `docs/proceso/trazabilidad-auditoria.md` §Evidencias y checklist de release ·
  `docs/proceso/lineamientos-desarrollo.md` §Documentación · el kit 1.14.3 implementa
  `Tarjeta.cambios()` en `scripts/seg_base.py` leyendo cada renglón de forma independiente y
  `release()` en `scripts/seguimiento.py` consume ese resultado. Por ello cada entrada envuelta
  queda reducida a su primera línea en `docs/proyecto/CHANGELOG.md`. En `v0.4.0`, B18, B25 y B26
  están truncadas; B37 conserva el marcador vacío de plantilla bajo `Añadido`, que el kit
  descarta, y no produjo nota.
  El tag anotado `v0.4.0` apunta al commit de release y ambos son evidencia inmutable
- **Ficheros:** en el repositorio del kit, `scripts/seg_base.py`, `scripts/seguimiento.py`,
  `kit.mk`, la ayuda/plantilla que documente el nuevo comando y pruebas unitarias del seguimiento;
  en este proyecto, `docs/proyecto/tarjetas/B37-validar-p11-con-fuentes-reales-durante-una-semana.md`
  para sustituir el marcador por una nota válida y `docs/proyecto/CHANGELOG.md` exclusivamente
  mediante el comando nuevo del kit; actualizar el kit instalado solo con `make actualizar-kit`
- **Criterios de aceptación:**
  1. `Tarjeta.cambios()` reconoce una entrada cuyo primer renglón comienza por
     `- Añadido|Cambiado|Corregido|Eliminado|Seguridad:` y concatena sus renglones indentados de
     continuación hasta la siguiente viñeta o encabezado, normalizando el espacio sin perder
     Markdown; no incorpora `Impacto en comportamiento`, `Atlas actualizado`, comentarios HTML,
     listas de otras secciones ni una segunda entrada
  2. la regresión del kit cubre entradas de una y varias líneas, varias entradas consecutivas,
     líneas en blanco, texto Markdown, marcadores de plantilla/vacíos y campos auxiliares; falla
     con la implementación 1.14.3 y pasa con la corrección
  3. el kit ofrece y documenta un comando explícito, propuesto como
     `make fe-erratas V=0.4.0`, que exige una versión ya presente en el changelog y una etiqueta
     `v0.4.0` existente, selecciona las tarjetas con `VERSION: v0.4.0`, rechaza cualquiera sin
     línea válida o con marcador y genera una fe de erratas completa a partir de sus §Cambios
  4. la salida se inserta como bloque generado y delimitado `Fe de erratas de 0.4.0`, separado de
     la entrada histórica: declara que corrige solo las notas y no el contenido publicado. Repetir
     el comando con las mismas tarjetas reemplaza ese bloque de forma determinista, sin duplicarlo;
     no cambia entradas de otras versiones
  5. antes de generar, B37 contiene una nota válida y factual bajo §Cambios:
     `Cambiado: P11 queda registrado como pasa con observaciones tras una observación abreviada
     de 71 h 26 min; no acredita las 168 horas del criterio original, hubo 51 intervalos sin
     ejecución por origen y no se observó un cambio posterior de las fuentes reales`
  6. la fe de erratas recoge completas las entradas de B18, B25 y B26 y la nueva entrada de B37,
     agrupadas por tipo y con su ID; una prueba dorada compara el bloque generado con esas cuatro
     tarjetas y demuestra que no termina en fragmentos como `inventario verificable`,
     `cifrar antes de` o `jobs separados sobre`
  7. las comprobaciones antes y después muestran que `git rev-parse v0.4.0^{commit}` sigue siendo
     `599e8cf0138bb844d5b93c0eba301652c52fbcc0`, que el objeto tag anotado conserva su identidad y
     sigue siendo `2eb52bf6ce832e4bf15e1405ea605c5249bfed8f`, y que no se ha usado `git tag -f`,
     rebase, amend ni push forzado
  8. la corrección se publica primero en el repositorio del kit con sus pruebas; este proyecto la
     incorpora mediante `make actualizar-kit`, ejecuta el comando de fe de erratas y termina con
     `make verificar test` verde. El diff del proyecto no contiene edición manual de
     `docs/proyecto/CHANGELOG.md` ni de `scripts/`, `kit.mk` o `docs/proceso/`
- **No-objetivos:** no alterar código de ingesta, comportamiento, APIs, atlas ni casos P; no
  cambiar el contenido aprobado de B18/B25/B26 salvo detectar otra incorrección separada; no
  presentar B37 como siete días cumplidos; no reconstruir, borrar o mover `v0.4.0`; no modificar
  directamente ficheros generados o gestionados por el kit; no publicar una versión nueva del
  producto como sustitución de la fe de erratas
- **Cómo probar:** en un clon temporal del kit, ejecutar sus pruebas y una fixture con cuatro
  tarjetas equivalentes a B18/B25/B26/B37; instalar esa versión con `make actualizar-kit` en una
  rama de B49; guardar `TAG_COMMIT=$(git rev-parse 'v0.4.0^{commit}')` y
  `TAG_OBJECT=$(git rev-parse v0.4.0)`; ejecutar `make fe-erratas V=0.4.0` dos veces y comprobar
  que la segunda no cambia el árbol, que hay un solo bloque de errata y que contiene las cuatro
  notas completas; confirmar ambos identificadores del tag, ejecutar `make verificar test` y
  revisar `git diff` para demostrar que CHANGELOG solo cambió a través del comando y que los
  ficheros gestionados proceden de la actualización del kit

## Revisión

<!-- Plantilla C (la rellena el Validador). Una ronda = un bloque; si hay CAMBIOS, la siguiente ronda AÑADE otro bloque
     debajo (no se borra el anterior): así se mide el retrabajo. -->

```text
Ronda 1 · Revisor: Validador · Claude (Sonnet 5.5)   Modo: completa (kit y trazabilidad de release)   Commit/rama revisada: 5f930ec · feat/B49-fe-erratas-v040 (+ kit 5b46615, main del repo del kit)
Verificación: kit `make test` → 33 pruebas OK (clon limpio de origin/main en 5b46615). Proyecto `CI=1 make verificar test` → verde (verificar: 0 errores, 2 avisos de diario ya existentes; atlas OK; 827 pruebas, cobertura 98 %).
Criterios de la tarjeta: cumplidos 1-8 (detalle abajo)
  1. ✓ `Tarjeta.cambios()` une renglones de continuación hasta viñeta, encabezado o línea en blanco; excluye comentarios HTML, marcadores, Impacto/Atlas y sublistas.
  2. ✓ 5 pruebas unitarias + 1 de punta a punta (4 tarjetas equivalentes a B18/B25/B26/B37). Reproducido: con `seg_base.py` de 1.14.3 (bec7ed9) fallan 4 de las 5 unitarias; la de fe de erratas no puede pasar sin el comando.
  3. ✓ `make fe-erratas V=0.4.0` exige versión en el changelog y etiqueta existente, selecciona `VERSION: v0.4.0`, rechaza tarjeta sin nota válida (probado con el marcador).
  4. ✓ Bloque delimitado `Fe de erratas de 0.4.0`, con declaración de alcance. Reproducido: re-ejecutar el comando en la rama deja `git status` limpio; un solo bloque; entrada histórica `## [0.4.0]` y otras versiones intactas (la prueba del kit comprueba además 0.5.0).
  5. ✓ B37 contiene exactamente la nota factual del criterio 5 (diff de la tarjeta: solo esa línea sustituye al marcador).
  6. ✓ Bloque con las notas completas de B18 (2), B25 (2+2) y B26 (1) más B37 (1), agrupadas Añadido/Cambiado/Seguridad con ID; sin los fragmentos `inventario verificable`, `cifrar antes de`, `jobs separados sobre` al final de nota; prueba dorada en el kit.
  7. ✓ `v0.4.0^{commit}` = 599e8cf0138bb844d5b93c0eba301652c52fbcc0 y objeto tag = 2eb52bf6ce832e4bf15e1405ea605c5249bfed8f (local y en origin); reflog sin tag -f, amend ni rebase; 5 commits de la rama lineales sobre main.
  8. ✓ Kit publicado antes (5b46615, en origin/main, versión 1.15.0, pruebas incluidas). En el proyecto: `kit.mk`, `scripts/seg_base.py`, `scripts/seguimiento.py` y `docs/plantillas/tarjeta.md` son byte a byte los del kit 5b46615 (diff vacío); sin cambios en `docs/proceso/`; el CHANGELOG solo difiere por el bloque que reproduce el comando (regenerado aquí = idéntico).
Checklist de lineamientos: ✓ 1-8 (sin código de ingesta ni atlas tocados; commits con identidad y formato válidos)
Hallazgos:
  1. (menor) `make actualizar-kit` ha vuelto a crear `.pre-commit-config.yaml` (40 líneas), que B28 retiró por inerte (5c1995a). Llega por el manifiesto `iniciales` del kit, no por edición manual, pero el PO debería decidir si lo conserva o lo retira en una tarjeta aparte. Nota para el kit/B28: re-copia ficheros iniciales que el proyecto eliminó.
  2. (menor) `cambios()` acepta como continuación también un renglón sin sangría que siga a la entrada sin línea en blanco (el criterio 1 habla de renglones indentados). No afecta a las tarjetas actuales ni a las cuatro de v0.4.0; sin acción.
  3. (menor) Fricción B48 ya declarada: `make estado/verificar` en worktrees requiere `CI=1`. Fuera de alcance; nota para B48.
Veredicto: VISTO BUENO   (el Validador nunca escribe APROBADO: eso es del PO)
```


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

- Corregido: generación de notas de versión con entradas multilínea completas y fe de erratas
  auditable para `v0.4.0`, sin alterar su commit ni su etiqueta
- Impacto en comportamiento: ninguno en la aplicación; cambia solo la trazabilidad de releases
- Atlas actualizado: ninguno

## Notas

<!-- Diario breve con fecha: qué avancé · qué bloquea · qué sigue. -->

- 2026-10-03 · Defecto reproducido en kit 1.14.3: `Tarjeta.cambios()` aplica la expresión
  regular por renglón y `release()` solo recibe el primer renglón. La entrada 0.4.0 publicada
  muestra siete fragmentos truncados de B18/B25/B26 y omite B37 porque su marcador es vacío.
  Se propone un bloque de fe de erratas idempotente generado por el kit. No se editaron
  CHANGELOG, scripts gestionados, commit ni tag.
  ⏱ proceso: 20 min · 📖 leídos: ESTADO, CHANGELOG 0.4.0, §Cambios de B18/B25/B26/B37,
  seg_base.py, seguimiento.py y reglas de release/trazabilidad · ⚠️ fricción: el kit carece de
  comando para corregir metadatos de una versión ya etiquetada

- 2026-10-03 · Implementado y en revisión. Kit 1.15.0 publicado primero en su repo (commit
  `5b46615`, push a `main`): `Tarjeta.cambios()` une los renglones indentados de continuación,
  `make fe-erratas V=X.Y.Z` idempotente y 6 pruebas nuevas (la regresión falla con 1.14.3 y pasa
  con la corrección; la dorada usa cuatro tarjetas equivalentes a B18/B25/B26/B37). Traído aquí
  solo con `make actualizar-kit` + `make registrar-kit`. §Cambios de B37 con la nota factual del
  criterio 5 y fe de erratas de v0.4.0 generada con el kit en dos pasadas byte a byte iguales:
  4 tarjetas, 8 notas completas, un solo bloque delimitado, entrada histórica intacta.
  `v0.4.0^{commit}` sigue en `599e8cf0138bb844d5b93c0eba301652c52fbcc0` y el objeto anotado en
  `2eb52bf6ce832e4bf15e1405ea605c5249bfed8f`; sin `tag -f`, rebase, amend ni push forzado.
  ⏱ proceso: 75 min · 📖 leídos: ESTADO, B49, §Cambios de B18/B25/B26/B37, ficha de Desarrollador,
  kit.mk, seg_base.py, seguimiento.py, test_kit.py, CHANGELOG 0.4.0 · ⚠️ fricción: B48 (el kit
  asume `.git` directorio) obliga a `CI=1` en `make estado/verificar` dentro de worktrees; su
  arreglo no se toca en esta tarjeta
