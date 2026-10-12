# Definición técnica — Ingesta de datos abiertos

> **Fecha:** 2026-09-21 · **Estado:** aprobado · **Ámbito:** proyecto
> Fuente de verdad técnica. Decisiones cerradas por el PO el 2026-09-16/18; migrada al kit 1.6.0 el 2026-09-21 (solo formato: IDs `D`, pruebas movidas a `plan-pruebas.md`, CI → portero local). Instancia los [lineamientos](../proceso/lineamientos-desarrollo.md): lo común no se repite aquí.

## Decisiones cerradas

| ID | Área | Decisión | Registro | Fecha |
|---|---|---|---|---|
| D1 | Lenguaje | Python 3.12+ | [ADR-0002](adr/0002-stack-lenguaje.md) | 2026-09-16 |
| D2 | Enfoque de herramientas | Librerías ligeras ensambladas; sin plataformas (Airbyte descartado; orquestadoras solo como plan B en F03) | [ADR-0001](adr/0001-construir-vs-envolver-herramientas.md) | 2026-09-16 |
| D3 | Almacenamiento | SQLite (WAL) interna + exportación CSV; interfaz de persistencia propia para sumar BD externa en F03. Ampliada por D11 | [ADR-0003](adr/0003-almacenamiento.md) | 2026-09-16 |
| D4 | Interfaz MVP | Web local sencilla: FastAPI + Jinja2 + HTML/CSS mínimo (sin build de frontend) | este documento | 2026-09-16 |
| D5 | Capacidades de ingesta | Tres vías de primera clase (APIs, scraping, ficheros). "API-first" es orden de evaluación, no exclusión. Cambios por hash (archivo → fila); sin diffs complejos | idea 001 | 2026-09-16 |
| D6 | Despliegue | Local-first; SaaS opcional en F06 | idea 001 | 2026-09-16 |
| D7 | Organización de orígenes | Carpetas y subcarpetas jerárquicas (Carpeta auto-referenciada); asignación opcional por origen | PO | 2026-09-18 |
| D8 | Ediciones | Personal (monousuario) es el desarrollo inicial (F01–F05); Empresarial añade usuarios/roles/permisos (F06) | [ADR-0004](adr/0004-modelo-de-comercializacion.md) | 2026-09-18 |
| D9 | Portero de calidad | `make verificar test` en local + hook pre-push (sin depender de GitHub Actions; se puede añadir después) | kit 1.6.0 | 2026-09-21 |
| D10 | LLM (F05) | MiniCPM local tras una interfaz abstracta e intercambiable (Ollama / llama.cpp / LM Studio) | [analisis-mercado.md](analisis-mercado.md) DM4 | 2026-09-18 |
| D11 | Destino de datos | Cada origen elige su destino (`sqlite_interna` por defecto, `csv`; `bd_externa` en F03). La SQLite interna es siempre el plano de control (catálogo, ejecuciones, estado de filas) | [ADR-0005](adr/0005-destino-de-datos-por-origen.md) | 2026-09-22 |

## Stack concreto

| Necesidad | Herramienta | Notas |
|---|---|---|
| Proyecto y dependencias | `uv` | lockfile en el repo |
| Cliente HTTP | `httpx` | timeouts y reintentos centralizados |
| Scheduler | `APScheduler` | una tarea por origen; jobs persistidos en SQLite |
| Datos y export | `DuckDB` (+ `pandas` si hace falta) | consultas y exportación CSV |
| Web local | `FastAPI` + `Jinja2` + HTML/CSS mínimo | `localhost`, sin build de frontend |
| Scraping | `selectolax` o BeautifulSoup para tablas simples; Scrapy/Playwright solo si se justifica | siempre con robots.txt y rate limits |
| Pruebas | `pytest` + `respx` + `hypothesis` | detalle en [plan-pruebas.md](plan-pruebas.md) |
| Lint/format | `ruff` | configurado en `pyproject.toml` |
| Automatización | `Makefile` + `kit.mk` + ganchos de git del kit (`make ganchos`) | bucle en segundos |

Versiones exactas: en el lockfile. Alternativa a evaluar en B02: `dlt` para conectores API (DM1).

## Arquitectura

```
src/ingesta/
├── fuentes/        # conectores: interfaz común Fuente + json_api, ckan, archivo, tabla_html
├── nucleo/         # ejecutor, scheduler, detección de cambios (hash), salud
├── almacenamiento/ # plano de control (Repositorio SQLite) + interfaz Destino: sqlite_interna, csv (bd_externa en F03) + export CSV
├── catalogo/       # modelo de datos y consultas del catálogo
├── web/            # FastAPI: registro/gestión de orígenes, estado, ejecuciones
└── config/         # configuración parametrizable (NFR6) e i18n (NFR2)
```

**Reglas de dependencia** (las hace cumplir `atlas.config.json`): `nucleo` no conoce HTTP ni SQL directamente (usa `fuentes` y `almacenamiento`); `web` solo habla con `nucleo` y `catalogo`; `almacenamiento` es el único que toca SQL; `fuentes` no persiste nada.

**Módulos núcleo** (revisión completa, cobertura ≥ 80 %): `nucleo`, `almacenamiento`, `fuentes`.

La arquitectura real (ficheros, interfaces, flujos) vive en [`../atlas/`](../atlas/INDEX.md).

## Modelo de datos

> **Modelo vivo (acuerdo con el PO):** se refina según la necesidad real. Antes de cada cambio se pide al Validador una propuesta de mejora y el cambio se documenta aquí.

