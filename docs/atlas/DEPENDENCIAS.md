# Dependencias

> **Fecha:** 2026-09-24 · **Estado:** vivo · **Ámbito:** código del proyecto

## Internas (entre subsistemas)

- El grafo real se genera en `generado/DEPENDENCIAS-INTERNAS.tsv` y el resumen por subsistema en `generado/RESUMEN.md`.
- Las **reglas** viven en `atlas.config.json` §dependencias_prohibidas y las hace cumplir el CI.

| Regla | Por qué |
|---|---|
| `fuentes` puede importar solo los puertos públicos de `catalogo`, nunca `almacenamiento` ni `sqlite3` | B30 permite entregar cambios de mapeo sin que los conectores persistan ni conozcan SQL |
| `almacenamiento` es el único subsistema que importa `sqlite3` | Mantiene el plano de control y las transacciones detrás de interfaces; incluye el job store de B22 (`trabajos.py`), también SQLite |
| `web` solo importa `nucleo` y `catalogo` (nunca `almacenamiento`, `fuentes`, `sqlite3` ni `httpx`) | La UI no conoce conectores ni persistencia (D4, B23); la composición real (`ingesta.composicion`, fuera de `web`) es quien conecta esos puertos con `almacenamiento` y `fuentes` |
| El job store solo serializa función importable + primitivos; las dependencias las aporta el proceso vivo (`registrar_dependencias`) | Reabrir la BD no debe despertar conexiones muertas ni conectores con estado (CONTRACT-programacion-persistente) |

## Externas (paquetes y servicios)

Versión exacta: en el lockfile, **no aquí**. Aquí van el porqué y el impacto.

| ID | Dependencia | Tipo | Para qué | Dónde se usa | Licencia | Decisión | Alternativa si falla |
|---|---|---|---|---|---|---|---|
| DEP-httpx | httpx | librería | Cliente HTTP de los conectores (json_api, archivo, ckan y tabla_html; socrata después) y, en pruebas, su doble respx | fuentes (json_api.py, archivo.py, ckan.py, tabla_html.py), pruebas | BSD-3-Clause | D2 (stack), PoC B02 | `urllib.request` de la stdlib |
| DEP-selectolax | selectolax | librería | Parser HTML del conector tabla_html (motor Modest, rápido y sin build): resuelve el selector CSS de la tabla y extrae el texto de las celdas con entidades decodificadas | fuentes (tabla_html.py) | MIT | D2 (stack) | BeautifulSoup4 + html.parser (más lenta; misma función) |
| DEP-openpyxl | openpyxl | librería | Lector XLSX del conector archivo, en modo `read_only` (no carga la hoja en memoria) y `data_only` (valor calculado, no la fórmula) | fuentes (archivo.py), generación de su fixture en pruebas | MIT | D2 (stack), B13 | hoja de cálculo exportada a CSV por la fuente |
| DEP-apscheduler | APScheduler 3.x (`>=3.10,<4`; la 4 sigue en beta) | librería | Scheduler por origen con trabajos persistidos: trigger de intervalo, `max_instances`, coalescencia y su interfaz de job store | nucleo (programador.py: scheduler, adaptador), almacenamiento (trabajos.py: `BaseJobStore`), composición de B23 | MIT | D2 (stack), B22 | job store propio sin APScheduler o, en F03, orquestadora externa (plan B de D2) |
| DEP-fastapi | fastapi | librería | Framework web de la UI (rutas, formularios HTML de B23) y TestClient de las pruebas | web (app.py, rutas), composición (construir_app), pruebas | MIT | D2 (stack) | Starlette directa (menos validación y OpenAPI) o Flask (sin tipado de rutas) |
| DEP-uvicorn | uvicorn | librería | Servidor ASGI con el que la composición sirve la app local (`ingesta.composicion:app`) | composición (servidor local) | BSD-3-Clause | D2 (stack) | hypercorn u otro servidor ASGI |
| DEP-jinja2 | jinja2 | librería | Motor de plantillas HTML de la UI (listados y formularios) | web (plantillas) | BSD-3-Clause | D2 (stack) | Mako u otro motor de plantillas |
| DEP-duckdb | duckdb | librería | Almacén analítico y exportación del stack D2 (definicion-tecnica §Stack): declarada en `pyproject.toml` para la fase de datos; aún sin módulo que la importe (el destino activo es `sqlite_interna`) | — (declarada, sin uso en el código hoy) | MIT | D2 (stack) | SQLite con exportación CSV directa |
| DEP-python-multipart | python-multipart | librería | FastAPI la exige para leer formularios (`Form(...)`, `application/x-www-form-urlencoded` y `multipart/form-data`) en `POST /origenes` | web (app.py, vía FastAPI), pruebas de integración/e2e con `TestClient` | Apache-2.0 | B23 (alta manual de orígenes por formulario HTML, D4) | ninguna razonable: es la dependencia que Starlette/FastAPI documentan para formularios |
| DEP-cryptography | cryptography (`>=44`; PyCA, mantenida; versión exacta en el lock) | librería | Cifrado autenticado de credenciales locales (AES-256-GCM con nonce aleatorio y soporte de AAD): la única primitiva criptográfica del proyecto, sin implementación propia | config (secretos.py, B25), consumido por almacenamiento (`Repositorio.guardar_credenciales`/`leer_credenciales`) | Apache-2.0 OR BSD-3-Clause (dual) | B25 (NFR5, credenciales cifradas en local); PyCA es el estándar de facto mantenido y auditado | stdlib `hashlib`/`hmac` no aporta AEAD (no es opción para cifrado autenticado); `libsodium` vía PyNaCl exigiría otra binaria sin ganar nada aquí |

Añadir una dependencia exige una fila aquí en la misma rama (checklist del Validador, punto 5).

## Compatibilidad de la cadena de pruebas (B36)

`fastapi.testclient` importa `starlette.testclient`, que con la matriz fijada en el lock —
**fastapi 0.141.1 · starlette 1.7.0 · httpx 0.28.1 (sin `httpx2`)** — emite una única
`StarletteDeprecationWarning` («Using `httpx` with `starlette.testclient` is deprecated;
install `httpx2` instead.`) desde el propio módulo de Starlette (`starlette/testclient.py`,
su fallback a `httpx` cuando falta `httpx2`). Es una herramienta de pruebas, nunca código de
producción (`src/ingesta/web/` no importa `httpx`: lo vigila test_web.py por AST). Decisión
de B36: seguirla como compatibilidad de la cadena de pruebas y **no** actualizar dependencias
solo para silenciarla. `pyproject.toml` §`filterwarnings` promueve toda advertencia a error y
permite exclusivamente esa, con coincidencia precisa de mensaje y categoría: si cambia el
mensaje, la categoría o aparece otra advertencia, la suite falla y será visible. Sustituir
`httpx` por `httpx2` exigiría una investigación de matriz soportada y renovar el lock en una
tarjeta propia.
