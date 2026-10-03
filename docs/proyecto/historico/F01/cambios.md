# Mapa de cambios — F01 (GENERADO 2026-10-03)

> Commits y ficheros tocados por cada tarjeta de la fase (`git log --grep`).

## B31 — bug: CI falla en Python 3.12 por anotaciones evaluadas en destino.py

```
079cf6a 2026-09-26 docs(B31): tablero tras fusionar

M	docs/proyecto/ESTADO.md
M	docs/proyecto/METRICAS.md
d62586d 2026-09-26 feat(B31): fusionar
9a28528 2026-09-26 docs(B31): PO aprueba

M	docs/proyecto/backlog.md
M	docs/proyecto/tarjetas/B31-bug-ci-falla-en-python-3-12-por-anotaciones-evalua.md
b7cd41c 2026-09-26 docs(B31): revisión ronda 1, VISTO BUENO

M	docs/proyecto/tarjetas/B31-bug-ci-falla-en-python-3-12-por-anotaciones-evalua.md
c37ed8d 2026-09-24 docs(B31): §Cambios y tarjeta a En revisión

M	docs/proyecto/backlog.md
M	docs/proyecto/tarjetas/B31-bug-ci-falla-en-python-3-12-por-anotaciones-evalua.md
a28adb2 2026-09-24 docs(B31): atlas con la prueba de importación

M	docs/atlas/generado/ARCHIVOS.tsv
M	docs/atlas/generado/RESUMEN.md
M	docs/atlas/generado/SIMBOLOS.tsv
9564b93 2026-09-24 fix(B31): diferir anotaciones de destino.py y prueba de importación en 3.12

M	src/ingesta/almacenamiento/destino.py
A	tests/unit/test_compatibilidad_python.py
bc651ff 2026-09-24 docs(B31): En curso, GLM 5.3 Flash, rama fix/B31-python-312-anotaciones

M	docs/proyecto/backlog.md
M	docs/proyecto/tarjetas/B31-bug-ci-falla-en-python-3-12-por-anotaciones-evalua.md
b990aec 2026-09-24 docs(B31): priorizar defecto de Python 3.12

M	docs/proyecto/ESTADO.md
M	docs/proyecto/METRICAS.md
M	docs/proyecto/backlog.md
M	docs/proyecto/tarjetas/B31-bug-ci-falla-en-python-3-12-por-anotaciones-evalua.md
4b0b6dd 2026-09-24 docs(B31): crear defecto de compatibilidad con Python 3.12

M	docs/proyecto/backlog.md
A	docs/proyecto/tarjetas/B31-bug-ci-falla-en-python-3-12-por-anotaciones-evalua.md
```

## B19 — Esqueleto del repo: pyproject, módulos vacíos y helpers de prueba

```
a2cc09a 2026-09-23 docs(B19): tablero tras fusionar

M	docs/proyecto/ESTADO.md
M	docs/proyecto/METRICAS.md
8882f73 2026-09-23 feat(B19): fusionar
2b8d4f8 2026-09-23 docs(B19): PO aprueba

M	docs/proyecto/backlog.md
M	docs/proyecto/tarjetas/B19-esqueleto-del-repo-pyproject-modulos-vacios-y-help.md
2aa5d27 2026-09-23 docs(B19): ronda 3 de revision: VISTO BUENO

M	docs/proyecto/tarjetas/B19-esqueleto-del-repo-pyproject-modulos-vacios-y-help.md
b738086 2026-09-23 docs(B19): atender ronda 2 (H1/H2): Cambios y notas al dia

M	docs/proyecto/tarjetas/B19-esqueleto-del-repo-pyproject-modulos-vacios-y-help.md
95519bd 2026-09-23 feat(B19): setup con uv sync y ganchos del kit (sin pre-commit)

D	.pre-commit-config.yaml
M	Makefile
M	docs/proyecto/backlog.md
M	docs/proyecto/definicion-tecnica.md
M	docs/proyecto/piloto.md
M	docs/proyecto/plan-pruebas.md
A	docs/proyecto/tarjetas/B28-realojar-el-escaneo-de-secretos-gitleaks-tras-reti.md
M	pyproject.toml
M	uv.lock
97fa033 2026-09-23 docs(B19): ronda 2 de revision con main (kit 1.14.0): CAMBIOS

M	docs/proyecto/tarjetas/B19-esqueleto-del-repo-pyproject-modulos-vacios-y-help.md
3b7cfe6 2026-09-23 docs(B19): ronda 1 de revision (ligera) sin bloqueantes

M	docs/proyecto/tarjetas/B19-esqueleto-del-repo-pyproject-modulos-vacios-y-help.md
1b954c6 2026-09-23 docs(B19): pasar a En revision con resumen de cambios y notas

M	docs/proyecto/ESTADO.md
M	docs/proyecto/backlog.md
M	docs/proyecto/diario/2026-09-23.md
M	docs/proyecto/tarjetas/B19-esqueleto-del-repo-pyproject-modulos-vacios-y-help.md
50dc245 2026-09-23 feat(B19): setup usa pre-commit del entorno uv para funcionar en clon limpio

M	Makefile
dc71d27 2026-09-23 feat(B19): esqueleto del repo (pyproject, uv.lock, modulos vacios y helpers de prueba)

M	Makefile
M	docs/atlas/generado/ARCHIVOS.tsv
M	docs/atlas/generado/RESUMEN.md
A	pyproject.toml
A	src/ingesta/__init__.py
A	src/ingesta/almacenamiento/__init__.py
A	src/ingesta/catalogo/__init__.py
A	src/ingesta/config/__init__.py
A	src/ingesta/fuentes/__init__.py
A	src/ingesta/nucleo/__init__.py
A	src/ingesta/web/__init__.py
A	tests/conftest.py
A	tests/fixtures/README.md
A	tests/fixtures/hdx/README.md
A	tests/fixtures/nyc_socrata/README.md
A	tests/fixtures/owid_csv/README.md
A	tests/fixtures/wikipedia_tabla/README.md
A	tests/fixtures/worldbank/README.md
A	tests/unit/test_humo.py
A	uv.lock
d9b9716 2026-09-23 docs(B19): poner la tarjeta En curso (inicio 2026-09-23)

M	docs/proyecto/backlog.md
M	docs/proyecto/tarjetas/B19-esqueleto-del-repo-pyproject-modulos-vacios-y-help.md
```

## B21 — Almacenamiento: plano de control SQLite + destinos por origen (SQLite interna y CSV)

```
9f49efe 2026-09-23 docs(B21): tablero tras fusionar

M	docs/proyecto/ESTADO.md
M	docs/proyecto/METRICAS.md
84a7ab7 2026-09-23 feat(B21): fusionar
5f4be23 2026-09-23 docs(B21): PO aprueba

M	docs/proyecto/backlog.md
M	docs/proyecto/tarjetas/B21-almacenamiento-repositorio-sqlite-wal-exportacion-.md
7267e5c 2026-09-23 docs(B21): revision ronda 3, veredicto VISTO BUENO

M	docs/proyecto/tarjetas/B21-almacenamiento-repositorio-sqlite-wal-exportacion-.md
2b7913e 2026-09-23 docs(B21): hallazgo 3 ronda 2 documentado, cambios y notas de la ronda 3, en revision

M	docs/atlas/LIMITACIONES.md
M	docs/atlas/generado/ARCHIVOS.tsv
M	docs/atlas/generado/RESUMEN.md
M	docs/atlas/generado/SIMBOLOS.tsv
M	docs/atlas/subsistemas/almacenamiento.md
M	docs/proyecto/tarjetas/B21-almacenamiento-repositorio-sqlite-wal-exportacion-.md
7812df7 2026-09-23 fix(B21): hallazgo 1 ronda 2: sufijo __historico reservado, aislamiento del par x/x__historico en ambos ordenes

M	src/ingesta/almacenamiento/__init__.py
M	src/ingesta/almacenamiento/identificadores.py
M	src/ingesta/almacenamiento/repositorio.py
M	tests/integracion/test_repositorio.py
edfbe45 2026-09-23 docs(B21): revision ronda 2, veredicto CAMBIOS

M	docs/proyecto/tarjetas/B21-almacenamiento-repositorio-sqlite-wal-exportacion-.md
af05e69 2026-09-23 docs(B21): cambios y notas de la ronda 2, en revision

M	docs/proyecto/ESTADO.md
M	docs/proyecto/tarjetas/B21-almacenamiento-repositorio-sqlite-wal-exportacion-.md
5c9925c 2026-09-23 fix(B21): hallazgos ronda 1: aislamiento de origenes, metacolumnas explicitas, atomicidad csv tras el commit, ids de version y claves repetidas

M	docs/atlas/generado/ARCHIVOS.tsv
M	docs/atlas/generado/RESUMEN.md
M	docs/atlas/generado/SIMBOLOS.tsv
M	src/ingesta/almacenamiento/destino.py
M	src/ingesta/almacenamiento/destino_csv.py
M	src/ingesta/almacenamiento/destino_sqlite.py
M	src/ingesta/almacenamiento/publicar.py
M	src/ingesta/almacenamiento/repositorio.py
M	tests/integracion/test_destinos.py
M	tests/integracion/test_repositorio.py
06834f3 2026-09-23 docs(B21): revision ronda 1, veredicto CAMBIOS

M	docs/proyecto/tarjetas/B21-almacenamiento-repositorio-sqlite-wal-exportacion-.md
2875103 2026-09-23 docs(B21): a En revision

M	docs/proyecto/backlog.md
M	docs/proyecto/tarjetas/B21-almacenamiento-repositorio-sqlite-wal-exportacion-.md
1f97ca3 2026-09-23 docs(B21): inventario del atlas al dia

M	docs/atlas/generado/ARCHIVOS.tsv
M	docs/atlas/generado/SIMBOLOS.tsv
a7ce983 2026-09-23 docs(B21): cambios y notas de cierre

M	docs/proyecto/tarjetas/B21-almacenamiento-repositorio-sqlite-wal-exportacion-.md
ca8d0dd 2026-09-23 style(B21): formato ruff

M	src/ingesta/almacenamiento/modelos.py
a883bcd 2026-09-23 docs(B21): atlas del subsistema almacenamiento y registro de modelos

M	docs/atlas/CONTRATOS.md
M	docs/atlas/INDEX.md
M	docs/atlas/INTERFACES.md
M	docs/atlas/LIMITACIONES.md
M	docs/atlas/generado/ARCHIVOS.tsv
M	docs/atlas/generado/RESUMEN.md
M	docs/atlas/generado/SIMBOLOS.tsv
A	docs/atlas/subsistemas/almacenamiento.md
M	src/ingesta/almacenamiento/modelos.py
M	src/ingesta/almacenamiento/repositorio.py
e81ecde 2026-09-23 feat(B21): plano de control SQLite (WAL) y destinos sqlite_interna y csv

M	src/ingesta/almacenamiento/__init__.py
A	src/ingesta/almacenamiento/destino.py
A	src/ingesta/almacenamiento/destino_csv.py
A	src/ingesta/almacenamiento/destino_sqlite.py
A	src/ingesta/almacenamiento/identificadores.py
A	src/ingesta/almacenamiento/migraciones.py
A	src/ingesta/almacenamiento/modelos.py
A	src/ingesta/almacenamiento/publicar.py
A	src/ingesta/almacenamiento/repositorio.py
A	tests/integracion/ayudas.py
A	tests/integracion/conftest.py
A	tests/integracion/test_destinos.py
A	tests/integracion/test_repositorio.py
A	tests/integracion/test_transaccion.py
bec0063 2026-09-23 docs(B21): poner En curso

M	docs/proyecto/backlog.md
M	docs/proyecto/tarjetas/B21-almacenamiento-repositorio-sqlite-wal-exportacion-.md
cac0082 2026-09-22 Merge pull request #4 from jlsa2180/docs/B02-preparar-semana-1
27f2a5d 2026-09-22 docs(B21): anotar alcance de la prueba WAL

M	docs/proyecto/tarjetas/B21-almacenamiento-repositorio-sqlite-wal-exportacion-.md
b08c605 2026-09-22 docs(B21): incorporar hallazgo SQL de la PoC

M	docs/proyecto/tarjetas/B21-almacenamiento-repositorio-sqlite-wal-exportacion-.md
```

