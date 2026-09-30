# Seguridad local (B25, P08): credenciales cifradas en reposo y ninguna petición
# saliente durante el ciclo de vida normal. Claves y credenciales CANARIAS generadas
# dentro de la prueba: la ausencia de texto claro se demuestra sobre la SQLite temporal,
# su volcado textual y sus bytes, los logs capturados, los mensajes y repr de las
# excepciones y el bundle exportado/importado (en test_bundle.py). El cerco de red es
# REAL en el proceso de pruebas —socket, DNS y cualquier transporte HTTP no interceptado
# (un cliente accidental o de telemetría acabaría en socket.connect)—: cualquier salida
# no simulada levanta la prueba. Sin Internet, sin fuentes reales y sin DNS en ninguna
# prueba de B25; sin acceso a la instalación de B37/P11. El valor opaco completo no se
# imprime nunca: en aserciones se identifica por una huella abreviada no reversible.

import ast
import base64
import hashlib
import json
import logging
import secrets
import socket
import sqlite3
from pathlib import Path

import pytest
from ayudas import origen_simple
from fastapi.testclient import TestClient

import ingesta
from ingesta import composicion
from ingesta.almacenamiento import Repositorio
from ingesta.config import (
    VARIABLE_CLAVE_CIFRADO,
    VERSION_FORMATO,
    ErrorClaveCifrados,
    ErrorCredencial,
    cifrar_credenciales,
    descifrar_credenciales,
    generar_clave,
    leer_clave_cifrados,
)

PREFIJO = f"credencial.v{VERSION_FORMATO}:"


@pytest.fixture
def clave_hex() -> str:
    """Clave AES-256 canaria en forma canónica: generada aquí, nunca persistida."""
    return generar_clave()


@pytest.fixture
def clave(clave_hex) -> bytes:
    return bytes.fromhex(clave_hex)


@pytest.fixture
def credenciales() -> dict[str, str]:
    """Credenciales canarias con valores únicos por ejecución de la prueba."""
    return {
        "api_token": secrets.token_urlsafe(24),
        "usuario": f"canaria-{secrets.token_hex(4)}",
    }


def _huella(valor_opaco: str) -> str:
    """Identificador abreviado del valor opaco para diagnóstico: no permite reconstruirlo."""
    return hashlib.sha256(valor_opaco.encode("utf-8")).hexdigest()[:12]


def json_canonico(credenciales: dict[str, str]) -> str:
    """La forma canónica que cifra el servicio; su texto en claro no debe quedar en ningún sitio."""
    return json.dumps(credenciales, sort_keys=True, separators=(",", ":"), ensure_ascii=True)


def _volcar_sqlite(conexion: sqlite3.Connection) -> str:
    """Volcado textual de todo el plano de control: cada celda de cada tabla."""
    trozos: list[str] = []
    for (nombre,) in conexion.execute("SELECT name FROM sqlite_master WHERE type='table'"):
        if nombre.startswith("sqlite_"):
            continue
        trozos.append(nombre)
        for fila in conexion.execute(f'SELECT * FROM "{nombre}"'):
            trozos.extend(repr(valor) for valor in fila)
    return "\n".join(trozos)


def _bytes_en_disco(ruta: Path) -> str:
    """El contenido bruto de la base y sus ficheros WAL, buscable por subcadenas."""
    trozos = []
    for fichero in (ruta, Path(str(ruta) + "-wal"), Path(str(ruta) + "-shm")):
        if fichero.exists():
            trozos.append(fichero.read_bytes().decode("latin-1"))  # conserva los bytes
    return "\n".join(trozos)


def _capturar_errores(acciones) -> list[Exception]:
    errores = []
    for accion in acciones:
        try:
            accion()
        except Exception as error:  # auditar toda la superficie de errores, cualquiera que sea
            errores.append(error)
    return errores


# -- config.secretos: cifrado autenticado versionado


def test_cifrar_y_descifrar_redondean_las_credenciales(clave, credenciales):
    sobre = cifrar_credenciales(credenciales, clave)
    assert sobre.startswith(PREFIJO)  # la versión de formato viaja en el valor opaco
    assert len(sobre) > len(PREFIJO)
    assert descifrar_credenciales(sobre, clave) == credenciales


def test_dos_cifrados_del_mismo_valor_son_distintos(clave, credenciales):
    primero = cifrar_credenciales(credenciales, clave)
    segundo = cifrar_credenciales(credenciales, clave)
    assert primero != segundo  # nonce aleatorio: el mismo valor no produce el mismo sobre
    assert descifrar_credenciales(primero, clave) == credenciales
    assert descifrar_credenciales(segundo, clave) == credenciales


