# B49 — mantenimiento: corregir notas de v0.4.0 y soporte de cambios multilinea del kit

ESTADO: En revisión
TIPO: tecnica
FASE: F01
PRIORIDAD: 10
CUBRE: —
PRUEBAS: —
RESPONSABLE: Desarrollador
MODELO: GLM 5.3 Flash
CREADA: 2026-10-03
INICIO: 2026-10-03
CIERRE: —
RAMA: feat/B49-fe-erratas-v040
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