## B29 — Refactorizar repositorio de almacenamiento antes de B20

```
1c9106e 2026-09-23 docs(B29): tablero tras fusionar

M	docs/proyecto/ESTADO.md
M	docs/proyecto/METRICAS.md
4f3deee 2026-09-23 feat(B29): fusionar
da08c80 2026-09-23 docs(B29): PO aprueba

M	docs/proyecto/backlog.md
M	docs/proyecto/tarjetas/B29-refactorizar-repositorio-de-almacenamiento-antes-d.md
dedeb39 2026-09-23 docs(B29): revision ronda 1

M	docs/proyecto/ESTADO.md
M	docs/proyecto/tarjetas/B29-refactorizar-repositorio-de-almacenamiento-antes-d.md
35144dc 2026-09-23 docs(B29): atlas del refactor, cambios y tarjeta en revision

M	docs/atlas/INTERFACES.md
M	docs/atlas/generado/ARCHIVOS.tsv
M	docs/atlas/generado/PRUEBAS.tsv
M	docs/atlas/generado/RESUMEN.md
M	docs/atlas/generado/SIMBOLOS.tsv
M	docs/atlas/subsistemas/almacenamiento.md
M	docs/proyecto/backlog.md
M	docs/proyecto/tarjetas/B29-refactorizar-repositorio-de-almacenamiento-antes-d.md
6912222 2026-09-23 feat(B29): dividir repositorio en modulos privados de catalogo y versiones

A	src/ingesta/almacenamiento/_catalogo.py
A	src/ingesta/almacenamiento/_versiones.py
M	src/ingesta/almacenamiento/repositorio.py
A	tests/unit/test_fachada_repositorio.py
56e3266 2026-09-23 docs(B29): tarjeta en curso

M	docs/proyecto/backlog.md
M	docs/proyecto/tarjetas/B29-refactorizar-repositorio-de-almacenamiento-antes-d.md
bda2f1e 2026-09-23 docs(B29): preparar refactor del repositorio

M	docs/atlas/subsistemas/almacenamiento.md
M	docs/proyecto/ESTADO.md
M	docs/proyecto/METRICAS.md
M	docs/proyecto/backlog.md
A	docs/proyecto/tarjetas/B29-refactorizar-repositorio-de-almacenamiento-antes-d.md
```

## B20 — Núcleo: ejecución de una ingesta y detección de cambios por hash

```
b2fdad7 2026-09-24 docs(B20): tablero tras fusionar

M	docs/proyecto/ESTADO.md
M	docs/proyecto/METRICAS.md
7ad6c21 2026-09-24 feat(B20): fusionar
d6ea355 2026-09-24 docs(B20): PO aprueba

M	docs/proyecto/backlog.md
M	docs/proyecto/tarjetas/B20-nucleo-ejecucion-de-una-ingesta-y-deteccion-de-cam.md
59db322 2026-09-24 docs(B20): revisión ronda 1, VISTO BUENO

M	docs/proyecto/tarjetas/B20-nucleo-ejecucion-de-una-ingesta-y-deteccion-de-cam.md
1cbc02a 2026-09-23 docs(B20): ficha de nucleo, interfaces, contratos, flujo y cambios

M	docs/atlas/CONTRATOS.md
M	docs/atlas/FLUJOS.md
M	docs/atlas/INDEX.md
M	docs/atlas/INTERFACES.md
M	docs/atlas/LIMITACIONES.md
M	docs/atlas/generado/ARCHIVOS.tsv
M	docs/atlas/generado/RESUMEN.md
M	docs/atlas/generado/SIMBOLOS.tsv
M	docs/atlas/subsistemas/almacenamiento.md
A	docs/atlas/subsistemas/nucleo.md
M	docs/proyecto/backlog.md
M	docs/proyecto/tarjetas/B20-nucleo-ejecucion-de-una-ingesta-y-deteccion-de-cam.md
be1d036 2026-09-23 feat(B20): ejecutor de ingestas y deteccion de cambios por hash

M	src/ingesta/nucleo/__init__.py
A	src/ingesta/nucleo/cambios.py
A	src/ingesta/nucleo/ejecutor.py
A	tests/e2e/conftest.py
A	tests/e2e/test_cambio_detectado.py
A	tests/unit/test_hash.py
d33f4e0 2026-09-23 docs(B20): tarjeta en curso

M	docs/proyecto/backlog.md
M	docs/proyecto/tarjetas/B20-nucleo-ejecucion-de-una-ingesta-y-deteccion-de-cam.md
efcb7f7 2026-09-22 docs(B20): incorporar hallazgos de la PoC

M	docs/proyecto/tarjetas/B20-nucleo-ejecucion-de-una-ingesta-y-deteccion-de-cam.md
```

## B30 — Historial auditable de cambios en rutas de extracción

```
4519dc0 2026-09-24 docs(B30): tablero tras fusionar

M	docs/proyecto/ESTADO.md
M	docs/proyecto/METRICAS.md
aa6ec12 2026-09-24 feat(B30): fusionar
9420117 2026-09-24 docs(B30): PO aprueba

M	docs/proyecto/backlog.md
M	docs/proyecto/tarjetas/B30-historial-auditable-de-cambios-en-rutas-de-extracc.md
3c3582f 2026-09-24 docs(B30): revision ronda 2, veredicto VISTO BUENO

M	docs/proyecto/tarjetas/B30-historial-auditable-de-cambios-en-rutas-de-extracc.md
7ecec5d 2026-09-24 docs(B30): atlas y contratos de la ronda 2, tarjeta a En revision

M	docs/atlas/CONTRATOS.md
M	docs/atlas/INTERFACES.md
M	docs/atlas/generado/ARCHIVOS.tsv
M	docs/atlas/generado/SIMBOLOS.tsv
M	docs/atlas/subsistemas/almacenamiento.md
M	docs/atlas/subsistemas/catalogo.md
M	docs/proyecto/tarjetas/B30-historial-auditable-de-cambios-en-rutas-de-extracc.md
402813c 2026-09-24 feat(B30): bloquear replace, secuencia explicita, utc y no-op en el historial

M	src/ingesta/almacenamiento/_catalogo.py
M	src/ingesta/almacenamiento/migraciones.py
M	tests/integracion/test_historial_rutas.py
e913a79 2026-09-24 docs(B30): revision ronda 1, veredicto CAMBIOS

M	docs/proyecto/tarjetas/B30-historial-auditable-de-cambios-en-rutas-de-extracc.md
e4908c0 2026-09-24 docs(B30): atlas, contratos y tarjeta a En revision

M	docs/atlas/CONTRATOS.md
M	docs/atlas/INDEX.md
M	docs/atlas/INTERFACES.md
M	docs/atlas/generado/ARCHIVOS.tsv
M	docs/atlas/generado/DEPENDENCIAS-INTERNAS.tsv
M	docs/atlas/generado/RESUMEN.md
M	docs/atlas/generado/SIMBOLOS.tsv
M	docs/atlas/subsistemas/almacenamiento.md
A	docs/atlas/subsistemas/catalogo.md
M	docs/proyecto/backlog.md
M	docs/proyecto/tarjetas/B30-historial-auditable-de-cambios-en-rutas-de-extracc.md
9f4286e 2026-09-24 feat(B30): historial inmutable y transaccional de rutas de extraccion

M	src/ingesta/almacenamiento/_catalogo.py
M	src/ingesta/almacenamiento/migraciones.py
M	src/ingesta/catalogo/__init__.py
A	src/ingesta/catalogo/rutas.py
A	tests/integracion/test_historial_rutas.py
M	tests/integracion/test_repositorio.py
M	tests/unit/test_fachada_repositorio.py
fee94b4 2026-09-24 docs(B30): tarjeta En curso con rama y modelo

M	docs/proyecto/backlog.md
M	docs/proyecto/tarjetas/B30-historial-auditable-de-cambios-en-rutas-de-extracc.md
98d6a07 2026-09-24 docs(B30): preparar historial auditable de rutas

M	atlas.config.json
M	docs/atlas/CONTRATOS.md
M	docs/atlas/DEPENDENCIAS.md
M	docs/atlas/INDEX.md
M	docs/atlas/INTERFACES.md
M	docs/atlas/subsistemas/almacenamiento.md
M	docs/proyecto/ESTADO.md
M	docs/proyecto/METRICAS.md
M	docs/proyecto/backlog.md
M	docs/proyecto/roadmap.md
M	docs/proyecto/tarjetas/B09-conector-api-json-generica-con-configuracion-decla.md
A	docs/proyecto/tarjetas/B30-historial-auditable-de-cambios-en-rutas-de-extracc.md
```

