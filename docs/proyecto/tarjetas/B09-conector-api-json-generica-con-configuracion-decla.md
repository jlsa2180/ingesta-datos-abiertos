# B09 — Conector: API JSON genérica con configuración declarativa

ESTADO: Listo
TIPO: funcionalidad
FASE: F01
PRIORIDAD: 5
CUBRE: O1
PRUEBAS: P11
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

- **Objetivo:** Ingerir una API JSON cualquiera configurando URL, método, paginación y mapeo de campos sin código
- **Contexto:** depende de B19 y B30; para integración extremo a extremo, de B20 · SUB-fuentes · interfaz `Fuente` e INTF-catalogo-rutas-extraccion · entidades `Origen`, `Campo` · D5 · contribuye a P11, que solo puede cerrarse con B13, B12 y B22
- **Ficheros:** src/ingesta/fuentes/json_api.py, tests/integracion/test_json_api.py, tests/fixtures/worldbank/
- **Criterios de aceptación:**
  1. la configuración declarativa valida URL, método GET, ruta hasta la lista de registros, parámetros, paginación por número de página y mapeo de campos; una configuración inválida falla antes de hacer HTTP
  2. recorre todas las páginas de una fixture versionada de World Bank, conserva tipos y valores nulos, y devuelve registros mediante la interfaz `Fuente`
  3. crea o actualiza el mapeo de `Campo` del `Origen` sin persistir desde `fuentes`; entrega los cambios mediante INTF-catalogo-rutas-extraccion y pasa el contexto exigido por B30: actor y motivación recibidos del llamador con origen `importacion`, o actor/origen `sistema` y motivación opcional para el alta automática
  4. los tests cubren respuesta válida multipágina, página vacía final, JSON malformado, estado HTTP no exitoso y timeout, todos con `respx` y sin red
- **No-objetivos:** no POST ni autenticación; no reintentos avanzados (F02); no persistir ni tocar web; no declarar P11 completo hasta integrar las demás vías y B22
- **Cómo probar:** `make test` sobre `tests/integracion/test_json_api.py` con fixture World Bank y `respx`; después de B20, ejecutar el caso e2e local del origen World Bank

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
