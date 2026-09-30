# Credenciales cifradas en local (NFR5, B25): un servicio pequeño que serializa
# credenciales de forma canónica, las cifra de forma autenticada con una versión de
# formato y las descifra fallando cerrado. No conoce SQL, no hace HTTP y no lee
# claves por su cuenta: la clave llega explícita (la composición la obtiene de la
# variable de entorno, ver ``leer_clave_cifrados``). La criptografía es de la
# dependencia mantenida ``cryptography`` (AES-256-GCM de PyCA, DEP-cryptography):
# aquí no se implementa ninguna.

import base64
import binascii
import json
import os
import re
from collections.abc import Mapping
from typing import Any

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

VARIABLE_CLAVE_CIFRADO = "INGESTA_CLAVE_CIFRADO"
VERSION_FORMATO = 1
_LONGITUD_CLAVE = 32  # AES-256
_LONGITUD_NONCE = 12  # 96 bits, el estándar de GCM
_LONGITUD_ETIQUETA = 16  # la etiqueta de autenticación de GCM
_PREFIJO = f"credencial.v{VERSION_FORMATO}:"
_HEX = re.compile(r"[0-9a-fA-F]+")
# Datos autenticados pero no cifrados: atan la etiqueta a este formato; un sobre de
# otra versión o alterado no se descifra aunque la clave sea la correcta.
_AAD = f"ingesta-credenciales-v{VERSION_FORMATO}".encode("ascii")


class ErrorSecretos(ValueError):
    """Base de los errores de credenciales locales.

    El mensaje es estable y constante: nunca incluye la clave, la credencial, un
    token ni el valor cifrado (criterio 3 de B25).
    """

    def __init__(self, codigo: str, mensaje: str) -> None:
        super().__init__(mensaje)
        self.codigo = codigo


class ErrorClaveCifrados(ErrorSecretos):
    """La clave de credenciales falta, no vale como AES-256 o no cuadra la longitud."""


class ErrorCredencial(ErrorSecretos):
    """El valor opaco no se autentica: formato o versión desconocidos, clave distinta
    o valor alterado. Por diseño, clave distinta y valor alterado son indistinguibles."""


def generar_clave() -> str:
    """Una clave nueva en forma canónica (64 caracteres hexadecimales, AES-256).

    Para quien instala: la pone en ``VARIABLE_CLAVE_CIFRADO``. La aleatoriedad es la
    del sistema (``secrets``/``os.urandom``); nunca se deriva de una contraseña.
    """
    return os.urandom(_LONGITUD_CLAVE).hex()


def leer_clave_cifrados(entorno: Mapping[str, str] | None = None) -> bytes:
    """Lee y valida la clave de credenciales del entorno dado (por defecto, el proceso).

    Solo la invoca quien guarda o lee credenciales: la aplicación arranca sin la
    variable mientras ningún origen la use. No hay valor por defecto ni derivación
    desde contraseñas: se exige exactamente una clave AES-256 en hexadecimal.
    """
    bruto = (os.environ if entorno is None else entorno).get(VARIABLE_CLAVE_CIFRADO)
    if bruto is None:
        raise ErrorClaveCifrados(
            "clave_ausente",
            f"{VARIABLE_CLAVE_CIFRADO}: falta y es obligatoria para guardar o leer "
            "credenciales (NFR5)",
        )
    if not isinstance(bruto, str) or not _HEX.fullmatch(bruto) or len(bruto) != 2 * _LONGITUD_CLAVE:
        raise ErrorClaveCifrados(
            "clave_mal_formada",
            f"{VARIABLE_CLAVE_CIFRADO}: se esperaban {2 * _LONGITUD_CLAVE} caracteres "
            "hexadecimales (clave AES-256); no se deriva una clave de una contraseña",
        )
    return bytes.fromhex(bruto)


def cifrar_credenciales(credenciales: Mapping[str, Any], clave: bytes) -> str:
    """Cifra autenticadamente las credenciales y devuelve el valor opaco para
    ``credenciales_ref``.

    La serialización canónica (JSON con claves ordenadas y separadores compactos)
    hace que el mismo contenido produzca el mismo texto en claro; el nonce aleatorio
    de cada cifrado hace que los valores opacos sean distintos entre sí. El resultado
    lleva la versión de formato en el prefijo y en el primer byte del sobre.
    """
    aes = _aes_de(clave)
    nonce = os.urandom(_LONGITUD_NONCE)
    sobre = (
        bytes([VERSION_FORMATO])
        + nonce
        + aes.encrypt(nonce, _serializar_canonico(credenciales), _AAD)
    )
    return _PREFIJO + base64.urlsafe_b64encode(sobre).decode("ascii")