## B09 — Conector: API JSON genérica con configuración declarativa

```
ba95536 2026-09-24 docs(B09): tablero tras fusionar

M	docs/proyecto/ESTADO.md
M	docs/proyecto/METRICAS.md
dc2a37c 2026-09-24 feat(B09): fusionar
7d01db1 2026-09-24 docs(B09): PO aprueba

M	docs/proyecto/backlog.md
M	docs/proyecto/tarjetas/B09-conector-api-json-generica-con-configuracion-decla.md
ac989ee 2026-09-24 docs(B09): revisión ronda 3, veredicto VISTO BUENO

M	docs/proyecto/tarjetas/B09-conector-api-json-generica-con-configuracion-decla.md
11f75a8 2026-09-24 docs(B09): contrato y ficha de fuentes con la entrega planificada, tarjeta con relevo de ronda 3

M	docs/atlas/CONTRATOS.md
M	docs/atlas/generado/ARCHIVOS.tsv
M	docs/atlas/generado/SIMBOLOS.tsv
M	docs/atlas/subsistemas/fuentes.md
M	docs/proyecto/tarjetas/B09-conector-api-json-generica-con-configuracion-decla.md
db5d09e 2026-09-24 test(B09): sonda del Validador reproducida y contexto inválido sin altas parciales

M	tests/e2e/test_ingesta_json_api.py
M	tests/integracion/test_json_api.py
668e9e9 2026-09-24 feat(B09): hallazgos ronda 2 — motivación automática de sistema y entrega planificada antes de escribir

M	src/ingesta/fuentes/__init__.py
M	src/ingesta/fuentes/json_api.py
dc5018d 2026-09-24 docs(B09): revisión ronda 2, veredicto CAMBIOS

M	docs/proyecto/tarjetas/B09-conector-api-json-generica-con-configuracion-decla.md
68d98f1 2026-09-24 docs(B09): atlas y contrato de la ronda 2, tarjeta con relevo

M	docs/atlas/CONTRATOS.md
M	docs/atlas/INTERFACES.md
M	docs/atlas/LIMITACIONES.md
M	docs/atlas/generado/ARCHIVOS.tsv
M	docs/atlas/generado/RESUMEN.md
M	docs/atlas/generado/SIMBOLOS.tsv
M	docs/atlas/subsistemas/fuentes.md
M	docs/proyecto/ESTADO.md
M	docs/proyecto/tarjetas/B09-conector-api-json-generica-con-configuracion-decla.md
32811a9 2026-09-24 test(B09): cubrir los hallazgos de la ronda 1

M	tests/e2e/test_ingesta_json_api.py
M	tests/integracion/test_json_api.py
53f51dd 2026-09-24 feat(B09): hallazgos ronda 1 — puerto de catálogo, contexto auditado, query prohibida y timeout

M	src/ingesta/catalogo/rutas.py
M	src/ingesta/fuentes/__init__.py
M	src/ingesta/fuentes/_config.py
M	src/ingesta/fuentes/json_api.py
dfeab8b 2026-09-24 docs(B09): revisión ronda 1, veredicto CAMBIOS

M	docs/proyecto/tarjetas/B09-conector-api-json-generica-con-configuracion-decla.md
c2c42f5 2026-09-24 docs(B09): ficha de fuentes, interfaces, contratos y tarjeta en revisión

M	docs/atlas/CONTRATOS.md
M	docs/atlas/DEPENDENCIAS.md
M	docs/atlas/FLUJOS.md
M	docs/atlas/INDEX.md
M	docs/atlas/INTERFACES.md
M	docs/atlas/LIMITACIONES.md
A	docs/atlas/subsistemas/fuentes.md
M	docs/proyecto/ESTADO.md
M	docs/proyecto/backlog.md
M	docs/proyecto/tarjetas/B09-conector-api-json-generica-con-configuracion-decla.md
11ea17c 2026-09-24 refactor(B09): config declarativa del conector en _config.py

M	docs/atlas/generado/ARCHIVOS.tsv
M	docs/atlas/generado/RESUMEN.md
M	docs/atlas/generado/SIMBOLOS.tsv
M	src/ingesta/fuentes/__init__.py
A	src/ingesta/fuentes/_config.py
M	src/ingesta/fuentes/json_api.py
30b5493 2026-09-24 test(B09): e2e local del origen World Bank con el núcleo

A	tests/e2e/test_ingesta_json_api.py
2ef12e7 2026-09-24 feat(B09): conector json_api declarativo con validación previa y paginación

M	src/ingesta/fuentes/__init__.py
A	src/ingesta/fuentes/json_api.py
M	tests/fixtures/README.md
M	tests/fixtures/worldbank/README.md
A	tests/fixtures/worldbank/malformado.json
A	tests/fixtures/worldbank/pagina_1.json
A	tests/fixtures/worldbank/pagina_2.json
A	tests/fixtures/worldbank/pagina_vacia.json
A	tests/integracion/test_json_api.py
29dece7 2026-09-24 docs(B09): tarjeta en curso

M	docs/proyecto/ESTADO.md
M	docs/proyecto/backlog.md
M	docs/proyecto/tarjetas/B09-conector-api-json-generica-con-configuracion-decla.md
```

## B13 — Conector: descarga de ficheros CSV/Excel

```
92173a1 2026-09-24 docs(B13): tablero tras fusionar

M	docs/proyecto/ESTADO.md
M	docs/proyecto/METRICAS.md
3a6a74f 2026-09-24 feat(B13): fusionar
686576b 2026-09-24 docs(B13): PO aprueba

M	docs/proyecto/backlog.md
M	docs/proyecto/tarjetas/B13-conector-descarga-de-ficheros-csv-excel.md
29d06cb 2026-09-24 docs(B13): revisión ronda 2 — VISTO BUENO

M	docs/proyecto/tarjetas/B13-conector-descarga-de-ficheros-csv-excel.md
ce10d31 2026-09-24 docs(B13): ronda 2 — contrato, atlas y tarjeta a En revisión

M	docs/atlas/CONTRATOS.md
M	docs/atlas/subsistemas/fuentes.md
M	docs/proyecto/ESTADO.md
M	docs/proyecto/backlog.md
M	docs/proyecto/tarjetas/B13-conector-descarga-de-ficheros-csv-excel.md
4b0664e 2026-09-24 fix(B13): mapeo antes del catálogo y límite del XLSX descomprimido

M	docs/atlas/generado/ARCHIVOS.tsv
M	docs/atlas/generado/PRUEBAS.tsv
M	docs/atlas/generado/RESUMEN.md
M	docs/atlas/generado/SIMBOLOS.tsv
A	src/ingesta/fuentes/_celdas_archivo.py
M	src/ingesta/fuentes/archivo.py
M	tests/integracion/test_archivo.py
bfd4030 2026-09-24 docs(B13): tarjeta en curso para ronda 2

M	docs/proyecto/ESTADO.md
M	docs/proyecto/backlog.md
M	docs/proyecto/tarjetas/B13-conector-descarga-de-ficheros-csv-excel.md
8ecdbba 2026-09-24 docs(B13): revisión ronda 1 — CAMBIOS

M	docs/proyecto/tarjetas/B13-conector-descarga-de-ficheros-csv-excel.md
b7d555a 2026-09-24 docs(B13): atlas, contrato y tarjeta a En revisión

M	docs/atlas/CONTRATOS.md
M	docs/atlas/DEPENDENCIAS.md
M	docs/atlas/INTERFACES.md
M	docs/atlas/generado/ARCHIVOS.tsv
M	docs/atlas/generado/RESUMEN.md
M	docs/atlas/generado/SIMBOLOS.tsv
M	docs/atlas/subsistemas/fuentes.md
M	docs/proyecto/ESTADO.md
M	docs/proyecto/backlog.md
M	docs/proyecto/tarjetas/B13-conector-descarga-de-ficheros-csv-excel.md
A	src/ingesta/fuentes/_config_archivo.py
M	src/ingesta/fuentes/archivo.py
dc90de9 2026-09-24 feat(B13): conector de ficheros CSV y XLSX

M	pyproject.toml
M	src/ingesta/fuentes/__init__.py
A	src/ingesta/fuentes/archivo.py
A	tests/e2e/test_ingesta_archivo.py
M	tests/fixtures/README.md
M	tests/fixtures/owid_csv/README.md
A	tests/fixtures/owid_csv/muestra.csv
A	tests/fixtures/owid_xlsx/README.md
A	tests/fixtures/owid_xlsx/muestra.xlsx
A	tests/integracion/test_archivo.py
M	uv.lock
4514aa8 2026-09-24 docs(B13): tarjeta en curso

M	docs/proyecto/backlog.md
M	docs/proyecto/tarjetas/B13-conector-descarga-de-ficheros-csv-excel.md
042b20f 2026-09-24 docs(B13): preparar conector de archivos

M	docs/proyecto/ESTADO.md
M	docs/proyecto/backlog.md
M	docs/proyecto/tarjetas/B13-conector-descarga-de-ficheros-csv-excel.md
```

## B22 — Scheduler por origen con configuración parametrizable

