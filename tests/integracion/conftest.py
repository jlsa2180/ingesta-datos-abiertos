# Fixtures de las pruebas de integración de almacenamiento.

import pytest

from ingesta.almacenamiento import Repositorio


@pytest.fixture
def repo(tmp_path, reloj):
    """Repositorio en disco con migraciones aplicadas y tiempo controlado por la prueba."""
    repositorio = Repositorio(tmp_path / "control.sqlite", reloj=reloj.ahora)
    repositorio.poner_configuracion("versiones_max", "5")  # retención global por defecto (NFR6)
    with repositorio:
        yield repositorio
