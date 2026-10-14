# Roadmap — Ingesta de datos abiertos

> **Fecha:** 2026-09-23 · **Estado:** aprobado · **Ámbito:** proyecto
> Estimaciones orientativas (1 persona + agentes IA, ≥ 10 h/semana del PO) que se re-planifican al cerrar cada fase con el throughput real (`make metricas`). Una fase termina cuando se cumple su criterio de salida y se aprueba su acta.

## Resumen

| Fase | Nombre | Estado | Inicio | Fin previsto | Cierra CE | Versión | Acta |
|---|---|---|---|---|---|---|---|
| F00 | Definición y decisiones | cerrada | 2026-09-16 | 2026-09-23 | — | — | [F00](fases/F00-acta.md) |
| F01 | MVP núcleo de ingesta | cerrada | 2026-09-23 | 2026-10-03 | CE2 (parcial) | v0.4.0 | [F01](fases/F01-acta.md) |
| F02 | Robustez y salud | en curso | 2026-10-03 | 2026-11-13 | CE2 | v0.5.0 | — |
| F03 | Escala y base de conocimiento | pendiente | — | — | CE1 | por decidir | — |
| F04 | Interfaz para no técnicos | pendiente | — | — | CE3 | por decidir | — |
| F05 | Agente interno | pendiente | — | — | — | por decidir | — |
| F06 | Edición empresarial y comercialización (opcional) | pendiente | — | — | — | v1.x | — |

Estado: `pendiente` · `en curso` (solo una) · `cerrada`. Las fases posteriores a la actual son hipótesis: sus fechas se fijan al planificarlas.
Las versiones previstas originalmente para F02–F04 ya fueron consumidas por entregas incrementales
de F01; sus siguientes versiones se decidirán al planificar cada fase, sin reutilizar etiquetas.

## F00 — Definición y decisiones (sin código de producto)

**Objetivo:** empezar a construir sobre decisiones tomadas, no sobre supuestos.
**Hecho en el portafolio (v1.0):** inventario de 17 fuentes (B01), ADR-0001 a 0004, modelo de datos (B07), boceto de UI (B08) y definición técnica (B11).
**Resultado:** migración al kit ratificada y PoC B02 aprobada; ADR-0001, ADR-0002, ADR-0003 y ADR-0005 confirmados antes del primer commit de producto.
**Criterio de salida:** ADRs aceptados (o re-abiertos según B02), documentos del kit aprobados, `make verificar` sin errores y acta F00 aprobada.
**Tarjetas:** B01, B02, B04–B08, B11.

## F01 — MVP núcleo de ingesta (~4–6 semanas)

**Objetivo:** datos fluyendo solos, por las tres vías.
**Alcance:** esqueleto del repo y helpers de prueba (B19); plano de control SQLite + destinos por origen `sqlite_interna` y `csv` + exportación CSV (B21, ADR-0005); ejecución y detección de cambios por hash (B20); historial auditable de rutas de extracción (B30, previo a B09); scheduler por origen (B22); seguridad local (B25) y portabilidad (B26); conectores API JSON (B09), CKAN (B10), ficheros CSV/Excel (B13) y tablas HTML (B12), con validación real abreviada en P11 (B37; el PO redujo la semana prevista el 2026-10-02, con observaciones obligatorias); web local mínima (B23) e historial de ejecuciones (B24); carpetas (B16); exportación/importación de configuración (B15); plan de la interfaz final (B18).
**Cierra:** CE2 parcial aceptado por el PO el 2026-10-03 (P01/P12/P13 automatizados más P11 abreviado; un cambio posterior real queda para una aceptación nueva, sin reinterpretar B37; la alerta es de F02) · NFR1, NFR2, NFR4, NFR5, NFR6, NFR7. NFR1 se acredita con P04 sobre el commit `9cf37da`; NFR5, con P08/B25.
**Pruebas:** criterios de entrada/salida y casos obligatorios en [plan-pruebas.md](plan-pruebas.md) §5.
**Criterio de salida:** 3–5 fuentes reales de tipos distintos (al menos una API, un fichero y una tabla web) con ingestas programadas observadas bajo el criterio abreviado de P11; la detección de cambios se acredita con P01/P12/P13 automatizados. No se afirma que P11 demostrara un cambio posterior real ni siete días continuos.

## F02 — Robustez y salud (~2–4 semanas)

**Objetivo:** poder confiar sin mirar.
**Alcance:** monitor de salud + alertas (tras B14); rate limiting, backoff y `robots.txt`; reintentos y gestión de errores; detección de cambios de estructura en scraping.
**Criterio de salida:** 10+ fuentes estables durante 2 semanas; un fallo de fuente se notifica sin revisar logs.