```
ba5f7ba 2026-09-24 docs(B22): tablero tras fusionar

M	docs/proyecto/ESTADO.md
M	docs/proyecto/METRICAS.md
9e5005e 2026-09-24 feat(B22): fusionar
21fbd81 2026-09-24 docs(B22): PO aprueba

M	docs/proyecto/backlog.md
M	docs/proyecto/tarjetas/B22-scheduler-por-origen-con-configuracion-parametriza.md
a58802a 2026-09-24 docs(B22): revisión ronda 2, VISTO BUENO

M	docs/proyecto/tarjetas/B22-scheduler-por-origen-con-configuracion-parametriza.md
64058be 2026-09-24 docs(B22): atlas regenerado

M	docs/atlas/generado/ARCHIVOS.tsv
e2fd1d5 2026-09-24 docs(B22): corrección tras ronda 1, En revisión

M	docs/proyecto/backlog.md
M	docs/proyecto/tarjetas/B22-scheduler-por-origen-con-configuracion-parametriza.md
e8620f4 2026-09-24 fix(B22): P09 de tamano_maximo_fuente por comportamiento y cierre de hallazgos 2-5

M	src/ingesta/nucleo/programador.py
M	tests/integracion/test_programador_persistente.py
M	tests/unit/test_configuracion.py
M	tests/unit/test_programador.py
581175e 2026-09-24 docs(B22): retomada tras CAMBIOS, En curso

M	docs/proyecto/backlog.md
M	docs/proyecto/tarjetas/B22-scheduler-por-origen-con-configuracion-parametriza.md
38ff9bc 2026-09-24 docs(B22): revisión ronda 1, CAMBIOS

M	docs/proyecto/tarjetas/B22-scheduler-por-origen-con-configuracion-parametriza.md
1f026bc 2026-09-24 docs(B22): tarjeta en revisión

M	docs/proyecto/backlog.md
M	docs/proyecto/tarjetas/B22-scheduler-por-origen-con-configuracion-parametriza.md
ba7d1ed 2026-09-24 docs(B22): atlas de scheduler, config y job store

M	docs/atlas/CONTRATOS.md
M	docs/atlas/DEPENDENCIAS.md
M	docs/atlas/FLUJOS.md
M	docs/atlas/INDEX.md
M	docs/atlas/INTERFACES.md
M	docs/atlas/generado/ARCHIVOS.tsv
M	docs/atlas/generado/RESUMEN.md
M	docs/atlas/generado/SIMBOLOS.tsv
M	docs/atlas/subsistemas/almacenamiento.md
A	docs/atlas/subsistemas/config.md
M	docs/atlas/subsistemas/nucleo.md
7575552 2026-09-24 feat(B22): programador por origen con reconciliación y compensación

M	src/ingesta/nucleo/__init__.py
A	src/ingesta/nucleo/programador.py
A	tests/integracion/test_programador_persistente.py
A	tests/unit/test_programador.py
2aaa5c1 2026-09-24 feat(B22): job store persistente en la SQLite interna y consultas de programación

M	src/ingesta/almacenamiento/__init__.py
M	src/ingesta/almacenamiento/_catalogo.py
M	src/ingesta/almacenamiento/migraciones.py
A	src/ingesta/almacenamiento/trabajos.py
M	tests/integracion/test_historial_rutas.py
M	tests/unit/test_fachada_repositorio.py
370ca8d 2026-09-24 feat(B22): config con límites de producto parametrizables

M	src/ingesta/config/__init__.py
A	src/ingesta/config/limites.py
A	tests/unit/test_configuracion.py
396fa74 2026-09-24 docs(B22): tarjeta en curso

M	docs/proyecto/backlog.md
M	docs/proyecto/tarjetas/B22-scheduler-por-origen-con-configuracion-parametriza.md
6dcfde8 2026-09-24 docs(B22): preparar scheduler parametrizable

M	docs/proyecto/ESTADO.md
M	docs/proyecto/backlog.md
M	docs/proyecto/tarjetas/B22-scheduler-por-origen-con-configuracion-parametriza.md
```

## B10 — Conector: CKAN con descubrimiento de recursos

```
e86dd59 2026-09-24 docs(B10): tablero tras fusionar

M	docs/proyecto/ESTADO.md
M	docs/proyecto/METRICAS.md
dee93a5 2026-09-24 feat(B10): fusionar
d34b33c 2026-09-24 docs(B10): PO aprueba

M	docs/proyecto/backlog.md
M	docs/proyecto/tarjetas/B10-conector-ckan-con-descubrimiento-de-recursos.md
d17d18f 2026-09-24 docs(B10): revisión ronda 1 del validador, visto bueno técnico

M	docs/proyecto/tarjetas/B10-conector-ckan-con-descubrimiento-de-recursos.md
d8b447d 2026-09-24 docs(B10): atlas con CONTRACT-ckan-declarativa y tarjeta en revisión

M	docs/atlas/CONTRATOS.md
M	docs/atlas/INTERFACES.md
M	docs/atlas/LIMITACIONES.md
M	docs/atlas/generado/ARCHIVOS.tsv
M	docs/atlas/generado/PRUEBAS.tsv
M	docs/atlas/generado/RESUMEN.md
M	docs/atlas/generado/SIMBOLOS.tsv
M	docs/atlas/subsistemas/fuentes.md
M	docs/proyecto/backlog.md
M	docs/proyecto/tarjetas/B10-conector-ckan-con-descubrimiento-de-recursos.md
3c4a078 2026-09-24 refactor(B10): dividir ckan.py: el sobre y el descubrimiento pasan a _sobre_ckan.py

M	src/ingesta/fuentes/__init__.py
A	src/ingesta/fuentes/_sobre_ckan.py
M	src/ingesta/fuentes/ckan.py
ed7a0c3 2026-09-24 test(B10): integración respx, e2e de ingesta ckan y fixtures HDX sintéticas

M	src/ingesta/fuentes/_config_ckan.py
A	tests/e2e/test_ingesta_ckan.py
M	tests/fixtures/hdx/README.md
A	tests/fixtures/hdx/busqueda.json
A	tests/fixtures/hdx/dataset_centros.json
A	tests/fixtures/hdx/dataset_poblacion.json
A	tests/fixtures/hdx/dataset_poblacion_url_nueva.json
A	tests/fixtures/hdx/fallo.json
A	tests/fixtures/hdx/malformado.json
A	tests/fixtures/hdx/recurso_poblacion.csv
A	tests/integracion/test_ckan.py
3ed9175 2026-09-24 feat(B10): conector CKAN con descubrimiento de recursos y delegación en B13

M	src/ingesta/fuentes/__init__.py
A	src/ingesta/fuentes/_config_ckan.py
A	src/ingesta/fuentes/ckan.py
89416a4 2026-09-24 docs(B10): En curso, GLM 5.3 Flash, rama feat/B10-conector-ckan

M	docs/proyecto/backlog.md
M	docs/proyecto/tarjetas/B10-conector-ckan-con-descubrimiento-de-recursos.md
1fd0638 2026-09-24 docs(B10): preparar conector CKAN

M	docs/proyecto/ESTADO.md
M	docs/proyecto/backlog.md
M	docs/proyecto/tarjetas/B10-conector-ckan-con-descubrimiento-de-recursos.md
```

## B12 — Conector: scraping de tablas HTML sencillas

```
ff26753 2026-09-27 docs(B12): tablero tras fusionar

M	docs/proyecto/ESTADO.md
M	docs/proyecto/METRICAS.md
c465006 2026-09-27 feat(B12): fusionar
2ffcbe4 2026-09-27 docs(B12): PO aprueba

M	docs/proyecto/backlog.md
M	docs/proyecto/tarjetas/B12-conector-scraping-de-tablas-html-sencillas.md
cddb425 2026-09-27 docs(B12): ronda 1 de revisión, VISTO BUENO con un hallazgo menor

M	docs/proyecto/tarjetas/B12-conector-scraping-de-tablas-html-sencillas.md
a70e09a 2026-09-27 docs(B12): tarjeta en revisión con changelog y diario; tablero y estado

M	docs/proyecto/ESTADO.md
M	docs/proyecto/backlog.md
M	docs/proyecto/tarjetas/B12-conector-scraping-de-tablas-html-sencillas.md
0292639 2026-09-27 refactor(B12): partir tabla_html.py (parseo a _tabla_sencilla.py) y registrar el conector en el atlas

M	docs/atlas/CONTRATOS.md
M	docs/atlas/DEPENDENCIAS.md
M	docs/atlas/INTERFACES.md
M	docs/atlas/LIMITACIONES.md
M	docs/atlas/generado/ARCHIVOS.tsv
M	docs/atlas/generado/PRUEBAS.tsv
M	docs/atlas/generado/RESUMEN.md
M	docs/atlas/generado/SIMBOLOS.tsv
M	docs/atlas/subsistemas/fuentes.md
A	src/ingesta/fuentes/_tabla_sencilla.py
M	src/ingesta/fuentes/tabla_html.py
7e912ed 2026-09-27 test(B12): integración respx, e2e de ingesta tabla_html y fixture sintética

A	tests/e2e/test_ingesta_tabla_html.py
M	tests/fixtures/wikipedia_tabla/README.md
A	tests/fixtures/wikipedia_tabla/tabla.html
A	tests/integracion/test_tabla_html.py
f1e5e8d 2026-09-27 feat(B12): conector tabla_html con robots.txt, cortesía y límites de descarga

M	src/ingesta/fuentes/__init__.py
A	src/ingesta/fuentes/_config_tabla_html.py
A	src/ingesta/fuentes/_robots.py
A	src/ingesta/fuentes/tabla_html.py
7c5204c 2026-09-27 docs(B12): En curso, GLM 5.3 Flash, rama feat/B12-tablas-html

M	docs/proyecto/backlog.md
M	docs/proyecto/tarjetas/B12-conector-scraping-de-tablas-html-sencillas.md
d2a1f1a 2026-09-27 docs(B12): preparar conector de tablas HTML

M	docs/proyecto/backlog.md
M	docs/proyecto/tarjetas/B12-conector-scraping-de-tablas-html-sencillas.md
```

## B28 — Realojar el escaneo de secretos (gitleaks) tras retirar pre-commit en B19

```
82a185f 2026-09-27 docs(B28): tablero tras fusionar

M	docs/proyecto/ESTADO.md
M	docs/proyecto/METRICAS.md
ee118b2 2026-09-27 feat(B28): fusionar
c9c4985 2026-09-27 docs(B28): PO aprueba

M	docs/proyecto/backlog.md
M	docs/proyecto/tarjetas/B28-realojar-el-escaneo-de-secretos-gitleaks-tras-reti.md
0c40822 2026-09-27 docs(B28): ronda 1 de revisión — VISTO BUENO con 2 hallazgos menores

M	docs/proyecto/tarjetas/B28-realojar-el-escaneo-de-secretos-gitleaks-tras-reti.md
1097f69 2026-09-27 docs(B28): plan de pruebas, tarjeta en revisión y tablero al día

M	docs/atlas/generado/ARCHIVOS.tsv
M	docs/atlas/generado/RESUMEN.md
M	docs/atlas/generado/SIMBOLOS.tsv
M	docs/proyecto/ESTADO.md
M	docs/proyecto/backlog.md
M	docs/proyecto/plan-pruebas.md
M	docs/proyecto/tarjetas/B28-realojar-el-escaneo-de-secretos-gitleaks-tras-reti.md
2e92535 2026-09-27 style(B28): formatear _tabla_sencilla (lint rojo preexistente en main)

M	src/ingesta/fuentes/_tabla_sencilla.py
5c1995a 2026-09-27 chore(B28): retirar .pre-commit-config.yaml inerte desde B19

D	.pre-commit-config.yaml
45c19e2 2026-09-27 test(B28): canaria del escaneo de secretos en repositorio temporal

A	tests/unit/test_escaneo_secretos.py
affda6d 2026-09-27 feat(B28): escanear secretos con gitleaks 8.21.2 fijado en make secretos y make test

M	.gitignore
M	Makefile
A	tools/gitleaks.py
5830987 2026-09-27 docs(B23,B28): fusionar preparación de web y secretos
e1782a5 2026-09-27 docs(B23,B28): preparar web minima y escaneo de secretos

M	docs/proyecto/ESTADO.md
M	docs/proyecto/backlog.md
M	docs/proyecto/tarjetas/B23-web-local-minima-registrar-y-listar-origenes.md
M	docs/proyecto/tarjetas/B28-realojar-el-escaneo-de-secretos-gitleaks-tras-reti.md
```

