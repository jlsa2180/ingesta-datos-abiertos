# B25 — Seguridad local: credenciales cifradas y sin telemetría

ESTADO: Hecho
TIPO: funcionalidad
FASE: F01
PRIORIDAD: 15
CUBRE: NFR5
PRUEBAS: P08
RESPONSABLE: Desarrollador
MODELO: GLM 5.3 Flash
CREADA: 2026-09-21
INICIO: 2026-09-29
CIERRE: 2026-09-29
RAMA: feat/B25-seguridad-local
BLOQUEO: —
APROBADO: PO · 2026-09-29
VERSION: v0.4.0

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

- **Objetivo:** Guardar y recuperar las credenciales de cada origen mediante cifrado autenticado
  en la instalación local, sin persistir ni revelar el texto claro, y demostrar que la aplicación
  no inicia telemetría ni conexiones salientes ajenas a los conectores de fuentes
- **Contexto:** SUB-config y SUB-almacenamiento · fila «gestión de credenciales de un
  origen» que B25 debe añadir a ambos CHANGE-MAP · nueva API-config-secretos y ampliación de
  API-almacenamiento-repositorio · nuevo CONTRACT-credenciales-locales · entidad
  `Origen.credenciales_ref` ya presente en la migración 1, por lo que no se cambia el esquema
  aplicado · `definicion-tecnica.md` §Modelo de datos y §Configuración · NFR5/P08 ·
  `INGESTA_CLAVE_CIFRADO` obligatoria solo al guardar o leer credenciales · B15 ya excluye
  `credenciales_ref` del bundle y B28/B35 ya cubren el escaneo estático de secretos. B37/P11
  puede continuar en paralelo: B25 no usa su instalación de aceptación, red, fuentes, base,
  procesos, configuración, credenciales ni evidencia. Se mantiene prioridad 15, inmediatamente
  compatible con B37 (13) tras B18 (14, Hecho); la prioridad final corresponde al PO
- **Ficheros:** nuevos `src/ingesta/config/secretos.py` y
  `tests/integracion/test_seguridad.py`; modificar `src/ingesta/config/__init__.py`,
  `src/ingesta/almacenamiento/_catalogo.py`, `src/ingesta/almacenamiento/repositorio.py`,
  `src/ingesta/composicion.py`, `.env.example`, `pyproject.toml`, `uv.lock`,
  `docs/atlas/subsistemas/config.md`, `docs/atlas/subsistemas/almacenamiento.md`,
  `docs/atlas/INTERFACES.md`, `docs/atlas/CONTRATOS.md` y `docs/atlas/DEPENDENCIAS.md`; regenerar
  `docs/atlas/generado/` con `make atlas`. No modificar migraciones ni otros ficheros salvo que
  una prueba revele una dependencia directa imprescindible y quede justificada en la tarjeta
- **Criterios de aceptación:**
  1. `config.secretos` expone un servicio pequeño, sin SQL ni HTTP, que recibe la clave de forma
     explícita (la composición la obtiene de `INGESTA_CLAVE_CIFRADO`) y cifra de forma autenticada
     una credencial serializada canónicamente; el resultado incluye una versión de formato y dos
     cifrados del mismo valor no son iguales. Se usa una dependencia mantenida con licencia
     compatible, fijada en `uv.lock` y documentada en DEPENDENCIAS; no se implementa criptografía
     propia
  2. la API del repositorio para guardar credenciales de un origen exige que el origen exista,
     cifra antes de escribir y persiste exclusivamente el valor opaco en `credenciales_ref`; la
     lectura lo descifra solo a petición. La SQLite temporal, sus volcados de texto y los registros
     capturados no contienen la credencial en claro, sus claves ni una representación completa del
     valor cifrado
  3. una clave ausente o mal formada al intentar usar credenciales, una clave distinta y un valor
     cifrado alterado fallan de forma cerrada con errores estables que no incluyen clave,
     credencial ni token; sin credenciales la aplicación sigue arrancando sin exigir la variable
  4. actualizar una credencial sustituye el cifrado de forma atómica y devuelve el valor nuevo; el
     valor anterior deja de ser accesible. Guardar credenciales vacías elimina la referencia sin
     dejar texto claro ni residuos observables mediante la API
  5. la prueba de regresión del bundle mantiene ausentes `credenciales_ref`, secretos, claves y
     tokens tras exportar e importar un origen con credenciales; ninguna excepción o log del flujo
     contiene esos valores
  6. P08 instala un bloqueo de red real en el proceso de prueba (socket/transporte que falla ante
     cualquier salida no simulada), construye, arranca, usa y apaga la app con SQLite temporal y
     dobles, y verifica cero intentos salientes. Además inventariará los imports y dependencias de
     producción: no hay SDK de telemetría/analítica ni cliente HTTP fuera de SUB-fuentes; una
     regresión que intente telemetría o un dominio ajeno falla la prueba
  7. las peticiones permitidas de cada conector se prueban solo con `respx` o clientes falsos y
     contra la URL del origen configurado (incluido `robots.txt` del mismo origen para
     `tabla_html`); no se llama a fuentes reales, DNS ni servicios de telemetría durante ninguna
     prueba de B25
  8. `make verificar test` y `make secretos` pasan; el atlas documenta la API de secretos, la
     ampliación del repositorio, el contrato de no texto claro/no telemetría y la nueva dependencia,
     y P08 queda respaldado por `tests/integracion/test_seguridad.py`
- **No-objetivos:** no gestión de usuarios, autenticación, roles ni permisos (B17/F06); no UI o
  formulario para introducir credenciales; no rotación o recuperación de una clave perdida; no
  llavero del sistema operativo ni KMS remoto; no cifrar datos ingeridos, URLs públicas,
  configuración general ni toda la SQLite; no credenciales de `Destino.bd_externa` (B27); no
  cambiar el esquema ni reescribir la migración 1; no modificar los conectores o permitir dominios
  adicionales; no tocar, inspeccionar ni reutilizar ningún recurso o evidencia de B37/P11
- **Cómo probar:** `uv run pytest -q tests/integracion/test_seguridad.py
  tests/integracion/test_bundle.py` con directorio temporal, clave y credenciales canarias generadas
  dentro de la prueba, clientes falsos/respx y salida de red bloqueada; después
  `make verificar test` (incluye atlas y P08) y `make secretos`. No usar la instalación, base,
  configuración, procesos programados, fuentes ni credenciales de aceptación de B37

