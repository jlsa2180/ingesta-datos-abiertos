# P09 (NFR6): los límites de producto se leen de Configuracion y cambiar un valor cambia
# el comportamiento, sin tocar código. Sin SQL: el lector de claves es un doble en memoria.

import pytest

from ingesta.config import (
    CLAVE_FRECUENCIA_MINIMA,
    CLAVE_MISFIRE_GRACIA,
    CLAVE_TAMANO_MAXIMO_FUENTE,
    ErrorConfiguracion,
    entero_positivo,
    frecuencia_canonica,
    leer_limites_frecuencia,
    leer_misfire_gracia,
    leer_tamano_maximo_fuente,
    validar_intervalo_frecuencia,
)
from ingesta.fuentes import FuenteArchivo


class ConfiguracionEnMemoria:
    """Doble del puerto de lectura de claves (``Repositorio.configuracion``)."""

    def __init__(self, **valores: str) -> None:
        self.valores = dict(valores)

    def __call__(self, clave: str) -> str | None:
        return self.valores.get(clave)


# -- el intervalo canónico y sus rechazos (criterio 1)


@pytest.mark.parametrize("valor", ["3600", 3600, "1", 1])
def test_acepta_texto_decimal_y_entero_positivo(valor):
    assert entero_positivo("frecuencia", valor) == int(valor)


@pytest.mark.parametrize(
    "valor",
    [None, True, False, 0, "0", -5, "-5", 3.5, "3600.5", "3600.0", "1h", "", " 60", "٦٠", []],
)
def test_rechaza_ausentes_booleanos_decimales_cero_negativos_y_no_decimales(valor):
    with pytest.raises(ErrorConfiguracion, match="frecuencia"):
        entero_positivo("frecuencia", valor)


def test_la_forma_canonica_es_texto_decimal_en_segundos():
    assert frecuencia_canonica("frecuencia", "3600") == "3600"
    assert frecuencia_canonica("frecuencia", 3600) == "3600"
    assert frecuencia_canonica("frecuencia", "0060") == "60"


# -- límites de frecuencia leídos de Configuracion (criterio 1 y 8)


def test_lee_los_dos_limites_y_valida_inclusivo_por_ambos_extremos():
    config = ConfiguracionEnMemoria(frecuencia_minima="600", frecuencia_maxima="3600")
    limites = leer_limites_frecuencia(config)
    assert (limites.minima, limites.maxima) == (600, 3600)
    validar_intervalo_frecuencia(600, limites)  # extremo inferior exacto: acepta
    validar_intervalo_frecuencia(3600, limites)  # extremo superior exacto: acepta
    with pytest.raises(ErrorConfiguracion, match="frecuencia_minima"):
        validar_intervalo_frecuencia(599, limites)  # inmediatamente fuera por abajo
    with pytest.raises(ErrorConfiguracion, match="frecuencia_maxima"):
        validar_intervalo_frecuencia(3601, limites)  # inmediatamente fuera por arriba


def test_rechaza_claves_ausentes_mal_formadas_y_minimo_mayor_que_maximo():
    vacia = ConfiguracionEnMemoria()
    with pytest.raises(ErrorConfiguracion, match="frecuencia_minima"):
        leer_limites_frecuencia(vacia)
    with pytest.raises(ErrorConfiguracion, match="frecuencia_maxima"):
        leer_limites_frecuencia(
            ConfiguracionEnMemoria(frecuencia_minima="60", frecuencia_maxima="diaria")
        )
    invertida = ConfiguracionEnMemoria(frecuencia_minima="3600", frecuencia_maxima="600")
    with pytest.raises(ErrorConfiguracion) as error:
        leer_limites_frecuencia(invertida)
    assert "frecuencia_minima" in str(error.value)
    assert "frecuencia_maxima" in str(error.value)


def test_cambiar_un_limite_cambia_la_aceptacion_sin_tocar_codigo():
    config = ConfiguracionEnMemoria(frecuencia_minima="600", frecuencia_maxima="3600")
    limites = leer_limites_frecuencia(config)
    validar_intervalo_frecuencia(600, limites)  # aceptada con mínimo 600
    config.valores[CLAVE_FRECUENCIA_MINIMA] = "700"
    limites = leer_limites_frecuencia(config)
    with pytest.raises(ErrorConfiguracion, match="límites vigentes"):
        validar_intervalo_frecuencia(600, limites)  # la misma frecuencia ahora se rechaza


# -- tamano_maximo_fuente: el límite que se inyecta en FuenteArchivo (P09)


def test_tamano_maximo_fuente_cambia_el_limite_inyectado_en_fuente_archivo():
    config = ConfiguracionEnMemoria(tamano_maximo_fuente="1024")
    limite = leer_tamano_maximo_fuente(config)
    fuente = FuenteArchivo(tamano_maximo_fuente=limite)
    assert fuente._tamano_maximo == 1024
    config.valores[CLAVE_TAMANO_MAXIMO_FUENTE] = "2048"
    fuente = FuenteArchivo(tamano_maximo_fuente=leer_tamano_maximo_fuente(config))
    assert fuente._tamano_maximo == 2048  # otro valor de Configuracion, otro límite inyectado


def test_tamano_maximo_fuente_rechaza_valores_que_fuente_archivo_rechazaria():
    config = ConfiguracionEnMemoria(tamano_maximo_fuente="0")
    with pytest.raises(ErrorConfiguracion, match=CLAVE_TAMANO_MAXIMO_FUENTE):
        leer_tamano_maximo_fuente(config)


# -- misfire_gracia: margen del scheduler, sin valor en duro (NFR6)


def test_misfire_gracia_se_lee_de_configuracion():
    config = ConfiguracionEnMemoria(misfire_gracia_segundos="60")
    assert leer_misfire_gracia(config) == 60
    with pytest.raises(ErrorConfiguracion, match=CLAVE_MISFIRE_GRACIA):
        leer_misfire_gracia(ConfiguracionEnMemoria())