## B23 — Web local mínima: registrar y listar orígenes

```
65493ce 2026-09-27 docs(B23): tablero tras fusionar

M	docs/proyecto/ESTADO.md
M	docs/proyecto/METRICAS.md
937d41d 2026-09-27 feat(B23): fusionar
ec3d2c9 2026-09-27 docs(B23): PO aprueba

M	docs/proyecto/backlog.md
M	docs/proyecto/tarjetas/B23-web-local-minima-registrar-y-listar-origenes.md
bcba50e 2026-09-27 docs(B23): ronda 2 de validación — VISTO BUENO tras cerrar el hallazgo 1

M	docs/proyecto/tarjetas/B23-web-local-minima-registrar-y-listar-origenes.md
331fe19 2026-09-27 docs(B23): nota de corrección de la ronda 1 y tarjeta a en revisión

M	docs/atlas/FLUJOS.md
M	docs/atlas/INTERFACES.md
M	docs/atlas/generado/ARCHIVOS.tsv
M	docs/atlas/generado/RESUMEN.md
M	docs/atlas/generado/SIMBOLOS.tsv
M	docs/proyecto/ESTADO.md
M	docs/proyecto/backlog.md
M	docs/proyecto/tarjetas/B23-web-local-minima-registrar-y-listar-origenes.md
8dfb4c6 2026-09-27 fix(B23): errores del alta estructurados por código y resueltos en i18n

M	src/ingesta/almacenamiento/_catalogo.py
M	src/ingesta/almacenamiento/modelos.py
M	src/ingesta/almacenamiento/puerto_origenes.py
M	src/ingesta/catalogo/origenes.py
M	src/ingesta/config/i18n/en.py
M	src/ingesta/config/i18n/es.py
M	src/ingesta/web/app.py
M	src/ingesta/web/formularios.py
M	tests/integracion/test_web.py
M	tests/unit/test_catalogo_origenes.py
M	tests/unit/test_i18n.py
d4a8e68 2026-09-27 chore(B23): devolver a en curso para corregir la ronda 1

M	docs/proyecto/ESTADO.md
M	docs/proyecto/backlog.md
M	docs/proyecto/tarjetas/B23-web-local-minima-registrar-y-listar-origenes.md
8aeef8e 2026-09-27 docs(B23): ronda 1 de validación — CAMBIOS por mensajes de error sin traducir

M	docs/proyecto/tarjetas/B23-web-local-minima-registrar-y-listar-origenes.md
198f00b 2026-09-27 docs(B23): atlas y tarjeta tras la web local

M	docs/atlas/DEPENDENCIAS.md
M	docs/atlas/FLUJOS.md
M	docs/atlas/INDEX.md
M	docs/atlas/INTERFACES.md
M	docs/atlas/LIMITACIONES.md
M	docs/atlas/generado/ARCHIVOS.tsv
M	docs/atlas/generado/RESUMEN.md
M	docs/atlas/generado/SIMBOLOS.tsv
M	docs/atlas/subsistemas/almacenamiento.md
M	docs/atlas/subsistemas/catalogo.md
M	docs/atlas/subsistemas/config.md
M	docs/atlas/subsistemas/nucleo.md
A	docs/atlas/subsistemas/web.md
M	docs/proyecto/ESTADO.md
M	docs/proyecto/backlog.md
M	docs/proyecto/tarjetas/B23-web-local-minima-registrar-y-listar-origenes.md
6452c78 2026-09-27 feat(B23): web local para registrar y listar orígenes

M	Makefile
M	pyproject.toml
M	src/ingesta/almacenamiento/__init__.py
M	src/ingesta/almacenamiento/_catalogo.py
A	src/ingesta/almacenamiento/puerto_origenes.py
M	src/ingesta/almacenamiento/repositorio.py
M	src/ingesta/catalogo/__init__.py
A	src/ingesta/catalogo/origenes.py
A	src/ingesta/composicion.py
M	src/ingesta/config/__init__.py
A	src/ingesta/config/i18n/__init__.py
A	src/ingesta/config/i18n/en.py
A	src/ingesta/config/i18n/es.py
M	src/ingesta/nucleo/__init__.py
A	src/ingesta/nucleo/despachador.py
M	src/ingesta/web/__init__.py
A	src/ingesta/web/app.py
A	src/ingesta/web/formularios.py
A	src/ingesta/web/plantillas/layout.html
A	src/ingesta/web/plantillas/origenes_lista.html
A	src/ingesta/web/plantillas/origenes_nuevo.html
A	tests/e2e/test_web_origenes.py
A	tests/fixtures/web_origenes/filas.json
A	tests/integracion/test_web.py
A	tests/unit/test_catalogo_origenes.py
A	tests/unit/test_despachador.py
M	tests/unit/test_fachada_repositorio.py
A	tests/unit/test_i18n.py
A	tests/unit/test_importacion_web.py
M	uv.lock
d2290a7 2026-09-27 chore(B23): mover a en curso

M	docs/proyecto/ESTADO.md
M	docs/proyecto/METRICAS.md
M	docs/proyecto/backlog.md
M	docs/proyecto/tarjetas/B23-web-local-minima-registrar-y-listar-origenes.md
```

## B49 — mantenimiento: corregir notas de v0.4.0 y soporte de cambios multilinea del kit

```
be99a0e 2026-10-03 feat(B49): fusionar
5730eb7 2026-10-03 docs(B49): PO aprueba

M	docs/proyecto/backlog.md
M	docs/proyecto/tarjetas/B49-mantenimiento-corregir-notas-de-v0-4-0-y-soporte-d.md
5122cbb 2026-10-03 docs(B49): VISTO BUENO del Validador

M	docs/proyecto/tarjetas/B49-mantenimiento-corregir-notas-de-v0-4-0-y-soporte-d.md
5f930ec 2026-10-03 docs(B49): en revision

M	docs/proyecto/ESTADO.md
M	docs/proyecto/backlog.md
M	docs/proyecto/tarjetas/B49-mantenimiento-corregir-notas-de-v0-4-0-y-soporte-d.md
c3c7c75 2026-10-03 docs(B49): fe de erratas de v0.4.0 con las notas completas

M	docs/proyecto/CHANGELOG.md
688e877 2026-10-03 docs(B37,B49): nota factual de P11 en cambios para la fe de erratas

M	docs/proyecto/tarjetas/B37-validar-p11-con-fuentes-reales-durante-una-semana.md
7bd2261 2026-10-03 docs(B49): tarjeta en curso

M	docs/proyecto/ESTADO.md
M	docs/proyecto/backlog.md
M	docs/proyecto/tarjetas/B49-mantenimiento-corregir-notas-de-v0-4-0-y-soporte-d.md
c3a7278 2026-10-03 docs(B49): integrar preparacion de fe de erratas
750c350 2026-10-03 docs(B49): preparar fe de erratas de v0.4.0

M	docs/proyecto/ESTADO.md
M	docs/proyecto/METRICAS.md
M	docs/proyecto/backlog.md
A	docs/proyecto/tarjetas/B49-mantenimiento-corregir-notas-de-v0-4-0-y-soporte-d.md
```

## B24 — Historial de ejecuciones consultable

```
e01fc3a 2026-09-28 docs(B24): tablero tras fusionar

M	docs/proyecto/ESTADO.md
M	docs/proyecto/METRICAS.md
9f24790 2026-09-28 feat(B24): fusionar
c6de33e 2026-09-28 docs(B24): PO aprueba

M	docs/proyecto/backlog.md
M	docs/proyecto/tarjetas/B24-historial-de-ejecuciones-consultable.md
564f829 2026-09-28 docs(B24): ronda 1 de revisión con VISTO BUENO

M	docs/proyecto/tarjetas/B24-historial-de-ejecuciones-consultable.md
ddb70ed 2026-09-28 docs(B24): tarjeta a en revision con cambios

M	docs/proyecto/backlog.md
M	docs/proyecto/tarjetas/B24-historial-de-ejecuciones-consultable.md
224470a 2026-09-28 docs(B24): atlas e interfaces del historial de ejecuciones

M	docs/atlas/INDEX.md
M	docs/atlas/INTERFACES.md
M	docs/atlas/generado/ARCHIVOS.tsv
M	docs/atlas/generado/RESUMEN.md
M	docs/atlas/generado/SIMBOLOS.tsv
M	docs/atlas/subsistemas/almacenamiento.md
M	docs/atlas/subsistemas/catalogo.md
M	docs/atlas/subsistemas/web.md
17d8fbf 2026-09-28 test(B24): adaptar llamadores de crear_app y superficie de la fachada

M	tests/e2e/test_web_origenes.py
M	tests/unit/test_fachada_repositorio.py
d215e03 2026-09-28 test(B24): P10 e historial por integracion con puerto real

A	tests/e2e/test_historial.py
A	tests/integracion/test_puerto_ejecuciones.py
M	tests/integracion/test_web.py
M	tests/unit/test_i18n.py
0e9ed8d 2026-09-28 feat(B24): rutas web de historial y detalle de ejecuciones

M	src/ingesta/composicion.py
M	src/ingesta/config/i18n/en.py
M	src/ingesta/config/i18n/es.py
M	src/ingesta/web/app.py
A	src/ingesta/web/plantillas/ejecucion_detalle.html
A	src/ingesta/web/plantillas/ejecuciones_lista.html
A	src/ingesta/web/plantillas/error.html
M	src/ingesta/web/plantillas/origenes_lista.html
872402e 2026-09-28 feat(B24): puerto de consulta de ejecuciones en catalogo

M	src/ingesta/almacenamiento/__init__.py
A	src/ingesta/almacenamiento/puerto_ejecuciones.py
M	src/ingesta/almacenamiento/repositorio.py
M	src/ingesta/catalogo/__init__.py
A	src/ingesta/catalogo/ejecuciones.py
bc6ee18 2026-09-28 docs(B24): pasar tarjeta a en curso

M	docs/proyecto/backlog.md
M	docs/proyecto/tarjetas/B24-historial-de-ejecuciones-consultable.md
7d01c03 2026-09-28 docs(B24): integrar preparacion
3b78bd8 2026-09-28 docs(B24): preparar historial de ejecuciones

M	docs/proyecto/ESTADO.md
M	docs/proyecto/backlog.md
M	docs/proyecto/tarjetas/B24-historial-de-ejecuciones-consultable.md
```