## Revisión

<!-- Plantilla C (la rellena el Validador). Una ronda = un bloque; si hay CAMBIOS, la siguiente ronda AÑADE otro bloque
     debajo (no se borra el anterior): así se mide el retrabajo. -->

```
Ronda 1 · Revisor: Validador · Claude Sonnet 5.5 (distinto del Desarrollador)   Modo: completa (seguridad)
Commit/rama revisada: 7f5c5f6 en feat/B25-seguridad-local (diff 8b287a6..7f5c5f6)
Verificación: CI=1 make verificar test secretos → verde (0 errores, 2 avisos preexistentes de los diarios 27 y 28/09;
  ATLAS OK; gitleaks v8.21.2 sin fugas en 274 commits; 796 pruebas, cobertura 98 %, secretos.py 96 %, composicion.py 100 %);
  test_seguridad + test_bundle: 45 aprobadas. Cifras del Desarrollador reproducidas.
Criterios de la tarjeta: 1 ✓ · 2 ✓ (con hallazgo 3) · 3 ✓ · 4 ✓ · 5 ✓ · 6 ✗ (hallazgos 1 y 2) · 7 ~ (hallazgo 4) · 8 ✓
Checklist de lineamientos: ✓ 1-8 salvo lo ligado a los hallazgos
Pruebas adversariales (sin exponer secretos; claves y credenciales canarias generadas en el momento):
  cripto: bytearray de 32 bytes, Unicode, anidados, vacío, sobre truncado, prefijo válido con base64 inválido, versión/nonce/
  cifrado/etiqueta alterados (falla cerrado con código estable), clave corta, opaco no-str/bytes; sin nonce inyectable (os.urandom
  interno); escritura que falla (trigger) conserva el valor anterior; JSON no serializable y str como credenciales no
  escriben nada; el diff no toca migraciones, conectores ni B37; el historial de la rama no contiene sobres ni claves.
  Sonda temporal del Validador contra el cerco (fuera del repo, ya eliminada): IPv4/IPv6 connect, create_connection,
  httpx y asyncio.open_connection → bloqueados; UDP sendto, getnameinfo, gethostbyname_ex, gethostbyaddr y
  _socket.socket.connect → NO bloqueados.
Hallazgos:
1. (BLOQUEANTE) tests/integracion/test_seguridad.py:385-415 — el cerco no bloquea «cualquier salida». Criterio 6 incumplido.
   Evidencia: con la fixture `cerco_red` activa, `socket.socket(AF_INET, SOCK_DGRAM).sendto(b"x", ("192.0.2.1", 53))`,
   `socket.getnameinfo(...)`, `socket.gethostbyname_ex(...)` y `socket.gethostbyaddr(...)` no lanzan el AssertionError ni
   quedan en `cerco_red.intentos` (5 registrados de 10 sondas). La telemetría por UDP (p. ej. statsd, que la propia denylist
   lista) o una resolución indirecta pasa inadvertida, y el atlas (CONTRACT-sin-texto-claro-ni-telemetria, ENUNCIADO/
   SE-HACE-CUMPLIR-EN) afirma «cualquier intento saliente». Además el cerco es una fixture opt-in usada solo por 2 pruebas.
   Corrección: bloquear también `socket.socket.sendto`/`sendmsg`/`send*` sobre sockets no conectados, `gethostbyname_ex`,
   `gethostbyaddr`, `getnameinfo` (y `getaddrinfo` ya cubierto), registrando cada intento; ampliar la prueba de regresión con
   UDP y esas resoluciones; hacer el cerco autouse en test_seguridad.py (independiente del orden y de olvidos) o, si se
   mantiene opt-in, acotar la afirmación del atlas a lo que cubre.
2. (BLOQUEANTE) tests/integracion/test_seguridad.py:439-492 — el inventario no cubre «dependencias» y se elude con
   facilidad. Criterio 6 («inventariará los imports y dependencias de producción»). Evidencia: `pyproject.toml` no se lee en
   ninguna prueba (un SDK de telemetría añadido a `dependencies` sin importarse pasa); `from urllib import request` y
   `from http import client` no se detectan (el módulo capturado es `urllib`/`http`, ausentes de MODULOS_RED_PROHIBIDOS);
   `requests`, `urllib3`, `aiohttp`, `httpcore`, `websockets` no figuran ni como SDK ni como cliente HTTP y por tanto pueden
   importarse fuera de `fuentes`; `import httpx.x` no se compara (solo `== "httpx"`).
   Corrección: añadir prueba sobre `[project].dependencies` de pyproject.toml (lista permitida o denylist ampliada, y
   coherencia con DEPENDENCIAS.md); resolver `from X import Y` como `X.Y` y comparar por prefijo de módulo; ampliar los
   clientes HTTP prohibidos fuera de `fuentes`; y una prueba negativa que demuestre que cada elusión anterior se detecta.
3. (menor) src/ingesta/almacenamiento/modelos.py:79-100 — el `repr`/`str` de `OrigenRegistro` (dataclass) incluye
   `credenciales_ref` completo. Verificado: `repr(repo.guardar_credenciales(...))` contiene el valor opaco entero, así que
   un log, traceback con locales o mensaje de aserción de pytest que muestre el registro lo filtra (criterio 2 habla de
   representación completa del valor cifrado). Hoy nada lo registra. Corrección: `field(repr=False)` en `credenciales_ref`
   (origen y destino) y una prueba de repr. Relacionado: test_seguridad.py:228-231, 261-265 y test_bundle.py:723-727
   asertan sin mensaje de huella; al fallar, pytest imprimiría el canario y el volcado completos.
4. (menor) Criterio 7 sin respaldo propio de B25: ninguna prueba nueva demuestra que cada conector solo contacta la URL
   configurada (y `robots.txt` del mismo origen). Lo cubren pruebas preexistentes con `respx_mock` (que rechaza rutas no
   simuladas), pero CONTRACT-sin-texto-claro-ni-telemetria (PROBADO-POR) no las cita y el ciclo de vida bajo cerco
   (test_seguridad.py:332-357) no ejecuta ninguna ingestión. Corrección: citar esas pruebas en el atlas o añadir una
   prueba bajo cerco que ejecute una ingestión con respx y afirme host = origen configurado.
5. (menor) src/ingesta/almacenamiento/repositorio.py:209 — `if credenciales` trata cualquier valor falsy como «eliminar»
   (`[]`, `""`, `0`) en lugar de rechazar el tipo, y no valida la clave al eliminar; CONTRATOS dice solo «None o mapeo sin
   entradas». Corrección: `credenciales is None or (isinstance(Mapping) and not credenciales)`; el resto, ErrorCredencial.
6. (menor) src/ingesta/config/secretos.py:140-150 — (a) `json.loads` puede devolver un tipo no-dict (lista, str, número,
   None) si el sobre autenticado se fabricó con la misma clave y AAD, contra la firma `-> dict`; (b) `json.dumps` admite
   NaN/Infinity y claves no-str (un `{1: "x"}` vuelve como `{"1": "x"}`), lo que rompe la «serialización canónica» y el
   round-trip; (c) `urlsafe_b64decode` sin `validate=True` ignora caracteres ajenos al alfabeto (opacos distintos del mismo
   sobre; sigue autenticado). Corrección: `allow_nan=False`, exigir claves str, comprobar `isinstance(dict)` tras
   descifrar y decodificar con `validate=True`.
Aspectos revisados sin hallazgo: AES-256-GCM de PyCA sin criptografía propia; clave de 32 bytes exactos; nonce de 96 bits por
cifrado de `os.urandom`; AAD y byte de versión validados; formato con prefijo `credencial.v1:`; errores constantes sin material
secreto; INGESTA_CLAVE_CIFRADO solo bajo demanda, sin valor por defecto, ni persistencia ni registro; `.env.example` sin clave;
cifrado antes de la transacción, KeyError previo, actualización atómica, vacío elimina; esquema y migración 1 intactos;
bundle sin `credenciales_ref` en export/import; `cryptography>=44` en pyproject, 50.0.1 fijada en uv.lock (Apache-2.0 OR
BSD-3-Clause en DEPENDENCIAS, única primitiva criptográfica); regla almacenamiento→config validada por `make atlas-check`;
sin autenticación, UI, rotación, KMS, cifrado global, destinos, cambios de conectores ni contacto con B37.
Veredicto: CAMBIOS
```