def test_la_clave_ausente_falla_cerrada_al_usar_credenciales():
    with pytest.raises(ErrorClaveCifrados) as capturado:
        leer_clave_cifrados({})
    assert capturado.value.codigo == "clave_ausente"
    assert VARIABLE_CLAVE_CIFRADO in str(capturado.value)  # nombra la variable, no un valor


def test_la_clave_mal_formada_falla_cerrada(clave_hex, credenciales):
    malas = [
        "",
        "   ",
        clave_hex[:-1],  # un carácter corto
        clave_hex + "ff",  # demasiado larga
        "z" * 64,  # no hexadecimal
        "0x" + clave_hex[2:],  # prefijo extraño
        clave_hex + "\n",  # residuo de shell
    ]
    for mala in malas:
        with pytest.raises(ErrorClaveCifrados) as capturado:
            leer_clave_cifrados({VARIABLE_CLAVE_CIFRADO: mala})
        assert capturado.value.codigo == "clave_mal_formada"
    # tampoco se acepta una clave de longitud equivocada entregada ya en bytes
    with pytest.raises(ErrorClaveCifrados):
        cifrar_credenciales(credenciales, b"corta")
    with pytest.raises(ErrorClaveCifrados):
        descifrar_credenciales(PREFIJO + "AAAA", b"corta")


def test_una_clave_distinta_no_descifra(clave, credenciales):
    sobre = cifrar_credenciales(credenciales, clave)
    with pytest.raises(ErrorCredencial) as capturado:
        descifrar_credenciales(sobre, bytes.fromhex(generar_clave()))
    assert capturado.value.codigo == "credencial_autenticacion"


def test_un_valor_alterado_no_descifra(clave, credenciales):
    sobre = cifrar_credenciales(credenciales, clave)
    bruto = bytearray(base64.urlsafe_b64decode(sobre[len(PREFIJO) :]))
    bruto[-1] ^= 0x01  # un bit del cifrado: la etiqueta GCM ya no autentica
    alterado = PREFIJO + base64.urlsafe_b64encode(bytes(bruto)).decode("ascii")
    with pytest.raises(ErrorCredencial) as capturado:
        descifrar_credenciales(alterado, clave)
    assert capturado.value.codigo == "credencial_autenticacion"


def test_formato_y_version_desconocidos_fallan_cerrados(clave):
    version_interna_2 = PREFIJO + base64.urlsafe_b64encode(bytes([2]) + b"\x00" * 40).decode(
        "ascii"
    )
    casos = [
        "",
        "gibberish",
        "credencial.v9:AAAA",
        PREFIJO + "!!!!",  # base64 inválido
        PREFIJO,  # sin contenido
        version_interna_2,  # prefijo actual, versión interna futura
    ]
    for caso in casos:
        with pytest.raises(ErrorCredencial) as capturado:
            descifrar_credenciales(caso, clave)
        assert capturado.value.codigo in {"credencial_formato", "credencial_version"}


def test_los_errores_no_revelan_clave_credencial_ni_cifrado(clave_hex, clave, credenciales):
    sobre = cifrar_credenciales(credenciales, clave)
    errores = _capturar_errores(
        [
            lambda: leer_clave_cifrados({}),
            lambda: leer_clave_cifrados({VARIABLE_CLAVE_CIFRADO: "mala"}),
            lambda: cifrar_credenciales(credenciales, b"corta"),
            lambda: descifrar_credenciales(sobre, bytes.fromhex(generar_clave())),
            lambda: descifrar_credenciales("otro-formato", clave),
            lambda: cifrar_credenciales({"x": object()}, clave),  # no JSON
        ]
    )
    assert len(errores) == 6
    for error in errores:
        for superficie in (str(error), repr(error)):
            assert clave_hex not in superficie
            assert sobre not in superficie
            for valor in credenciales.values():
                assert valor not in superficie


# -- repositorio: guardar, leer, actualizar y eliminar credenciales


def test_guardar_persiste_exclusivamente_el_valor_opaco(repo, clave, credenciales):
    origen = origen_simple(repo)
    guardado = repo.guardar_credenciales(origen.id, credenciales, clave=clave)
    sobre = guardado.credenciales_ref
    assert sobre and sobre.startswith(PREFIJO)
    assert credenciales["api_token"] not in sobre  # el opaco no lleva texto claro
    assert repo.origen(origen.id).credenciales_ref == sobre  # visible solo como opaco
    assert repo.leer_credenciales(origen.id, clave=clave) == credenciales


