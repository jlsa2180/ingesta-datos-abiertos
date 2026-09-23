# Utilidades compartidas de las pruebas: reloj inyectable; respx se usa vía su fixture respx_mock.

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

import pytest


@dataclass
class RelojFalso:
    """Reloj controlable para pruebas deterministas.

    El tiempo solo avanza cuando la prueba lo pide.
    """

    momento: datetime = datetime(2026, 1, 1, tzinfo=UTC)

    def ahora(self) -> datetime:
        return self.momento

    def avanzar(self, delta: timedelta) -> None:
        self.momento += delta


@pytest.fixture
def reloj() -> RelojFalso:
    """Reloj falso inyectable, exigido por plan-pruebas.md §2 (tiempo inyectado)."""
    return RelojFalso()
