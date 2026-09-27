# Sonda de importación (criterio 9 de B23): cargar `ingesta.web` es inerte. Se comprueba
# en un proceso aparte para medir hilos y ficheros sin el ruido de lo que ya importó pytest.

import subprocess
import sys


def _ejecutar(codigo: str, cwd) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, "-c", codigo],
        cwd=cwd,
        capture_output=True,
        text=True,
        timeout=15,
    )


def test_importar_ingesta_web_no_crea_hilos_ni_falla(tmp_path):
    codigo = (
        "import threading\n"
        "antes = threading.active_count()\n"
        "import ingesta.web\n"
        "despues = threading.active_count()\n"
        "assert despues == antes, (antes, despues)\n"
    )
    resultado = _ejecutar(codigo, tmp_path)
    assert resultado.returncode == 0, resultado.stderr


def test_importar_ingesta_web_no_crea_ficheros_en_el_directorio_de_trabajo(tmp_path):
    codigo = "import ingesta.web\n"
    resultado = _ejecutar(codigo, tmp_path)
    assert resultado.returncode == 0, resultado.stderr
    assert list(tmp_path.iterdir()) == []


def test_importar_ingesta_web_no_hace_trafico():
    """Ningún módulo bajo `ingesta.web` puede conectar un socket con solo importarlo.

    Se sustituye ``connect``/``connect_ex`` (no la clase ``socket.socket``, que la propia
    librería estándar usa como tipo base en otro sitio, p. ej. ``ssl``): así se detecta
    tráfico real sin romper importaciones internas de Python.
    """
    codigo = (
        "import socket\n"
        "def prohibido(self, *a, **k):\n"
        "    raise AssertionError('ingesta.web intentó conectar un socket al importarse')\n"
        "socket.socket.connect = prohibido\n"
        "socket.socket.connect_ex = prohibido\n"
        "import ingesta.web\n"
    )
    resultado = _ejecutar(codigo, None)
    assert resultado.returncode == 0, resultado.stderr
