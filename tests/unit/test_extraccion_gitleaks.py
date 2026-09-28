# B35 (NFR5): la extracción del paquete de gitleaks falla cerrada, con limpieza
# y sin trazas Python. Todo sin red real: un doble de `urlretrieve` sirve bytes
# construidos aquí (TAR/ZIP reales o basura) y la sonda parchea `SUMAS` con el
# SHA-256 de esos bytes, de modo que el fallo llegue exactamente a la extracción.
# El "ejecutable" es contenido inerte generado al vuelo: nunca se versionan secretos.

import hashlib
import importlib.util
import io
import os
import tarfile
import warnings
import zipfile
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[2]
_ESPECIFICA = importlib.util.spec_from_file_location(
    "gitleaks_herramienta_b35", RAIZ / "tools" / "gitleaks.py"
)
gitleaks = importlib.util.module_from_spec(_ESPECIFICA)
_ESPECIFICA.loader.exec_module(gitleaks)

# Par ajeno a SUMAS: cada prueba registra el suyo con la suma de sus bytes.
PLATAFORMA = ("sonda", "falsa")


def tar_con(*miembros: tuple[str, bytes]) -> bytes:
    """Paquete TAR.GZ real en memoria con los miembros dados."""
    buffer = io.BytesIO()
    with tarfile.open(fileobj=buffer, mode="w:gz") as paquete:
        for nombre, datos in miembros:
            info = tarfile.TarInfo(nombre)
            info.size = len(datos)
            paquete.addfile(info, io.BytesIO(datos))
    return buffer.getvalue()


def zip_con(*miembros: tuple[str, bytes]) -> bytes:
    """Paquete ZIP real en memoria con los miembros dados."""
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as paquete:
        for nombre, datos in miembros:
            paquete.writestr(nombre, datos)
    return buffer.getvalue()


def registrar(monkeypatch, nombre: str, contenido: bytes) -> list[str]:
    """Doble de `urlretrieve` (sin red) + sonda cuyo checksum acepta esos bytes."""
    urls: list[str] = []

    def doble(url, ruta):
        urls.append(url)
        Path(ruta).write_bytes(contenido)

    monkeypatch.setitem(gitleaks.SUMAS, PLATAFORMA, (nombre, hashlib.sha256(contenido).hexdigest()))
    monkeypatch.setattr(gitleaks.urllib.request, "urlretrieve", doble)
    return urls


def descargar(tmp_path: Path, monkeypatch, nombre: str, contenido: bytes) -> Path:
    registrar(monkeypatch, nombre, contenido)
    destino = tmp_path / "cache" / "gitleaks" / "gitleaks"
    gitleaks.descargar(*PLATAFORMA, destino)
    return destino


def fallo_cerrado(tmp_path: Path, monkeypatch, nombre: str, contenido: bytes) -> SystemExit:
    with pytest.raises(SystemExit) as resultado:
        descargar(tmp_path, monkeypatch, nombre, contenido)
    fallo = resultado.value
    assert fallo.code != 0, "el fallo de extracción debe terminar con código distinto de cero"
    return fallo


def sin_restos(destino: Path, nombre: str) -> None:
    """Limpieza explícita tras el fallo: ni temporal, ni destino, ni parciales."""
    carpeta = destino.parent
    assert not (carpeta / f"{nombre}.descarga").exists(), "queda el temporal *.descarga"
    assert not destino.exists(), "queda el ejecutable destino"
    restos = [r.name for r in carpeta.iterdir()]
    assert not restos, f"artefactos parciales: {restos}"


def con_instrucciones(fallo: SystemExit, nombre: str) -> None:
    mensaje = str(fallo)
    assert f"falló la extracción de {nombre}" in mensaje, "debe identificar la extracción fallida"
    assert "make secretos" in mensaje and "GITLEAKS_BIN" in mensaje, (
        "debe incluir las instrucciones accionables de B28"
    )


def test_tar_corrupto_con_checksum_de_la_sonda_falla_cerrado(tmp_path, monkeypatch):
    destino = tmp_path / "cache" / "gitleaks" / "gitleaks"
    fallo = fallo_cerrado(tmp_path, monkeypatch, "paquete.tar.gz", b"esto no es un tar.gz")
    con_instrucciones(fallo, "paquete.tar.gz")
    sin_restos(destino, "paquete.tar.gz")


def test_zip_corrupto_falla_cerrado(tmp_path, monkeypatch):
    destino = tmp_path / "cache" / "gitleaks" / "gitleaks"
    fallo = fallo_cerrado(tmp_path, monkeypatch, "paquete.zip", b"esto no es un zip")
    con_instrucciones(fallo, "paquete.zip")
    sin_restos(destino, "paquete.zip")


