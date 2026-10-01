# B26 — Portabilidad: verificación en macOS, Windows y Linux

ESTADO: Backlog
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

- **Objetivo:** Demostrar, desde tres instalaciones limpias, que la misma revisión de la app
  ejecuta la ingesta versionada de World Bank en macOS, Windows y Linux con el mismo resultado.
- **Contexto:** NFR1 · P04 · `docs/proyecto/plan-pruebas.md` §3, §4 y §6 paso 2 ·
  `README.md` §Requisitos/Puesta en marcha · `pyproject.toml` y `uv.lock` fijan Python 3.12 y
  dependencias · `tests/e2e/test_ingesta_json_api.py` recorre el flujo real
  `FuenteJsonApi` → núcleo → SQLite, mientras `respx` sirve las fixtures versionadas de
  `tests/fixtures/worldbank/` sin llamar a la fuente real. La comprobación debe usar el mismo
  commit en los tres sistemas y directorios nuevos, sin reutilizar `.venv`, cachés del proyecto,
  configuración ni bases de datos de otra instalación. `make setup` no es el guion común porque
  Windows no incluye `make`; los comandos portables de P04 son `uv` + `pytest`. Si aparece una
  diferencia, consultar solo la ficha del subsistema afectado en `docs/atlas/INDEX.md` y su fila
  CHANGE-MAP/contrato.
- **Ficheros:** esta tarjeta (evidencia y notas) · `docs/proyecto/plan-pruebas.md` (estado y
  referencia a la evidencia al completar P04) · solo los ficheros de producto/prueba que exija
  una diferencia reproducida. No modificar `.github/workflows/verificar.yml`: lo gestiona el kit.
- **Criterios de aceptación:**
  1. Hay evidencia de macOS, Windows y Linux para el mismo SHA: edición/versión del SO,
     arquitectura, `python --version`, `uv --version`, SHA, comandos ejecutados, código de salida
     y salida textual. Cada instalación parte de un clon/directorio nuevo y el comando
     `uv sync --frozen --python 3.12` termina con código 0.
  2. En los tres sistemas, `uv run pytest
     tests/e2e/test_ingesta_json_api.py::test_la_ingesta_worldbank_publica_la_version_y_entrega_el_mapeo_al_catalogo
     -q` termina con código 0. Esa prueba verifica en SQLite la misma secuencia:
     `ok_con_cambios` (3 nuevas), `ok_sin_cambios` y `ok_con_cambios` (1 cambiada), sin red real.
  3. La evidencia permite comparar los tres resultados y concluye explícitamente P04 como
     `pasa` solo si no hay divergencias. Toda divergencia se reproduce, se corrige con prueba de
     regresión dentro de B26 o se registra en una tarjeta de defecto; un defecto bloqueante deja
     P04 pendiente e impide cerrar F01.
  4. `docs/proyecto/plan-pruebas.md` cambia P04 de `pendiente` a `pasa` y enlaza la evidencia solo
     después de cumplir 1–3; `make verificar test` queda en verde.
- **No-objetivos:** empaquetado como app de escritorio · probar fuentes reales o regrabar fixtures
  · validar P11/B37 · ampliar la matriz a otras versiones de Python/SO · cambiar el CI gestionado
  por el kit sin una tarjeta/decisión separada.
- **Cómo probar:**
  1. El responsable proporciona tres entornos independientes: macOS, Windows y Linux. En cada uno
     instala Git, Python 3.12 y `uv`; no copia `.venv`, `.env`, SQLite ni salidas entre sistemas.
  2. Clona la rama de B26 en una carpeta nueva, fija el mismo SHA candidato y registra el entorno:
     `git rev-parse HEAD`, `python --version` y `uv --version` (en Windows, desde PowerShell).
  3. Ejecuta `uv sync --frozen --python 3.12` y el selector `pytest` del criterio 2. Conserva salida
     y código de salida sin editar. La descarga de dependencias puede usar red; la ingesta no llama
     a servidores externos porque `respx` responde desde `tests/fixtures/worldbank/`.
  4. Registra una tabla de evidencia con una fila por SO y columnas: proveedor/equipo, SO+versión,
     arquitectura, Python, uv, SHA, instalación, ingesta, enlace/log y observaciones. Adjunta los
     logs o un enlace estable; no basta declarar «funciona».
  5. Compara las tres filas con la secuencia esperada del criterio 2, trata diferencias según el
     criterio 3 y ejecuta `make verificar test` en la rama antes de revisión.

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
- 2026-10-01 · Preparación de DoR, sin iniciar B26 ni ejecutar P04. Disponibilidad comprobada desde
  el host: macOS 26.6.2 arm64 con `uv` 0.11.23; no hay Docker/Podman, VM, WSL ni PowerShell para
  disponer localmente de Linux o Windows. GitHub Actions configura únicamente `ubuntu-latest`:
  hubo ejecuciones Linux en verde el 2026-09-30, pero la de `main` 2958913 del 2026-10-01 fue
  cancelada tras 15 min porque ningún runner alojado adquirió el trabajo. No hay runner Windows
  configurado ni otro entorno Windows confirmado. Bloqueo previo a autorizar: identificar y
  reservar un Windows real o runner Windows capaz de conservar la evidencia; confirmar también
  una ejecución Linux adquirida para el SHA candidato. B37 y su aceptación P11 no se tocaron.
- 2026-10-01 · Estado conservado en Backlog: el brief y el guion son verificables, y el WIP
  permitiría otra tarjeta (`Listo` 1/5; trabajo activo conocido 1/2), pero la dependencia externa
  de Windows aún impide completar P04 sin detener al Desarrollador.

⏱ proceso: 18 min · 📖 leídos: AGENTS.md, AGENTS.proyecto.md, ESTADO.md, ficha del Coordinador,
marco-trabajo.md, roadmap.md §F01, tarjeta B26, plan-pruebas.md §1–§8, charter.md §NFR,
atlas/INDEX.md, README.md, Makefile, pyproject.toml, workflow verificar, fixture World Bank y prueba
e2e seleccionada · ⚠️ fricción: la rama `docs/B26-portabilidad` ya estaba ligada a otro worktree;
se usó `docs/B26-portabilidad-dor`. El CI Linux más reciente no obtuvo runner y no existe entorno
Windows confirmado.
