# Seguridad local (B25, P08): credenciales cifradas en reposo y ninguna petición
# saliente durante el ciclo de vida normal. Claves y credenciales CANARIAS generadas
# dentro de la prueba: la ausencia de texto claro se demuestra sobre la SQLite temporal,
# su volcado textual y sus bytes, los logs capturados, los mensajes y repr de las
# excepciones y el bundle exportado/importado (en test_bundle.py). El cerco de red es
# REAL en el proceso de pruebas y AUTOUSE en este módulo —conexión (TCP IPv4/IPv6),
# envío (send/sendall/sendto/sendmsg, incluida la telemetría UDP tipo statsd),
# create_connection y resolución DNS (getaddrinfo, gethostbyname, gethostbyname_ex,
# gethostbyaddr, getnameinfo); un cliente accidental (httpx) o asíncrono
# (asyncio.open_connection) acaba en ellas—: cualquier salida no simulada levanta la
# prueba. Sin Internet, sin fuentes reales y sin DNS en ninguna prueba de B25; sin
# acceso a la instalación de B37/P11. El valor opaco completo no se imprime nunca: en
# aserciones se identifica por una huella abreviada no reversible.

import ast
import asyncio
import base64
import json
import logging
import os
import re
import secrets
import socket
import sqlite3
import tomllib
from collections.abc import Callable
from dataclasses import replace
from pathlib import Path

import httpx
import pytest
from ayudas import huella_opaca, origen_simple
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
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
from ingesta.nucleo.ejecutor import ejecutar_ingesta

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


