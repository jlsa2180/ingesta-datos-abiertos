"""Obtiene el binario de gitleaks (versión y SHA-256 fijados) y escanea secretos.

`make secretos` lo invoca en modo `detectar` sobre el historial Git completo de
este repositorio; la prueba canaria lo usa en `--sin-descarga` sobre un
repositorio temporal. El binario solo se guarda en `.cache/` (ignorada por git).
Cualquier fallo de descarga o de checksum falla cerrado con instrucciones.
Solo biblioteca estándar: sin dependencias nuevas.
"""

import hashlib
import os
import platform
import shutil
import subprocess
import sys
import tarfile
import urllib.request
import zipfile
from pathlib import Path

VERSION = "v8.21.2"
ORIGEN = f"https://github.com/gitleaks/gitleaks/releases/download/{VERSION}"
# SHA-256 de los archivos de la publicación, tomados del checksums.txt oficial
# (gitleaks_8.21.2_checksums.txt), por plataforma: (sistema, arquitectura).
SUMAS = {
    ("darwin", "arm64"): (
        "gitleaks_8.21.2_darwin_arm64.tar.gz",
        "cad3de5dc9a4d5447d967a70a4d49499c557f04db028274cc324f9ff983f6502",
    ),
    ("darwin", "x86_64"): (
        "gitleaks_8.21.2_darwin_x64.tar.gz",
        "5b42c6e4b1fd693eaeb2b5b7faa5f17a1434299d4deb2de63d4b2efd7c753128",
    ),
    ("linux", "x86_64"): (
        "gitleaks_8.21.2_linux_x64.tar.gz",
        "5bc41815076e6ed6ef8fbecc9d9b75bcae31f39029ceb55da08086315316e3ba",
    ),
    ("linux", "aarch64"): (
        "gitleaks_8.21.2_linux_arm64.tar.gz",
        "654c935542c89f565aabe7bf7c6c500830f116c114f0aeb509d2460c1ac2e6da",
    ),
    ("windows", "AMD64"): (
        "gitleaks_8.21.2_windows_x64.zip",
        "f238c85e5f47e18fac779ce71ee11091cf70a0a8fb4415f165efba2800eef133",
    ),
}
SIN_BINARIO = 3  # código de salida: no hay binario y se pidió no descargar


def raiz_repo() -> Path:
    """Raíz del repositorio Git actual (o del proyecto si no hay Git)."""
    try:
        return Path(
            subprocess.run(
                ["git", "rev-parse", "--show-toplevel"],
                capture_output=True,
                text=True,
                check=True,
            ).stdout.strip()
        )
    except subprocess.CalledProcessError:
        return Path(__file__).resolve().parent.parent


def ruta_cache() -> Path:
    nombre = "gitleaks.exe" if os.name == "nt" else "gitleaks"
    return raiz_repo() / ".cache" / "gitleaks" / VERSION / nombre


def plataforma() -> tuple[str, str]:
    sistema = {"darwin": "darwin", "win32": "windows"}.get(sys.platform, "linux")
    return sistema, platform.machine()


def instrucciones() -> str:
    sistema, maquina = plataforma()
    par = (sistema, maquina)
    if par in SUMAS:
        archivo, suma = SUMAS[par]
        manual = (
            f"o descarga manualmente {ORIGEN}/{archivo}, comprueba que su "
            f"SHA-256 es {suma} y exporta GITLEAKS_BIN=/ruta/gitleaks"
        )
    else:
        manual = (
            f"no hay archivo publicado para {sistema}/{maquina}: "
            f"instala gitleaks {VERSION} y exporta GITLEAKS_BIN"
        )
    return (
        f"gitleaks {VERSION} no está disponible. Ejecuta `make secretos` con red "
        f"(lo descarga y verifica su checksum en .cache/gitleaks/{VERSION}/) {manual}."
    )


def version_de(binario: str) -> str | None:
    try:
        salida = subprocess.run(
            [binario, "version"], capture_output=True, text=True, check=True
        ).stdout.strip()
    except (subprocess.CalledProcessError, OSError):
        return None
    return salida.split()[-1].removeprefix("v") if salida else None


def exigir_version(binario: str, de_donde: str) -> str:
    if version_de(binario) != VERSION.removeprefix("v"):
        sys.exit(
            f"ERROR: {de_donde} no es gitleaks {VERSION} "
            f"(se exige esa versión exacta). {instrucciones()}"
        )
    return binario


