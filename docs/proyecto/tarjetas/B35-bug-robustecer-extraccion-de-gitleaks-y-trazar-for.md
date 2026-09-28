# B35 — bug: Robustecer extracción de gitleaks y trazar formateo mecánico de B28

ESTADO: En curso
TIPO: defecto
FASE: F01
PRIORIDAD: 11
CUBRE: NFR5
PRUEBAS: —
RESPONSABLE: Desarrollador
MODELO: GLM 5.3 Flash
CREADA: 2026-09-27
INICIO: 2026-09-27
CIERRE: —
RAMA: fix/B35-gitleaks-extraccion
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

- **Objetivo:** Hacer que la instalación fijada de gitleaks falle cerrada, con limpieza e instrucciones accionables, también cuando el paquete verificado no se puede extraer, y conservar la trazabilidad del formateo mecánico que entró en B28.
- **Contexto:** mantenimiento de la herramienta de seguridad estática entregada por B28 (NFR5) · hallazgos menores 1 y 2 de su ronda 1 de revisión · `make secretos`/`make test` · no pertenece a un SUB ni a una fila del CHANGE-MAP del código de producto y no cambia API/CONTRACT · B28 ya registra que `2e92535` solo reformateó dos cadenas de `src/ingesta/fuentes/_tabla_sencilla.py`, sin cambio textual ni funcional
- **Ficheros:** `tools/gitleaks.py`; pruebas unitarias nuevas o ampliadas bajo `tests/unit/` para la descarga/extracción; esta tarjeta B35 para la trazabilidad; `docs/proyecto/tarjetas/B28-realojar-el-escaneo-de-secretos-gitleaks-tras-reti.md` solo si hace falta añadir una referencia cruzada a B35; atlas generado si cambia el inventario de pruebas
- **Criterios de aceptación:**
  1. `descargar` captura los fallos al abrir o extraer un TAR/ZIP, la ausencia del miembro ejecutable esperado y los errores de E/S de esa fase; ninguno expone una traza Python sin tratar
  2. cualquiera de esos fallos termina con código distinto de cero, conserva el fallo cerrado y muestra un mensaje que identifica la extracción fallida e incluye las instrucciones accionables de instalación/reintento ya usadas por B28
  3. tras cada fallo de extracción no queda el archivo `*.descarga`, el ejecutable destino ni otro artefacto parcial creado por el intento; la prueba usa un directorio temporal y confirma explícitamente la limpieza
  4. la extracción TAR invoca la biblioteca estándar con `filter="data"` explícito, sin el aviso de cambio de comportamiento de Python 3.14; la extracción ZIP mantiene una protección equivalente dentro del alcance actual
  5. pruebas sin red real cubren, como mínimo, un TAR corrupto con checksum aceptado por la sonda, un ZIP corrupto, un paquete válido sin el miembro esperado y la limpieza posterior; las sondas no crean ni versionan secretos
  6. la descarga válida, la comprobación de SHA-256, la versión fijada 8.21.2, las plataformas soportadas, `GITLEAKS_BIN`, `--redact` y el escaneo del historial completo conservan el comportamiento de B28
  7. queda trazado explícitamente que `2e92535` fue un formateo mecánico de dos cadenas de `src/ingesta/fuentes/_tabla_sencilla.py`, incorporado en B28 para resolver un lint preexistente: no cambió el texto de los errores ni el comportamiento y no se revierte ni se vuelve a modificar ese fichero en B35
  8. `make verificar test secretos` queda en verde y `git diff main...HEAD -- src/ingesta/fuentes/_tabla_sencilla.py` no contiene cambios de B35
- **No-objetivos:** no actualizar gitleaks ni sus checksums; no cambiar las reglas o allowlist, el alcance del historial, `make secretos`, CI, ganchos o pre-commit; no modificar código de producto, incluido `_tabla_sencilla.py`; no reescribir B28 ni su historial; no ampliar este trabajo a un instalador genérico ni añadir dependencias; no implementar B23
- **Cómo probar:** con dobles de `urlretrieve` y paquetes construidos en directorios temporales, ejecutar las pruebas unitarias de extracción para TAR/ZIP corruptos y miembro ausente, comprobando código de salida, instrucciones y ausencia de temporales/destino; ejecutar `make verificar test secretos`; inspeccionar `git show 2e92535` y confirmar que el diff de B35 no toca `_tabla_sencilla.py` (PRUEBAS: —, no crea ni completa un caso P del plan)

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

- 2026-09-27 · DoR completado a partir de los dos hallazgos menores de la ronda 1 de B28 y de la orden del PO de conservar la trazabilidad de `2e92535`. Queda Listo: no tiene dependencias, el WIP lo permite y no bloquea B23; prioridad 11 propuesta, inmediatamente después de B23, porque el checksum ya reduce la probabilidad pero el fallo cerrado de seguridad debe quedar cubierto en F01. Sigue: ratificación de prioridad y autorización del PO al Desarrollador.
  ⏱ proceso: 12 min · 📖 leídos: ESTADO, B28 ronda 1 y notas, B31 como referencia de defecto, roadmap F01, plan de pruebas §2, atlas INDEX/LIMITACIONES, `tools/gitleaks.py`, canaria B28, Makefile y tablero · ⚠️ fricción: el hallazgo combina una corrección ejecutable con una trazabilidad documental ya presente en B28; B35 la hace explícita sin fingir un cambio funcional ni volver a tocar `_tabla_sencilla.py`
- 2026-09-27 · El PO autoriza B35 al Desarrollador como siguiente tarjeta. Prioridad 11 ratificada; B36 queda a continuación con prioridad 12. B35 permanece Listo hasta que el Desarrollador inicie su rama.
