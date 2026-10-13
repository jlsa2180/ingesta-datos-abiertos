# B50 (ronda 2): la clave de dominio de la cortesía se NORMALIZA — variantes de la
# misma URL (mayúsculas, puerto explícito, usuario@) comparten turno. B51: la política
# común de reintentos acotados (_reintentos) sobre esa cortesía. B52: ErrorEstructura
# queda en la lista de no transitorios: la política no reintenta la categoría estable.
# Sin red ni sueño: solo módulos privados de fuentes con reloj y espera falsos.

import pytest

from ingesta.fuentes._config import (
    ErrorConfiguracion,
    ErrorHttp,
    ErrorRed,
    ErrorRespuesta,
)
from ingesta.fuentes._config_archivo import ErrorTamano
from ingesta.fuentes._config_tabla_html import ErrorEstructura, ErrorRobots
from ingesta.fuentes._cortesia import CortesiaPorDominio, dominio_de
from ingesta.fuentes._reintentos import (
    PoliticaReintentos,
    es_transitorio,
    reintentos_de,
    retry_after_segundos,
)

URL = "https://datos.ejemplo.es/datos.json"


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


# -- B51: la política común de reintentos acotados, sin red ni sueño


def _politica(reloj: RelojFalso, **valores) -> PoliticaReintentos:
    """Una política de pruebas sobre la cortesía del reloj falso, con valores por defecto."""
    cortesia = CortesiaPorDominio(
        rate_limit_por_defecto=valores.pop("rate_limit", 1),  # el global sembrado por B50
        reloj=reloj.ahora,
        espera=reloj.dormir,
    )
    valores.setdefault("base_segundos", 0.5)
    valores.setdefault("tope_segundos", 10.0)
    valores.setdefault("presupuesto_segundos", 60.0)
    valores.setdefault("reintentos_defecto", 2)
    return PoliticaReintentos(cortesia=cortesia, espera=reloj.dormir, **valores)


@pytest.mark.parametrize(
    "error",
    [
        ErrorRed("timeout pidiendo la URL"),
        ErrorRed("fallo de red pidiendo la URL"),
        ErrorHttp("demasiadas peticiones", estado=429),
        ErrorHttp("error interno", estado=500),
        ErrorHttp("puerta de enlace mala", estado=502),
        ErrorHttp("servicio no disponible", estado=503),
    ],
)
def test_solo_timeout_conexion_y_429_5xx_son_transitorios(error):
    assert es_transitorio(error)


@pytest.mark.parametrize(
    "error",
    [
        ErrorHttp("no encontrado", estado=404),
        ErrorHttp("prohibido", estado=403),
        ErrorHttp("la API respondió un estado"),  # sin estado no se sabe si pedir calma
        ErrorRespuesta("estructura inválida"),
        ErrorEstructura("la tabla cambió de estructura"),  # B52: categoría estable, no transitoria
        ErrorConfiguracion("configuración inválida"),
        ErrorTamano("archivo demasiado grande"),
        ErrorRobots("robots.txt no permite la ruta"),
    ],
)
def test_lo_demas_falla_en_el_primer_intento(error):
    assert not es_transitorio(error)


@pytest.mark.parametrize(
    ("estado", "texto", "esperado"),
    [(429, "30", 30.0), (503, "7", 7.0), (429, "0", 0.0)],
)
def test_un_retry_after_canonico_en_429_o_503_da_segundos(estado, texto, esperado):
    assert retry_after_segundos(ErrorHttp("x", estado=estado, retry_after=texto)) == esperado


@pytest.mark.parametrize(
    ("estado", "texto"),
    [
        (429, None),
        (429, "pronto"),
        (429, "1.5"),
        (429, "1e2"),
        (429, " 30"),
        (500, "30"),
        (404, "30"),
    ],
)
def test_un_retry_after_no_canonico_o_en_otro_estado_no_se_negocia(estado, texto):
    assert retry_after_segundos(ErrorHttp("x", estado=estado, retry_after=texto)) is None