## B35 — bug: Robustecer extracción de gitleaks y trazar formateo mecánico de B28

```
6ff4a72 2026-09-28 docs(B35): tablero tras fusionar

M	docs/proyecto/ESTADO.md
M	docs/proyecto/METRICAS.md
2a77541 2026-09-28 feat(B35): fusionar
2aac522 2026-09-28 docs(B35): PO aprueba

M	docs/proyecto/backlog.md
M	docs/proyecto/tarjetas/B35-bug-robustecer-extraccion-de-gitleaks-y-trazar-for.md
cf8488e 2026-09-27 docs(B35): ronda 2 — VISTO BUENO tras cerrar el KeyError del hardlink roto

M	docs/proyecto/tarjetas/B35-bug-robustecer-extraccion-de-gitleaks-y-trazar-for.md
36341b2 2026-09-27 docs(B35): ronda 2 — correccion del KeyError y precision de filter=data

M	docs/atlas/generado/ARCHIVOS.tsv
M	docs/proyecto/ESTADO.md
M	docs/proyecto/backlog.md
M	docs/proyecto/tarjetas/B35-bug-robustecer-extraccion-de-gitleaks-y-trazar-for.md
462612f 2026-09-27 test(B35): regresion de hardlink roto, symlink absoluto y dispositivo TAR

M	tests/unit/test_extraccion_gitleaks.py
1d40657 2026-09-27 fix(B35): capturar KeyError de hardlink roto al extraer el paquete

M	tools/gitleaks.py
ac0659b 2026-09-27 docs(B35): tarjeta a En curso para corregir ronda 1

M	docs/proyecto/ESTADO.md
M	docs/proyecto/backlog.md
M	docs/proyecto/tarjetas/B35-bug-robustecer-extraccion-de-gitleaks-y-trazar-for.md
68532c1 2026-09-27 docs(B35): ronda 1 de revisión — CAMBIOS por KeyError sin capturar en hardlink roto

M	docs/proyecto/tarjetas/B35-bug-robustecer-extraccion-de-gitleaks-y-trazar-for.md
f2390c4 2026-09-27 docs(B35): a En revision con trazabilidad de 2e92535

M	docs/proyecto/ESTADO.md
M	docs/proyecto/backlog.md
M	docs/proyecto/tarjetas/B35-bug-robustecer-extraccion-de-gitleaks-y-trazar-for.md
7aa5669 2026-09-27 test(B35): extraccion de gitleaks sin red con dobles de urlretrieve

M	docs/atlas/generado/ARCHIVOS.tsv
M	docs/atlas/generado/RESUMEN.md
A	tests/unit/test_extraccion_gitleaks.py
96468af 2026-09-27 fix(B35): fallar cerrado al extraer el paquete de gitleaks

M	tools/gitleaks.py
24c398e 2026-09-27 docs(B35): tarjeta a En curso con rama y modelo

M	docs/proyecto/ESTADO.md
M	docs/proyecto/backlog.md
M	docs/proyecto/tarjetas/B35-bug-robustecer-extraccion-de-gitleaks-y-trazar-for.md
3a8788b 2026-09-27 docs(B35): fusionar mantenimiento de gitleaks
03f45be 2026-09-27 docs(B35): corregir plantilla de tipos

M	docs/proyecto/tarjetas/B35-bug-robustecer-extraccion-de-gitleaks-y-trazar-for.md
9a77f39 2026-09-27 docs(B35): preparar mantenimiento de gitleaks

M	docs/proyecto/backlog.md
A	docs/proyecto/tarjetas/B35-bug-robustecer-extraccion-de-gitleaks-y-trazar-for.md
```

## B16 — Organización de orígenes en carpetas y subcarpetas

```
dad2406 2026-09-28 docs(B16): tablero tras fusionar

M	docs/proyecto/ESTADO.md
M	docs/proyecto/METRICAS.md
c9f6f1f 2026-09-28 feat(B16): fusionar
c1f5003 2026-09-28 docs(B16): PO aprueba

M	docs/proyecto/backlog.md
M	docs/proyecto/tarjetas/B16-organizacion-de-origenes-en-carpetas-y-subcarpetas.md
959f739 2026-09-28 docs(B16): ronda 1 de validacion en la tarjeta

M	docs/proyecto/tarjetas/B16-organizacion-de-origenes-en-carpetas-y-subcarpetas.md
9de9ed3 2026-09-28 docs(B16): atlas y tarjeta a En revision

M	docs/proyecto/ESTADO.md
M	docs/proyecto/backlog.md
M	docs/proyecto/tarjetas/B16-organizacion-de-origenes-en-carpetas-y-subcarpetas.md
637c728 2026-09-28 refactor(B16): partir _catalogo y las rutas web de carpetas en modulos propios

M	docs/atlas/CONTRATOS.md
M	docs/atlas/INDEX.md
M	docs/atlas/INTERFACES.md
M	docs/atlas/generado/ARCHIVOS.tsv
M	docs/atlas/generado/PRUEBAS.tsv
M	docs/atlas/generado/RESUMEN.md
M	docs/atlas/generado/SIMBOLOS.tsv
M	docs/atlas/subsistemas/almacenamiento.md
M	docs/atlas/subsistemas/catalogo.md
M	docs/atlas/subsistemas/config.md
M	docs/atlas/subsistemas/web.md
A	src/ingesta/almacenamiento/_carpetas.py
M	src/ingesta/almacenamiento/_catalogo.py
M	src/ingesta/almacenamiento/repositorio.py
M	src/ingesta/web/app.py
A	src/ingesta/web/ayudas.py
A	src/ingesta/web/rutas_carpetas.py
26018ee 2026-09-28 test(B16): web de carpetas por integracion y E2E de reorganizacion completa

M	src/ingesta/catalogo/carpetas.py
A	tests/e2e/test_carpetas.py
M	tests/integracion/test_puerto_carpetas.py
A	tests/integracion/test_web_carpetas.py
fe2808d 2026-09-28 test(B16): reglas puras e integracion SQLite del puerto de carpetas

M	src/ingesta/catalogo/carpetas.py
A	tests/integracion/test_puerto_carpetas.py
A	tests/unit/test_catalogo_carpetas.py
94818b8 2026-09-28 feat(B16): rutas web de carpetas con arbol navegable, i18n y 400/404

M	src/ingesta/composicion.py
M	src/ingesta/config/i18n/en.py
M	src/ingesta/config/i18n/es.py
M	src/ingesta/web/app.py
A	src/ingesta/web/plantillas/carpeta_eliminar.html
M	src/ingesta/web/plantillas/origenes_lista.html
M	tests/e2e/test_historial.py
M	tests/e2e/test_web_origenes.py
M	tests/integracion/test_web.py
M	tests/unit/test_i18n.py
38995bb 2026-09-28 feat(B16): puerto de carpetas en catalogo y adaptador en almacenamiento

M	src/ingesta/almacenamiento/__init__.py
M	src/ingesta/almacenamiento/_catalogo.py
A	src/ingesta/almacenamiento/puerto_carpetas.py
M	src/ingesta/almacenamiento/puerto_origenes.py
M	src/ingesta/catalogo/__init__.py
A	src/ingesta/catalogo/carpetas.py
M	src/ingesta/catalogo/origenes.py
M	tests/unit/test_fachada_repositorio.py
db0a61b 2026-09-28 docs(B16): pasar tarjeta a en curso

M	docs/proyecto/backlog.md
M	docs/proyecto/tarjetas/B16-organizacion-de-origenes-en-carpetas-y-subcarpetas.md
1f7ca9b 2026-09-28 docs(B16): integrar preparacion
c37192c 2026-09-28 docs(B16): completar DoR de carpetas

M	docs/proyecto/ESTADO.md
M	docs/proyecto/backlog.md
M	docs/proyecto/tarjetas/B16-organizacion-de-origenes-en-carpetas-y-subcarpetas.md
```

## B36 — Robustecer composición y cierre del programador

```
ffd0169 2026-09-28 docs(B36): tablero tras fusionar

M	docs/proyecto/ESTADO.md
M	docs/proyecto/METRICAS.md
91b8417 2026-09-28 feat(B36): fusionar
5a13bdb 2026-09-28 docs(B36): PO aprueba

M	docs/proyecto/backlog.md
M	docs/proyecto/tarjetas/B36-robustecer-composicion-y-cierre-del-programador.md
34f616e 2026-09-28 docs(B36): ronda 1 de revision, VISTO BUENO

M	docs/proyecto/tarjetas/B36-robustecer-composicion-y-cierre-del-programador.md
34c6005 2026-09-28 docs(B36): atlas y tarjeta a En revision

M	docs/atlas/CONTRATOS.md
M	docs/atlas/DEPENDENCIAS.md
M	docs/atlas/INTERFACES.md
M	docs/atlas/LIMITACIONES.md
M	docs/atlas/generado/ARCHIVOS.tsv
M	docs/atlas/generado/RESUMEN.md
M	docs/atlas/generado/SIMBOLOS.tsv
M	docs/atlas/subsistemas/almacenamiento.md
M	docs/atlas/subsistemas/nucleo.md
M	docs/proyecto/ESTADO.md
M	docs/proyecto/backlog.md
M	docs/proyecto/tarjetas/B36-robustecer-composicion-y-cierre-del-programador.md
2a7ca77 2026-09-28 test(B36): composicion real, sonda determinista de la carrera y filtro de advertencias

M	pyproject.toml
A	tests/integracion/test_composicion.py
M	tests/integracion/test_programador_persistente.py
M	tests/unit/test_programador.py
cadc5d0 2026-09-28 fix(B36): cerrar el job store tras esperar al scheduler y conexiones por operacion

M	src/ingesta/almacenamiento/trabajos.py
M	src/ingesta/composicion.py
M	src/ingesta/nucleo/__init__.py
M	src/ingesta/nucleo/programador.py
A	src/ingesta/nucleo/trabajos.py
64b926a 2026-09-28 docs(B36): tarjeta a En curso con rama y modelo

M	docs/proyecto/ESTADO.md
M	docs/proyecto/backlog.md
M	docs/proyecto/tarjetas/B36-robustecer-composicion-y-cierre-del-programador.md
bfd1f82 2026-09-27 docs(B35,B36): registrar orden autorizado

M	docs/proyecto/ESTADO.md
M	docs/proyecto/tarjetas/B35-bug-robustecer-extraccion-de-gitleaks-y-trazar-for.md
M	docs/proyecto/tarjetas/B36-robustecer-composicion-y-cierre-del-programador.md
638669a 2026-09-27 docs(B36): fusionar preparación de cierre seguro
355577b 2026-09-27 docs(B36): preparar cierre seguro de composición

M	docs/proyecto/ESTADO.md
M	docs/proyecto/METRICAS.md
M	docs/proyecto/backlog.md
A	docs/proyecto/tarjetas/B36-robustecer-composicion-y-cierre-del-programador.md
```

