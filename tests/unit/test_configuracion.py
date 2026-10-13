# P09 (NFR6): los límites de producto se leen de Configuracion y cambiar un valor cambia
# el comportamiento, sin tocar código. Sin SQL: el lector de claves es un doble en memoria.

from types import SimpleNamespace

import pytest
from httpx import Response

from ingesta.config import (
    CLAVE_FRECUENCIA_MINIMA,
    CLAVE_MISFIRE_GRACIA,
    CLAVE_RATE_LIMIT_POR_DOMINIO,
    CLAVE_REINTENTO_BASE,
    CLAVE_REINTENTO_PRESUPUESTO,
    CLAVE_REINTENTO_TOPE,
    CLAVE_REINTENTOS_DEFECTO,
    CLAVE_TAMANO_MAXIMO_FUENTE,
    CLAVE_UMBRAL_RETRASO,
    ErrorConfiguracion,
    entero_no_negativo,
    entero_positivo,
    frecuencia_canonica,
    leer_limites_frecuencia,
    leer_misfire_gracia,
    leer_rate_limit_por_dominio,
    leer_reintento_base,
    leer_reintento_presupuesto,
    leer_reintento_tope,
    leer_reintentos_defecto,
    leer_tamano_maximo_fuente,
    leer_umbral_retraso,
    numero_positivo,
    validar_intervalo_frecuencia,
)
from ingesta.fuentes import CortesiaPorDominio, ErrorTamano, FuenteArchivo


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


URL_ARCHIVO = "https://fuente.test/datos.csv"


def contenido_de(n_bytes: int) -> bytes:
    """Un CSV válido de exactamente ``n_bytes`` (cabecera + una fila con relleno)."""
    base = b"a\n"
    return base + b"x" * (n_bytes - len(base))


def descargar(respx_mock, fuente: FuenteArchivo, n_bytes: int) -> list:
    respx_mock.get(URL_ARCHIVO).mock(return_value=Response(200, content=contenido_de(n_bytes)))
    origen = SimpleNamespace(
        id="o1",
        tipo="archivo_csv",
        url=URL_ARCHIVO,
        configuracion_extraccion={},
        cortesia={},
    )
    return list(fuente.leer(origen))


def test_tamano_maximo_fuente_de_configuracion_mueve_el_corte_de_fuente_archivo(respx_mock):
    config = ConfiguracionEnMemoria(tamano_maximo_fuente="1024")

    def fuente() -> FuenteArchivo:
        return FuenteArchivo(tamano_maximo_fuente=leer_tamano_maximo_fuente(config))

    assert len(descargar(respx_mock, fuente(), 1024)) == 1  # N bytes: acepta
    with pytest.raises(ErrorTamano):
        descargar(respx_mock, fuente(), 1025)  # N+1: rechaza

    config.valores[CLAVE_TAMANO_MAXIMO_FUENTE] = "2048"  # solo cambia Configuracion
    assert len(descargar(respx_mock, fuente(), 1025)) == 1  # lo que antes se rechazaba
    assert len(descargar(respx_mock, fuente(), 2048)) == 1
    with pytest.raises(ErrorTamano):
        descargar(respx_mock, fuente(), 2049)  # el corte se movió a 2048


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


# -- umbral_retraso_segundos: salud de orígenes (B53, D1), distinta del misfire


def test_el_umbral_de_retraso_es_otra_clave_distinta_del_misfire():
    """Criterio 2 de B53: el margen del disparo (APScheduler) y el umbral de salud no
    comparten clave; cambiar uno no debe mover el otro."""
    assert CLAVE_UMBRAL_RETRASO == "umbral_retraso_segundos"
    assert CLAVE_UMBRAL_RETRASO != CLAVE_MISFIRE_GRACIA


@pytest.mark.parametrize("valor, esperado", [("600", 600), (60, 60), ("1", 1)])
def test_acepta_el_umbral_de_retraso_entero_positivo(valor, esperado):
    config = ConfiguracionEnMemoria(**{CLAVE_UMBRAL_RETRASO: valor})
    assert leer_umbral_retraso(config) == esperado


@pytest.mark.parametrize(
    "valor",
    [None, True, False, 0, "0", -5, "-5", 3.5, "600.0", "1h", "", " 60", "٦٠", []],
)
def test_rechaza_un_umbral_de_retraso_ausente_no_canonico_o_no_positivo(valor):
    with pytest.raises(ErrorConfiguracion, match=CLAVE_UMBRAL_RETRASO):
        entero_positivo(CLAVE_UMBRAL_RETRASO, valor)


def test_leer_umbral_retraso_exige_la_clave_nominandola():
    with pytest.raises(ErrorConfiguracion, match=CLAVE_UMBRAL_RETRASO):
        leer_umbral_retraso(ConfiguracionEnMemoria())
    with pytest.raises(ErrorConfiguracion, match=CLAVE_UMBRAL_RETRASO):
        leer_umbral_retraso(ConfiguracionEnMemoria(**{CLAVE_UMBRAL_RETRASO: "0.5"}))


# -- rate_limit_default_por_dominio: la cortesía que heredan los orígenes (B50, P09)


@pytest.mark.parametrize(
    "valor, esperado",
    [("1", 1.0), ("0.5", 0.5), (2, 2.0), (0.25, 0.25), ("10", 10.0)],
)
def test_acepta_el_rate_limit_entero_o_decimal_positivo(valor, esperado):
    assert numero_positivo(CLAVE_RATE_LIMIT_POR_DOMINIO, valor) == esperado