def test_los_reintentos_del_origen_mandan_sobre_el_global():
    assert reintentos_de(None, 2) == 2
    assert reintentos_de({}, 2) == 2
    assert reintentos_de({"reintentos": 3}, 2) == 3
    assert reintentos_de({"reintentos": 0}, 2) == 0  # cero: válido y manda


@pytest.mark.parametrize("valor", [True, -1, 2.0, "2"])
def test_un_reintentos_del_origen_invalido_falla_antes_del_primer_http(valor):
    reloj = RelojFalso()
    politica = _politica(reloj)
    peticiones: list[int] = []

    def accion():
        peticiones.append(1)
        return "dato"

    with pytest.raises(ErrorConfiguracion, match="cortesia.reintentos"):
        politica.ejecutar(accion, url=URL, cortesia={"reintentos": valor})
    assert peticiones == []  # ni una petición ni un turno reservado
    assert reloj.esperas == []


def test_reintenta_los_transitorios_con_turno_y_backoff_acotados():
    reloj = RelojFalso()
    politica = _politica(reloj)
    intentos: list[int] = []

    def accion():
        intentos.append(1)
        if len(intentos) < 3:
            raise ErrorRed(f"fallo de red pidiendo {URL}")
        return "dato"

    assert politica.ejecutar(accion, url=URL) == "dato"
    assert len(intentos) == 3  # el primer intento y los dos reintentos adicionales
    # con el global sembrado por B50 (1 petición/s) y base 0,5 s: el segundo intento
    # solo debe el resto del turno (la mitad del intervalo la cubrió el backoff) y el
    # tercero cae ya fuera del intervalo de su antecesor
    assert reloj.esperas == [0.5, 0.5, 1.0]
    assert reloj.momento == pytest.approx(2.0)  # tiempo total: cortesía + backoff


def test_agotados_los_reintentos_eleva_el_ultimo_error_tras_el_ultimo_intento():
    reloj = RelojFalso()
    politica = _politica(reloj, reintentos_defecto=2)
    intentos: list[int] = []

    def accion():
        intentos.append(1)
        raise ErrorRed(f"fallo de red pidiendo {URL}")

    with pytest.raises(ErrorRed):
        politica.ejecutar(accion, url=URL)
    assert len(intentos) == 3
    # backoff tras los dos primeros fallos y, en medio, el resto del turno de cortesía
    # que el primer backoff (0,5 s) no agotó del intervalo global (1 s)
    assert reloj.esperas == [0.5, 0.5, 1.0]


@pytest.mark.parametrize(
    "error",
    [
        ErrorHttp("no encontrado", estado=404),
        ErrorRespuesta("estructura inválida"),
        ErrorTamano("archivo demasiado grande"),
        ErrorRobots("robots.txt no permite la ruta"),
    ],
)
def test_lo_no_transitorio_falla_en_el_primer_intento(error):
    reloj = RelojFalso()
    politica = _politica(reloj)
    intentos: list[int] = []

    def accion():
        intentos.append(1)
        raise error

    with pytest.raises(type(error)):
        politica.ejecutar(accion, url=URL)
    assert len(intentos) == 1
    assert reloj.esperas == []


def test_con_cero_reintentos_del_origen_tambien_sale_en_el_primer_intento():
    reloj = RelojFalso()
    politica = _politica(reloj)  # el global sería 2
    intentos: list[int] = []

    def accion():
        intentos.append(1)
        raise ErrorHttp("demasiadas peticiones", estado=429, retry_after="30")

    with pytest.raises(ErrorHttp):
        politica.ejecutar(accion, url=URL, cortesia={"reintentos": 0})
    assert len(intentos) == 1
    assert reloj.esperas == []