## B15 — Exportación/importación de configuración de orígenes

```
6e7195a 2026-09-29 docs(B15): tablero tras fusionar

M	docs/proyecto/ESTADO.md
M	docs/proyecto/METRICAS.md
654515f 2026-09-29 feat(B15): fusionar
1144daf 2026-09-29 docs(B15): PO aprueba

M	docs/proyecto/backlog.md
M	docs/proyecto/tarjetas/B15-exportacion-importacion-de-configuracion-de-origen.md
4ff83dc 2026-09-29 docs(B15): revision ronda 2 del validador, visto bueno

M	docs/proyecto/tarjetas/B15-exportacion-importacion-de-configuracion-de-origen.md
0797d6f 2026-09-29 docs(B15): nota de correccion de la ronda 1 y reglas del plan en el atlas

M	docs/atlas/CONTRATOS.md
M	docs/atlas/generado/ARCHIVOS.tsv
M	docs/atlas/generado/SIMBOLOS.tsv
M	docs/atlas/subsistemas/almacenamiento.md
M	docs/proyecto/tarjetas/B15-exportacion-importacion-de-configuracion-de-origen.md
158aa7a 2026-09-29 fix(B15): hijo de carpeta alta nunca reutiliza raiz local y destino homonimo es conflicto

M	src/ingesta/almacenamiento/_bundle_plan.py
M	src/ingesta/almacenamiento/puerto_bundle.py
M	tests/integracion/test_bundle.py
0f981fe 2026-09-29 docs(B15): revision ronda 1 del validador, cambios

M	docs/proyecto/tarjetas/B15-exportacion-importacion-de-configuracion-de-origen.md
abdcaa9 2026-09-29 docs(B15): atlas y tarjeta a En revision

M	docs/atlas/CONTRATOS.md
M	docs/atlas/INTERFACES.md
M	docs/atlas/generado/ARCHIVOS.tsv
M	docs/atlas/generado/RESUMEN.md
M	docs/atlas/generado/SIMBOLOS.tsv
M	docs/atlas/subsistemas/almacenamiento.md
M	docs/atlas/subsistemas/catalogo.md
M	docs/proyecto/backlog.md
M	docs/proyecto/tarjetas/B15-exportacion-importacion-de-configuracion-de-origen.md
fa632e5 2026-09-29 refactor(B15): partir los modulos del bundle en privados por el limite de 400 lineas

A	src/ingesta/almacenamiento/_bundle_plan.py
M	src/ingesta/almacenamiento/puerto_bundle.py
M	src/ingesta/catalogo/_bundle_esquema.py
A	src/ingesta/catalogo/_bundle_tipos.py
5f7259d 2026-09-29 feat(B15): puerto del bundle sobre el plano de control con importacion atomica

M	src/ingesta/almacenamiento/__init__.py
A	src/ingesta/almacenamiento/puerto_bundle.py
A	tests/integracion/test_bundle.py
M	tests/unit/test_fachada_repositorio.py
e684845 2026-09-29 feat(B15): modelo, validacion del esquema 1 y serializacion determinista del bundle

M	src/ingesta/catalogo/__init__.py
A	src/ingesta/catalogo/_bundle_esquema.py
A	src/ingesta/catalogo/bundle.py
A	tests/unit/test_catalogo_bundle.py
a30d204 2026-09-28 docs(B15): pasar tarjeta a en curso

M	docs/proyecto/backlog.md
M	docs/proyecto/tarjetas/B15-exportacion-importacion-de-configuracion-de-origen.md
c9fc969 2026-09-28 docs(B15): integrar preparacion
c869e1a 2026-09-28 docs(B15): completar DoR del bundle de configuración

M	docs/proyecto/ESTADO.md
M	docs/proyecto/backlog.md
M	docs/proyecto/tarjetas/B15-exportacion-importacion-de-configuracion-de-origen.md
```

## B37 — Validar P11 con fuentes reales durante una semana

```
7d3e8bc 2026-10-03 feat(B37): fusionar
e0cdabf 2026-10-03 docs(B37): PO aprueba

M	docs/proyecto/backlog.md
M	docs/proyecto/tarjetas/B37-validar-p11-con-fuentes-reales-durante-una-semana.md
bc3f715 2026-10-02 docs(B37): VISTO BUENO del Validador al criterio abreviado de P11 con observaciones

M	docs/proyecto/backlog.md
M	docs/proyecto/tarjetas/B37-validar-p11-con-fuentes-reales-durante-una-semana.md
8b8c51e 2026-10-02 docs(B37): registrar criterio abreviado del PO y observaciones P11

M	docs/proyecto/aceptacion/P11.md
M	docs/proyecto/plan-pruebas.md
M	docs/proyecto/roadmap.md
M	docs/proyecto/tarjetas/B37-validar-p11-con-fuentes-reales-durante-una-semana.md
405e465 2026-10-02 docs(B37): registrar corte anticipado de P11 por decisión del PO

M	docs/proyecto/aceptacion/P11.md
M	docs/proyecto/plan-pruebas.md
M	docs/proyecto/tarjetas/B37-validar-p11-con-fuentes-reales-durante-una-semana.md
c2e8c40 2026-10-01 docs(B37): registrar evidencia del 30/09 y 01/10 y el incidente de sueno del sistema

M	docs/proyecto/aceptacion/P11.md
M	docs/proyecto/tarjetas/B37-validar-p11-con-fuentes-reales-durante-una-semana.md
ff29e53 2026-09-29 docs(B37): registrar comprobación diaria del 30/09 (4 tandas correctas por origen)

M	docs/proyecto/aceptacion/P11.md
842d102 2026-09-29 docs(B37): cerrar dia 0 de la ventana con reinicio verificado

M	docs/proyecto/aceptacion/P11.md
M	docs/proyecto/tarjetas/B37-validar-p11-con-fuentes-reales-durante-una-semana.md
860257d 2026-09-29 docs(B37): registrar comienzo de ventanas y reinicio controlado

M	docs/proyecto/aceptacion/P11.md
28355ce 2026-09-29 docs(B37): registrar evidencia inicial de P11

A	docs/proyecto/aceptacion/P11.md
989bf2b 2026-09-29 docs(B37): iniciar validacion real de P11

M	docs/proyecto/ESTADO.md
M	docs/proyecto/backlog.md
M	docs/proyecto/tarjetas/B37-validar-p11-con-fuentes-reales-durante-una-semana.md
dd166ca 2026-09-29 docs(B37): preparar validación real de P11

M	docs/proyecto/ESTADO.md
M	docs/proyecto/METRICAS.md
M	docs/proyecto/backlog.md
M	docs/proyecto/roadmap.md
A	docs/proyecto/tarjetas/B37-validar-p11-con-fuentes-reales-durante-una-semana.md
```

## B18 — Plan de la interfaz final

