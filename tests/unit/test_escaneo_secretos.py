# B28 (NFR5, seguridad estática): la canaria demuestra que el escaneo de secretos
# del proyecto funciona. Todo ocurre en un repositorio Git temporal FUERA de este
# repositorio: la canaria se genera al azar en cada ejecución, nunca se versiona
# aquí y nunca se imprime completa (gitleaks corre con --redact). La prueba no
# hace red: si el binario fijado no está en caché, avisa de ejecutar `make
# secretos` (que `make test` ya ejecuta antes que pytest) y se omite.

import random
import shutil
import string
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[2]
HERRAMIENTA = RAIZ / "tools" / "gitleaks.py"
SIN_BINARIO = 3

# Excepción deliberada: configuración por defecto + UNA allowlist acotada a una
# regla concreta y a UNA ruta exacta (sin allowlists globales por palabra,
# entropía, extensión o directorio amplio). Sintaxis de allowlist global de
# gitleaks 8.21.x: el campo `rules` la restringe a la regla indicada.
CONFIG_ESTRECHA = """\
# Configuración por defecto de gitleaks + excepciones estrechas y comentadas.
[extend]
useDefault = true

# Canaria de prueba: solo la regla aws-access-token y solo esta ruta exacta.
[allowlist]
description = "canaria de prueba en su única ruta permitida"
rules = ["aws-access-token"]
paths = ['^credenciales/canaria\\.txt$']
"""


def canaria() -> str:
    """Credencial ficticia con forma de clave de acceso AWS; aleatoria por ejecución."""
    cuerpo = "".join(random.choices(string.ascii_uppercase + string.digits, k=16))
    return f"AKIA{cuerpo}"


def binario_gitleaks() -> str:
    """Binario de la versión fijada desde caché o PATH, sin descargar (sin red)."""
    resultado = subprocess.run(
        [sys.executable, str(HERRAMIENTA), "ruta", "--sin-descarga"],
        capture_output=True,
        text=True,
    )
    if resultado.returncode == SIN_BINARIO:
        pytest.skip("gitleaks fijado no disponible sin red; ejecuta `make secretos`")
    assert resultado.returncode == 0, resultado.stderr
    return resultado.stdout.strip()


def escanear(repo: Path) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(HERRAMIENTA), "detectar", "--fuente", str(repo), "--sin-descarga"],
        capture_output=True,
        text=True,
    )


def repo_temporal(*ficheros: tuple[str, str]) -> Path:
    """Repositorio Git desechable fuera de este proyecto con los ficheros dados."""
    repo = Path(tempfile.mkdtemp(prefix="b28-canaria-"))
    assert RAIZ not in repo.parents, "la canaria jamás debe crearse dentro del proyecto"

    def git(*orden: str) -> None:
        subprocess.run(["git", *orden], cwd=repo, check=True, capture_output=True)

    git("init", "-q")
    git("config", "user.email", "canaria@temporal.invalid")
    git("config", "user.name", "Canaria B28")
    (repo / "README.md").write_text("# Repositorio temporal de la prueba canaria\n")
    for ruta, contenido in ficheros:
        destino = repo / ruta
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_text(contenido)
    git("add", ".")
    git("commit", "-qm", "canaria B28")
    return repo


def test_canaria_en_historial_se_detecta_y_sale_redactada():
    valor = canaria()
    repo = repo_temporal(("credenciales.txt", f"aws_access_key_id = {valor}\n"))
    try:
        resultado = escanear(repo)
    finally:
        shutil.rmtree(repo, ignore_errors=True)
    assert resultado.returncode != 0, "el escaneo debe fallar ante un hallazgo"
    assert valor not in resultado.stdout + resultado.stderr, (
        "la salida debe salir redactada: jamás el valor completo de la canaria"
    )


def test_excepcion_deliberada_solo_excluye_su_ruta_exacta():
    valor = canaria()
    repo = repo_temporal(
        (".gitleaks.toml", CONFIG_ESTRECHA),
        ("credenciales/canaria.txt", f"aws_access_key_id = {valor}\n"),
    )
    try:
        exenta = escanear(repo)
        # La misma canaria, fuera de la única ruta exenta, sigue detectándose.
        (repo / "otra").mkdir()
        (repo / "otra" / "ruta.txt").write_text(f"aws_access_key_id = {valor}\n")
        subprocess.run(["git", "add", "."], cwd=repo, check=True, capture_output=True)
        subprocess.run(
            ["git", "commit", "-qm", "canaria fuera de la ruta exenta"],
            cwd=repo,
            check=True,
            capture_output=True,
        )
        fuera = escanear(repo)
    finally:
        shutil.rmtree(repo, ignore_errors=True)
    assert exenta.returncode == 0, "la allowlist estrecha debe excluir únicamente la ruta anclada"
    assert fuera.returncode != 0, "la excepción no debe proteger rutas distintas de la anclada"