def test_la_base_en_disco_no_contiene_texto_claro_ni_el_cifrado_fuera_de_su_columna(
    repo, tmp_path, clave_hex, clave, credenciales
):
    origen = origen_simple(repo)
    sobre = repo.guardar_credenciales(origen.id, credenciales, clave=clave).credenciales_ref
    repo.conexion.execute("PRAGMA wal_checkpoint(TRUNCATE)")  # todo en el fichero principal
    volcado = _volcar_sqlite(repo.conexion)
    bruto = _bytes_en_disco(tmp_path / "control.sqlite")
    for secreto in (*credenciales.values(), json_canonico(credenciales), clave_hex):
        assert secreto not in volcado
        assert secreto not in bruto
    # el sobre vive exactamente una vez: en la columna credenciales_ref del origen
    assert volcado.count(sobre) == 1
    assert bruto.count(sobre) == 1


def test_leer_descifra_solo_con_clave_y_a_peticion(repo, clave, credenciales):
    origen = origen_simple(repo)
    repo.guardar_credenciales(origen.id, credenciales, clave=clave)
    assert repo.leer_credenciales(origen.id, clave=clave) == credenciales
    with pytest.raises(ErrorCredencial):  # leer exige la clave correcta: el opaco no basta
        repo.leer_credenciales(origen.id, clave=bytes.fromhex(generar_clave()))
    repo.guardar_credenciales(origen.id, None, clave=clave)  # sin credenciales: None
    assert repo.leer_credenciales(origen.id, clave=clave) is None


def test_actualizar_reemplaza_el_cifrado_y_el_anterior_deja_de_ser_accesible(
    repo, clave, credenciales
):
    origen = origen_simple(repo)
    sobre_viejo = repo.guardar_credenciales(origen.id, credenciales, clave=clave).credenciales_ref
    credenciales_nuevas = {"api_token": secrets.token_urlsafe(24)}
    sobre_nuevo = repo.guardar_credenciales(
        origen.id, credenciales_nuevas, clave=clave
    ).credenciales_ref
    assert sobre_nuevo != sobre_viejo
    assert repo.leer_credenciales(origen.id, clave=clave) == credenciales_nuevas
    # por la API ya no se alcanza el valor anterior: la única lectura devuelve el nuevo
    assert repo.leer_credenciales(origen.id, clave=clave) != credenciales
    volcado = _volcar_sqlite(repo.conexion)
    for secreto in (
        *credenciales.values(),
        *credenciales_nuevas.values(),
        json_canonico(credenciales),
        json_canonico(credenciales_nuevas),
    ):
        assert secreto not in volcado  # el texto claro nuevo y el antiguo: ausentes


def test_guardar_vacio_elimina_la_referencia_sin_residuos_por_la_api(repo, clave, credenciales):
    origen = origen_simple(repo)
    repo.guardar_credenciales(origen.id, credenciales, clave=clave)
    eliminado = repo.guardar_credenciales(origen.id, {}, clave=clave)  # valor vacío = eliminar
    assert eliminado.credenciales_ref is None
    assert repo.origen(origen.id).credenciales_ref is None
    assert repo.leer_credenciales(origen.id, clave=clave) is None
    assert _volcar_sqlite(repo.conexion).count(credenciales["api_token"]) == 0


def test_origen_inexistente_da_un_error_estable_sin_secretos(repo, clave, credenciales):
    for accion in (
        lambda: repo.guardar_credenciales("inexistente", credenciales, clave=clave),
        lambda: repo.guardar_credenciales("inexistente", {}, clave=clave),
        lambda: repo.leer_credenciales("inexistente", clave=clave),
    ):
        with pytest.raises(KeyError) as capturado:
            accion()
        assert "inexistente" in str(capturado.value)
        assert credenciales["api_token"] not in str(capturado.value)


