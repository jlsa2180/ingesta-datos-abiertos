# B30 — Historial auditable de cambios en rutas de extracción

ESTADO: En curso
TIPO: funcionalidad
FASE: F01
PRIORIDAD: 4
CUBRE: —
PRUEBAS: —
RESPONSABLE: Desarrollador
MODELO: GLM 5.3 Flash
CREADA: 2026-09-24
INICIO: 2026-09-24
CIERRE: —
RAMA: feat/B30-historial-rutas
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

- **Objetivo:** Mantener un historial inmutable y consultable de cada alta o cambio de `Campo.ruta_extraccion`, confirmado en la misma transacción que el estado vigente del campo
- **Contexto:** prerrequisito de B09 · SUB-catalogo y SUB-almacenamiento · CHANGE-MAP de almacenamiento: nueva migración y cambio de entidad `Campo` · nueva INTF-catalogo-rutas-extraccion, expuesta a `fuentes` sin SQL · API-almacenamiento-repositorio · CONTRACT-historial-rutas-atomico, CONTRACT-esquema-versionado y CONTRACT-identificadores-sql · `definicion-tecnica.md` §Arquitectura y §Modelo de datos (`Campo`) · D11 y ADR-0003. `almacenamiento` implementa la persistencia; `catalogo` posee el puerto que consume B09
- **Ficheros:** `src/ingesta/catalogo/` (puerto y tipos públicos del historial); `src/ingesta/almacenamiento/migraciones.py`; `src/ingesta/almacenamiento/modelos.py`; `src/ingesta/almacenamiento/_catalogo.py`; `src/ingesta/almacenamiento/repositorio.py` y `__init__.py` solo si la fachada/exportación lo exige; `tests/integracion/test_repositorio.py`; nuevo test de integración del historial si conviene separarlo; `docs/atlas/subsistemas/catalogo.md`; `docs/atlas/subsistemas/almacenamiento.md`; `docs/atlas/INTERFACES.md`; `docs/atlas/CONTRATOS.md`; `docs/atlas/DEPENDENCIAS.md`; `docs/atlas/generado/`
- **Criterios de aceptación:**
  1. una migración nueva, versionada y aditiva crea el historial de rutas sin editar migraciones aplicadas; cada evento guarda identificador, `campo_id`, `origen_id`, ruta anterior anulable, ruta nueva anulable, fecha/hora del reloj inyectado, actor no vacío, motivación y origen del cambio limitado a `manual`, `importacion` o `sistema`
  2. el alta inicial del campo y su primer evento se confirman o revierten juntos; registra ruta anterior nula, permite motivación vacía y usa actor/origen del cambio `sistema`. Si el alta no declara ruta, el evento conserva explícitamente ruta anterior y nueva nulas
  3. cambiar una ruta existente exige actor y motivación no vacíos y un origen del cambio válido; la actualización de `Campo.ruta_extraccion` y la inserción del evento son una sola operación transaccional. Cualquier validación o fallo inyectado deja tanto el campo como el historial en su estado anterior
  4. cambiar la ruta no modifica `nombre_visible` ni `incluido`; retirar un campo del mapeo (`incluido = false`) no elimina ni altera sus eventos. Los eventos son append-only e inmutables, también ante intentos de `UPDATE` o `DELETE` en el plano de control
  5. la consulta por campo devuelve todos sus eventos en orden cronológico determinista (fecha/hora y un desempate estable), como registros inmutables y sin exponer filas SQL; consultar un campo sin eventos devuelve una lista vacía y un campo inexistente mantiene el convenio de error del repositorio
  6. INTF-catalogo-rutas-extraccion permite dar de alta y cambiar rutas sin importar `sqlite3` ni `almacenamiento` desde `fuentes`; la implementación del puerto delega en el plano de control y conserva una sola frontera transaccional
  7. B09 recibe de su llamador un contexto de cambio y lo pasa sin reinterpretarlo al puerto: para aplicar un mapeo importado usa `origen_cambio="importacion"`, actor no vacío que identifica al importador/proceso y motivación obligatoria; para el descubrimiento/alta automática usa actor `sistema`, `origen_cambio="sistema"` y motivación opcional. Una futura edición humana usará `manual`, pero autenticación queda fuera de alcance
  8. las pruebas existentes siguen verdes y las nuevas cubren alta inicial, dos cambios con reloj controlado y consulta ordenada, preservación de `nombre_visible`/`incluido`, retirada sin borrado, los tres orígenes permitidos, rechazo de actor/motivación/origen incompletos y rollback en fallos entre actualizar el campo y anexar el evento
- **No-objetivos:** no implementar B09 ni ningún conector; no autenticación, usuarios, permisos o UI; no historial general de todos los atributos de `Campo`; no borrar ni reescribir eventos; no tocar datos ingeridos, versiones o `EstadoFila`; no mover B09 a En curso
- **Cómo probar:** `make test` completo; pruebas de integración con SQLite temporal y reloj inyectado que verifiquen ambos sentidos del rollback, eventos incompletos y orden determinista; reabrir una BD creada con la migración anterior y comprobar aplicación idempotente de la nueva; `make verificar` para validar atlas y que `fuentes` no importa `sqlite3` ni `almacenamiento`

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

- 2026-09-24 · Preparada como dependencia previa de B09. La interfaz pertenece a `catalogo`; `fuentes` puede consumir ese puerto, pero sigue sin persistir ni conocer SQL. B09 permanece Listo y sin iniciar.
  ⏱ proceso: 15 min · 📖 leídos: ESTADO, roadmap F01, B09, definición técnica (arquitectura/modelo), SUB-almacenamiento, interfaces, contratos, dependencias, `_catalogo.py`, modelos y migraciones · ⚠️ fricción: la regla previa prohibía `fuentes` → `catalogo` pese a que B09 ya debía entregar cambios al catálogo
