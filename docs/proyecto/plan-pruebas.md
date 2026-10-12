# Plan de pruebas — Ingesta de datos abiertos

> **Fecha:** 2026-09-21 · **Estado:** vivo · **Ámbito:** proyecto
> Instancia las reglas comunes de [lineamientos-desarrollo.md](../proceso/lineamientos-desarrollo.md) §Tests. Migrado de `definicion-tecnica.md` §Bucle local y pruebas (v1.0, 2026-09-18) + casos `P` nuevos ligados a CE/NFR.

## 1. Alcance

| Dentro | Fuera (y por qué) |
|---|---|
| Núcleo, conectores, almacenamiento, catálogo, web local, configuración e i18n | Contenido JavaScript/headless (fuera del MVP) |
| Fuentes reales, solo vía fixtures grabadas y aceptación manual | Pruebas contra servidores reales en `make test` (prohibido) |

## 2. Herramientas y comandos

| Nivel | Herramienta | Comando | Tiempo objetivo | Dónde corre |
|---|---|---|---|---|
| Unitarios | `pytest` + `hypothesis` (invariantes del hash) + reloj inyectado | `make test-rapido` | < 30 s | local, CI |
| Integración | `pytest` + `respx` (HTTP) + SQLite temporal + TestClient de FastAPI | `make test` | < 3 min | antes de revisión |
| E2E | flujo registrar origen → ingesta → cambio → historial | `make test` | < 1 min | antes de revisión |
| Seguridad estática | gitleaks 8.21.2 (versión y checksum fijados en `tools/gitleaks.py`) sobre el historial Git completo, con salida redactada; hallazgo = fallo | `make secretos` (incluido en `make test`) | < 30 s | local, CI (job `verificar`) |
| Carga / rendimiento | script de ~200 orígenes simulados | `make carga` | — | manual, F03 |
| Aceptación manual | guion §6 | — | — | cierre de fase |

**Módulos núcleo** (cobertura ≥ 80 %): `nucleo`, `almacenamiento`, `fuentes`.
**Fixtures base:** muestras de las 5 fuentes MVP en `tests/fixtures/` (`make grabar-fixture FUENTE=<id>`).

## 3. Entornos y datos de prueba

| Entorno | Para qué | Cómo se crea | Datos |
|---|---|---|---|
| local | desarrollo | `make setup` | fixtures en `tests/fixtures/` |
| portero | verificación | `make verificar test` (local + pre-push) | fixtures versionadas; **sin red externa** |
| aceptación | guion del PO | instalación limpia en macOS (y Windows/Linux para P04) | fuentes reales abiertas (sin datos personales) |

## 4. Casos de prueba

