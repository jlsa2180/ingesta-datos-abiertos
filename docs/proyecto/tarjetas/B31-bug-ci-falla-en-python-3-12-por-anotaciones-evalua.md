# B31 — bug: CI falla en Python 3.12 por anotaciones evaluadas en destino.py

ESTADO: Hecho
TIPO: defecto
FASE: F01
PRIORIDAD: 1
CUBRE: —
PRUEBAS: —
RESPONSABLE: Desarrollador
MODELO: GLM 5.3 Flash
CREADA: 2026-09-24
INICIO: 2026-09-24
CIERRE: 2026-09-26
RAMA: fix/B31-python-312-anotaciones
BLOQUEO: —
APROBADO: PO · 2026-09-26
VERSION: v0.1.0

<!--
ESTADO: Backlog | Listo | En curso | En revisión | Bloqueada | Hecho | Descartada
TIPO: defecto | defecto | tecnica | docs   (los defectos cuentan en los indicadores de calidad)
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

- **Objetivo:** Restaurar la importación del paquete y la CI en Python 3.12 evitando que las anotaciones adelantadas de `destino.py` se evalúen en tiempo de ejecución
- **Contexto:** defecto urgente de compatibilidad: el proyecto declara Python `>=3.12` y CI ejecuta 3.12, mientras `DestinoRegistro` y `Repositorio` solo se importan bajo `TYPE_CHECKING` pero aparecen en la firma de `abrir_destino`; sin anotaciones diferidas, importar el módulo evalúa nombres ausentes · SUB-almacenamiento · INTF-almacenamiento-destino y API-almacenamiento-repositorio · no cambia CONTRACT-publicacion-atomica ni CONTRACT-destinos-paridad
- **Ficheros:** `src/ingesta/almacenamiento/destino.py`; prueba mínima de importación/compatibilidad en `tests/unit/test_humo.py` o un nuevo `tests/unit/test_compatibilidad_python.py`; atlas solo si cambia una interfaz (no se espera)
- **Criterios de aceptación:**
  1. `ingesta.almacenamiento.destino` y `ingesta.almacenamiento` se importan en Python 3.12 sin `NameError` por `DestinoRegistro`, `Repositorio` ni otro tipo usado solo para anotaciones
  2. las referencias de tipos permanecen fuera del ciclo de imports en ejecución (anotaciones diferidas o solución equivalente); no se trasladan los imports protegidos por `TYPE_CHECKING` al nivel de módulo si eso introduce dependencia circular
  3. se conserva sin cambios la firma pública y el comportamiento de `abrir_destino`, `Destino`, `EscrituraDestino` y `VersionAEscribir`; las implementaciones SQLite/CSV y la atomicidad siguen cubiertas por sus pruebas existentes
  4. una prueba de regresión importa la fachada y el módulo afectado, de modo que el fallo ocurra durante pytest y no solo durante la colección incidental de otros tests
  5. el job `verificar` de GitHub Actions, fijado en Python 3.12, completa `uv sync`, `make verificar` y `make test` en verde
- **No-objetivos:** no cambiar la versión de Python de CI ni relajar `requires-python`; no refactorizar destinos o repositorio; no cambiar SQL, persistencia, APIs, contratos ni dependencias; no corregir avisos ajenos
- **Cómo probar:** en Python 3.12 ejecutar `uv run python -c "import ingesta.almacenamiento; import ingesta.almacenamiento.destino"` y `make verificar test`; confirmar después el job `verificar` del push/PR en GitHub Actions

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

```text
Ronda 1 · Revisor: Validador · Claude Sonnet 5   Modo: completa   Commit/rama revisada: 69c6a42 · fix/B31-python-312-anotaciones (main...rama)
Verificación: make verificar test → verde (0 errores, 5 avisos ajenos; 357 pruebas, cobertura 98 %). CI run 36086469850 (headSha 69c6a42, job verificar, Python 3.12.14): success, 357 passed
Criterios de la tarjeta: cumplidos
  1. import de ingesta.almacenamiento y .destino en 3.12.13 local: OK; sobre main falla con NameError: DestinoRegistro
  2. imports de DestinoRegistro/Repositorio siguen bajo TYPE_CHECKING (destino.py:19-21); sin imports nuevos en ejecución
  3. código de producción: solo +5 líneas (comentario + from __future__ import annotations); firmas y comportamiento intactos
  4. tests/unit/test_compatibilidad_python.py importa fachada y módulo de forma explícita
  5. Actions en verde con 3.12 sobre el HEAD de la rama
Checklist de lineamientos: ✓ 1-8
Hallazgos: Ninguno bloqueante. Menor: la regresión solo protege cuando pytest corre en <3.14 (en 3.14 las anotaciones ya son diferidas); el job de CI en 3.12 la hace efectiva.
Veredicto: VISTO BUENO   (el Validador nunca escribe APROBADO: eso es del PO)
```

## Cambios

<!-- Lo que irá al CHANGELOG al publicar (make release). Tipos: Añadido, Cambiado, Corregido, Eliminado, Seguridad.
     Si no hay nada visible para el usuario, escribe "- sin cambios visibles". -->

- Corregido: importación de `ingesta.almacenamiento` (y `ingesta.almacenamiento.destino`) en Python 3.12: las anotaciones de `abrir_destino` se guardan sin evaluar (PEP 563) y ya no lanzan `NameError` por los tipos bajo `TYPE_CHECKING`.
- Impacto en comportamiento: ninguno en ejecución: firma y comportamiento de `abrir_destino`, `Destino`, `EscrituraDestino` y `VersionAEscribir` intactos; sin nuevos imports en ejecución (los tipos siguen bajo `TYPE_CHECKING`, sin ciclo).
- Atlas actualizado: generado (41→42 pruebas; sin cambios de interfaces ni contratos) · nueva prueba `tests/unit/test_compatibilidad_python.py`

## Notas

<!-- Diario breve con fecha: qué avancé · qué bloquea · qué sigue. -->

- 2026-09-24 · Marcada urgente por el PO: prioridad 1 y Listo. El arreglo debe ser quirúrgico; no se acepta ocultar el defecto ejecutando CI con otra versión.
  ⏱ proceso: 5 min · 📖 leídos: ESTADO, B31, workflow verificar, `destino.py`, interfaces y contratos de almacenamiento · ⚠️ fricción: el entorno local activo usa Python 3.14; la regresión decisiva es el job 3.12 de CI
- 2026-09-24 · Reproducido el `NameError` en 3.12.13 local y arreglado con `from __future__ import annotations` (PEP 563) en `destino.py`, sin tocar los imports de `TYPE_CHECKING` ni la firma de `abrir_destino`; nueva `tests/unit/test_compatibilidad_python.py`. `make verificar test` en verde local (357 pruebas) y job `verificar` de Actions en verde con Python 3.12 (run 36086168824). Sigue: revisión del Validador.
  ⏱ proceso: 40 min · 📖 leídos: AGENTS.md, AGENTS.proyecto.md, ficha del desarrollador, B31, ESTADO, atlas de almacenamiento (CHANGE-MAP), `destino.py`, `repositorio.py`, `__init__.py` de almacenamiento, `test_humo.py`, pyproject.toml, workflow verificar · ⚠️ fricción: primera ejecución de CI en rojo por atlas desfasado — la prueba nueva obliga a regenerar y subir el atlas dentro de la rama