**Plan (2026-10-03; fecha y versión fijadas por el PO el 2026-10-11):** fin el **2026-11-13**, versión **v0.5.0**. Re-planificado con el throughput real de F01: el desarrollo de B14–B54, B56 y B58 llega hacia el 23 de octubre y B55 reserva catorce días completos de observación en un anfitrión siempre activo (24/10–6/11), más acta y release. Rango: 6/11 en el mejor caso, 27/11 si falta el cambio posterior real o el anfitrión. Si la implementación, el anfitrión o un cambio posterior real llegan más tarde, se desplaza la fecha; el cierre depende de la evidencia y del acta, no del calendario.

| Orden propuesto | Tarjeta | Dependencia y resultado esperado |
|---|---|---|
| 1 | B14 | Estudio breve de changedetection.io; fija la recomendación del canal local y precede B53/B54. |
| 2 | B50 | Cortesía HTTP por dominio y robots.txt; extiende la protección ya existente de `tabla_html` a las demás peticiones que corresponda. |
| 3 | B51 | Política común de reintentos, backoff y errores; depende de B50 para incorporar la cortesía compartida. |
| 4 | B52 | Rotura estructural de tabla HTML detectable con fixture; puede prepararse en paralelo con B50/B51 y alimenta B53/B54. |
| 5 | B56 | Integración de la política en los cuatro conectores y el núcleo, con P15; depende de B51. |
| 6 | B53 | Núcleo de salud persistente y cadencia omitida; depende de B14, B52 y B56. |
| 7 | B57 | Presentación segura de la salud; depende de B53. |
| 8 | B54 | Núcleo persistente de avisos, deduplicación, recuperación y entrega reintentable; depende de B14, B53 y B57. |
| 9 | B58 | Disparo robusto de avisos tras ingestas manuales y programadas; depende de B54. |
| 10 | B60 | Base temporal correcta y transiciones de aviso por retraso; depende de B54 y es independiente de B58. |
| 11 | B61 | Sección web segura de avisos y P18 completo; depende de B58 y B60. |
| 12 | B55 | Aceptación de P19: diez orígenes reales, dos semanas y un cambio posterior real; depende de B50–B54, B56–B58, B60 y B61. |

B48 es un defecto del **kit**, reasignado a F02 pero sin autorización de implementación. Sigue en Backlog, fuera de la cadena de producto: debe resolverse en el origen del kit y llegar por `make actualizar-kit`; la mitigación documentada permanece mientras tanto. Por decisión del PO del 2026-10-14, B54 conserva el núcleo de avisos y está Hecha; B58 queda en Listo con el disparo robusto, B60 asume la base temporal y el aviso de retraso, y B61 la web segura y P18 completo, antes de B55. B59 es deuda técnica de F03, fuera de esta cadena y no bloquea B55 ni el cierre de F02. El canal de F02 queda fijado como entidad persistida más web local, sin red ni dependencias nuevas. P11 conserva su veredicto abreviado de F01: P19 crea evidencia nueva para el cambio real pendiente.

## F03 — Escala y base de conocimiento (~2–4 semanas)

**Objetivo:** cientos de fuentes sin degradación.
**Alcance:** cola de trabajos concurrente; destino `bd_externa` por origen (B27, ADR-0005); catálogo consultable (orígenes, campos, historial de cambios). Plan B del scheduler si hace falta (B03).
**Criterio de salida:** prueba de carga con ~200 orígenes simulados sin degradación; el catálogo responde "¿qué contiene esta fuente y cuándo cambió?".

## F04 — Interfaz para no técnicos (~4–6 semanas)

**Objetivo:** la promesa central del producto.
**Alcance:** sistema visual base y componentes reutilizables diferidos desde F01 (B38/B39); wizard de registro (pegar URL → descubrir recursos → proponer mapeo → previsualizar → confirmar); gestión visual de orígenes y su salud.
**Criterio de salida:** una persona no técnica registra una fuente nueva sin ayuda en ≤ 15 minutos (CE3).

## F05 — Agente interno (~2–4 semanas)

**Objetivo:** asistencia local con LLM (MiniCPM, tras interfaz intercambiable — DM4).
**Alcance:** lenguaje natural → configuración de origen; diagnóstico de fallos en lenguaje claro; preguntas sobre el catálogo.
**Criterio de salida:** el agente configura un origen sencillo y explica un fallo real, en local y sin conexión.

## F06 — Edición empresarial y comercialización (opcional, sin fecha)

**Objetivo:** licenciamiento por escala de uso ([ADR-0004](adr/0004-modelo-de-comercializacion.md)): personal (≤ 20 fuentes) y empresarial (> 20, con usuarios, roles y permisos — B17).

<!-- Reglas para las fases:
- Cada fase termina en algo usable (y versión etiquetada) o en una decisión tomada.
- Máximo 6 semanas por fase; si no cabe, se parte.
- Todo CE del charter debe quedar asignado a alguna fase.
- La columna Estado usa "en curso" para la fase actual (lo leen make estado y make metricas). -->