def descargar(sistema: str, maquina: str, destino: Path) -> None:
    par = (sistema, maquina)
    if par not in SUMAS:
        sys.exit(f"ERROR: no hay binario fijado para {sistema}/{maquina}. {instrucciones()}")
    archivo, suma_esperada = SUMAS[par]
    destino.parent.mkdir(parents=True, exist_ok=True)
    temporal = destino.parent / f"{archivo}.descarga"
    try:
        urllib.request.urlretrieve(f"{ORIGEN}/{archivo}", temporal)
    except OSError as error:
        temporal.unlink(missing_ok=True)
        sys.exit(f"ERROR: falló la descarga de {ORIGEN}/{archivo} ({error}). {instrucciones()}")
    suma = hashlib.sha256(temporal.read_bytes()).hexdigest()
    if suma != suma_esperada:
        temporal.unlink(missing_ok=True)
        sys.exit(
            f"ERROR: el SHA-256 de {archivo} no coincide "
            f"(esperado {suma_esperada}, obtenido {suma}). "
            f"Borra .cache/gitleaks/ y reintenta; {instrucciones()}"
        )
    abrir = tarfile.open if archivo.endswith(".tar.gz") else zipfile.ZipFile
    with abrir(temporal) as paquete:
        miembro = next(m for m in paquete.getmembers() if Path(m.name).name == destino.name)
        paquete.extract(miembro, destino.parent)
    temporal.unlink()
    destino.chmod(0o755)


def resolver(descargar_si_falta: bool = True) -> str | None:
    """Ruta a un gitleaks de la versión fijada; None si falta y no se descarga."""
    fijada = VERSION.removeprefix("v")
    sobre_entorno = os.environ.get("GITLEAKS_BIN")
    if sobre_entorno:
        if not Path(sobre_entorno).is_file():
            sys.exit(f"ERROR: GITLEAKS_BIN={sobre_entorno} no existe. {instrucciones()}")
        return exigir_version(sobre_entorno, f"GITLEAKS_BIN={sobre_entorno}")
    cache = ruta_cache()
    if cache.is_file() and version_de(str(cache)) == fijada:
        return str(cache)
    en_path = shutil.which("gitleaks")
    if en_path and version_de(en_path) == fijada:
        return en_path
    if descargar_si_falta:
        descargar(*plataforma(), destino=cache)
        return exigir_version(str(cache), f"la caché {cache}")
    return None


def detectar(fuente: Path, descargar_si_falta: bool = True) -> int:
    """Escanea el historial Git completo de `fuente`; 0 limpio, 1 con hallazgos."""
    binario = resolver(descargar_si_falta=descargar_si_falta)
    if binario is None:
        print(instrucciones(), file=sys.stderr)
        return SIN_BINARIO
    orden = [binario, "detect", "--source", str(fuente), "--redact", "--no-banner"]
    # gitleaks solo lee .gitleaks.toml del directorio actual: se pasa explícito
    # para que el escaneo no dependa de desde dónde se invoque.
    configuracion = fuente / ".gitleaks.toml"
    if configuracion.is_file():
        orden += ["--config", str(configuracion)]
    proceso = subprocess.run(orden)
    if proceso.returncode == 1:
        print(
            f"\ngitleaks {VERSION}: HALLAZGOS en {fuente} (valores redactados arriba). "
            "No los muestres ni reescribas el historial: abre una tarjeta de defecto "
            "y coordina la respuesta con el PO."
        )
    elif proceso.returncode == 0:
        print(f"gitleaks {VERSION}: sin secretos en el historial de {fuente}")
    return proceso.returncode


def main(argv: list[str]) -> int:
    orden = argv[1] if len(argv) > 1 else "detectar"
    sin_descarga = "--sin-descarga" in argv
    fuente = Path(argv[argv.index("--fuente") + 1]) if "--fuente" in argv else raiz_repo()
    if orden == "ruta":
        binario = resolver(descargar_si_falta=not sin_descarga)
        if binario is None:
            print(instrucciones(), file=sys.stderr)
            return SIN_BINARIO
        print(binario)
        return 0
    if orden == "detectar":
        return detectar(fuente, descargar_si_falta=not sin_descarga)
    sys.exit(f"Orden desconocida: {orden} (usa `ruta` o `detectar`)")


if __name__ == "__main__":
    sys.exit(main(sys.argv))