```
Ronda 2 · Revisor: Validador · Claude Sonnet 5.5 (distinto del Desarrollador)   Modo: completa (seguridad)
Commit/rama revisada: 16100ee en feat/B25-seguridad-local (correcciones 2c37300..16100ee; coherencia con el diff completo 8b287a6..16100ee)
Verificación (reproducida de forma independiente): test_seguridad + test_bundle → 69 aprobadas; CI=1 make verificar test secretos →
  0 errores y los 2 avisos preexistentes (diarios 27 y 28/09), ATLAS OK, 820 pruebas, cobertura 98 % (secretos.py 98 %, líneas 144-146
  sin cubrir: el ValueError de json.loads), gitleaks v8.21.2 sin fugas en 279 commits. Cifras del Desarrollador reproducidas.
  El diff no toca migraciones, conectores (fuentes/), fixtures ni nada de B37/P11; ESTADO/backlog solo reflejan el tablero de B25.
  No se accedió a ningún recurso de B37. Sondas propias fuera del repo y solo contra 127.0.0.1/localhost (ya eliminadas); una
  primera tanda contra una dirección TEST-NET sin cerco se colgó y se abortó: las sondas no bloqueadas se repitieron solo en loopback.
Cierre de los seis hallazgos de la ronda 1:
  1 Cerco de red — CERRADO. Fixture autouse en todo el módulo; las sondas que pasaron inadvertidas en la ronda 1 (UDP sendto, getnameinfo,
    gethostbyname_ex, gethostbyaddr) ahora fallan con «P08» y quedan registradas (1 intento cada una), y también sendto con flags,
    connect/send sobre UDP, UDP IPv6, sendmsg, DNS, ssl, http.client, urllib.request, httpx (síncrono y asíncrono) y
    asyncio.open_connection/create_datagram_endpoint. Precisión del límite: ver hallazgo 3 (menor).
  2 Inventario — CERRADO. Lee [project].dependencies (lista cerrada, sin denylist, contrastada con DEPENDENCIAS.md); resuelve
    from X import Y como X.Y y compara por prefijo; detecta from urllib import request, from http import client, httpx.submodulo,
    requests/urllib3/aiohttp/httpcore/websockets…, sentry_sdk, opentelemetry, xmlrpc; sus pruebas negativas pasan. Límites no
    documentados: ver hallazgo 5 (menor).
  3 Representación — CERRADO. repr/str de OrigenRegistro y DestinoRegistro no contienen credenciales_ref (comprobado también con el
    valor inyectado en el destino); los mensajes de aserción usan huella SHA-256 de 12 hex, no el canario ni el volcado.
  4 Conectores — CERRADO. La prueba nueva (ejecutar_ingesta, archivo_csv, respx_mock + cerco) afirma llamadas == [url configurada] y
    cero intentos de red; respx_mock rechaza rutas no simuladas; el contrato cita test_json_api/archivo/ckan/tabla_html (robots.txt
    de tabla_html en el mismo origen, sin ninguna prueba con cliente real). No usa Internet ni DNS. El resto de conectores sigue
    avalado por sus pruebas propias (aceptado, ya declarado por el Desarrollador).
  5 Tipos — CERRADO. Solo None, {} , MappingProxyType({}) y defaultdict vacío eliminan; [], "", 0, False, (), set(), "texto", 42 y
    frozenset() → ErrorCredencial(credencial_formato) sin alterar la referencia previa (comprobado). Al eliminar, la clave None,
    str, memoryview, de 31 o 33 bytes → ErrorClaveCifrados sin escribir. Excepción: hallazgo 2 (leer, menor).
  6 Formato — PARCIALMENTE CERRADO. allow_nan=False, claves no-str a cualquier profundidad, tipo dict tras descifrar y validate=True
    funcionan; pero el base64 NO es estricto (hallazgo 1, BLOQUEANTE) y descifrar admite NaN/Infinity (hallazgo 4, menor).
Criterios de la tarjeta: 1 ✓ · 2 ✓ · 3 ✓ · 4 ✓ · 5 ✓ · 6 ✓ (con hallazgos 3 y 5, menores) · 7 ✓ · 8 ✗ por la afirmación de CONTRATOS/INTERFACES
  «base64url estricto» (hallazgo 1)
Checklist de lineamientos: ✓ 1-8 salvo lo ligado al hallazgo 1
Hallazgos:
1. (BLOQUEANTE) src/ingesta/config/secretos.py:118 — el base64 no es estricto y CONTRATOS/INTERFACES/ficha config lo afirman («base64url
   estricto», «caracteres ajenos al alfabeto»). Criterio 8 (el atlas documenta con exactitud) y cierre del hallazgo 6c de la ronda 1.
   Reproducción (claves canarias efímeras): con b64decode(..., altchars=b"-_", validate=True) los caracteres «+» y «/» del alfabeto
   ESTÁNDAR siguen siendo válidos (solo se traduce «-»→«+», «_»→«/»). Tomar un valor opaco que contenga «-» o «_» y sustituirlos por «+»
   y «/» produce una cadena DISTINTA que descifra al mismo diccionario (alias_distinto=True, descifra=True): el mismo sobre sigue
   teniendo varias representaciones válidas, que era justo el defecto 6c. La prueba nueva solo usa «*», por eso no lo detecta.
   Corrección requerida: exigir la forma canónica tras decodificar — p. ej. `if base64.urlsafe_b64encode(sobre).decode("ascii") != cuerpo`
   → ErrorCredencial("credencial_formato") — lo que además rechaza padding no canónico; añadir una prueba con «+» y «/» sustituidos (y otra
   con relleno alterado) y que la afirmación del atlas siga siendo cierta.
2. (menor) src/ingesta/almacenamiento/repositorio.py:230-243 — leer_credenciales no valida la clave si el origen no tiene credenciales:
   con `clave=b"corta"` o `clave=None` y credenciales_ref NULL devuelve None sin error (reproducido), mientras CONTRACT-credenciales-locales
   dice que «la clave se exige y valida en todas las operaciones». Corrección: validar la clave al principio de leer (mismo cierre que
   guardar), con su prueba; o acotar la frase a guardar/eliminar.
3. (menor) docs/atlas/CONTRATOS.md (CONTRACT-sin-texto-claro-ni-telemetria) y docstring de cerco_red — el límite declarado («sockets
   fabricados por la vía interna _socket.socket») se queda corto y a la vez la lista dice «resolución DNS completa». Reproducido bajo el
   cerco activo, sin bloquear ni registrar: `_socket.getaddrinfo(...)`, `_socket.gethostbyname(...)` (resolución directa desde la extensión C)
   y `socket.SocketType.sendto(sock, ...)` (método de la clase base sin parchear). Es aceptable para el criterio 6 (ningún SDK real usa estas
   vías, todas privadas o de bajo nivel y el límite ya se admite), pero debe describirse con exactitud: añadir «funciones DNS de _socket y
   métodos de la clase base _socket.socket invocados sin pasar por socket.socket» y no afirmar «completa». Tampoco cubre procesos hijo.
4. (menor) src/ingesta/config/secretos.py:143 y 173 — (a) json.loads acepta NaN/Infinity/claves duplicadas en un sobre autenticado fabricado con
   la misma clave y AAD (reproducido: devuelve dict con nan); el cifrado los rechaza pero el descifrado no es simétrico; corrección: `parse_constant`
   que lance ValueError. (b) Una anidación muy profunda o circular al cifrar, o un JSON profundo autenticado al descifrar, levanta RecursionError
   (sin material secreto en el mensaje) en lugar de ErrorCredencial estable; corrección: capturar RecursionError junto a TypeError/ValueError.
   Ninguna es explotable sin la clave ni por la UI (que no existe aún).
5. (menor) tests/integracion/test_seguridad.py:~700-720 — el contraste con DEPENDENCIAS.md es una búsqueda de subcadena sobre todo el fichero
   (`nombre not in documentadas`), así que basta mencionar el nombre en cualquier lugar; y el inventario AST no ve imports dinámicos
   (`importlib.import_module("requests")`, `__import__`) ni `from http import *`. Corrección: exigir el ID `DEP-<nombre>` y documentar los
   límites del inventario en el contrato. (El cierre por lista cerrada de pyproject compensa la mayor parte del riesgo.)
Aspectos revisados sin hallazgo: alcance de B25 (sin ampliar: sin UI, rotación, KMS, cifrado global, destinos ni cambios de conectores); esquema y
migración 1 intactos; API pública del repositorio ampliada de forma consciente (test_fachada_repositorio); errores de tipo y de clave constantes y
sin material secreto (excepto el nombre de la variable); nonce de os.urandom por cifrado; prefijo+byte de versión+AAD; historial de la rama sin
sobres ni claves (gitleaks); huella SHA-256 12 hex no reversible en los mensajes de aserción; dataclasses.asdict devuelve el opaco (esperado: repr=False
solo afecta a la representación); ninguna instalación, base ni configuración de B37 utilizada.
Veredicto: CAMBIOS
Relevo para el Desarrollador: corregir el hallazgo 1 (BLOQUEANTE, base64 canónico) con su prueba y el atlas exacto; los menores 2-5 conviene cerrarlos en la
  misma pasada (1-2 líneas cada uno) o, si prefiere aplazar alguno, anotarlo en la tarjeta para el PO. Después, CI=1 make verificar test secretos y ronda 3
  limitada al diff de 16100ee en adelante (bastan las sondas de base64, leer con clave inválida, RecursionError/NaN y el texto del límite del cerco).
  Nada más pendiente de B25: no escribir APROBADO, no mover a Hecho y no fusionar (decide el PO).
⏱ proceso: 55 min · 📖 leídos: AGENTS.md, AGENTS.proyecto.md, ficha del Validador, tarjeta B25 (ronda 1 y notas), diff 8b287a6..16100ee de secretos.py,
  repositorio.py, modelos.py, composicion.py, pyproject, test_seguridad.py y test_bundle.py completos, CONTRATOS/INTERFACES/DEPENDENCIAS/fichas config y
  almacenamiento (solo lo añadido) · ⚠️ fricción: macOS sin `timeout` (usé perl alarm); una sonda sin cerco contra TEST-NET se colgó y hubo que repetirla en
  loopback; el agente no debe sondear vías sin cerco fuera de 127.0.0.1
```