@pytest.mark.parametrize(
    "valor",
    [
        None,
        True,
        False,
        0,
        "0",
        -1,
        "-0.5",
        0.0,
        -0.25,
        float("nan"),
        float("inf"),
        "1h",
        "",
        " 1",
        "1.",
        ".5",
        "1e-3",
        "٦٠",
        [],
    ],
)
def test_rechaza_un_rate_limit_ausente_no_canonico_o_no_positivo(valor):
    with pytest.raises(ErrorConfiguracion, match=CLAVE_RATE_LIMIT_POR_DOMINIO):
        numero_positivo(CLAVE_RATE_LIMIT_POR_DOMINIO, valor)


def test_leer_rate_limit_por_dominio_exige_la_clave_nominandola():
    assert (
        leer_rate_limit_por_dominio(ConfiguracionEnMemoria(rate_limit_default_por_dominio="2"))
        == 2.0
    )
    with pytest.raises(ErrorConfiguracion, match=CLAVE_RATE_LIMIT_POR_DOMINIO):
        leer_rate_limit_por_dominio(ConfiguracionEnMemoria())


def test_cambiar_el_rate_limit_global_cambia_la_espera_sin_tocar_codigo(respx_mock):
    reloj = RelojCortesia()
    config = ConfiguracionEnMemoria(rate_limit_default_por_dominio="2")

    # como la composición: el global se lee UNA vez al construir la cortesía
    cortesia = CortesiaPorDominio(
        rate_limit_por_defecto=leer_rate_limit_por_dominio(config),
        reloj=reloj.ahora,
        espera=reloj.dormir,
    )
    fuente = FuenteArchivo(tamano_maximo_fuente=10_000, cortesia=cortesia)

    assert len(descargar(respx_mock, fuente, 100)) == 1  # primer turno: sin espera
    assert len(descargar(respx_mock, fuente, 100)) == 1  # mismo dominio: hereda el global
    assert reloj.esperas == [0.5]

    config.valores[CLAVE_RATE_LIMIT_POR_DOMINIO] = "1"  # solo cambia Configuracion
    # al rearmar (reinicio), la cortesía nueva lee el valor vigente de la tabla
    rearriba = FuenteArchivo(
        tamano_maximo_fuente=10_000,
        cortesia=CortesiaPorDominio(
            rate_limit_por_defecto=leer_rate_limit_por_dominio(config),
            reloj=reloj.ahora,
            espera=reloj.dormir,
        ),
    )
    assert len(descargar(respx_mock, rearriba, 100)) == 1  # reinicio: primer turno
    assert len(descargar(respx_mock, rearriba, 100)) == 1
    assert reloj.esperas == [0.5, 1.0]  # ahora el intervalo heredado es de 1 segundo


class RelojCortesia:
    """Monótono falso para la cortesía: dormir avanza el tiempo, sin demoras reales."""

    def __init__(self) -> None:
        self.momento = 0.0
        self.esperas: list[float] = []

    def ahora(self) -> float:
        return self.momento

    def dormir(self, segundos: float) -> None:
        self.esperas.append(segundos)
        self.momento += segundos


# -- reintentos y backoff: la política común acotada (B51, P09)


@pytest.mark.parametrize("valor, esperado", [(0, 0), ("0", 0), (2, 2), ("12", 12)])
def test_acepta_reintentos_cero_y_entero_canonico(valor, esperado):
    assert entero_no_negativo(CLAVE_REINTENTOS_DEFECTO, valor) == esperado


@pytest.mark.parametrize(
    "valor",
    [None, True, False, -1, "-1", 1.5, "1.0", "1h", "", " 1", "٦٠", []],
)
def test_rechaza_reintentos_booleanos_negativos_y_no_canonicos(valor):
    with pytest.raises(ErrorConfiguracion, match=CLAVE_REINTENTOS_DEFECTO):
        entero_no_negativo(CLAVE_REINTENTOS_DEFECTO, valor)


def test_leer_reintentos_defecto_exige_la_clave_nominandola():
    assert leer_reintentos_defecto(ConfiguracionEnMemoria(reintentos_default="2")) == 2
    assert leer_reintentos_defecto(ConfiguracionEnMemoria(reintentos_default="0")) == 0
    with pytest.raises(ErrorConfiguracion, match=CLAVE_REINTENTOS_DEFECTO):
        leer_reintentos_defecto(ConfiguracionEnMemoria())


@pytest.mark.parametrize(
    ("leer", "clave"),
    [
        (leer_reintento_base, CLAVE_REINTENTO_BASE),
        (leer_reintento_tope, CLAVE_REINTENTO_TOPE),
        (leer_reintento_presupuesto, CLAVE_REINTENTO_PRESUPUESTO),
    ],
)
def test_las_duraciones_del_backoff_son_numeros_positivos_en_segundos(leer, clave):
    assert leer(ConfiguracionEnMemoria(**{clave: "0.5"})) == 0.5
    assert leer(ConfiguracionEnMemoria(**{clave: 2})) == 2.0
    for valor in (None, True, False, 0, "0", -1, "1h", float("nan"), float("inf")):
        with pytest.raises(ErrorConfiguracion, match=clave):
            leer(ConfiguracionEnMemoria(**{clave: valor}))