| ID | Qué verifica | Verifica | Nivel | Tipo | Automatizado en / guion | Fase | Estado |
|---|---|---|---|---|---|---|---|
| P01 | Un cambio en la fuente produce una ejecución `ok_con_cambios` con filas nuevas/cambiadas/eliminadas correctas | CE2 | e2e | funcional | `tests/e2e/test_cambio_detectado.py` | F01 | pasa |
| P02 | 10 fuentes reales de los 3 tipos ingiriéndose 4 semanas sin intervención | CE1 | aceptación | funcional | guion §6 (paso 3) + historial | F03 | pendiente |
| P03 | Persona no técnica registra un origen en ≤ 15 min solo con la documentación | CE3 | aceptación | usabilidad | guion §6 (paso 4) | F04 | pendiente |
| P04 | Instala y ejecuta una ingesta en macOS, Windows y Linux | NFR1 | aceptación | portabilidad | `aceptacion/P04.md` + guion §6 (paso 2) | F01 | pasa |
| P05 | Ningún texto de UI en duro; es/en completos | NFR2 | unitario | i18n | `tests/unit/test_i18n.py` (claves de plantilla vs catálogos) | F01 | pasa |
| P06 | Ingesta de 50 MB ≤ 5 min; web ≤ 200 ms con 100 orígenes; ingesta en segundo plano | NFR3 | carga | rendimiento | `make carga` | F03 | pendiente |
| P07 | Corte a mitad de ingesta deja la versión anterior intacta; el fallo de una fuente no afecta a otras | NFR4 | integración | fiabilidad | `tests/integracion/test_transaccion.py` | F01 | pasa |
| P08 | Credenciales cifradas en reposo; ninguna petición saliente salvo a las fuentes | NFR5 | integración | seguridad | `tests/integracion/test_seguridad.py` | F01 | pasa |
| P09 | Límites de producto leídos de `Configuracion`; cambiar un valor cambia el comportamiento | NFR6 | unitario | configuración | `tests/unit/test_configuracion.py` | F01 | pasa |
| P10 | Cada ejecución queda consultable (inicio, fin, resultado, cambios, error) desde la web | NFR7 | e2e | observabilidad | `tests/e2e/test_historial.py` | F01 | pasa |
| P11 | 3–5 fuentes reales (API, fichero, tabla web) en programación con detección de cambios; observación abreviada por decisión del PO el 02/10 | CE2 | aceptación | funcional | guion §6 (paso 1) | F01 | pasa con observaciones |
| P12 | Invariantes del hash: mismo contenido → mismo hash; orden de filas irrelevante si se declara; cambio de una celda → cambio detectado | CE2 | unitario | propiedades | `tests/unit/test_hash.py` (hypothesis) | F01 | pasa |
| P13 | Dos orígenes iguales, uno con destino `sqlite_interna` y otro `csv`: mismos conteos de filas nuevas/cambiadas/eliminadas; un corte a mitad deja el CSV anterior intacto | CE2 | integración | funcional | `tests/e2e/test_cambio_detectado.py` + `tests/integracion/test_destinos.py` | F01 | pasa |
| P14 | Peticiones HTTP de orígenes del mismo dominio respetan cortesía compartida; una tabla respeta `robots.txt` sin hacer la petición prohibida | NFR5, NFR6, R2 | integración | cortesía | B50: `tests/integracion/test_{json_api,archivo,ckan,tabla_html}.py` y `tests/unit/test_cortesia.py`; Validador VISTO BUENO en dos rondas. Matiz aceptado: puertos distintos del mismo host comparten turno | F02 | pasa |
| P15 | Fallo transitorio recupera con reintentos y backoff acotados; agotamiento y errores definitivos dejan una sola ejecución segura sin publicación parcial | CE2, NFR4, NFR6 | integración | fiabilidad | `tests/integracion/test_{json_api,archivo,ckan,tabla_html}.py` + `tests/e2e/test_cambio_detectado.py` | F02 | pendiente |
| P16 | HTML con estructura alterada se diagnostica como tal y no altera versión ni mapeo; estructura restaurada recupera | CE2, R1 | e2e | caos ligero | `tests/e2e/test_ingesta_tabla_html.py` con fixture alterada | F02 | pendiente |
| P17 | La salud muestra fallo, retraso/misfire, pausa y recuperación, incluso tras reinicio, desde evidencia persistida | CE2, NFR7, R8 | integración | observabilidad | pruebas de puerto de salud, programación y web | F02 | pendiente |
| P18 | Rotura estructural y retraso generan aviso sin logs, sin duplicados; recuperación cierra el incidente y la evidencia persiste tras reinicio | CE2, NFR5, NFR7 | e2e | alertas | pruebas con notificador falso + fixture HTML alterada | F02 | pendiente |
| P19 | Diez orígenes reales en programación durante catorce días completos, con un cambio posterior real reflejado en ≤ 1 ciclo y fallos avisados | CE2, R8 | aceptación | funcional | `aceptacion/P19.md` + guion §6 (paso 5) | F02 | pendiente |

Reglas: todo CE/NFR tiene al menos un caso; cada bug corregido añade un caso de regresión; las tarjetas citan en `PRUEBAS:` los casos que crean o deben pasar.

### Evidencia de ratificación de F01 (2026-10-03)

- P01, P05, P07, P08, P09, P10, P12 y P13 fueron ratificados conjuntamente por el PO tras
  244 pruebas dirigidas en verde; el portero completo reunió 827 pruebas y 98 % de cobertura.