```
Ronda 3 · Revisor: Validador · Claude Sonnet 5.5 (distinto del Desarrollador)   Modo: completa (seguridad)
Commit/rama revisada: 4ae01d2 en feat/B25-seguridad-local (correcciones fdcb052..4ae01d2; coherencia con el diff completo 8b287a6..4ae01d2)
Verificación (reproducida de forma independiente): test_seguridad + test_bundle → 76 aprobadas; CI=1 make verificar test secretos →
  0 errores y los 2 avisos antiguos (diarios 27 y 28/09), ATLAS OK, 827 pruebas, cobertura 98 % (secretos.py 100 %), gitleaks v8.21.2
  sin fugas en el historial. Cifras comunicadas por el Desarrollador reproducidas. El diff completo no toca migraciones, fuentes/,
  fixtures, docs/proceso, scripts ni kit; ESTADO/backlog solo reflejan el tablero de B25; no se escribió APROBADO. No se accedió a
  ningún recurso de B37. Sondas propias fuera del repo (ya eliminadas), efímeras y, las de red, solo contra 127.0.0.1/::1/localhost.
Cierre de los cinco hallazgos de la ronda 2:
  1 Base64url — CERRADO. Sobre canónico descifra y roundtrip correcto (4 estructuras, incluidos Unicode, enteros grandes y surrogates).
    Con «-»/«_» sustituidos por «+»/«/», solo «-»→«+», relleno «=» quitado o añadido («=», «==»), bits bajos del último grupo alterados
    (3 variantes) y caracteres ajenos (* espacio \n é \x00 U+200B % . \t, en medio y al final) → todos ErrorCredencial("credencial_formato").
    Código (recodificación exigida, secretos.py:137), CONTRATOS, INTERFACES (FIRMA/ERRORES/PROBADO-POR), ficha config y docstring
    describen la misma regla («forma canónica exacta de base64url»).
  2 Clave al leer — CERRADO. Origen sin credenciales: None, b"corta", 31 y 33 bytes, str y memoryview → ErrorClaveCifrados
    (clave_mal_formada); clave válida o bytearray de 32 → None. Mismo resultado en un origen con credenciales. 0 escrituras en la
    conexión durante las lecturas y credenciales_ref intacta; ni la clave ni el canario aparecen en los mensajes.
  3 Cerco — CERRADO. Docstring y CONTRACT ya no dicen «resolución DNS completa» (dicen «por `socket`») y listan como fuera de cobertura las
    funciones DNS de `_socket`, los métodos de la clase base y los procesos hijo, más `_socket.socket` directo y AF_UNIX. Sonda en loopback
    con la propia fixture: sendto, connect, connect_ex, sendmsg, create_connection, getaddrinfo, gethostbyname(_ex), gethostbyaddr,
    getnameinfo y UDP IPv6 → bloqueadas y registradas (1 intento cada una); `socket.SocketType.sendto`, `_socket.getaddrinfo/gethostbyname`,
    `_socket.socket` directo y un subproceso NO se bloquean, exactamente como declara el contrato (el límite es exacto, ni más ni menos).
  4 JSON autenticado — CERRADO. Sobres forjados con la misma clave y AAD: NaN, Infinity, -Infinity, claves duplicadas (también anidadas),
    100 000 niveles de dict y de lista, lista/str/null en la raíz, JSON truncado y UTF-8 inválido → ErrorCredencial("credencial_formato"),
    sin RecursionError; el mensaje y la cadena de excepciones no filtran el canario. Al cifrar: dict/lista circular, 100 000 niveles,
    NaN, inf y claves int (raíz y anidadas) → ErrorCredencial estable. Credenciales JSON válidas cifran y descifran sin cambios.
  5 Inventario — CERRADO CON RESERVA (hallazgo 1, menor). Una mención casual del nombre ya no basta y quitar la fila `| DEP-fastapi |`
    del documento real hace fallar el contraste. El contrato y el docstring declaran los límites: imports dinámicos
    (`importlib.import_module`, `__import__`) y `from X import *`, sin afirmar cobertura absoluta.
Cierre de la ronda 1: los seis hallazgos siguen cerrados (cerco autouse, inventario y dependencias, repr sin opaco y huella en aserciones,
  respaldo del criterio 7, tipos al eliminar, formato estricto); sin regresiones en las 827 pruebas.
Criterios de la tarjeta: 1 ✓ · 2 ✓ · 3 ✓ · 4 ✓ · 5 ✓ · 6 ✓ · 7 ✓ · 8 ✓
Checklist de lineamientos: ✓ 1-8
Hallazgos:
1. (menor) tests/integracion/test_seguridad.py:906-911 (`_dependencias_sin_fila`) — la regla exige el identificador, no una FILA. Criterio 6
   (inventario de dependencias) y criterio 8. Reproducción: `_dependencias_sin_fila(["cryptography"], "Nota: véase DEP-cryptography")` → `[]`
   y `["httpx"]` contra `"| DEP-httpx2 | otra |"` → `[]` (coincidencia por subcadena `dep-<nombre>`, también como prefijo de otro
   identificador o dentro de un comentario). Es exactamente lo que pidió la corrección de la ronda 2 («exigir el ID `DEP-<nombre>`»), por lo que
   no bloquea; y la lista cerrada de pyproject y la fila real de las diez dependencias actuales compensan el riesgo. Corrección sugerida
   (puede ir en otra tarjeta o en la siguiente pasada): comparar por línea con `re.search(rf"^\| DEP-{re.escape(n)} \|", doc, re.M | re.I)`
   y añadir el caso negativo «mención en prosa» y «prefijo de otro id».
Observación sin hallazgo: `guardar_credenciales` valida la clave antes de comprobar que el origen existe, mientras que `leer_credenciales`
  responde primero KeyError (origen inexistente + clave mala → KeyError). Ambos son errores estables sin material secreto y no hay contrato
  que fije el orden; no requiere acción.
Aspectos revisados sin hallazgo: alcance de B25 (sin UI, rotación, KMS, cifrado global, destinos ni cambios de conectores); esquema y migración 1
  intactos; AES-256-GCM de PyCA sin criptografía propia; nonce por cifrado; errores sin material secreto; INGESTA_CLAVE_CIFRADO solo bajo demanda;
  `validar_clave` exportada y usada sin romper la regla almacenamiento→config (ATLAS OK); atlas coherente con el código (CONTRATOS, INTERFACES,
  fichas config y almacenamiento, DEPENDENCIAS); historial sin sobres ni claves; autoría de los commits (Desarrollador/Validador); B37 intacta.
Veredicto: VISTO BUENO
Relevo para el PO: B25 lista para su decisión (aprobar, mover a Hecho y fusionar son del PO; el Validador no lo hace). El hallazgo menor 1 puede
  cerrarse con una línea en una tarjeta técnica posterior o antes de fusionar, a su elección. Nada más pendiente de B25.
⏱ proceso: 40 min · 📖 leídos: AGENTS.md, AGENTS.proyecto.md, ficha del Validador, tarjeta B25 completa (rondas 1 y 2), diff fdcb052..4ae01d2
  (secretos.py, repositorio.py, __init__, test_seguridad, atlas) y la lista de ficheros de 8b287a6..4ae01d2 · ⚠️ fricción: BSD sed y pytest fuera
  del repo (rutas de import) obligaron a rehacer dos sondas; el resto sin fricción
```

