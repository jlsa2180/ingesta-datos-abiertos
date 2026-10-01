# B26 — Portabilidad: verificación en macOS, Windows y Linux

ESTADO: Listo
TIPO: tecnica
FASE: F01
PRIORIDAD: 16
CUBRE: NFR1
PRUEBAS: P04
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

- **Objetivo:** Demostrar, desde instalaciones limpias del mismo commit, que la aplicación se
  instala con el lock vigente y ejecuta la misma ingesta de fixture en macOS, Windows y Linux,
  dejando evidencia reproducible para resolver P04
- **Contexto:** NFR1 · `plan-pruebas.md` P04 y §6 paso 2 · Python 3.12 y `uv.lock` son
  la base común · las rutas y temporales deben ser portables y no depender de shell POSIX.
  B37/P11 continúa en paralelo durante su ventana de siete días: B26 usa exclusivamente un
  checkout, entorno, fixture y temporales propios, sin acceder a la instalación de aceptación
- **Ficheros:** nuevo `docs/proyecto/aceptacion/P04.md`; nuevo workflow de proyecto
  `.github/workflows/portabilidad.yml` para ejecutar el guion en runners limpios cuando proceda;
  `docs/proyecto/plan-pruebas.md` solo para registrar el veredicto final de P04; ajustes de
  portabilidad y sus pruebas únicamente si el guion descubre un defecto reproducible. No modificar
  `.github/workflows/verificar.yml`, gestionado por el kit
- **Criterios de aceptación:**
  1. `docs/proyecto/aceptacion/P04.md` define un único guion copiable, sin `make` ni sintaxis
     específica de Bash o PowerShell, que parte de un checkout limpio, fija Python 3.12, ejecuta
     `uv sync --frozen` y registra commit, SO, arquitectura y versiones de Python y `uv`
  2. macOS, Windows y Linux ejecutan el mismo commit, `uv.lock`, comandos y fixture versionada;
     cada ejecución usa un entorno virtual y directorio temporal nuevos, sin base, caché de
     aplicación, configuración ni artefactos de otra plataforma
  3. en los tres sistemas la importación de `ingesta` funciona y
     `tests/e2e/test_ingesta_archivo.py` termina en verde, sin red externa y con los mismos
     resultados observables que aserta la prueba (estado y conteos), no con una comparación de
     bytes de SQLite dependiente de plataforma
  4. un workflow nuevo, propiedad del proyecto, ejecuta al menos `ubuntu-latest` y
     `windows-latest` en trabajos separados y conserva sus logs; macOS puede acreditarse con un
     runner limpio o con el procedimiento local aislado del guion. Ningún trabajo cancelado o
     omitido cuenta como evidencia
  5. la evidencia por sistema identifica commit, imagen/versión del SO, arquitectura, Python,
     `uv`, comandos, salida y código final; una tabla resume `CUMPLE`/`NO CUMPLE` sin guardar
     secretos, datos reales ni entornos virtuales
  6. cualquier diferencia se reproduce en un checkout limpio: si requiere código, se abre una
     tarjeta de defecto con prueba de regresión; si solo requiere documentación o workflow, se
     corrige dentro de B26. No se ocultan fallos con comandos alternativos por plataforma
  7. P04 permanece `pendiente` hasta que las tres evidencias válidas cumplan; solo entonces se
     actualiza a `pasa` y `make verificar test` queda verde
  8. ninguna ejecución de B26 lee o modifica la instalación, base, procesos, configuración,
     fuentes, credenciales, tarjeta ni evidencia de B37/P11
- **No-objetivos:** no empaquetado como aplicación de escritorio, instalador nativo, firma o
  publicación; no ampliar versiones de Python; no probar fuentes reales, red, scheduler ni P11;
  no resolver defectos funcionales ajenos mediante esta tarjeta; no modificar ficheros del kit;
  no tocar ni reutilizar recursos o evidencia de B37
- **Cómo probar:** seguir literalmente `docs/proyecto/aceptacion/P04.md` sobre el mismo commit en
  los tres sistemas; conservar los logs del workflow y la evidencia local aislada; ejecutar al
  final `make verificar test` en un entorno compatible con `make`. El núcleo portable del guion es
  `uv sync --frozen --python 3.12`, la sonda de entorno/importación y
  `uv run --python 3.12 pytest -q tests/e2e/test_ingesta_archivo.py`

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

- 2026-09-21 · Nueva en la migración: `make verificar` detectó que NFR sin tarjeta tenía caso obligatorio en F01.
- 2026-10-01 · DoR completada y P04 separado de B37. macOS 26.6.2 arm64 disponible y
  comprobado en worktree aislado con Python 3.12.13: `uv sync --frozen` y las 2 pruebas E2E de
  ingesta de fichero pasan. Linux está disponible mediante GitHub Actions (`ubuntu-latest`) y
  tiene ejecuciones anteriores verdes, pero la ejecución del commit actual fue cancelada antes
  de ejecutar pasos y no sirve como evidencia. Windows no tiene job configurado ni evidencia.
  No hay Docker ni Podman local para una comprobación Linux independiente. Estos puntos no
  impiden autorizar el trabajo, pero Windows y una ejecución Linux no cancelada bloquean cerrar
  P04.