- P04 corresponde exactamente al commit `9cf37da` de B26. Los tres jobs ejecutaron ese mismo SHA;
  los detalles y enlaces están en `aceptacion/P04.md`.
- P11 conserva su doble resultado: el criterio original **NO CUMPLE** y el criterio abreviado del
  PO `pasa con observaciones`. Hubo 21 ejecuciones correctas, 0 errores y 1 versión por origen en
  71 h 26 min, pero faltaron 51 de 72 intervalos por origen y no se observó un cambio posterior
  real. No acredita 168 horas ni continuidad semanal; ver `aceptacion/P11.md`.

## 5. Criterios de entrada y salida por fase

| Fase | Entrada | Salida | Casos obligatorios |
|---|---|---|---|
| F00 | — | PoC B02 con veredicto; esqueleto B19 con `make lint test` verde | — |
| F01 | helpers listos (reloj inyectable, respx, fixtures de las 5 fuentes) | casos obligatorios en *pasa*; 0 defectos bloqueantes; cobertura núcleo ≥ 80 % | P01, P04, P05, P07, P08, P09, P10, P11, P12, P13 |
| F02 | F01 cerrada | P14–P18 en pasa; caos ligero: fixture HTML alterada → rotura y aviso; P19 acredita diez orígenes reales durante catorce días completos y un cambio posterior real, sin huecos de cadencia no explicados | P01, P07–P10, P14–P19 |
| F03 | F02 cerrada | carga de ~200 orígenes sin degradación | P02, P06 |
| F04 | F03 cerrada | e2e de UI con Playwright + guion del PO | P03 |
| F05 | F04 cerrada | dataset de evaluación del agente (frase → configuración JSON esperada) | a definir |

## 6. Guion de aceptación manual (PO)

| Paso | Acción | Resultado esperado | Caso |
|---|---|---|---|
| 1 | Registrar World Bank API, OWID CSV y Wikipedia tabla (+ HDX CKAN si está B10) y observar sus ejecuciones programadas hasta el corte del PO del 02/10 a las 12:00 Lima; registrar que fueron menos de 72 h y no una semana | al menos una ejecución correcta y una versión por tipo; documentar intervalos saltados, ausencia de errores y que los cambios posteriores de las fuentes no se ejercitaron si no ocurrieron | P11 |
| 2 | Instalar desde cero en macOS, Windows y Linux y ejecutar una ingesta | funciona igual en los tres | P04 |
| 3 | Mantener 10 fuentes 4 semanas | sin intervención manual | P02 |
| 4 | Pedir a una persona no técnica que registre un origen con la documentación | ≤ 15 min, sin ayuda | P03 |
| 5 | En un anfitrión siempre activo, observar al menos diez orígenes públicos de varios tipos durante catorce días completos desde su primera ejecución programada correcta; inspeccionar la salud/avisos, documentar cada intervalo y cotejar un cambio posterior real de una fuente con la ejecución siguiente | sin recuperación manual ni huecos no explicados; cambio real reflejado en ≤ 1 ciclo con versión y conteos; fallo avisado sin logs; si el cambio no ocurre o no se puede fechar, no se declara CE2 completo | P19 |

## 7. Gestión de defectos

Todo defecto es una tarjeta (`make tarjeta T="bug: …"`, queda con `TIPO: defecto`) con pasos para reproducir, esperado vs obtenido, versión y severidad. Un defecto bloqueante abierto impide cerrar la fase. La tarjeta del arreglo cita su caso de regresión en `PRUEBAS:`.

## 8. Riesgos de las pruebas

| Riesgo | Mitigación |
|---|---|
| Fixtures desactualizadas respecto a la fuente real | regrabar las de las 5 fuentes MVP al inicio de cada fase |
| APScheduler difícil de probar en tiempo real | reloj inyectado; nada de `sleep` en tests |
| Tests lentos que rompen el bucle | separar `test-rapido`; vigilar el tiempo objetivo |