**Origen** — una fuente registrada: `id`, `nombre`, `descripcion`, `carpeta_id` (opcional → Carpeta), `tipo` (`json_api | ckan | socrata | archivo_csv | archivo_excel | tabla_html`), `url`, `configuracion_extraccion` (JSON por tipo), `programacion` (`activo` + frecuencia dentro de los límites globales), `politica_versiones` (`solo_ultima | historico`, decisión del usuario por origen), `cortesia` (`rate_limit`, `timeout`, `reintentos`; heredan de la configuración global), `destino_id` (→ Destino; por defecto la SQLite interna), `clave` (lista de campos que identifican una fila; vacía = el hash es la clave), `versiones_max` (opcional; hereda de Configuracion), `credenciales_ref` (opcional, cifradas), `creado_en`, `actualizado_en`, `estado_salud` derivado (`ok | ok_con_cambios | error | pausado | nunca_ejecutado`), `ultimo_error`.

**Carpeta** — `id`, `nombre`, `carpeta_padre_id` (null = raíz), `creado_en`. Jerarquía ilimitada.

**Destino** (ADR-0005) — dónde se escriben los datos de uno o varios orígenes: `id`, `nombre`, `tipo` (`sqlite_interna | csv | bd_externa`), `configuracion` (carpeta para CSV; cadena de conexión para BD externa), `credenciales_ref` (cifradas, NFR5), `por_defecto` (solo uno: la SQLite interna, que siempre existe).

**EstadoFila** (ADR-0005, plano de control) — `origen_id`, `clave`, `hash`, `version_id`. Es contra lo que se detectan filas nuevas, cambiadas y eliminadas, sea cual sea el destino.

**Campo** — `id`, `origen_id`, `nombre_tecnico`, `nombre_visible`, `descripcion`, `tipo_dato`, `ruta_extraccion`, `incluido`.

**Ejecucion** — `id`, `origen_id`, `tipo` (`programada | manual`), `iniciada`, `terminada`, `duracion_ms`, `resultado` (`ok | ok_sin_cambios | ok_con_cambios | error`), `detalle_error`, `filas_nuevas`, `filas_cambiadas`, `filas_eliminadas` (por hash de fila).

**VersionDatos** — `id`, `origen_id`, `fecha`, `hash_archivo`, `n_filas`, `destino_id`, `ubicacion` (tabla o fichero en el destino). Con `historico`, cada versión se conserva en el destino (hasta `versiones_max`); con `solo_ultima`, solo la vigente + el registro de la última transición.

**Configuracion** — clave/valor, nada en duro (NFR6): `versiones_max`, `frecuencia_minima`, `frecuencia_maxima`, `tamano_maximo_fuente`, `timeout_default`, `reintentos_default` (entero no negativo; intentos adicionales), `reintento_base_segundos`, `reintento_tope_segundos`, `reintento_presupuesto_segundos` (números positivos; base, tope y presupuesto de las esperas de reintento), `rate_limit_default_por_dominio`, `idioma`, `tema`, `edicion`, `limite_fuentes` (20 en personal).

**F06 (fuera del MVP):** `Usuario` y `Rol`; requerirá ADR sobre orígenes compartidos vs segmentados.

**Reglas:** los datos de cada origen se escriben en su Destino; metadatos, ejecuciones y `EstadoFila` viven siempre en la SQLite interna, y el `EstadoFila` solo se confirma si el destino confirmó la escritura (NFR4); el límite de licencia cuenta todos los orígenes excepto los eliminados (los pausados cuentan) y se muestra en la UI ("12 de 20 fuentes"); el bundle de exportación JSON (`schema_version` + destinos sin credenciales + carpetas + orígenes + campos + programación + política de versiones + cortesía) no incluye datos ingeridos; el catálogo debe responder en F03 "¿qué contiene y cuándo cambió?" (Origen → Campo → VersionDatos → Ejecucion).

## Integraciones externas

Las fuentes de datos: ver [inventario-fuentes.md](inventario-fuentes.md) (17 fuentes; 5 MVP: World Bank API, HDX CKAN, NYC Socrata, OWID CSV, Wikipedia tabla HTML). Cortesía por dominio en `Configuracion`.

## Configuración

| Variable | Descripción | Por defecto | Obligatoria |
|---|---|---|---|
| `INGESTA_DATA_DIR` | carpeta de la BD y los snapshots | `./data` | no |
| `INGESTA_IDIOMA` | idioma de la UI | `es` | no |
| `INGESTA_CLAVE_CIFRADO` | clave local para credenciales (NFR5) | — | sí si hay credenciales |

(Se refleja en `.env.example`. Los límites de producto viven en la entidad `Configuracion`, no en variables.)

## Pruebas

Herramientas, comandos, casos, datos y criterios por fase: [plan-pruebas.md](plan-pruebas.md).

## Checklist antes de la primera línea de código

- [x] B01 inventario de fuentes
- [x] Nombre del proyecto y repositorio propio (`~/Proyectos/ingesta-datos-abiertos`)
- [x] Paquete de inicio migrado al kit 1.6.0
- [ ] El PO ratifica la migración (ver [piloto.md](piloto.md) §Primeros pasos)
- [ ] `make setup` instala los hooks; un commit sin ID es rechazado
- [ ] `seguimiento.config.json`: `po_autores` y `respaldo_remotos` configurados; `make respaldo` ✓
- [ ] B02: PoC de httpx + APScheduler + SQLite (y `dlt`) con veredicto escrito
- [ ] B19: esqueleto del repo (pyproject, módulos vacíos, tests de humo, helpers de prueba) con `make lint test` en verde
- [ ] Acta F00 aprobada