def test_con_el_global_a_cero_tambien_sale_en_el_primer_intento():
    reloj = RelojFalso()
    politica = _politica(reloj, reintentos_defecto=0)
    intentos: list[int] = []

    def accion():
        intentos.append(1)
        raise ErrorRed(f"fallo de red pidiendo {URL}")

    with pytest.raises(ErrorRed):
        politica.ejecutar(accion, url=URL)
    assert len(intentos) == 1
    assert reloj.esperas == []


def test_el_global_heredado_se_valida_al_construir_la_politica():
    reloj = RelojFalso()
    cortesia = CortesiaPorDominio(reloj=reloj.ahora, espera=reloj.dormir)

    with pytest.raises(ErrorConfiguracion, match="reintentos_default"):
        PoliticaReintentos(
            cortesia=cortesia,
            base_segundos=0.5,
            tope_segundos=10.0,
            presupuesto_segundos=60.0,
            reintentos_defecto=True,  # un booleano no es un recuento
        )


@pytest.mark.parametrize(
    ("campo", "valor"),
    [
        # con base 0 o negativa el backoff no crece: la serie acotada por el tope
        # no terminaría de calcularse (0·2 = 0, un negativo se aleja hacia −inf)
        ("base_segundos", 0),
        ("base_segundos", -0.5),
        # no finito: no es un lapso razonable (NFR6)
        ("base_segundos", float("inf")),
        ("base_segundos", float("nan")),
        # sin tope positivo y finito no hay acotación posible
        ("tope_segundos", 0),
        ("tope_segundos", -1.0),
        ("tope_segundos", float("inf")),
    ],
)
def test_base_y_tope_del_backoff_se_validan_al_construir_la_politica(campo, valor):
    reloj = RelojFalso()
    cortesia = CortesiaPorDominio(reloj=reloj.ahora, espera=reloj.dormir)
    valores = {"base_segundos": 0.5, "tope_segundos": 10.0}
    valores[campo] = valor

    with pytest.raises(ErrorConfiguracion, match=f"reintento_{campo}"):
        PoliticaReintentos(
            cortesia=cortesia,
            presupuesto_segundos=60.0,
            reintentos_defecto=2,
            **valores,
        )


def test_un_retry_after_valido_sustituye_al_backoff_sin_superar_el_tope():
    reloj = RelojFalso()
    politica = _politica(reloj, tope_segundos=10.0)
    intentos: list[int] = []

    def accion():
        intentos.append(1)
        if len(intentos) == 1:
            raise ErrorHttp("demasiadas peticiones", estado=429, retry_after="30")
        return "dato"

    assert politica.ejecutar(accion, url=URL) == "dato"
    assert len(intentos) == 2
    assert reloj.esperas == [10.0]  # pide 30, manda el tope: sin sumarle el backoff
    assert reloj.momento == pytest.approx(10.0)


def test_un_retry_after_valido_en_503_se_respeta_debajo_del_tope():
    reloj = RelojFalso()
    politica = _politica(reloj, tope_segundos=10.0)
    intentos: list[int] = []

    def accion():
        intentos.append(1)
        if len(intentos) == 1:
            raise ErrorHttp("servicio no disponible", estado=503, retry_after="7")
        return "dato"

    assert politica.ejecutar(accion, url=URL) == "dato"
    assert reloj.esperas == [7.0]


@pytest.mark.parametrize(
    "error",
    [
        ErrorHttp("demasiadas peticiones", estado=429, retry_after="pronto"),
        ErrorHttp("demasiadas peticiones", estado=429, retry_after="1.5"),
        ErrorHttp("demasiadas peticiones", estado=429),
        ErrorHttp("error interno", estado=500, retry_after="30"),
    ],
)
def test_un_retry_after_no_negociable_cae_al_backoff(error):
    reloj = RelojFalso()
    politica = _politica(reloj)
    intentos: list[int] = []

    def accion():
        intentos.append(1)
        if len(intentos) == 1:
            raise error
        return "dato"

    assert politica.ejecutar(accion, url=URL) == "dato"
    # la base (no el Retry-After) y, después, el resto del turno de cortesía global
    assert reloj.esperas == [0.5, 0.5]


