# Subsistema: fuentes

ID: SUB-fuentes
RUTA: src/ingesta/fuentes/
ESTADO: produccion
RESPONSABILIDAD: leer los registros de cada tipo de origen con conectores declarativos y entregarlos por el protocolo `Fuente`, sin persistir nada
DEPENDE-DE: DEP-httpx (cliente HTTP de json_api); el catálogo lo toca solo vía la interfaz estructural `ReceptorCampos` que el ensamblado le inyecta
USADO-POR: nucleo (`ejecutar_ingesta` consume sus filas vía INTF-nucleo-fuente), web (B23 instanciará el conector según `Origen.tipo`)
PROBADO-POR: tests/integracion/test_json_api.py, tests/e2e/test_ingesta_json_api.py
DOCS: definicion-tecnica.md §Arquitectura, inventario-fuentes.md, D5, plan-pruebas.md (P11)
RIESGO: alto
VERIFICADO: 2026-09-24

## Objetivo y límites

Convertir la configuración declarativa de un origen (la de `Origen.configuracion_extraccion`)
en filas JSON-estándar: valida URL, método GET, ruta de registros, parámetros, paginación
por página y mapeo **antes del primer HTTP**, recorre las páginas hasta una vacía y entrega
cada registro conservando tipos y nulos.

**No hace:** ninguna persistencia ni SQL (escribe `almacenamiento`); el alta de campos la
hace el catálogo vía el `ReceptorCampos` inyectado — `fuentes` solo le pide crear lo que
falta; programación (B22); reintentos, POST ni autenticación (no-objetivos de B09, F02);
conectores ckan, socrata, archivo y tabla_html (tarjetas B10-B12/B13).

## Ficheros por papel

Detalle completo: `awk -F '\t' '$2=="fuentes"' docs/atlas/generado/ARCHIVOS.tsv`

| Papel | Ficheros |
|---|---|
| Fachada (`__all__`) | `__init__.py` |
| Conector json_api | `json_api.py` (`FuenteJsonApi`, normalización de valores) |
| Config declarativa (privado) | `_config.py` (errores, `validar_configuracion`, protocolos `OrigenJsonApi`/`ReceptorCampos`) |

## Interfaces que expone

| ID | Nombre | Ficha |
|---|---|---|
| INTF-nucleo-fuente | `FuenteJsonApi` (implementa el protocolo `Fuente`) | [INTERFACES.md](../INTERFACES.md) |
| INTF-fuentes-receptor-campos | `ReceptorCampos` (protocolo estructural que satisface el Repositorio) | [INTERFACES.md](../INTERFACES.md) |

## CHANGE-MAP

| Tipo de cambio | Ficheros a inspeccionar | Pruebas mínimas | Contratos / flujos afectados | Riesgos |
|---|---|---|---|---|
| Cambiar la validación declarativa | `_config.py` (`validar_configuracion`) | test_json_api (config inválida antes de HTTP) | CONTRACT-json-api-declarativa | HTTP inútil a fuentes de terceros; config rota aceptada |
| Cambiar la normalización de valores | `json_api.py` (`_normalizar`) | test_json_api (tipos, nulos, NaN) | CONTRACT-json-api-declarativa, CONTRACT-cambios-por-hash | JSON no estándar aguas abajo; hash no calculable |
| Cambiar la paginación | `json_api.py` (`_recorrer`, `_pagina`) | test_json_api (multipágina, vacía final, paginas_max) | CONTRACT-json-api-declarativa | recorridos infinitos o páginas perdidas |
| Cambiar la entrega de campos | `json_api.py` (`_entregar_campos`) | test_json_api (alta sin duplicar), e2e test_ingesta_json_api | INTF-fuentes-receptor-campos | campos duplicados o mapeo desfasado en el catálogo |
| Añadir un conector (ckan, socrata…) | nuevo fichero + `__init__.py` | test propio con su fixture, sin red | INTF-nucleo-fuente | duplicar validación o persistir desde fuentes |

## Reglas locales

- `fuentes` no importa `almacenamiento`, `catalogo` ni `web` (atlas.config.json): el
  protocolo `ReceptorCampos` replica estructuralmente la parte del catálogo que necesita
  (`campos_de`, `crear_campo`) y el ensamblado inyecta el `Repositorio` — CONFIRMADO EN
  CÓDIGO (`_config.py:92`), CONFIRMADO POR PRUEBA (e2e pasa el `Repositorio` como receptor).
- Toda la configuración se valida antes del primer HTTP; los fallos de lectura son
  `ErrorLectura` y nucleo cierra la ejecución en `error` sin datos parciales —
  CONFIRMADO POR PRUEBA (test_json_api).
- La normalización no coerciona: 1 ≠ "1", `None` se conserva, NaN/±Infinity y tipos no
  serializables se rechazan con `ErrorDato` (JSON RFC 8259) — CONFIRMADO POR PRUEBA
  (test_json_api, e2e comprueba `typeof` en el destino).
- Pruebas sin red: `respx` sirve las fixtures versionadas de `tests/fixtures/`; regrabar
  una fixture real exige permiso del PO — DECLARADO EN DOCUMENTACIÓN
  (AGENTS.proyecto.md, tests/fixtures/README.md).

## Limitaciones conocidas

LIMIT-fuentes-json-api-rutas, LIMIT-fuentes-json-api-get-sin-auth (detalle en
[LIMITACIONES.md](../LIMITACIONES.md)).