```
7e0021d 2026-09-29 docs(B18): tablero tras fusionar

M	docs/proyecto/ESTADO.md
M	docs/proyecto/METRICAS.md
0fff585 2026-09-29 feat(B18): fusionar
eec6080 2026-09-29 docs(B18): PO aprueba

M	docs/proyecto/backlog.md
M	docs/proyecto/tarjetas/B18-plan-de-la-interfaz-final.md
a50c102 2026-09-29 docs(B18): ronda 3 de revision del Validador con VISTO BUENO

M	docs/proyecto/tarjetas/B18-plan-de-la-interfaz-final.md
77422e1 2026-09-29 docs(B18): corregir los cuatro hallazgos menores de la ronda 2

M	docs/proyecto/backlog.md
M	docs/proyecto/plan-interfaz.md
M	docs/proyecto/tarjetas/B18-plan-de-la-interfaz-final.md
M	docs/proyecto/tarjetas/B40-panel-ampliado-resumen-filtros-y-acciones-por-fila.md
M	docs/proyecto/tarjetas/B41-wizard-pasos-1-y-2-origen-con-tipo-detectado-y-des.md
M	docs/proyecto/tarjetas/B42-wizard-pasos-3-y-4-vista-previa-y-mapeo-de-campos.md
M	docs/proyecto/tarjetas/B43-wizard-pasos-5-y-6-programacion-politica-y-resumen.md
M	docs/proyecto/tarjetas/B44-detalle-de-origen-ficha-campos-mapeados-y-acciones.md
c942700 2026-09-29 docs(B18): ronda 2 de revision del Validador con CAMBIOS

M	docs/proyecto/tarjetas/B18-plan-de-la-interfaz-final.md
e8c4ee6 2026-09-29 docs(B18): corregir los nueve hallazgos de la ronda 1 del validador

M	docs/proyecto/backlog.md
M	docs/proyecto/plan-interfaz.md
M	docs/proyecto/tarjetas/B18-plan-de-la-interfaz-final.md
M	docs/proyecto/tarjetas/B38-sistema-visual-base-sin-build-tokens-css-y-estruct.md
M	docs/proyecto/tarjetas/B39-componentes-de-interfaz-reutilizables-en-las-panta.md
M	docs/proyecto/tarjetas/B40-panel-ampliado-resumen-filtros-y-acciones-por-fila.md
M	docs/proyecto/tarjetas/B41-wizard-pasos-1-y-2-origen-con-tipo-detectado-y-des.md
M	docs/proyecto/tarjetas/B42-wizard-pasos-3-y-4-vista-previa-y-mapeo-de-campos.md
M	docs/proyecto/tarjetas/B43-wizard-pasos-5-y-6-programacion-politica-y-resumen.md
M	docs/proyecto/tarjetas/B44-detalle-de-origen-ficha-campos-mapeados-y-acciones.md
M	docs/proyecto/tarjetas/B45-pantalla-de-configuracion-limites-idioma-y-traslad.md
A	docs/proyecto/tarjetas/B46-ejecutar-ahora-y-pausar-o-reanudar-desde-el-panel.md
A	docs/proyecto/tarjetas/B47-editar-y-eliminar-origen-con-confirmacion.md
96cd88b 2026-09-29 docs(B18): ronda 1 de revision del Validador con CAMBIOS

M	docs/proyecto/tarjetas/B18-plan-de-la-interfaz-final.md
3ec204a 2026-09-29 docs(B18): tarjeta a en revision con cambios y notas de cierre

M	docs/proyecto/backlog.md
M	docs/proyecto/tarjetas/B18-plan-de-la-interfaz-final.md
7f6c547 2026-09-29 docs(B18): crear tarjetas hijas B38-B45 en backlog con DoR

M	docs/proyecto/backlog.md
A	docs/proyecto/tarjetas/B38-sistema-visual-base-sin-build-tokens-css-y-estruct.md
A	docs/proyecto/tarjetas/B39-componentes-de-interfaz-reutilizables-en-las-panta.md
A	docs/proyecto/tarjetas/B40-panel-ampliado-resumen-filtros-y-acciones-por-fila.md
A	docs/proyecto/tarjetas/B41-wizard-pasos-1-y-2-origen-con-tipo-detectado-y-des.md
A	docs/proyecto/tarjetas/B42-wizard-pasos-3-y-4-vista-previa-y-mapeo-de-campos.md
A	docs/proyecto/tarjetas/B43-wizard-pasos-5-y-6-programacion-politica-y-resumen.md
A	docs/proyecto/tarjetas/B44-detalle-de-origen-ficha-campos-mapeados-y-acciones.md
A	docs/proyecto/tarjetas/B45-pantalla-de-configuracion-limites-idioma-y-traslad.md
2a9dd11 2026-09-29 docs(B18): redactar el plan de la interfaz final

A	docs/proyecto/plan-interfaz.md
bce9d1e 2026-09-29 docs(B18): pasar tarjeta a en curso

M	docs/proyecto/backlog.md
M	docs/proyecto/tarjetas/B18-plan-de-la-interfaz-final.md
ec34019 2026-09-29 docs(B18): integrar preparacion
3c76f7c 2026-09-29 docs(B18): completar DoR del plan de interfaz

M	docs/proyecto/backlog.md
M	docs/proyecto/tarjetas/B18-plan-de-la-interfaz-final.md
```

## B25 — Seguridad local: credenciales cifradas y sin telemetría

```
10382e8 2026-09-29 feat(B25): fusionar
5d0c08a 2026-09-29 docs(B25): PO aprueba

M	docs/proyecto/backlog.md
M	docs/proyecto/tarjetas/B25-seguridad-local-credenciales-cifradas-y-sin-teleme.md
4a2e112 2026-09-29 docs(B25): revisión ronda 3 del Validador — VISTO BUENO

M	docs/proyecto/tarjetas/B25-seguridad-local-credenciales-cifradas-y-sin-teleme.md
4ae01d2 2026-09-29 docs(B25): atlas y tarjeta precisados tras corregir la ronda 2, con relevo

M	docs/atlas/CONTRATOS.md
M	docs/atlas/INTERFACES.md
M	docs/atlas/generado/ARCHIVOS.tsv
M	docs/atlas/generado/RESUMEN.md
M	docs/atlas/generado/SIMBOLOS.tsv
M	docs/atlas/subsistemas/almacenamiento.md
M	docs/atlas/subsistemas/config.md
M	docs/proyecto/tarjetas/B25-seguridad-local-credenciales-cifradas-y-sin-teleme.md
943c279 2026-09-29 test(B25): regresiones de la ronda 2: forma canonica, NaN/duplicadas/profundo, clave al leer y fila DEP

M	tests/integracion/test_seguridad.py
5152dec 2026-09-29 fix(B25): sobre canonico base64url, JSON autenticado estricto y clave validada al leer

M	src/ingesta/almacenamiento/repositorio.py
M	src/ingesta/config/__init__.py
M	src/ingesta/config/secretos.py
fdcb052 2026-09-29 docs(B25): revisión ronda 2 del Validador — CAMBIOS

M	docs/proyecto/tarjetas/B25-seguridad-local-credenciales-cifradas-y-sin-teleme.md
16100ee 2026-09-29 docs(B25): contratos y fichas precisados tras corregir la ronda 1

M	docs/atlas/CONTRATOS.md
M	docs/atlas/INTERFACES.md
M	docs/atlas/generado/ARCHIVOS.tsv
M	docs/atlas/generado/PRUEBAS.tsv
M	docs/atlas/generado/RESUMEN.md
M	docs/atlas/subsistemas/almacenamiento.md
M	docs/atlas/subsistemas/config.md
M	docs/proyecto/tarjetas/B25-seguridad-local-credenciales-cifradas-y-sin-teleme.md
6ec9ac8 2026-09-29 test(B25): cerco autouse completo (UDP y DNS), inventario de dependencias e imports y adversariales con huella

M	tests/integracion/ayudas.py
M	tests/integracion/test_bundle.py
M	tests/integracion/test_seguridad.py
cbc89f7 2026-09-29 docs(B25): filas del stack D2 que faltaban en DEPENDENCIAS (fastapi, uvicorn, jinja2, duckdb)

M	docs/atlas/DEPENDENCIAS.md
9172e57 2026-09-29 fix(B25): formato de credenciales estricto, tipos al eliminar y repr sin opaco

M	src/ingesta/almacenamiento/modelos.py
M	src/ingesta/almacenamiento/repositorio.py
M	src/ingesta/config/secretos.py
2c37300 2026-09-29 docs(B25): revisión ronda 1 del Validador — CAMBIOS

M	docs/proyecto/tarjetas/B25-seguridad-local-credenciales-cifradas-y-sin-teleme.md
7f5c5f6 2026-09-29 docs(B25): atlas, contratos, dependencias y tarjeta en revisión

M	docs/atlas/CONTRATOS.md
M	docs/atlas/DEPENDENCIAS.md
M	docs/atlas/INTERFACES.md
M	docs/atlas/generado/ARCHIVOS.tsv
M	docs/atlas/generado/PRUEBAS.tsv
M	docs/atlas/generado/RESUMEN.md
M	docs/atlas/generado/SIMBOLOS.tsv
M	docs/atlas/subsistemas/almacenamiento.md
M	docs/atlas/subsistemas/config.md
M	docs/proyecto/ESTADO.md
M	docs/proyecto/backlog.md
M	docs/proyecto/tarjetas/B25-seguridad-local-credenciales-cifradas-y-sin-teleme.md
b1959b3 2026-09-29 test(B25): seguridad P08 con cerco de red real y ausencia de texto claro

M	tests/integracion/test_bundle.py
A	tests/integracion/test_seguridad.py
b637b1e 2026-09-29 feat(B25): servicio de secretos con cifrado autenticado y credenciales en el repositorio

M	.env.example
M	pyproject.toml
M	src/ingesta/almacenamiento/repositorio.py
M	src/ingesta/composicion.py
M	src/ingesta/config/__init__.py
A	src/ingesta/config/secretos.py
M	tests/unit/test_fachada_repositorio.py
M	uv.lock
8b287a6 2026-09-29 docs(B25): integrar preparacion
1803df4 2026-09-29 docs(B25): completar DoR de seguridad local

M	docs/proyecto/ESTADO.md
M	docs/proyecto/backlog.md
M	docs/proyecto/tarjetas/B25-seguridad-local-credenciales-cifradas-y-sin-teleme.md
```

## B26 — Portabilidad: verificación en macOS, Windows y Linux

```
2bae4ca 2026-10-01 feat(B26): fusionar
4b9245d 2026-10-01 docs(B26): PO aprueba

M	docs/proyecto/backlog.md
M	docs/proyecto/tarjetas/B26-portabilidad-verificacion-en-macos-windows-y-linux.md
2192026 2026-10-01 docs(B26): revisión ronda 1

M	docs/proyecto/tarjetas/B26-portabilidad-verificacion-en-macos-windows-y-linux.md
7ad4650 2026-10-01 docs(B26): evidencia P04 CUMPLE en macOS, Windows y Linux del commit 9cf37da

M	docs/proyecto/ESTADO.md
M	docs/proyecto/METRICAS.md
M	docs/proyecto/aceptacion/P04.md
A	docs/proyecto/aceptacion/evidencia/p04-macos-9cf37da.txt
M	docs/proyecto/backlog.md
M	docs/proyecto/plan-pruebas.md
M	docs/proyecto/tarjetas/B26-portabilidad-verificacion-en-macos-windows-y-linux.md
9cf37da 2026-10-01 ci(B26): registrar en la evidencia P04 el estado final del checkout

M	.github/workflows/portabilidad.yml
695ccd7 2026-10-01 ci(B26): workflow de portabilidad con evidencia P04 en windows-2025 y ubuntu-24.04

A	.github/workflows/portabilidad.yml
0bd9416 2026-10-01 docs(B26): tarjeta en curso y alta del defecto B48 del kit en worktrees

M	docs/proyecto/ESTADO.md
M	docs/proyecto/METRICAS.md
M	docs/proyecto/backlog.md
M	docs/proyecto/tarjetas/B26-portabilidad-verificacion-en-macos-windows-y-linux.md
A	docs/proyecto/tarjetas/B48-bug-el-kit-falla-en-worktrees-de-git-porque-asume-.md
M	seguimiento.config.json
0154fed 2026-10-01 docs(B26): integrar preparacion conciliada
cbc46e1 2026-10-01 docs(B26): conciliar preparacion de portabilidad
43b7696 2026-10-01 docs(B26): preparar validacion multiplataforma

M	docs/proyecto/ESTADO.md
A	docs/proyecto/aceptacion/P04.md
M	docs/proyecto/backlog.md
M	docs/proyecto/plan-pruebas.md
M	docs/proyecto/tarjetas/B26-portabilidad-verificacion-en-macos-windows-y-linux.md
efde660 2026-10-01 docs(B26): concretar guion de portabilidad

M	docs/proyecto/tarjetas/B26-portabilidad-verificacion-en-macos-windows-y-linux.md
```