def descifrar_credenciales(valor_opaco: str, clave: bytes) -> dict[str, Any]:
    """Descifra el valor opaco de ``credenciales_ref`` y devuelve las credenciales.

    Falla cerrado con ``ErrorCredencial`` ante formato o versión desconocidos, valor
    alterado o clave distinta; los mensajes no incluyen material secreto.
    """
    _aes_de(clave)  # una clave inválida falla antes de tocar el sobre
    if not isinstance(valor_opaco, str) or not valor_opaco.startswith(_PREFIJO):
        raise ErrorCredencial(
            "credencial_formato", "credenciales: el formato del valor opaco no es reconocido"
        )
    try:
        # validación estricta del alfabeto: un opaco con caracteres ajenos a base64url
        # se rechaza aunque sus bytes válidos decodifiquen a un sobre auténtico
        sobre = base64.b64decode(valor_opaco[len(_PREFIJO) :], altchars=b"-_", validate=True)
    except (binascii.Error, ValueError) as error:
        raise ErrorCredencial(
            "credencial_formato", "credenciales: el formato del valor opaco no es reconocido"
        ) from error
    minimo = 1 + _LONGITUD_NONCE + _LONGITUD_ETIQUETA
    if len(sobre) < minimo:
        raise ErrorCredencial("credencial_formato", "credenciales: el valor opaco está incompleto")
    version = sobre[0]
    if version != VERSION_FORMATO:
        raise ErrorCredencial(
            "credencial_version",
            f"credenciales: la versión de formato {version} es desconocida (se soporta "
            f"la {VERSION_FORMATO})",
        )
    nonce = sobre[1 : 1 + _LONGITUD_NONCE]
    cifrado = sobre[1 + _LONGITUD_NONCE :]
    try:
        plano = AESGCM(clave).decrypt(nonce, cifrado, _AAD)
    except InvalidTag:
        raise ErrorCredencial(
            "credencial_autenticacion",
            "credenciales: la autenticación falló (clave distinta o valor alterado)",
        ) from None
    try:
        credenciales = json.loads(plano)
    except ValueError:
        # el mensaje de json.loads puede citar el texto en claro: no se propaga
        raise ErrorCredencial(
            "credencial_formato",
            "credenciales: el contenido descifrado no es un conjunto clave-valor",
        ) from None
    if not isinstance(credenciales, dict):
        # un sobre autenticado con esta clave y AAD pero con lista, texto o número no
        # es compatible con el tipo público (Mapping de credenciales)
        raise ErrorCredencial(
            "credencial_formato",
            "credenciales: el contenido descifrado no es un conjunto clave-valor",
        )
    return credenciales


def _serializar_canonico(credenciales: Mapping[str, Any]) -> bytes:
    """La forma canónica del texto en claro: JSON compacto con claves ordenadas.

    Estricta por contrato: todas las claves (también en estructuras anidadas) deben ser
    de texto — una clave no-str se convertiría en texto dentro de JSON y rompería la
    ida y vuelta — y ``allow_nan=False`` rechaza NaN/Infinity, que no son JSON.
    """
    if not isinstance(credenciales, Mapping):
        raise ErrorCredencial(
            "credencial_formato", "credenciales: se esperaba un conjunto clave-valor"
        )
    _exigir_claves_str(credenciales)
    try:
        texto = json.dumps(
            dict(credenciales),
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=True,
            allow_nan=False,
        )
    except (TypeError, ValueError) as error:
        # el mensaje del error de json puede incluir el tipo del valor: no se propaga
        raise ErrorCredencial(
            "credencial_formato", "credenciales: solo se admiten valores JSON"
        ) from error
    return texto.encode("utf-8")


def _exigir_claves_str(valor: Any) -> None:
    """Toda clave de todo mapeo, a cualquier profundidad, debe ser una cadena."""
    if isinstance(valor, Mapping):
        for clave, contenido in valor.items():
            if not isinstance(clave, str):
                raise ErrorCredencial(
                    "credencial_formato", "credenciales: todas las claves deben ser de texto"
                )
            _exigir_claves_str(contenido)
    elif isinstance(valor, (list, tuple)):
        for elemento in valor:
            _exigir_claves_str(elemento)


def _aes_de(clave: bytes) -> AESGCM:
    """El cifrador AES-GCM sobre una clave del tamaño exacto (falla cerrado si no)."""
    if not isinstance(clave, (bytes, bytearray)) or len(clave) != _LONGITUD_CLAVE:
        raise ErrorClaveCifrados(
            "clave_mal_formada",
            f"la clave de credenciales debe ser de {_LONGITUD_CLAVE} bytes (AES-256)",
        )
    return AESGCM(clave)