def test_base64_con_caracteres_ajenos_al_alfabeto_se_rechaza(clave, credenciales):
    """Validación estricta del alfabeto: un opaco con un carácter ajeno a base64url es
    un error de FORMATO, aunque sus bytes válidos decodificaran a un sobre auténtico."""
    sobre = cifrar_credenciales(credenciales, clave)
    cuerpo = sobre[len(PREFIJO) :]
    corrompido = PREFIJO + cuerpo[: len(cuerpo) // 2] + "*" + cuerpo[len(cuerpo) // 2 + 1 :]
    assert corrompido != sobre
    with pytest.raises(ErrorCredencial) as capturado:
        descifrar_credenciales(corrompido, clave)
    assert capturado.value.codigo == "credencial_formato"


def test_el_sobre_exige_su_forma_canonica_base64url(clave, credenciales):
    """Forma canónica (CONTRACT-credenciales-locales): decodificar vale poco si
    recodificar no devuelve el cuerpo recibido. Sustituir «-» por «+» y «_» por «/»
    (alfabeto estándar) o alterar el relleno «=» produce OTRAS cadenas que decodifican
    a un sobre distinto y se rechazan como formato; el canónico sigue descifrando."""
    sobre = cifrar_credenciales(credenciales, clave)
    cuerpo = sobre[len(PREFIJO) :]
    for _ in range(50):  # un opaco real casi siempre trae «-» o «_»; lo aseguramos
        if "-" in cuerpo or "_" in cuerpo:
            break
        sobre = cifrar_credenciales(credenciales, clave)
        cuerpo = sobre[len(PREFIJO) :]
    assert "-" in cuerpo or "_" in cuerpo
    alias_estandar = PREFIJO + cuerpo.replace("-", "+").replace("_", "/")
    # relleno no canónico: bits bajos del último grupo a 1 («_»); sin relleno real,
    # un «=» extra rompe la longitud de grupo
    relleno_alterado = PREFIJO + cuerpo[:-1] + "_" if "=" in cuerpo else PREFIJO + cuerpo + "="
    for no_canonico in (alias_estandar, relleno_alterado):
        assert no_canonico != sobre
        with pytest.raises(ErrorCredencial) as capturado:
            descifrar_credenciales(no_canonico, clave)
        assert capturado.value.codigo == "credencial_formato"
    # el sobre canónico, ese sí, descifra al valor original
    assert descifrar_credenciales(sobre, clave) == credenciales


def _sobre_autenticado(plano: bytes, clave: bytes) -> str:
    """Fabrica un opaco autenticado con esta clave y AAD cuyo contenido en claro es el
    dado: sirve para comprobar el descifrado contra contenidos que ``cifrar``
    jamás produciría (no canónicos). Su texto no es un secreto."""
    aad = f"ingesta-credenciales-v{VERSION_FORMATO}".encode("ascii")
    nonce = os.urandom(12)
    sobre = bytes([VERSION_FORMATO]) + nonce + AESGCM(clave).encrypt(nonce, plano, aad)
    return PREFIJO + base64.urlsafe_b64encode(sobre).decode("ascii")


def test_json_autenticado_que_no_es_un_objeto_falla_cerrado(clave):
    """Un sobre fabricado con esta misma clave y AAD pero cuyo contenido autenticado no
    es un objeto compatible (lista, texto, número, nulo) no se devuelve jamás."""
    for plano in (b"[1, 2, 3]", b'"texto"', b"42", b"null"):
        with pytest.raises(ErrorCredencial) as capturado:
            descifrar_credenciales(_sobre_autenticado(plano, clave), clave)
        assert capturado.value.codigo == "credencial_formato"


def test_nan_e_infinito_en_un_sobre_autenticado_no_descifran(clave):
    """El descifrado es simétrico con el cifrado: NaN/Infinity no se pueden cifrar y un
    sobre autenticado fabricado a mano que los traiga tampoco se descifra (no es JSON
    canónico)."""
    for plano in (b'{"token": NaN}', b'{"token": Infinity}', b'{"token": -Infinity}'):
        with pytest.raises(ErrorCredencial) as capturado:
            descifrar_credenciales(_sobre_autenticado(plano, clave), clave)
        assert capturado.value.codigo == "credencial_formato"


def test_claves_duplicadas_en_un_sobre_autenticado_no_descifran(clave):
    """La forma canónica tiene claves únicas: un objeto autenticado con claves repetidas
    colapsaría a la última y nunca pudo salir de ``cifrar_credenciales``; se rechaza
    como formato (límite decidido y documentado en el contrato)."""
    with pytest.raises(ErrorCredencial) as capturado:
        descifrar_credenciales(_sobre_autenticado(b'{"a": 1, "a": 2}', clave), clave)
    assert capturado.value.codigo == "credencial_formato"


def test_json_autenticado_demasiado_profundo_no_descifra(clave):
    """Un JSON autenticado con anidación extrema agota la pila del analizador: se
    traduce a ErrorCredencial estable, sin RecursionError ni material en el mensaje."""
    profundo = b"[" * 4000 + b"]" * 4000
    with pytest.raises(ErrorCredencial) as capturado:
        descifrar_credenciales(_sobre_autenticado(profundo, clave), clave)
    assert capturado.value.codigo == "credencial_formato"
    assert "recursion" not in str(capturado.value).lower()


def test_estructura_circular_o_demasiado_profunda_no_se_cifra(clave):
    """Ni una estructura circular ni una anidación extensa se cifran: el recorrido de
    claves o json agotan la pila y el fallo se traduce a ErrorCredencial estable."""
    circular = {}
    circular["yo"] = circular
    profundo = actual = {}
    for _ in range(5000):
        actual["hijo"] = {}
        actual = actual["hijo"]
    for mala in (circular, profundo):
        with pytest.raises(ErrorCredencial) as capturado:
            cifrar_credenciales(mala, clave)
        assert capturado.value.codigo == "credencial_formato"
        assert "recursion" not in str(capturado.value).lower()


def test_nan_infinito_y_claves_no_str_no_se_cifran(clave):
    """La serialización canónica es estricta: NaN/Infinity no son JSON y toda clave (en
    cualquier nivel de anidamiento) debe ser de texto; nada se cifra con ellos."""
    malos = [
        {"token": float("nan")},
        {"token": float("inf")},
        {"token": float("-inf")},
        {1: "uno"},  # clave no str en el primer nivel
        {"externo": {2: "dos"}},  # clave no str anidada en un objeto
        {"externo": [{"tercero": {3: "tres"}}]},  # anidada dentro de una lista
    ]
    for malo in malos:
        with pytest.raises(ErrorCredencial) as capturado:
            cifrar_credenciales(malo, clave)
        assert capturado.value.codigo == "credencial_formato"
        # errores estables: ni el valor ni su tipo en el mensaje
        assert "nan" not in str(capturado.value).lower()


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
            assert clave_hex not in superficie, f"clave en un error: {huella_opaca(clave_hex)}"
            assert sobre not in superficie, f"opaco en un error: {huella_opaca(sobre)}"
            for valor in credenciales.values():
                assert valor not in superficie, f"credencial en un error: {huella_opaca(valor)}"


# -- repositorio: guardar, leer, actualizar y eliminar credenciales


def test_guardar_persiste_exclusivamente_el_valor_opaco(repo, clave, credenciales):
    origen = origen_simple(repo)
    guardado = repo.guardar_credenciales(origen.id, credenciales, clave=clave)
    sobre = guardado.credenciales_ref
    assert sobre and sobre.startswith(PREFIJO), f"prefijo ausente; opaco {huella_opaca(sobre)}"
    assert credenciales["api_token"] not in sobre, (  # el opaco no lleva texto claro
        f"texto claro en el opaco: {huella_opaca(credenciales['api_token'])}"
    )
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
        assert secreto not in volcado, f"secreto en el volcado: {huella_opaca(secreto)}"
        assert secreto not in bruto, f"secreto en los bytes: {huella_opaca(secreto)}"
    # el sobre vive exactamente una vez: en la columna credenciales_ref del origen
    assert volcado.count(sobre) == 1, f"opaco repetido en el volcado: {huella_opaca(sobre)}"
    assert bruto.count(sobre) == 1, f"opaco repetido en los bytes: {huella_opaca(sobre)}"


def test_leer_descifra_solo_con_clave_y_a_peticion(repo, clave, credenciales):
    origen = origen_simple(repo)
    repo.guardar_credenciales(origen.id, credenciales, clave=clave)
    assert repo.leer_credenciales(origen.id, clave=clave) == credenciales
    with pytest.raises(ErrorCredencial):  # leer exige la clave correcta: el opaco no basta
        repo.leer_credenciales(origen.id, clave=bytes.fromhex(generar_clave()))
    repo.guardar_credenciales(origen.id, None, clave=clave)  # sin credenciales: None
    assert repo.leer_credenciales(origen.id, clave=clave) is None


def test_leer_sin_credenciales_tambien_valida_la_clave(repo, clave):
    """CONTRACT-credenciales-locales: la clave se exige y valida en TODAS las
    operaciones — también al leer un origen cuya credenciales_ref es NULL. Con clave
    válida la lectura sigue devolviendo None (semántica intacta); ausente o mal
    formada es ErrorClaveCifrados aunque no haya sobre que descifrar."""
    origen = origen_simple(repo)
    assert repo.leer_credenciales(origen.id, clave=clave) is None
    for mala in (None, b"corta", b"ab" * 31):
        with pytest.raises(ErrorClaveCifrados):
            repo.leer_credenciales(origen.id, clave=mala)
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
        assert secreto not in volcado, (  # el texto claro nuevo y el antiguo: ausentes
            f"texto claro en el volcado: {huella_opaca(secreto)}"
        )


def test_guardar_vacio_elimina_la_referencia_sin_residuos_por_la_api(repo, clave, credenciales):
    origen = origen_simple(repo)
    repo.guardar_credenciales(origen.id, credenciales, clave=clave)
    eliminado = repo.guardar_credenciales(origen.id, {}, clave=clave)  # valor vacío = eliminar
    assert eliminado.credenciales_ref is None
    assert repo.origen(origen.id).credenciales_ref is None
    assert repo.leer_credenciales(origen.id, clave=clave) is None
    volcado = _volcar_sqlite(repo.conexion)
    assert volcado.count(credenciales["api_token"]) == 0, (
        f"texto claro canario en el volcado: {huella_opaca(credenciales['api_token'])}"
    )


def test_un_valor_de_otro_tipo_no_elimina_ni_altera_lo_guardado(repo, clave, credenciales):
    """Solo None o un mapeo sin entradas eliminan: los falsy de otro tipo ([] , "" , 0)
    son un ErrorCredencial y la credencial anterior queda intacta y legible."""
    origen = origen_simple(repo)
    sobre = repo.guardar_credenciales(origen.id, credenciales, clave=clave).credenciales_ref
    for invalido in ([], "", 0, "texto", 42, frozenset()):
        with pytest.raises(ErrorCredencial) as capturado:
            repo.guardar_credenciales(origen.id, invalido, clave=clave)
        assert capturado.value.codigo == "credencial_formato"
        assert repo.origen(origen.id).credenciales_ref == sobre, (
            f"un valor inválido ({invalido!r}) alteró la credencial anterior"
        )
    assert repo.leer_credenciales(origen.id, clave=clave) == credenciales


def test_eliminar_tambien_exige_y_valida_la_clave(repo, clave, credenciales):
    """La clave es obligatoria y válida en TODAS las operaciones: eliminar con una clave
    mal formada falla cerrado y no toca la referencia ni el valor anterior."""
    origen = origen_simple(repo)
    sobre = repo.guardar_credenciales(origen.id, credenciales, clave=clave).credenciales_ref
    for vacio in (None, {}):
        with pytest.raises(ErrorClaveCifrados) as capturado:
            repo.guardar_credenciales(origen.id, vacio, clave=b"corta")
        assert capturado.value.codigo == "clave_mal_formada"
        assert repo.origen(origen.id).credenciales_ref == sobre
    assert repo.leer_credenciales(origen.id, clave=clave) == credenciales
    repo.guardar_credenciales(origen.id, None, clave=clave)  # con la clave buena: sí elimina
    assert repo.origen(origen.id).credenciales_ref is None


def test_el_repr_y_str_de_los_registros_no_muestran_el_valor_opaco(repo, clave, credenciales):
    """Criterio 2: la representación completa del valor cifrado no aparece en repr/str
    de los registros; un traceback o un fallo de pytest no puede imprimir el opaco."""
    origen = origen_simple(repo)
    sobre = repo.guardar_credenciales(origen.id, credenciales, clave=clave).credenciales_ref
    registro = repo.origen(origen.id)
    destino_con_opaco = replace(
        repo.destino(registro.destino_id), credenciales_ref=sobre
    )  # el destino también lleva el campo, aunque hoy solo el origen lo usa
    for entidad in (registro, destino_con_opaco):
        for superficie in (repr(entidad), str(entidad)):
            assert sobre not in superficie, (
                f"valor opaco visible en la representación: {huella_opaca(sobre)}"
            )


def test_origen_inexistente_da_un_error_estable_sin_secretos(repo, clave, credenciales):
    for accion in (
        lambda: repo.guardar_credenciales("inexistente", credenciales, clave=clave),
        lambda: repo.guardar_credenciales("inexistente", {}, clave=clave),
        lambda: repo.leer_credenciales("inexistente", clave=clave),
    ):
        with pytest.raises(KeyError) as capturado:
            accion()
        assert "inexistente" in str(capturado.value)
        assert credenciales["api_token"] not in str(capturado.value), (
            f"canario en el KeyError: {huella_opaca(credenciales['api_token'])}"
        )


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
                assert secreto not in superficie, f"filtrado en un error: {huella_opaca(secreto)}"
    for secreto in secretos:
        assert secreto not in caplog.text, f"filtrado en los logs: {huella_opaca(secreto)}"
    volcado = _volcar_sqlite(repo.conexion)
    for secreto in secretos:
        assert secreto not in volcado, f"filtrado en el volcado: {huella_opaca(secreto)}"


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


def test_una_ingesta_real_solo_habla_con_la_url_del_origen_configurado(repo, cerco_red, respx_mock):
    """Criterio 7 bajo el cerco de este módulo: una ingesta completa (extracción,
    detección de cambios y publicación) contra una URL canaria toca EXACTAMENTE esa
    URL — respx rechaza cualquier ruta no simulada — y el cerco no registra ni un
    intento de red real: ninguna vía se cuela por debajo del cliente simulado."""
    url = "https://fuente-canaria.test/datos.csv"
    origen = repo.crear_origen("canaria_csv", "archivo_csv", url=url)
    respx_mock.get(url).mock(return_value=httpx.Response(200, content=b"codigo,valor\nA,1\nB,2\n"))
    fuente = composicion.construir_fuente(origen, repo, tamano_maximo=1024)
    resumen = ejecutar_ingesta(repo, origen, fuente)
    assert resumen.ejecucion.resultado == "ok_con_cambios"
    assert [str(llamada.request.url) for llamada in respx_mock.calls] == [url]
    assert cerco_red.intentos == []


# -- P08: cerco de red real del proceso de pruebas


class CercoRed:
    """Bloqueo real: cada intento de salida queda registrado y levanta la prueba."""

    def __init__(self) -> None:
        self.intentos: list[str] = []

    def _rechazar(self, descripcion: str) -> None:
        self.intentos.append(descripcion)
        raise AssertionError(f"P08: intento de salida de red bloqueado: {descripcion}")


@pytest.fixture(autouse=True)
def cerco_red(monkeypatch) -> CercoRed:
    """Parchea socket y DNS del proceso en TODAS las pruebas de este módulo: nada
    conecta, envía ni resuelve fuera de lo simulado (autouse: ni el orden ni un olvido
    dejan una prueba fuera del cerco).

    Cubre la conexión TCP (``connect``/``connect_ex``, IPv4 e IPv6), el envío en
    familias de red (``send``/``sendall``/``sendto``/``sendmsg``: la telemetría UDP
    tipo statsd no necesita ``connect``), ``create_connection`` y la resolución DNS
    por ``socket`` (``getaddrinfo``, ``gethostbyname``, ``gethostbyname_ex``,
    ``gethostbyaddr``, ``getnameinfo``). Un transporte HTTP no interceptado por respx
    (httpx accidental) o un cliente asíncrono (``asyncio.open_connection``) descienden
    hasta estas mismas funciones y hacen fallar la prueba.

    Límites documentados del cerco (lo que NO promete): las llamadas directas a las
    funciones DNS de la extensión ``_socket`` (``_socket.getaddrinfo``,
    ``_socket.gethostbyname``, …), los métodos de la clase base ``_socket.socket``
    invocados evitando ``socket.socket`` (p. ej. ``socket.SocketType.sendto``) y los
    procesos hijo quedan fuera — vías privadas o de bajo nivel que ningún SDK real
    usa—; los sockets fabricados por la vía interna ``_socket.socket`` (extensión C,
    no parcheable) tampoco, y los envíos sobre familias NO de red (AF_UNIX, como el
    self-pipe interno de asyncio, que ``call_soon_threadsafe`` usa para despertar el
    bucle) se delegan al original para no romper la propia maquinaria de pruebas. El
    cerco pertenece SOLO al proceso de pruebas: no bloquea los conectores legítimos
    en producción.
    """
    cerco = CercoRed()
    familias_de_red = (socket.AF_INET, socket.AF_INET6)
    # originales capturados ANTES de parchear: la delegación AF_UNIX no puede
    # volver a entrar en los sustitutos
    envio_original = socket.socket.send
    envio_total_original = socket.socket.sendall
    datagrama_original = socket.socket.sendto
    mensajes_original = socket.socket.sendmsg

    def connect(self, direccion):
        cerco._rechazar(f"connect({direccion!r})")

    def connect_ex(self, direccion):
        cerco._rechazar(f"connect_ex({direccion!r})")

    def send(self, datos, *resto):
        if self.family in familias_de_red:
            cerco._rechazar(f"send({len(datos)} bytes)")
        return envio_original(self, datos, *resto)

    def sendall(self, datos, *resto):
        if self.family in familias_de_red:
            cerco._rechazar(f"sendall({len(datos)} bytes)")
        return envio_total_original(self, datos, *resto)

    def sendto(self, datos, *resto):
        if self.family in familias_de_red:
            cerco._rechazar(f"sendto({len(datos)} bytes -> {resto[-1]!r})")
        return datagrama_original(self, datos, *resto)

    def sendmsg(self, buffers, *resto):
        if self.family in familias_de_red:
            cerco._rechazar(f"sendmsg({len(buffers)} buffers)")
        return mensajes_original(self, buffers, *resto)

    def create_connection(direccion, *args, **kwargs):
        cerco._rechazar(f"create_connection({direccion!r})")

    def getaddrinfo(nombre, *args, **kwargs):
        cerco._rechazar(f"getaddrinfo({nombre!r})")

    def gethostbyname(nombre, *args, **kwargs):
        cerco._rechazar(f"gethostbyname({nombre!r})")

    def gethostbyname_ex(nombre, *args, **kwargs):
        cerco._rechazar(f"gethostbyname_ex({nombre!r})")

    def gethostbyaddr(direccion, *args, **kwargs):
        cerco._rechazar(f"gethostbyaddr({direccion!r})")

    def getnameinfo(direccion, *args, **kwargs):
        cerco._rechazar(f"getnameinfo({direccion!r})")

    monkeypatch.setattr(socket.socket, "connect", connect)
    monkeypatch.setattr(socket.socket, "connect_ex", connect_ex)
    monkeypatch.setattr(socket.socket, "send", send)
    monkeypatch.setattr(socket.socket, "sendall", sendall)
    monkeypatch.setattr(socket.socket, "sendto", sendto)
    monkeypatch.setattr(socket.socket, "sendmsg", sendmsg)
    monkeypatch.setattr(socket, "create_connection", create_connection)
    monkeypatch.setattr(socket, "getaddrinfo", getaddrinfo)
    monkeypatch.setattr(socket, "gethostbyname", gethostbyname)
    monkeypatch.setattr(socket, "gethostbyname_ex", gethostbyname_ex)
    monkeypatch.setattr(socket, "gethostbyaddr", gethostbyaddr)
    monkeypatch.setattr(socket, "getnameinfo", getnameinfo)
    return cerco


def _vias_de_salida() -> list[tuple[str, Callable[[], object]]]:
    """Las vías de salida que el cerco debe atrapar, una a una: conexión TCP (IPv4 e
    IPv6), envío en datagrama y en flujo, create_connection, resolución DNS y los
    clientes de alto nivel (httpx, asyncio.open_connection), que descienden hasta estas
    mismas funciones."""
    registro: list[tuple[str, Callable[[], object]]] = []

    def via(nombre: str):
        def decorar(accion):
            registro.append((nombre, accion))
            return accion

        return decorar

    @via("connect-ipv4")
    def por_connect_ipv4():
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as tcp:
            tcp.connect(("telemetry.ajena.test", 443))

    @via("connect-ipv6")
    def por_connect_ipv6():
        with socket.socket(socket.AF_INET6, socket.SOCK_STREAM) as tcp:
            tcp.connect(("2001:db8::1", 443))

    @via("connect_ex")
    def por_connect_ex():
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as tcp:
            tcp.connect_ex(("telemetry.ajena.test", 443))

    @via("sendto-udp")
    def por_sendto_udp():
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as udp:
            udp.sendto(b"x", ("192.0.2.1", 53))  # telemetría tipo statsd

    @via("sendmsg-udp")
    def por_sendmsg_udp():
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as udp:
            udp.sendmsg([b"x"], ("192.0.2.1", 53))

    @via("send-tcp")
    def por_send_tcp():
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as tcp:
            tcp.send(b"x")

    @via("sendall-tcp")
    def por_sendall_tcp():
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as tcp:
            tcp.sendall(b"x")

    @via("create_connection")
    def por_create_connection():
        socket.create_connection(("dominio-ajeno.invalid", 80))

    @via("getaddrinfo")
    def por_getaddrinfo():
        socket.getaddrinfo("analitica.ajena.invalid", 443)

    @via("gethostbyname")
    def por_gethostbyname():
        socket.gethostbyname("analitica.ajena.invalid")

    @via("gethostbyname_ex")
    def por_gethostbyname_ex():
        socket.gethostbyname_ex("analitica.ajena.invalid")

    @via("gethostbyaddr")
    def por_gethostbyaddr():
        socket.gethostbyaddr("192.0.2.1")

    @via("getnameinfo")
    def por_getnameinfo():
        socket.getnameinfo(("192.0.2.1", 53))

    @via("httpx")
    def por_httpx():
        with httpx.Client(timeout=1) as cliente:
            cliente.get("http://dominio-ajeno.invalid/")

    @via("asyncio-open_connection")
    def por_asyncio():
        async def abrir():
            await asyncio.open_connection("dominio-ajeno.invalid", 443)

        asyncio.run(abrir())

    return registro


@pytest.mark.parametrize("via", _vias_de_salida(), ids=lambda via: via[0])
def test_cada_via_de_salida_falla_cerrada_y_queda_registrada(cerco_red, via):
    """La regresión que P08 debe atrapar: cualquier salida no simulada levanta la
    prueba Y queda registrada como intento (telemetría, DNS o dominio ajeno)."""
    nombre, accion = via
    with pytest.raises(AssertionError) as bloqueado:
        accion()
    assert "P08" in str(bloqueado.value), f"la vía {nombre} no levantó el cerco"
    assert len(cerco_red.intentos) == 1, f"la vía {nombre} no quedó registrada"


# -- inventario de telemetría: imports y dependencias de producción

RAIZ_CODIGO = Path(ingesta.__file__).resolve().parent
RAIZ_PROYECTO = RAIZ_CODIGO.parent.parent
_PYPROJECT = RAIZ_PROYECTO / "pyproject.toml"
_DEPENDENCIAS_MD = RAIZ_PROYECTO / "docs" / "atlas" / "DEPENDENCIAS.md"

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

# módulos de red de la stdlib: prohibidos en toda la producción
MODULOS_RED_PROHIBIDOS = (
    "socket",
    "ssl",
    "http.client",
    "urllib.request",
    "ftplib",
    "smtplib",
    "telnetlib",
    "xmlrpc.client",
)

# clientes HTTP de terceros ajenos a DEP-httpx: prohibidos en toda la producción
# (incluso en fuentes, cuyo cliente es httpx según DEP-httpx)
CLIENTES_HTTP_PROHIBIDOS = (
    "requests",
    "urllib3",
    "aiohttp",
    "httpcore",
    "websockets",
    "websocket",
    "pycurl",
    "httplib2",
    "grequests",
)

# la lista cerrada de dependencias de producción autorizadas: añadir una exige tocar
# esta prueba Y añadir su fila a docs/atlas/DEPENDENCIAS.md (regla del propio atlas)
DEPENDENCIAS_PRODUCCION_PERMITIDAS = (
    "apscheduler",
    "cryptography",
    "duckdb",
    "fastapi",
    "httpx",
    "jinja2",
    "openpyxl",
    "python-multipart",
    "selectolax",
    "uvicorn",
)


def _modulos_de(arbol: ast.AST) -> list[str]:
    """Módulos importados en un árbol AST, RESUELTOS: ``from X import Y`` cuenta
    también como ``X.Y`` (es la forma que elude una denylist que solo mire ``X``)."""
    modulos = []
    for nodo in ast.walk(arbol):
        if isinstance(nodo, ast.Import):
            modulos.extend(alias.name for alias in nodo.names)
        elif isinstance(nodo, ast.ImportFrom) and nodo.level == 0:
            for alias in nodo.names:
                modulos.append(f"{nodo.module}.{alias.name}" if nodo.module else alias.name)
    return modulos


def _imports_de(fichero: Path) -> list[str]:
    return _modulos_de(ast.parse(fichero.read_text(encoding="utf-8")))


def _coincide(modulo: str, prefijos: tuple[str, ...]) -> bool:
    """Coincidencia por prefijo: ``httpx.submodulo`` cubre la regla ``httpx``."""
    return any(modulo == prefijo or modulo.startswith(f"{prefijo}.") for prefijo in prefijos)


def _violaciones_de(modulos: list[str], relativo: str) -> list[str]:
    """Las reglas del inventario sobre una lista de módulos resueltos de un fichero."""
    violaciones = []
    en_fuentes = relativo.split("/")[0] == "fuentes"
    for modulo in modulos:
        raiz = modulo.split(".")[0]
        if any(raiz == sdk.split(".")[0] for sdk in SDKS_TELEMETRIA):
            violaciones.append(f"{relativo}: SDK de telemetría {modulo!r}")
        elif _coincide(modulo, MODULOS_RED_PROHIBIDOS):
            violaciones.append(f"{relativo}: módulo de red {modulo!r}")
        elif _coincide(modulo, CLIENTES_HTTP_PROHIBIDOS):
            violaciones.append(f"{relativo}: cliente HTTP {modulo!r}")
        elif _coincide(modulo, ("httpx",)) and not en_fuentes:
            violaciones.append(f"{relativo}: httpx fuera de SUB-fuentes ({modulo!r})")
    return violaciones


def _paquete_normalizado(requisito: str) -> str:
    """El nombre PEP 503 del paquete de un requisito: «Sentry_SDK>=2.0» → «sentry-sdk»."""
    nombre = re.match(r"[A-Za-z0-9][A-Za-z0-9_.-]*", requisito).group(0)
    return re.sub(r"[-_.]+", "-", nombre).lower()


def _dependencias_sin_fila(nombres: list[str], texto_documentacion: str) -> list[str]:
    """Las dependencias sin su fila ``DEP-<nombre>`` en el documento: la regla del
    atlas exige el identificador específico, no una mención casual del nombre en
    cualquier otra parte del texto."""
    documento = texto_documentacion.lower()
    return [nombre for nombre in nombres if f"dep-{nombre}" not in documento]


def test_sin_sdk_de_telemetria_ni_cliente_http_fuera_de_fuentes():
    """Inventario AST mantenible: producción no trae SDK de telemetría, ni módulos de
    red stdlib, ni clientes HTTP ajenos a httpx; httpx solo puede vivir en `fuentes`.

    Límites documentados (CONTRACT-sin-texto-claro-ni-telemetria): el análisis AST no
    detecta imports dinámicos (`importlib.import_module`, `__import__`) ni
    `from X import *`; las otras barreras son la lista cerrada de
    `[project].dependencies` de pyproject y el cerco de ejecución de este módulo.
    No se afirma cobertura absoluta del inventario."""
    violaciones: list[str] = []
    for fichero in sorted(RAIZ_CODIGO.rglob("*.py")):
        relativo = fichero.relative_to(RAIZ_CODIGO).as_posix()
        violaciones.extend(_violaciones_de(_imports_de(fichero), relativo))
    assert violaciones == [], f"imports prohibidos en producción: {violaciones}"


def test_las_dependencias_de_produccion_son_las_autorizadas_y_estan_documentadas():
    """Criterio 6: el inventario cubre también las DEPENDENCIAS. ``[project].dependencies``
    de pyproject.toml es exactamente la lista autorizada — un SDK de telemetría o un
    cliente HTTP añadido allí sin importarse también se detecta — y cada una tiene su
    fila ``DEP-<nombre>`` en DEPENDENCIAS.md."""
    pyproject = tomllib.loads(_PYPROJECT.read_text(encoding="utf-8"))
    nombres = [_paquete_normalizado(r) for r in pyproject["project"]["dependencies"]]
    assert set(nombres) == set(DEPENDENCIAS_PRODUCCION_PERMITIDAS), (
        "pyproject.toml cambió sus dependencias de producción: revisa la lista cerrada "
        "de esta prueba y añade la fila correspondiente a docs/atlas/DEPENDENCIAS.md"
    )
    prohibidos = {_paquete_normalizado(p) for p in (*SDKS_TELEMETRIA, *CLIENTES_HTTP_PROHIBIDOS)}
    colisiones = [nombre for nombre in nombres if nombre in prohibidos]
    assert colisiones == [], f"dependencias prohibidas en pyproject.toml: {colisiones}"
    sin_fila = _dependencias_sin_fila(nombres, _DEPENDENCIAS_MD.read_text(encoding="utf-8"))
    assert sin_fila == [], f"sin fila DEP-<nombre> en DEPENDENCIAS.md: {sin_fila}"


def test_la_fila_de_documentacion_exige_el_identificador_dep_no_una_mencion():
    """Regresión del contraste con DEPENDENCIAS.md: una mención del nombre en otra
    parte del documento NO cuenta como documentación; la fila debe ser «DEP-<nombre>»."""
    mencion_casual = "el paquete cryptography cifra las credenciales del origen"
    assert _dependencias_sin_fila(["cryptography"], mencion_casual) == ["cryptography"]
    assert _dependencias_sin_fila(["cryptography"], "| DEP-cryptography | … |") == []


def test_el_inventario_detecta_cada_patron_de_elusion():
    """Pruebas negativas: cada patrón que antes se colaba queda detectado hoy."""
    patrones = [
        ("from urllib import request", "urllib.request"),
        ("from http import client", "http.client"),
        ("import urllib.request", "urllib.request"),
        ("import http.client", "http.client"),
        ("import requests", "requests"),
        ("import urllib3", "urllib3"),
        ("import aiohttp", "aiohttp"),
        ("import httpcore", "httpcore"),
        ("import websockets", "websockets"),
        ("import sentry_sdk", "sentry_sdk"),
        ("import httpx", "httpx"),
        ("import httpx.submodulo", "httpx.submodulo"),
        ("from httpx import _client", "httpx._client"),
    ]
    for codigo, esperado in patrones:
        violaciones = _violaciones_de(_modulos_de(ast.parse(codigo)), "web/app.py")
        assert violaciones and esperado in violaciones[0], f"{codigo!r} no se detecta"
    # y la excepción correcta: en SUB-fuentes httpx (con submódulos) está permitido
    assert _violaciones_de(_modulos_de(ast.parse("import httpx.submodulo")), "fuentes/x.py") == []


def test_el_inventario_de_dependencias_rechaza_los_paquetes_prohibidos():
    """Pruebas negativas del inventario de dependencias: cada paquete prohibido,
    escrito como requisito real de pyproject, queda detectado y ninguno se cuela."""
    sospechosos = [
        "sentry-sdk>=2.0",
        "requests==2.31.0",
        "urllib3",
        "aiohttp>=3.9",
        "httpcore",
        "websockets>=12",
        "datadog",
        "statsd",
        "posthog",
    ]
    prohibidos = {_paquete_normalizado(p) for p in (*SDKS_TELEMETRIA, *CLIENTES_HTTP_PROHIBIDOS)}
    for sospechoso in sospechosos:
        assert _paquete_normalizado(sospechoso) in prohibidos, f"{sospechoso!r} no se detecta"