def test_el_backoff_exponencial_se_acota_por_el_tope():
    reloj = RelojFalso()
    politica = _politica(reloj, base_segundos=2.0, tope_segundos=3.0, reintentos_defecto=3)

    def accion():
        raise ErrorRed(f"fallo de red pidiendo {URL}")

    with pytest.raises(ErrorRed):
        politica.ejecutar(accion, url=URL)
    assert reloj.esperas == [2.0, 3.0, 3.0]  # 2 · 4→3 · 8→3: nunca por encima del tope


def test_el_presupuesto_acota_la_suma_de_esperas_sin_cambiar_los_intentos():
    reloj = RelojFalso()
    politica = _politica(reloj, base_segundos=2.0, tope_segundos=100.0, presupuesto_segundos=3.0)
    intentos: list[int] = []

    def accion():
        intentos.append(1)
        raise ErrorRed(f"fallo de red pidiendo {URL}")

    with pytest.raises(ErrorRed):
        politica.ejecutar(accion, url=URL)  # reintentos_defecto=2: tres intentos
    assert len(intentos) == 3
    assert reloj.esperas == [2.0, 1.0]  # lo que resta de presupuesto acota el segundo
    assert reloj.momento == pytest.approx(3.0)  # la suma no pasa del presupuesto


# -- B56: integración — guarda del exponente y presupuesto frente a cortesía


def test_el_backoff_aguenta_un_recuento_extremo_sin_desbordar():
    """Criterio 4 de B56: cualquier recuento válido de reintentos, incluso > 1023,
    no lanza ``OverflowError`` y las esperas siguen limitadas por tope y presupuesto."""
    reloj = RelojFalso()
    politica = _politica(
        reloj,
        rate_limit=None,  # sin turnos de cortesía: las esperas son solo de reintento
        base_segundos=2.0,
        tope_segundos=8.0,
        presupuesto_segundos=20.0,
        reintentos_defecto=2000,
    )
    intentos: list[int] = []

    def accion():
        intentos.append(1)
        raise ErrorRed(f"fallo de red pidiendo {URL}")

    with pytest.raises(ErrorRed):
        politica.ejecutar(accion, url=URL)
    # cuántos intentos hay lo decide solo la configuración: el primero y los 2000
    assert len(intentos) == 2001
    assert max(reloj.esperas) <= 8.0  # nunca por encima del tope
    assert sum(reloj.esperas) == pytest.approx(20.0)  # la suma, en el presupuesto
    assert reloj.esperas == [2.0, 4.0, 8.0, 6.0]  # 2·4·8 y lo que resta (20 − 14)


def test_agotar_el_presupuesto_no_elimina_los_turnos_de_cortesia():
    """Criterio 5 de B56: el presupuesto acota la SUMA de esperas de reintento; los
    turnos de cortesía siguen esperando su intervalo con el presupuesto ya a cero."""
    reloj = RelojFalso()
    politica = _politica(
        reloj,
        rate_limit=2,  # intervalo de cortesía de 0,5 s
        base_segundos=2.0,
        tope_segundos=100.0,
        presupuesto_segundos=3.0,
        reintentos_defecto=3,
    )
    intentos: list[int] = []

    def accion():
        intentos.append(1)
        raise ErrorRed(f"fallo de red pidiendo {URL}")

    with pytest.raises(ErrorRed):
        politica.ejecutar(accion, url=URL)
    assert len(intentos) == 4
    # backoff 2 + lo que resta (1) agotan el presupuesto; el tercer reintento ya no
    # espera nada de backoff… y aun así el cuarto intento espera su TURNO de
    # cortesía (0,5 s tras el turno anterior): el presupuesto no limita el tiempo
    # total de la ejecución, que incluye cortesía, duración y procesamiento
    assert reloj.esperas == [2.0, 1.0, 0.5]
