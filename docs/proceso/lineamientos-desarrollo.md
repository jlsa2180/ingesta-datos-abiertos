# Lineamientos de desarrollo de software

> **Fecha:** 2026-09-21 · **Estado:** activo · **Ámbito:** todos los proyectos

La regla que manda: **menos piezas, mejor mantenidas**. Toda excepción a este documento se registra en un ADR del proyecto.

## Repositorios y Git

- Un repositorio por proyecto, con los ficheros base de `plantillas/repo/` desde el primer commit.
- `main` siempre funcional y protegida (ver [trazabilidad-auditoria.md](trazabilidad-auditoria.md) §Protección del historial).
- Ramas `feat/B07-slug`, `fix/B08-slug`, `docs/…`, `chore/…`, `poc/…` (esta última nunca se fusiona).
- **Commits `tipo(ID): descripción` obligatorios** (ver [trazabilidad-auditoria.md](trazabilidad-auditoria.md) §Formato de commit obligatorio); lo imponen el hook `commit-msg` y `make verificar`.
- Ramas pequeñas: una tarjeta = una rama.
- Nunca se suben al repo secretos ni volúmenes de datos.

## Calidad de código

- Linter y formatter obligatorios desde el día 1, uno por stack, fijados en la config del repo y en pre-commit.
- Tipado estático cuando el lenguaje lo permita.
- **Todo fichero de código empieza con un comentario de una línea con su responsabilidad** (lo recoge el atlas en `ARCHIVOS.tsv`).
- Nombres que cuenten el porqué; funciones cortas; se abstrae a partir de la tercera repetición.
- El PO debe poder leer el código: la complejidad innecesaria es un hallazgo de revisión.

## Tests

- Pirámide: muchos unitarios, integración para lo crítico (integraciones externas, persistencia) y e2e solo para los flujos que no pueden romperse.
- Las integraciones externas se prueban con respuestas grabadas; el CI nunca llama a servidores reales.
- Cobertura objetivo ≥ 80 % en el núcleo (definido por proyecto); no se persigue el 100 %.
- Portero desde el primer día: `make verificar test` (lint, tests, cobertura, secretos, licencias, atlas, seguimiento) antes de cada revisión y en el hook pre-push.
- Bucle local en **segundos**: `make lint` (~1 s) y `make test-rapido` (< 30 s) en cada guardado; `pre-commit` repite lo barato; `make test` repite todo.
- Las pruebas automáticas **nunca llaman a la red externa**: fixtures versionadas (`make grabar-fixture` para regrabarlas).
- **Todo `CE` y `NFR` tiene al menos un caso `P`**; cada fase declara sus criterios de salida de pruebas; cada bug corregido trae el test que lo reproduce.

| Nivel | Qué cubre | Cuándo corre |
|---|---|---|
| Unitarios (< 30 s) | Lógica del dominio; tiempo inyectado (reloj falso); propiedades para invariantes | Local, pre-commit, `make test` |
| Integración | Módulos contra dependencias simuladas: fixtures, BD temporal, cliente HTTP de prueba | `make test` |
| E2E mínimos | 1–3 flujos críticos de punta a punta | `make test` |
| Seguridad estática | Secretos, dependencias vulnerables, licencias | `make test` / pre-commit |
| Carga / rendimiento | NFR de rendimiento | `make carga`, manual por hito |
| Aceptación manual | Guion del PO contra el mundo real | Cierre de fase (resultado en el acta) |

Cada proyecto concreta herramientas, casos, datos y criterios en su `plan-pruebas.md`.

## Revisión — checklist del Validador