## Cambios

<!-- Lo que irá al CHANGELOG al publicar (make release). Tipos: Añadido, Cambiado, Corregido, Eliminado, Seguridad.
     Si no hay nada visible para el usuario, escribe "- sin cambios visibles". -->

- Añadido: `config.secretos` (B25, NFR5): credenciales de cada origen cifradas en local
  con AES-256-GCM (dependencia `cryptography` de PyCA, sin criptografía propia), sobre
  versionado `credencial.v1:` con nonce aleatorio — dos cifrados del mismo valor son
  distintos — y clave local `INGESTA_CLAVE_CIFRADO` (AES-256 en hexadecimal, exigida
  solo al guardar o leer credenciales; la app arranca sin ella).
- Añadido: `Repositorio.guardar_credenciales`/`leer_credenciales`: cifrar antes de
  escribir, solo el valor opaco en `origen.credenciales_ref` (sin migración nueva),
  lectura únicamente bajo petición explícita con la clave, actualización atómica y
  eliminación solo con `None` o un mapeo vacío — los falsy de otro tipo (`[]`, `""`,
  `0`) se rechazan sin alterar lo guardado —; origen inexistente con el `KeyError`
  estable de siempre.
- Seguridad: formato de credenciales estricto y CANÓNICO (el sobre solo vale en su
  forma exacta de base64url: se rechazan los alias del alfabeto estándar —«+»/«/»— y
  los rellenos no canónicos; claves de texto y únicas a cualquier profundidad, sin
  NaN/Infinity ni estructuras circulares o demasiado profundas; descifrado simétrico
  que exige un objeto JSON canónico y rechaza también NaN/Infinity, claves repetidas
  y JSON demasiado profundo en un sobre autenticado) y clave validada en TODAS las
  operaciones —también al eliminar y al leer orígenes sin credenciales (con clave
  válida, esa lectura sigue devolviendo `None`)—; `repr`/`str` de `OrigenRegistro` y
  `DestinoRegistro` ocultan `credenciales_ref` (`field(repr=False)`).
