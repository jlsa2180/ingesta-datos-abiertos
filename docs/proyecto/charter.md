# Charter — Ingesta de datos abiertos

> **Fecha:** 2026-09-21 · **Estado:** aprobado · **Ámbito:** proyecto
> Idea de origen: portafolio "Nuevas ideas" · `ideas/001-ingesta-datos-abiertos.md`. Migrado al kit 1.6.0 el 2026-09-21 (contenido aprobado por el PO el 2026-09-16/18; solo cambia el formato: IDs y tablas).

## Visión

Una plataforma local donde cualquier persona no técnica registra fuentes de datos abiertos — APIs, páginas web o ficheros publicados — y el sistema las mantiene sincronizadas, consolidadas y explicadas, sin que nadie tenga que escribir código ni conocer de APIs.

## Problema

Los datos abiertos están dispersos: cada institución, portal o proyecto publica en formatos heterogéneos (HTML, Excel, CSV, APIs), con cambios sin aviso y cero consistencia entre fuentes. Consolidarlos a mano para explotarlos (análisis, reportes, productos) es lento, frágil e insostenible a escala.

## Usuarios y stakeholders

| Quién | Qué necesita | Cómo participa |
|---|---|---|
| Persona no técnica que explota datos abiertos | Registrar fuentes sin código y confiar en que se mantienen al día | usuario |
| PO (José Luis) | Producto útil y comercializable (ADR-0004) | decide |

## Objetivos (medibles)

| ID | Objetivo | Métrica | Meta |
|---|---|---|---|
| O1 | Consolidar datos de cientos/miles de fuentes abiertas en una base explotable, sin intervención manual recurrente | fuentes ingiriéndose solas | 10 (MVP) → cientos (F03) |
| O2 | Que registrar un origen nuevo tome minutos y no requiera conocimientos técnicos (wizard primero, agente local después) | tiempo de registro por persona no técnica | ≤ 15 min |
| O3 | Que los datos sean confiables: saber de qué fuente vienen, cuándo se trajeron y qué cambió | orígenes con historial de ejecuciones y cambios consultable | 100 % |

## Alcance del MVP

Tres capacidades de ingesta, de primera clase:

- **APIs**: conector de API JSON genérica + conector para portales CKAN (descubrimiento de datasets/recursos)
- **Ficheros publicados**: descarga de CSV/Excel desde una URL
- **Web scraping**: tablas HTML sencillas

Y el núcleo que las sostiene:

- Ejecución programada por origen
- Detección de cambios por hash (archivo → fila)
- Destino por origen, elegido por el usuario: SQLite interna (por defecto) o carpeta CSV; la base de datos externa, local o remota, llega en F03 (ADR-0005). Exportación CSV siempre disponible
- Monitor de salud básico (última ejecución, estado, error)
- Web local sencilla (FastAPI + HTML mínimo) para registrar y gestionar orígenes
- Organización de orígenes en carpetas y subcarpetas
- Exportación/importación de la configuración de orígenes (JSON; XML opcional)

## Fuera de alcance (por ahora)

- Scraping complejo con navegador headless o contenido JavaScript (Playwright en fases posteriores)
- Wizard visual guiado con descubrimiento automático y mapeo propuesto (F04); el MVP solo cubre registro manual básico
- Agente LLM interno (F05)
- Multiusuario y gestión de usuarios/roles (edición empresarial, F06); el desarrollo inicial es monousuario
- Transformación/limpieza avanzada de datos (solo consolidación)
- Diffs semánticos entre versiones de datos

## Criterios de éxito

| ID | Criterio verificable | Relacionado con | Cómo se verifica |
|---|---|---|---|
| CE1 | 10 fuentes reales (de los tres tipos de acceso) ingiriéndose en programación durante 4 semanas seguidas sin intervención manual | O1 | P02 (observación con historial de ejecuciones) |
| CE2 | Un cambio en una fuente queda reflejado en la base en ≤ 1 ciclo programado, con alerta si falla | O1, O3 | P01, P12 |
| CE3 | (F04) Una persona no técnica registra un origen nuevo en ≤ 15 min solo con la documentación | O2 | P03 (guion del PO) |

## Requisitos no funcionales

| ID | Categoría | Requisito (medible) | Cómo se verifica |
|---|---|---|---|
| NFR1 | Portabilidad | macOS, Windows y Linux desde el MVP | P04 |
| NFR2 | Multiidioma | i18n desde el diseño: español e inglés en el MVP; ningún texto de UI en duro | P05 |
| NFR3 | Rendimiento | ingesta estándar (≤ 50 MB) en ≤ 5 min; web local ≤ 200 ms con 100 orígenes; las ingestas nunca bloquean la interfaz | P06 |
| NFR4 | Fiabilidad | ingesta transaccional (un corte deja la versión anterior intacta o la nueva completa); el fallo de una fuente no afecta a las demás | P07 |
| NFR5 | Seguridad | credenciales cifradas en local; sin telemetría ni envío de datos por defecto (local-first) | P08 |
| NFR6 | Parametrización | ningún límite ni umbral de producto en duro (frecuencias, tamaños, reintentos, topes de licencia) | P09 |
| NFR7 | Observabilidad | cada ejecución deja registro consultable (inicio, fin, resultado, cambios, error) sin leer logs crudos | P10 |

## Supuestos y restricciones

| Tipo | Descripción |
|---|---|
| Restricción | Capacidad: ≥ 10 h/semana de dedicación del PO (antes "NFR b7"); el roadmap se planifica con ella |
| Restricción | Una sola persona + agentes IA: WIP ≤ 2, fases pequeñas |
| Supuesto | Las 5 fuentes MVP del inventario siguen accesibles sin clave (se confirma en B02) |

## Riesgos

Registro vivo en [riesgos.md](riesgos.md).

## Roles

| Rol | Quién (persona o modelo + versión) | Desde |
|---|---|---|
| Product Owner | José Luis | 2026-09-16 |
| Coordinador | GPT | 2026-09-16 |
| Desarrollador | GLM 5.3 Flash | 2026-09-16 |
| Validador | Claude | 2026-09-16 |

## Enlaces

- Roadmap: [roadmap.md](roadmap.md) · Tablero: [backlog.md](backlog.md) (generado) · Estado: [ESTADO.md](ESTADO.md) (generado)
- Plan de pruebas: [plan-pruebas.md](plan-pruebas.md) · ADRs: [adr/](adr/)
- Análisis de mercado: [analisis-mercado.md](analisis-mercado.md) · Inventario de fuentes: [inventario-fuentes.md](inventario-fuentes.md)
- Piloto del kit: [piloto.md](piloto.md)

## Historial de cambios de alcance

| Fecha | Cambio | Motivo | Aprobado por |
|---|---|---|---|
| 2026-09-16 | Versión inicial | — | PO |
| 2026-09-18 | NFRs, carpetas, exportación/importación, ediciones | Decisiones del PO (b2–b7) | PO |
| 2026-09-22 | Cada origen elige su destino de datos (SQLite interna, CSV; BD externa en F03) | Decisión del PO | PO (pendiente de aceptar ADR-0005) |
| 2026-09-21 | Migración al kit 1.6.0: IDs O/CE/NFR, riesgos a `riesgos.md`, la capacidad pasa a restricción | Piloto del kit | PO (2026-09-21) |