def test_ningun_secreto_en_logs_errores_repr_ni_volcado_durante_el_flujo(
    repo, caplog, clave_hex, clave, credenciales
):
    """El flujo completo —guardar, leer, actualizar, fallar, eliminar— no filtra nada."""
    credenciales_v2 = {"api_token": secrets.token_urlsafe(24), "usuario": "otra"}
    with caplog.at_level(logging.DEBUG):
        origen = origen_simple(repo)
        sobre_v1 = repo.guardar_credenciales(origen.id, credenciales, clave=clave).credenciales_ref
        assert repo.leer_credenciales(origen.id, clave=clave) == credenciales
        repo.guardar_credenciales(origen.id, credenciales_v2, clave=clave)
        errores = _capturar_errores(
            [
                lambda: repo.leer_credenciales(origen.id, clave=bytes.fromhex(generar_clave())),
                lambda: repo.leer_credenciales("inexistente", clave=clave),
                lambda: repo.guardar_credenciales("inexistente", credenciales_v2, clave=clave),
                lambda: descifrar_credenciales("credencial.v9:AAAA", clave),
            ]
        )
        repo.guardar_credenciales(origen.id, {}, clave=clave)
    assert len(errores) == 4
    secretos = (
        *credenciales.values(),
        *credenciales_v2.values(),
        json_canonico(credenciales),
        json_canonico(credenciales_v2),
        clave_hex,
        sobre_v1,
    )
    for error in errores:
        for superficie in (str(error), repr(error)):
            for secreto in secretos:
                assert secreto not in superficie, f"filtrado en un error: {_huella(secreto)}"
    for secreto in secretos:
        assert secreto not in caplog.text, f"filtrado en los logs: {_huella(secreto)}"
    volcado = _volcar_sqlite(repo.conexion)
    for secreto in secretos:
        assert secreto not in volcado, f"filtrado en el volcado: {_huella(secreto)}"


# -- composición: la clave llega del entorno solo cuando se usan credenciales


def test_arranque_uso_y_apagado_sin_credenciales_ni_variable_y_sin_salidas(
    tmp_path, monkeypatch, cerco_red, credenciales
):
    """P08, ciclo de vida normal: construir, arrancar, usar y apagar sin la variable y
    sin UN solo intento saliente; las credenciales solo piden la clave al usarlas."""
    monkeypatch.delenv(VARIABLE_CLAVE_CIFRADO, raising=False)
    ruta_bd = tmp_path / "control" / "app.sqlite"  # directorios temporales
    app = composicion.construir_app(ruta_bd)  # arranca sin INGESTA_CLAVE_CIFRADO
    with TestClient(app) as cliente:
        assert cliente.get("/origenes").status_code == 200
        creacion = cliente.post(
            "/carpetas",
            data={"nombre": "Local", "carpeta_padre_id": "", "idioma": "es"},
            follow_redirects=False,
        )
        assert creacion.status_code == 303
        assert cliente.get("/origenes").status_code == 200
    assert cerco_red.intentos == []  # cero intentos salientes en el ciclo normal

    monkeypatch.setenv(VARIABLE_CLAVE_CIFRADO, generar_clave())  # ahora sí: credenciales
    clave_local = composicion.clave_cifrados()
    with Repositorio(ruta_bd) as repo:
        origen = repo.crear_origen("local", "json_api", url="https://ejemplo.test/datos")
        repo.guardar_credenciales(origen.id, credenciales, clave=clave_local)
        assert repo.leer_credenciales(origen.id, clave=composicion.clave_cifrados()) == credenciales
    assert cerco_red.intentos == []


def test_la_clave_de_la_composicion_sale_del_entorno_y_falla_cerrada(monkeypatch):
    monkeypatch.delenv(VARIABLE_CLAVE_CIFRADO, raising=False)
    buena = generar_clave()
    assert len(composicion.clave_cifrados({VARIABLE_CLAVE_CIFRADO: buena})) == 32
    with pytest.raises(ErrorClaveCifrados) as capturado:
        composicion.clave_cifrados()  # ausente del entorno real
    assert capturado.value.codigo == "clave_ausente"
    with pytest.raises(ErrorClaveCifrados):
        composicion.clave_cifrados({VARIABLE_CLAVE_CIFRADO: "1234"})


# -- P08: cerco de red real del proceso de pruebas


class CercoRed:
    """Bloqueo real: cada intento de salida queda registrado y levanta la prueba."""

    def __init__(self) -> None:
        self.intentos: list[str] = []

    def _rechazar(self, descripcion: str) -> None:
        self.intentos.append(descripcion)
        raise AssertionError(f"P08: intento de salida de red bloqueado: {descripcion}")


