# B31 — bug: CI falla en Python 3.12 por anotaciones evaluadas en destino.py

ESTADO: En curso
TIPO: defecto
FASE: F01
PRIORIDAD: 1
CUBRE: —
PRUEBAS: —
RESPONSABLE: Desarrollador
MODELO: GLM 5.3 Flash
CREADA: 2026-09-24
INICIO: 2026-09-24
CIERRE: —
RAMA: fix/B31-python-312-anotaciones
BLOQUEO: —
APROBADO: —
VERSION: —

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

## Cambios

<!-- Lo que irá al CHANGELOG al publicar (make release). Tipos: Añadido, Cambiado, Corregido, Eliminado, Seguridad.
     Si no hay nada visible para el usuario, escribe "- sin cambios visibles". -->

- Añadido: …
- Impacto en comportamiento: …
- Atlas actualizado: generado · subsistemas/… · INTERFACES API-… · CONTRATOS … · ninguno

## Notas

<!-- Diario breve con fecha: qué avancé · qué bloquea · qué sigue. -->

- 2026-09-24 · Marcada urgente por el PO: prioridad 1 y Listo. El arreglo debe ser quirúrgico; no se acepta ocultar el defecto ejecutando CI con otra versión.
  ⏱ proceso: 5 min · 📖 leídos: ESTADO, B31, workflow verificar, `destino.py`, interfaces y contratos de almacenamiento · ⚠️ fricción: el entorno local activo usa Python 3.14; la regresión decisiva es el job 3.12 de CI
