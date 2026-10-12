# B50 (ronda 2): la clave de dominio de la cortesía se NORMALIZA — variantes de la
# misma URL (mayúsculas, puerto explícito, usuario@) comparten turno. Sin red:
# solo el módulo privado _cortesia con reloj y espera falsos.

import pytest

from ingesta.fuentes._cortesia import CortesiaPorDominio, dominio_de


class RelojFalso:
    """Monótono falso: dormir solo apunta la espera y avanza el tiempo."""

    def __init__(self) -> None:
        self.momento = 0.0
        self.esperas: list[float] = []

    def ahora(self) -> float:
        return self.momento

    def dormir(self, segundos: float) -> None:
        self.esperas.append(segundos)
        self.momento += segundos


@pytest.mark.parametrize(
    ("url", "dominio"),
    [
        ("https://datos.ejemplo.es/datos.json", "datos.ejemplo.es"),
        ("https://DATOS.ejemplo.es/datos.json", "datos.ejemplo.es"),
        ("https://datos.ejemplo.es:443/datos.json", "datos.ejemplo.es"),
        ("https://usuario@datos.ejemplo.es/datos.json", "datos.ejemplo.es"),
        ("https://Usuario@DATOS.ejemplo.es:8443/ruta", "datos.ejemplo.es"),
    ],
)
def test_variantes_de_la_misma_url_caen_en_el_mismo_dominio(url, dominio):
    assert dominio_de(url) == dominio


def test_sin_autoridad_la_clave_es_vacia_como_con_el_netloc_vacio():
    assert dominio_de("file:///tmp/datos.csv") == ""


def test_variantes_del_dominio_comparten_turno_en_la_cortesia():
    reloj = RelojFalso()
    cortesia = CortesiaPorDominio(reloj=reloj.ahora, espera=reloj.dormir)

    cortesia.esperar_turno("https://DATOS.ejemplo.es/a.json", 2)
    cortesia.esperar_turno("https://usuario@datos.ejemplo.es:443/b.json", 2)

    # la segunda (otra grafía del MISMO dominio) espera detrás de la primera:
    # 2 peticiones/segundo → 0,5 s de intervalo, una sola espera
    assert reloj.esperas == [0.5]