- Seguridad: ausencia de texto claro demostrada por P08 (`tests/integracion/test_seguridad.py`)
  sobre la SQLite temporal, su volcado y sus bytes, los logs, los mensajes y repr de
  errores y el bundle exportado/importado (regresión añadida a `test_bundle.py`); cerco
  de red real AUTOUSE en las pruebas de seguridad —conexión IPv4/IPv6, envío UDP/TCP
  (`send`/`sendall`/`sendto`/`sendmsg`), `create_connection` y resolución DNS por
  `socket`, con sus límites documentados (funciones DNS de `_socket`, métodos de la
  clase base `_socket.socket` invocados evitando `socket.socket`, procesos hijo y
  sockets `_socket.socket` directos)—
  con cero intentos salientes en el ciclo de vida completo y en una ingesta real
  simulada con respx contra la URL del origen; inventario AST (con `from X import Y`
  resuelto y comparación por prefijo; no detecta imports dinámicos ni
  `from X import *`, límite documentado: lo compensan la lista cerrada de
  dependencias y el cerco de ejecución) y de dependencias (`[project].dependencies`
  contrastada con DEPENDENCIAS.md por la fila `DEP-<nombre>`; una mención casual del
  nombre no cuenta): sin SDK de telemetría/analítica y sin cliente HTTP
  fuera de SUB-fuentes; ninguna prueba de B25 toca Internet, fuentes reales ni DNS;
  sin acceso a la instalación de B37/P11.
- Impacto en comportamiento: ninguno visible salvo la nueva variable
  `INGESTA_CLAVE_CIFRADO` (documentada en `.env.example` y definicion-tecnica §Configuración,
  que ya la anunciaba); los conectores, el esquema y el contrato del bundle no cambian.
- Atlas actualizado: generado · subsistemas/config · subsistemas/almacenamiento ·
  INTERFACES API-config-secretos + API-almacenamiento-repositorio · CONTRATOS
  CONTRACT-credenciales-locales + CONTRACT-sin-texto-claro-ni-telemetria ·
  DEPENDENCIAS DEP-cryptography (+ filas que faltaban del stack D2: fastapi,
  uvicorn, jinja2, duckdb, que el inventario de dependencias exige documentadas)

## Notas

<!-- Diario breve con fecha: qué avancé · qué bloquea · qué sigue. -->

- 2026-09-21 · Nueva en la migración: `make verificar` detectó que NFR sin tarjeta tenía caso obligatorio en F01.
- 2026-09-29 · DoR completada: dependencias previas B15/B28/B35 están Hecho; la columna
  `origen.credenciales_ref` ya existe y no requiere migración; WIP tras moverla es Listo 2/5,
  En curso 0/2 y En revisión 0/2. Se propone conservar prioridad 15 y desarrollarla en paralelo
  con la ventana de B37, siempre aislada con temporales, dobles y red bloqueada; decide el PO.
  ⏱ proceso: 25 min · 📖 leídos: ESTADO, B25/B37/B18, rol Coordinador,
  AGENTS.proyecto, NFR5/P08, definición técnica, lineamientos, atlas config/almacenamiento,
  INTERFACES/CONTRATOS/DEPENDENCIAS y código/pruebas de composición, catálogo, bundle y red ·
  ⚠️ fricción: `credenciales_ref` existe pero aún no tiene API ni semántica de cifrado; el
  DoR la fija sin ampliar B25 a credenciales de destinos o a una política de red de producción