@pytest.fixture
def cerco_red(monkeypatch) -> CercoRed:
    """Parchea socket y DNS del proceso: nada conecta ni resuelve fuera de lo simulado.

    Cubre socket/connect_ex, create_connection y resolución DNS (getaddrinfo y
    gethostbyname); un transporte HTTP no interceptado por respx o un cliente creado
    por accidente acaban aquí y hacen fallar la prueba.
    """
    cerco = CercoRed()

    def connect(self, direccion):
        cerco._rechazar(f"connect({direccion!r})")

    def connect_ex(self, direccion):
        cerco._rechazar(f"connect_ex({direccion!r})")

    def create_connection(direccion, *args, **kwargs):
        cerco._rechazar(f"create_connection({direccion!r})")

    def getaddrinfo(nombre, *args, **kwargs):
        cerco._rechazar(f"getaddrinfo({nombre!r})")

    def gethostbyname(nombre, *args, **kwargs):
        cerco._rechazar(f"gethostbyname({nombre!r})")

    monkeypatch.setattr(socket.socket, "connect", connect)
    monkeypatch.setattr(socket.socket, "connect_ex", connect_ex)
    monkeypatch.setattr(socket, "create_connection", create_connection)
    monkeypatch.setattr(socket, "getaddrinfo", getaddrinfo)
    monkeypatch.setattr(socket, "gethostbyname", gethostbyname)
    return cerco


def test_un_intento_de_telemetria_o_dominio_ajeno_hace_fallar_p08(cerco_red):
    """La regresión que P08 debe atrapar: cualquier salida no simulada levanta."""
    with (
        pytest.raises(AssertionError) as socket_bloqueado,
        socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sospechoso,
    ):
        sospechoso.connect(("telemetry.ajena.test", 443))  # cerrado por el with
    with pytest.raises(AssertionError) as dns_bloqueado:
        socket.getaddrinfo("analitica.ajena.invalid", 443)
    with pytest.raises(AssertionError) as cliente_bloqueado:
        socket.create_connection(("dominio-ajeno.invalid", 80))
    for capturado in (socket_bloqueado, dns_bloqueado, cliente_bloqueado):
        assert "P08" in str(capturado.value)
    assert len(cerco_red.intentos) == 3


# -- inventario de telemetría: imports y dependencias de producción

RAIZ_CODIGO = Path(ingesta.__file__).resolve().parent

# SDK conocidos de telemetría/analítica: ninguno puede aparecer en producción
SDKS_TELEMETRIA = (
    "sentry_sdk",
    "opentelemetry",
    "datadog",
    "newrelic",
    "rollbar",
    "bugsnag",
    "mixpanel",
    "segment",
    "analytics",
    "posthog",
    "amplitude",
    "statsd",
    "prometheus_client",
    "elasticapm",
    "applicationinsights",
    "azure",
    "boto3",
    "botocore",
    "google.cloud",
    "firebase",
)

# módulos de red de la stdlib: en producción solo puede hablar `fuentes`, y con httpx
MODULOS_RED_PROHIBIDOS = ("socket", "ssl", "http.client", "urllib.request", "ftplib", "smtplib")


def _imports_de(fichero: Path) -> list[str]:
    arbol = ast.parse(fichero.read_text(encoding="utf-8"))
    modulos = []
    for nodo in ast.walk(arbol):
        if isinstance(nodo, ast.Import):
            modulos.extend(alias.name for alias in nodo.names)
        elif isinstance(nodo, ast.ImportFrom) and nodo.module and nodo.level == 0:
            modulos.append(nodo.module)
    return modulos


def test_sin_sdk_de_telemetria_ni_cliente_http_fuera_de_fuentes():
    """Inventario mantenible: producción no trae SDK de telemetría ni HTTP fuera de
    SUB-fuentes; composición, catálogo, almacenamiento, núcleo y web no importan red."""
    violaciones: list[str] = []
    for fichero in sorted(RAIZ_CODIGO.rglob("*.py")):
        relativo = fichero.relative_to(RAIZ_CODIGO).as_posix()
        for modulo in _imports_de(fichero):
            raiz = modulo.split(".")[0]
            completo = modulo
            if any(raiz == sdk.split(".")[0] for sdk in SDKS_TELEMETRIA):
                violaciones.append(f"{relativo}: SDK de telemetría {modulo!r}")
            if completo in MODULOS_RED_PROHIBIDOS or raiz in MODULOS_RED_PROHIBIDOS:
                violaciones.append(f"{relativo}: módulo de red {modulo!r}")
            if completo == "httpx" and relativo.split("/")[0] != "fuentes":
                violaciones.append(f"{relativo}: httpx fuera de SUB-fuentes")
    assert violaciones == []