def test_tar_valido_sin_ejecutable_esperado_falla_cerrado(tmp_path, monkeypatch):
    destino = tmp_path / "cache" / "gitleaks" / "gitleaks"
    fallo = fallo_cerrado(tmp_path, monkeypatch, "paquete.tar.gz", tar_con(("README.txt", b"x\n")))
    con_instrucciones(fallo, "paquete.tar.gz")
    sin_restos(destino, "paquete.tar.gz")


def test_zip_valido_sin_ejecutable_esperado_falla_cerrado(tmp_path, monkeypatch):
    destino = tmp_path / "cache" / "gitleaks" / "gitleaks"
    fallo = fallo_cerrado(tmp_path, monkeypatch, "paquete.zip", zip_con(("README.txt", b"x\n")))
    con_instrucciones(fallo, "paquete.zip")
    sin_restos(destino, "paquete.zip")


@pytest.mark.parametrize("donde", ["apertura", "movimiento", "permisos"])
def test_error_de_e_s_durante_extraccion_o_instalacion_falla_cerrado(tmp_path, monkeypatch, donde):
    destino = tmp_path / "cache" / "gitleaks" / "gitleaks"
    registrar(monkeypatch, "paquete.tar.gz", tar_con(("gitleaks", b"#!/bin/sh\n")))

    def romper(*_):
        raise OSError(f"E/S simulada por la prueba en {donde}")

    if donde == "apertura":
        monkeypatch.setattr(gitleaks.tarfile, "open", romper)
    elif donde == "movimiento":
        monkeypatch.setattr(gitleaks.shutil, "move", romper)
    else:
        monkeypatch.setattr(Path, "chmod", romper)

    with pytest.raises(SystemExit) as resultado:
        gitleaks.descargar(*PLATAFORMA, destino)
    con_instrucciones(resultado.value, "paquete.tar.gz")
    sin_restos(destino, "paquete.tar.gz")


def test_fallo_elimina_tambien_un_destino_preexistente(tmp_path, monkeypatch):
    destino = tmp_path / "cache" / "gitleaks" / "gitleaks"
    destino.parent.mkdir(parents=True)
    destino.write_bytes(b"binario viejo\n")
    fallo_cerrado(tmp_path, monkeypatch, "paquete.tar.gz", b"tar corrupto")
    sin_restos(destino, "paquete.tar.gz")


@pytest.mark.parametrize(
    "construir,nombre", [(tar_con, "paquete.tar.gz"), (zip_con, "paquete.zip")]
)
def test_descarga_valida_instala_ejecutable_y_no_deja_restos(
    tmp_path, monkeypatch, construir, nombre
):
    datos = b"ejecutable inerte de la sonda\n"
    urls = registrar(monkeypatch, nombre, construir(("gitleaks", datos)))
    destino = tmp_path / "cache" / "gitleaks" / "gitleaks"
    gitleaks.descargar(*PLATAFORMA, destino)
    assert urls == [f"{gitleaks.ORIGEN}/{nombre}"], "debe descargar la versión y origen fijados"
    assert destino.read_bytes() == datos
    assert os.access(destino, os.X_OK), "el binario instalado debe quedar ejecutable"
    assert [r.name for r in destino.parent.iterdir()] == [destino.name], (
        "sin temporal ni directorio de ensayo tras el éxito"
    )


def test_extraccion_tar_sin_deprecationwarning(tmp_path, monkeypatch):
    with warnings.catch_warnings():
        warnings.simplefilter("error", DeprecationWarning)
        destino = descargar(
            tmp_path, monkeypatch, "paquete.tar.gz", tar_con(("gitleaks", b"bin\n"))
        )
    assert destino.is_file(), "la extracción con filter='data' no debe avisar ni fallar"


def test_tar_con_ruta_de_fuga_es_rechazado_por_filter_data(tmp_path, monkeypatch):
    destino = tmp_path / "cache" / "gitleaks" / "gitleaks"
    fuga = tar_con(("../gitleaks", b"fuga\n"))
    fallo = fallo_cerrado(tmp_path, monkeypatch, "paquete.tar.gz", fuga)
    con_instrucciones(fallo, "paquete.tar.gz")
    sin_restos(destino, "paquete.tar.gz")


def test_zip_con_ruta_de_fuga_no_escapa_del_destino(tmp_path, monkeypatch):
    # El ZIP se sanea (desmonta rutas absolutas y ".."): extrae en el ensayo, nunca fuera.
    destino = descargar(tmp_path, monkeypatch, "paquete.zip", zip_con(("../gitleaks", b"sanear\n")))
    assert destino.read_bytes() == b"sanear\n"
    assert [r.name for r in destino.parent.iterdir()] == [destino.name]
