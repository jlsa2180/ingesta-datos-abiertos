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

- **Objetivo:** Confirmar o reabrir ADR-0001, ADR-0002, ADR-0003 y ADR-0005 con una PoC de media jornada antes del primer commit de producto
- **Contexto:** bloquea el cierre de F00 y, por tanto, el inicio de B19 · D1, D2, D3, D11 · ADR-0001, ADR-0002, ADR-0003 y ADR-0005 (aceptada) · `analisis-mercado.md` DM1
- **Ficheros:** rama `poc/B02-nucleo` (nunca se fusiona): `poc/README.md`, `poc/` (scripts, datos temporales ignorados y resultados resumidos)
- **Criterios de aceptación:**
  1. ejecutar tres escenarios reproducibles: API JSON simulada, la misma API mediante `dlt` y consulta real de lectura a HDX CKAN; documentar comando, duración y resultado de cada uno
  2. comparar `httpx` puro y `dlt` sobre la misma entrada: líneas y dependencias añadidas, paginación, normalización, manejo de error y encaje con una interfaz `Fuente`; concluir cuál se adopta
  3. probar ADR-0005 con el mismo conjunto de filas en dos orígenes: uno `sqlite_interna` y otro `csv`, ambos con clave configurada; una segunda carga debe identificar al menos una fila nueva, una cambiada y una eliminada mediante `EstadoFila`, con los mismos conteos
  4. registrar en §Notas un veredicto separado para cada ADR; cualquier rechazo o cambio material exige un ADR sustitutorio antes de B19
  5. completar únicamente las celdas marcadas «por verificar» de las cinco fuentes MVP en `inventario-fuentes.md`, citando la URL y la fecha comprobada
- **No-objetivos:** no crear la estructura de producto (B19); no convertir la PoC en tests de producto; no fusionar la rama `poc/B02-nucleo`; no modificar ADRs aceptadas
- **Cómo probar:** seguir desde limpio los comandos de `poc/README.md`; adjuntar en §Notas la salida resumida, la tabla comparativa, los conteos de ambos destinos y el veredicto por ADR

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