- 2026-09-29 · Implementada en worktree aislado (`/Users/joseluis/Proyectos/ingesta-b25`,
  desde origin/main @ 8b287a6) sin tocar la rama, la base ni la evidencia de B37/P11.
  Diseño: AES-256-GCM con AAD que ata la versión; sobre `credencial.v1:<base64url>` con
  byte de versión y nonce de 96 bits; serialización canónica JSON (claves ordenadas,
  separadores compactos); clave AES-256 hex de 64 caracteres validada de forma cerrada,
  sin derivación de contraseñas ni valor por defecto. `guardar_credenciales` cifra antes
  de abrir la transacción: una clave inválida no escribe. Nota de interpretación para el
  Validador: el criterio 2 se cumple entendiendo que el opaco vive ÚNICAMENTE en su
  columna `credenciales_ref` (por diseño, criterio 1) y que volcados, logs, errores,
  repr, salida y bundle no contienen texto claro, claves, tokens ni el cifrado completo —
  así lo demuestran las pruebas (conteo de apariciones del opaco = 1 en base y volcado).
  La huella abreviada (SHA-256, 12 hex) solo se usa en mensajes de fallo de aserción.
  Pendiente para el Validador: la superficie pública de `Repositorio` creció
  deliberadamente (`guardar_credenciales`, `leer_credenciales`; test_fachada_repositorio
  actualizado). ⏱ proceso: 95 min · 📖 leídos: AGENTS/AGENTS.proyecto, rol Desarrollador,
  ESTADO, B25 completa, atlas config/almacenamiento, INTERFACES, CONTRATOS, DEPENDENCIAS,
  NFR5, P08, definicion-tecnica §Configuración, código de migraciones/modelos/_catalogo/
  repositorio/composicion/config y pruebas de bundle/composición/fachada/red ·
  ⚠️ fricción: gitleaks fija v8.21.2 y el binario del sistema era otro (se descargó el
  fijado a `.cache/`); el resto sin fricción
- 2026-09-29 · Corregidos los seis hallazgos de la ronda 1 en la misma rama, sin ampliar
  alcance; B25 sigue En revisión para la ronda 2. **1 (BLOQUEANTE, cerco):** fixture
  `cerco_red` AUTOUSE en todo test_seguridad.py; bloquea además `send`/`sendall`/
  `sendto`/`sendmsg` en familias de red (la telemetría UDP tipo statsd no necesita
  `connect`), `gethostbyname_ex`, `gethostbyaddr` y `getnameinfo`; prueba adversarial
  parametrizada con 15 vías (TCP IPv4/IPv6, `connect_ex`, datagrama y flujo,
  `create_connection`, DNS completo, httpx y `asyncio.open_connection`): cada una falla
  cerrado y queda registrada como intento. Límites DOCUMENTADOS en el contrato: sockets
  creados por la vía interna `_socket.socket` (extensión C, no parcheable) y envíos
  AF_UNIX (el self-pipe interno de asyncio se delega al original capturado antes de
  parchear: sondeado aparte, bloquearlo rompería `call_soon_threadsafe` y el propio
  TestClient). **2 (BLOQUEANTE, inventario):** nueva prueba que lee
  `[project].dependencies` y exige exactamente la lista cerrada autorizada, contrastada
  con DEPENDENCIAS.md (añadidas las filas que faltaban del stack D2: fastapi, uvicorn,
  jinja2, duckdb — esta última declarada y aún sin uso, documentada como tal);
  `_modulos_de` resuelve `from X import Y` como `X.Y` y las reglas comparan por prefijo
  (`import httpx.submodulo` cuenta como httpx); denylist ampliada con clientes HTTP
  (requests, urllib3, aiohttp, httpcore, websockets, websocket, pycurl, httplib2,
  grequests) prohibidos en TODA la producción y stdlib extra (telnetlib, xmlrpc.client);
  pruebas negativas: cada elusión de la ronda 1 (`from urllib import request`, `from
  http import client`, cada cliente, `httpx.submodulo`, `sentry_sdk` y requisitos de
  pyproject como `sentry-sdk>=2.0`) queda detectada. Sin dependencias nuevas. **3
  (menor, repr):** `field(repr=False)` en `credenciales_ref` de `OrigenRegistro` y
  `DestinoRegistro` + prueba de regresión (repr/str sin opaco); las aserciones de
  ausencia de secretos de test_seguridad y test_bundle llevan mensajes con la huella
  (ahora compartida en `ayudas.huella_opaca`) para que un fallo de pytest no imprima
  canarios ni volcados. **4 (menor, criterio 7):** el contrato cita ahora las pruebas
  respx de los cuatro conectores (solo la URL simulada; robots.txt del mismo origen en
  tabla_html) y añade una prueba propia bajo cerco: una ingesta real (`ejecutar_ingesta`,
  archivo_csv) contra una URL canaria toca EXACTAMENTE esa URL y el cerco no registra
  nada. **5 (menor, tipos):** eliminar SOLO con `None` o mapeo vacío; `[]`, `""`, `0`,
  "texto", 42 y `frozenset()` se rechazan con `ErrorCredencial` sin alterar lo guardado;
  la clave se exige y valida en TODAS las operaciones, también al eliminar
  (`ErrorClaveCifrados` sin escribir). **6 (menor, formato):** `allow_nan=False`, claves
  str exigidas a cualquier profundidad, base64 con `validate=True` (carácter ajeno →
  `credencial_formato`) y descifrado que exige un objeto (JSON autenticado que no lo es,
  fabricado con la misma clave y AAD, falla cerrado); AES-256-GCM, sobre versionado,
  nonce aleatorio y errores estables sin cambios. Documentación precisada: CONTRATOS
  (rutas exactas y límites del cerco, semántica de tipos, respx de conectores),
  INTERFACES (errores), fichas config y almacenamiento; atlas regenerado. Pruebas:
  test_seguridad + test_bundle 69 aprobadas (45 antes); `CI=1 make verificar test
  secretos` en verde (820 pruebas, 98 % de cobertura, gitleaks sin fugas; los 2 avisos
  de los diarios 27 y 28/09 son los preexistentes). Riesgos restantes: el cerco no
  cubre sockets `_socket.socket` directos (documentado); el inventario de dependencias
  mira `pyproject.toml` y los imports, no el lockfile (un cliente HTTP TRANSITIVO de una
  dependencia autorizada no se detecta); la ingesta bajo cerco cubre `archivo_csv` — el
  resto de conectores sigue avalado por sus pruebas respx propias, ahora citadas en el
  contrato. Nota operativa: `make verificar` SIN `CI=1` falla en este worktree porque
  el chequeo de versión del kit escribe su caché dentro de `.git` (fichero en worktrees,
  kit-managed, fuera de alcance de B25); con `CI=1` —como pide la tarjeta— está verde.
  Relevo para el Validador (Claude): repetir la sonda del round 1 contra el cerco nuevo
  (UDP `sendto`, `getnameinfo`, `gethostbyname_ex`, `gethostbyaddr`: debe fallar y
  registrarse); releer CONTRACT-sin-texto-claro-ni-telemetria, que ahora delimita con
  precisión qué cubre y qué no; comprobar la prueba de dependencias introduciendo un
  requisito prohibido en una copia de pyproject. ⏱ proceso: 150 min · 📖 leídos: ronda 1
  de B25, test_seguridad/test_bundle completos, secretos.py, repositorio.py, modelos.py,
  composicion/ejecutor, ayudas de integración, CONTRATOS, INTERFACES, DEPENDENCIAS.md,
  pyproject, fichas config/almacenamiento, fuente de asyncio (self-pipe) ·
  ⚠️ fricción: `make verificar` sin CI en worktree (caché del kit en `.git` fichero),
  evitable con `CI=1`; el resto sin fricción