1. ¿Cumple los criterios de aceptación de la tarjeta?
2. ¿Los tests cubren el comportamiento nuevo y los casos límite obvios?
3. ¿Hay secretos, credenciales o datos personales expuestos (código, logs, fixtures)?
4. ¿Es legible y consistente con el resto del proyecto y respeta las reglas de dependencia de módulos?
5. ¿Introduce dependencias nuevas? ¿Están justificadas, mantenidas y con licencia compatible?
6. ¿Está actualizada la documentación afectada (README, ADR) y la §Cambios de la tarjeta? ¿Los casos `P` de la tarjeta existen y pasan?
7. ¿Hay valores de producto en duro que deberían ir en configuración?
8. ¿El atlas refleja el cambio? (ficha y CHANGE-MAP del subsistema, interfaces o contratos nuevos, dependencias externas en `DEPENDENCIAS.md`)

## Documentación

- Cada repo tiene: `README.md` (qué es, cómo se ejecuta, cómo se contribuye), `AGENTS.md` (entrada para IAs), `docs/proyecto/` (paquete de inicio vivo), `docs/atlas/` (mapa del código), ADRs y `CHANGELOG.md`.
- La documentación se actualiza en la misma rama que el cambio. No existe el "luego lo documento".

| Convención | Regla |
|---|---|
| Cabecera de contexto | Todo documento empieza con `> **Fecha:** AAAA-MM-DD · **Estado:** … · **Ámbito:** …` |
| Un fichero = un tema | Si cubre dos temas o supera ~250 líneas, se divide |
| Un hecho = un sitio | Cada dato vive en un único fichero dueño; el resto enlaza |
| Tablas, no párrafos | Lo enumerable va en tablas: modificar es tocar una fila |
| Cabeceras estables | Las secciones no se renombran: se citan como `fichero.md §Sección` |
| IDs estables | Según [trazabilidad-auditoria.md](trazabilidad-auditoria.md) §IDs; nunca se reutilizan |
| Vocabulario canónico | Un concepto = un término (glosario opcional: `plantillas/glosario.md`) |
| Rutas relativas y fechas ISO | Enlaces relativos al fichero; fechas `AAAA-MM-DD` |
| Generado ≠ escrito | Lo extraíble (tablero, estado, métricas, CHANGELOG, inventario del atlas) se genera y no se edita; lo escrito recoge juicio |

Estados: charter, definición técnica y roadmap *borrador → aprobado*; ADR *propuesta → aceptada / rechazada / sustituida*; acta *borrador → aprobada*; proceso *activo / obsoleto*.

## Versionado y entregas

- SemVer (`MAJOR.MINOR.PATCH`), con releases etiquetadas en git y entrada en `CHANGELOG.md`.
- El MVP es `0.1.0`; `1.0.0` cuando haya usuarios reales fuera del equipo.
- Cada cierre de fase que entregue software corresponde a una versión etiquetada.

## Seguridad y datos

- Secretos en variables de entorno fuera del repo (`.env` ignorado; `.env.example` documentado).
- Escaneo de secretos en pre-commit y en CI.
- Datos de terceros: se registra la procedencia (origen, fecha, método) y se respetan los términos de uso y `robots.txt`.
- Datos personales: si los hay, `seguridad-privacidad.md` es obligatorio (base legal, retención, minimización).
- Licencias de dependencias: se prefieren MIT, Apache o BSD; cualquier copyleft (GPL/AGPL) se documenta en un ADR.
- Mínimo privilegio en todo acceso a sistemas externos.

## Dependencias

- Pocas y mantenidas: revisar la última release y la actividad antes de adoptarlas.
- El lockfile se sube al repo.
- Las actualizaciones se hacen como tarjetas periódicas (o con un bot tipo Dependabot/Renovate), no por incendio.

## Configuración y entornos

- Configuración por variables de entorno (12-factor), con valores por defecto sensatos para desarrollo local.
- Configuración separada del código desde el inicio, aunque solo exista un entorno.
- **Nada de límites ni umbrales de producto en duro** (frecuencias, tamaños, reintentos, cuotas): todo en configuración editable.

## Observabilidad (si hay algo desplegado)

- Logs estructurados sin datos sensibles; niveles consistentes.
- Health check y métricas mínimas de los NFR del charter.
- Qué vigilar y cómo actuar: `runbook.md`.