- 2026-09-29 · Corregidos los cinco hallazgos de la ronda 2 en la misma rama y en la
  misma pasada (el BLOQUEANTE y los cuatro menores); las rondas 1 y 2 se conservan
  íntegras y B25 sigue En revisión para la ronda 3, limitada al diff 16100ee..HEAD.
  **1 (BLOQUEANTE, base64 canónico):** al descifrar, después de decodificar con
  `validate=True`, se EXIGE la forma canónica — `urlsafe_b64encode(sobre)` debe
  devolver exactamente el cuerpo recibido, o `ErrorCredencial("credencial_formato")` —:
  ya no hay dos representaciones del mismo sobre. Regresiones nuevas: alias con
  «+»/«/» sustituidos en un sobre válido (rechazado), relleno «=» alterado de forma no
  canónica (rechazado), carácter ajeno al alfabeto (ya cubierto) y el sobre canónico
  que SÍ descifra al valor original. Atlas exacto: «base64url estricto» pasó a
  «forma canónica exacta» en CONTRACT-credenciales-locales, INTERFACES
  (API-config-secretos: FIRMA/ERRORES/PROBADO-POR) y ficha config. **2 (menor, clave al
  leer):** `leer_credenciales` valida la clave SIEMPRE —nueva `config.secretos.validar_clave`,
  exportada por `ingesta.config`— también con `credenciales_ref` NULL: `None`,
  `b"corta"` y `b"ab"*31` → `ErrorClaveCifrados`; con clave válida la lectura sigue
  devolviendo `None` (semántica intacta). Contrato, INTERFACES (API-almacenamiento-repositorio)
  y ficha almacenamiento precisados. **3 (menor, límites del cerco):** el docstring de
  `cerco_red` y CONTRACT-sin-texto-claro-ni-telemetria (ENUNCIADO y fila del catálogo)
  dicen ahora qué NO cubre: funciones DNS de la extensión `_socket`, métodos de la
  clase base `_socket.socket` invocados evitando `socket.socket` (p. ej.
  `socket.SocketType.sendto`), procesos hijo y sockets `_socket.socket` directos; se
  retiró «resolución DNS completa» (queda «resolución DNS por `socket`») y se mantuvo
  la cobertura real ya lograda. Sin sondas contra direcciones externas: los límites
  citados son los reproducidos por el propio Validador en ronda 2. **4 (menor, JSON
  autenticado estricto y errores estables):** el descifrado pasa a ser simétrico con
  el cifrado: `parse_constant` rechaza NaN/Infinity y un `object_pairs_hook` rechaza
  claves duplicadas (decisión: la forma canónica tiene claves únicas, así que un
  sobre autenticado con duplicados no es representable por `cifrar` y se rechaza como
  `credencial_formato`; límite documentado en el contrato); `RecursionError` se captura
  al cifrar (estructura circular o demasiado profunda) y al descifrar (JSON
  autenticado profundo) y se traduce a `ErrorCredencial` estable sin material secreto.
  Pruebas dirigidas: NaN/Infinity en sobre autenticado, claves duplicadas, JSON
  profundo autenticado, circular y profunda al cifrar. **5 (menor, inventario y
  documentación):** el contraste con DEPENDENCIAS.md exige la fila `DEP-<nombre>`
  (auxiliar `_dependencias_sin_fila` + prueba de regresión: una mención casual del
  nombre ya no cuenta); los límites del inventario AST —no ve `importlib.import_module`,
  `__import__` ni `from X import *`; la lista cerrada de dependencias y el cerco de
  ejecución son las otras barreras; sin cobertura absoluta afirmada— quedan
  documentados en el contrato y en el docstring de la prueba. Pruebas dirigidas:
  test_seguridad + test_bundle → 76 aprobadas (69 antes; 7 nuevas); `CI=1 make
  verificar test secretos` en verde (gitleaks sin fugas; los 2 avisos de los diarios
  27 y 28/09 siguen siendo los preexistentes). Límites restantes (declarados, no
  ocultos): el cerco no cubre `_socket` directo, clase base ni procesos hijo; el
  inventario no cubre imports dinámicos ni star-imports ni dependencias transitivas
  del lockfile; claves duplicadas al descifrar se rechazan (no se colapsan). Relevo
  para el Validador (ronda 3, limitada al diff 16100ee..HEAD): base64 canónico —
  recomprobar la sonda de la ronda 2 (alias «+»/«/» debe fallar con
  `credencial_formato`)—, leer con clave inválida y credenciales_ref NULL, los cuatro
  casos nuevos de RecursionError/NaN/duplicados, la fila `DEP-<nombre>` y el texto del
  límite del cerco y del inventario. ⏱ proceso: 70 min · 📖 leídos: ronda 2 completa de
  B25, secretos.py y repositorio.py completos, test_seguridad.py (cerco e inventario),
  CONTRATOS, INTERFACES (ambas APIs), fichas config y almacenamiento, DEPENDENCIAS.md,
  AGENTS/AGENTS.proyecto, rol Desarrollador · ⚠️ fricción: mi primera versión de la
  prueba de relleno sustituía «=» por «A» y producía otro opaco CANÓNICO (fallaba en
  autenticación, no en formato): el caso correcto es alterar los bits bajos del último
  grupo («_») o romper la longitud de grupo; el resto sin fricción
