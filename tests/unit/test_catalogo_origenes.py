# Reglas puras del puerto de orígenes (B23; salud de B53): sin SQL ni HTTP, deterministas.

from dataclasses import FrozenInstanceError
from datetime import UTC, datetime, timedelta

import pytest
from hypothesis import assume, given
from hypothesis import strategies as st

from ingesta.catalogo import (
    ESTADOS_SALUD,
    PREFIJO_ERROR_ESTRUCTURA,
    ErrorAltaOrigen,
    SaludOrigen,
    cadencia_segundos,
    calcular_estado_origen,
    calcular_salud,
    detalle_error_seguro,
    es_error_estructural,
    validar_configuracion_extraccion,
)

T0 = datetime(2026, 1, 1, tzinfo=UTC)


def test_configuracion_vacia_o_solo_espacios_es_objeto_vacio():
    assert validar_configuracion_extraccion("") == {}
    assert validar_configuracion_extraccion("   ") == {}
    assert validar_configuracion_extraccion(None) == {}


def test_configuracion_json_valido_se_conserva_intacta():
    assert validar_configuracion_extraccion('{"a": 1, "b": [1, 2]}') == {"a": 1, "b": [1, 2]}


def test_configuracion_json_invalido_falla_antes_de_nada():
    with pytest.raises(ErrorAltaOrigen) as capturada:
        validar_configuracion_extraccion("{no-es-json")
    assert capturada.value.codigo == "alta_error_configuracion_json_invalido"
    assert "detalle" in capturada.value.parametros  # diagnóstico técnico de la librería json


@pytest.mark.parametrize("valor", ["[1, 2, 3]", "42", '"texto"', "null"])
def test_configuracion_que_no_es_un_objeto_falla(valor):
    with pytest.raises(ErrorAltaOrigen) as capturada:
        validar_configuracion_extraccion(valor)
    assert capturada.value.codigo == "alta_error_configuracion_no_objeto"
    assert capturada.value.parametros == {}


def test_los_errores_son_estructurados_sin_texto_visible_ni_de_idioma():
    """Criterio 8 de B23: el error lleva un código estable, no una frase ya compuesta.

    Ni `catalogo` ni `almacenamiento` conocen idiomas: los códigos son claves de los
    catálogos i18n (su existencia allí se comprueba en `tests/unit/test_i18n.py`) y la
    web es quien resuelve el texto en el idioma de la sesión.
    """
    with pytest.raises(ErrorAltaOrigen) as capturada:
        validar_configuracion_extraccion("[1]")
    codigo = capturada.value.codigo
    assert codigo == codigo.lower() and " " not in codigo
    assert all(" " not in clave for clave in capturada.value.parametros)


def test_estado_sin_ejecuciones_es_nunca_ejecutado():
    estado = calcular_estado_origen(
        programacion_activa=False, frecuencia=None, resultado_ultima_ejecucion=None
    )
    assert estado == "nunca_ejecutado"


@pytest.mark.parametrize(
    ("resultado", "esperado"),
    [
        ("ok_sin_cambios", "ok"),
        ("ok_con_cambios", "ok_con_cambios"),
        ("error", "error"),
    ],
)
def test_estado_traduce_el_resultado_de_la_ultima_ejecucion_completada(resultado, esperado):
    estado = calcular_estado_origen(
        programacion_activa=False, frecuencia=None, resultado_ultima_ejecucion=resultado
    )
    assert estado == esperado


def test_un_origen_con_frecuencia_e_inactivo_esta_pausado_pase_lo_que_pase():
    estado = calcular_estado_origen(
        programacion_activa=False, frecuencia="600", resultado_ultima_ejecucion="ok_con_cambios"
    )
    assert estado == "pausado"


def test_un_origen_con_frecuencia_y_activo_no_esta_pausado():
    estado = calcular_estado_origen(
        programacion_activa=True, frecuencia="600", resultado_ultima_ejecucion=None
    )
    assert estado == "nunca_ejecutado"


# -- salud persistente (B53, criterios 1-3): cálculo puro con reloj inyectable ------------


def _salud(
    *,
    ahora=T0 + timedelta(seconds=10),
    programacion_activa=False,
    frecuencia=None,
    creado_en=T0,
    umbral_retraso=300,
    proxima_ejecucion=None,
    iniciada=None,
    terminada=None,
    resultado=None,
    detalle_error=None,
):
    return calcular_salud(
        origen_id="o1",
        programacion_activa=programacion_activa,
        frecuencia=frecuencia,
        creado_en=creado_en,
        ahora=ahora,
        umbral_retraso=umbral_retraso,
        proxima_ejecucion=proxima_ejecucion,
        iniciada=iniciada,
        terminada=terminada,
        resultado=resultado,
        detalle_error=detalle_error,
    )


def test_estados_salud_son_los_del_listado_mas_retrasado():
    assert ESTADOS_SALUD == (
        "nunca_ejecutado",
        "ok",
        "ok_con_cambios",
        "error",
        "pausado",
        "retrasado",
    )


def test_salud_sin_ejecuciones_y_dentro_de_cadencia_es_nunca_ejecutado():
    """La ausencia de ejecuciones nunca equivale a éxito (criterio 1 de B53)."""
    salud = _salud(
        programacion_activa=True,
        frecuencia="600",
        ahora=T0 + timedelta(seconds=800),  # cadencia 600 + umbral 300: aún no vence
    )
    assert salud.estado == "nunca_ejecutado"
    assert salud.referencia == T0  # la base del retraso es el alta, no hay ejecuciones
    assert salud.retraso_segundos == 800
    assert salud.cadencia_segundos == 600
    assert salud.frecuencia == "600"
    assert salud.iniciada is salud.terminada is salud.resultado is salud.detalle_error is None


def test_salud_sin_ejecuciones_pasada_la_cadencia_mas_umbral_es_retrasada():
    """D1: nunca ejecutado + cadencia vencida (creado_en de referencia) es retrasado."""
    salud = _salud(
        programacion_activa=True,
        frecuencia="600",
        ahora=T0 + timedelta(seconds=901),  # un segundo más que 600 + 300
    )
    assert salud.estado == "retrasado"


def test_igualar_el_limite_de_retraso_no_es_retraso_un_segundo_mas_si():
    for delta, esperado in ((900, "nunca_ejecutado"), (901, "retrasado")):
        salud = _salud(
            programacion_activa=True,
            frecuencia="600",
            umbral_retraso=300,
            ahora=T0 + timedelta(seconds=delta),
        )
        assert salud.estado == esperado, delta


def test_el_retraso_se_mide_desde_el_inicio_de_la_ultima_completada():
    """D1: la referencia es la `iniciada` de la última completada, como mide el scheduler."""
    salud = _salud(
        programacion_activa=True,
        frecuencia="3600",
        iniciada=T0 + timedelta(seconds=30),
        terminada=T0 + timedelta(seconds=90),
        resultado="ok_sin_cambios",
        ahora=T0 + timedelta(seconds=3900),  # desde iniciada: 3870 < 3600 + 300
    )
    assert salud.estado == "ok"
    assert salud.referencia == T0 + timedelta(seconds=30)
    assert salud.retraso_segundos == 3870


# -- base temporal correcta del retraso (B60, criterio 2): el intervalo vigente ----------


def test_la_proxima_ejecucion_deriva_la_referencia_del_intervalo_vigente():
    """La referencia es la evidencia más reciente: con el trabajo acreditando una
    programación posterior, la base es ``proxima_ejecucion - cadencia`` y no retrocede
    hasta la última ejecución completada ni ``creado_en`` (falso retrasado del hallazgo 1
    de B53)."""
    proxima = T0 + timedelta(seconds=700)  # intervalo vigente: arrancó en T0+100
    salud = _salud(
        programacion_activa=True,
        frecuencia="600",
        iniciada=T0,  # una ejecución vieja: sin B60, la base sería esta
        terminada=T0 + timedelta(seconds=5),
        resultado="ok_sin_cambios",
        proxima_ejecucion=proxima,
        ahora=T0 + timedelta(seconds=1000),  # desde el intervalo vigente: 900 ≤ 600+300
    )
    assert salud.referencia == T0 + timedelta(seconds=100)
    assert salud.retraso_segundos == 900
    assert salud.estado == "ok"  # igualar el límite de retraso no es retraso


def test_reactivada_tras_pausa_larga_no_aparece_retrasada():
    """Reactivar tras una pausa superior a ``cadencia + umbral`` reemplaza el trabajo
    desde ahora: la referencia es el intervalo vigente, no la última ejecución."""
    reactivacion = T0 + timedelta(seconds=100000)
    salud = _salud(
        programacion_activa=True,
        frecuencia="600",
        creado_en=T0,
        iniciada=T0,  # la última completada es anterior a la pausa entera
        terminada=T0 + timedelta(seconds=5),
        resultado="error",
        proxima_ejecucion=reactivacion + timedelta(seconds=600),
        ahora=reactivacion + timedelta(seconds=10),
    )
    assert salud.referencia == reactivacion
    assert salud.estado == "error"  # su resultado íntegro; sin falso retraso


def test_activacion_tardia_de_origen_creado_en_pausa_sigue_nunca_ejecutado():
    """Activar tarde un origen creado en pausa no hereda ``creado_en``: la base es el
    intervalo vigente y el estado permanece ``nunca_ejecutado`` —no ``retrasado``—
    hasta que venza la nueva ejecución esperada más el umbral."""
    activacion = T0 + timedelta(seconds=100000)
    salud = _salud(
        programacion_activa=True,
        frecuencia="600",
        creado_en=T0,
        proxima_ejecucion=activacion + timedelta(seconds=600),
        ahora=activacion + timedelta(seconds=10),
    )
    assert salud.estado == "nunca_ejecutado"
    assert salud.referencia == activacion
    # venida la nueva ejecución esperada más el umbral, sí es retraso (un segundo más)
    vencida = _salud(
        programacion_activa=True,
        frecuencia="600",
        creado_en=T0,
        proxima_ejecucion=activacion + timedelta(seconds=600),
        ahora=activacion + timedelta(seconds=600) + timedelta(seconds=600 + 300 + 1),
    )
    assert vencida.estado == "retrasado"


def test_la_ejecucion_mas_reciente_que_el_intervalo_sigue_siendo_la_referencia():
    """Si la última completada es más fresca que el arranque del intervalo, manda ella
    (la evidencia más reciente), igual que en B53."""
    salud = _salud(
        programacion_activa=True,
        frecuencia="600",
        iniciada=T0 + timedelta(seconds=400),
        terminada=T0 + timedelta(seconds=410),
        resultado="ok_sin_cambios",
        proxima_ejecucion=T0 + timedelta(seconds=500),  # intervalo desde T0-100
        ahora=T0 + timedelta(seconds=500),
    )
    assert salud.referencia == T0 + timedelta(seconds=400)
    assert salud.retraso_segundos == 100


def test_sin_proxima_ejecucion_la_referencia_es_la_de_b53():
    """Trabajo ausente o pausado (``proxima_ejecucion`` None) o callable no inyectado:
    la base sigue siendo la última completada o ``creado_en`` (criterio 3)."""
    salud = _salud(
        programacion_activa=True,
        frecuencia="600",
        iniciada=T0 + timedelta(seconds=30),
        terminada=T0 + timedelta(seconds=35),
        resultado="ok_sin_cambios",
        proxima_ejecucion=None,
        ahora=T0 + timedelta(seconds=1000),
    )
    assert salud.referencia == T0 + timedelta(seconds=30)
    assert salud.retraso_segundos == 970


def test_proxima_ejecucion_ingenua_es_error_de_contrato():
    """Una fecha ingenua no produce una comparación ingenua: se rechaza aquí mismo."""
    with pytest.raises(ValueError, match="consciente"):
        _salud(
            programacion_activa=True,
            frecuencia="600",
            proxima_ejecucion=datetime(2026, 1, 1),  # sin tzinfo
        )


def test_proxima_ejecucion_sin_cadencia_derivada_no_cambia_la_base():
    """Frecuencia no reconciliable: sin cadencia no hay intervalo que derivar ni retraso
    (el programador ya descarta programar ese origen), aunque llegue una próxima."""
    salud = _salud(
        programacion_activa=True,
        frecuencia="6_0",  # no canónica: el programador la descarta
        creado_en=T0,
        proxima_ejecucion=T0 + timedelta(seconds=700),
        ahora=T0 + timedelta(seconds=10_000),
    )
    assert salud.cadencia_segundos is None
    assert salud.referencia == T0
    assert salud.retraso_segundos is None
    assert salud.estado == "nunca_ejecutado"


def test_salud_traduce_el_resultado_de_la_ultima_completada():
    salud = _salud(
        iniciada=T0,
        terminada=T0 + timedelta(seconds=5),
        resultado="ok_con_cambios",
        ahora=T0 + timedelta(seconds=10),
    )
    assert salud.estado == "ok_con_cambios"
    assert (salud.iniciada, salud.terminada, salud.resultado) == (
        T0,
        T0 + timedelta(seconds=5),
        "ok_con_cambios",
    )
    assert salud.retraso_segundos is None  # sin programación activa no hay retraso


def test_salud_retrasada_gana_al_resultado_obsoleto_y_lo_conserva():
    """Lo fresco de un origen activo vencido es que la cadencia no se cumple (D1); el
    último resultado queda íntegro en el DTO para quien presente (B57)."""
    salud = _salud(
        programacion_activa=True,
        frecuencia="600",
        iniciada=T0,
        terminada=T0 + timedelta(seconds=5),
        resultado="error",
        detalle_error="ErrorEstructura: el selector no resolvió ninguna <table>",
        ahora=T0 + timedelta(seconds=1000),
    )
    assert salud.estado == "retrasado"
    assert salud.resultado == "error"
    assert salud.detalle_error.startswith(PREFIJO_ERROR_ESTRUCTURA)
    assert salud.error_estructural is True


def test_pausado_gana_al_retraso_y_no_deriva_retraso():
    """Un origen con frecuencia e inactivo se ve pausado pase lo que pase (criterio 1 de B23)."""
    salud = _salud(
        programacion_activa=False,
        frecuencia="600",
        iniciada=T0,
        terminada=T0 + timedelta(seconds=5),
        resultado="ok_sin_cambios",
        ahora=T0 + timedelta(seconds=100000),
    )
    assert salud.estado == "pausado"
    assert salud.retraso_segundos is None


def test_una_evidencia_sin_resultado_no_cuenta_como_completada():
    """Una ejecución abierta no sustituye ni completa la última evidencia (criterio 1)."""
    salud = _salud(
        iniciada=T0 + timedelta(seconds=60),
        resultado=None,
        detalle_error=None,
        ahora=T0 + timedelta(seconds=70),
    )
    assert salud.estado == "nunca_ejecutado"
    assert (salud.iniciada, salud.terminada, salud.detalle_error) == (None, None, None)
    assert salud.referencia == T0  # sin completada, la base vuelve al alta


@pytest.mark.parametrize(
    "frecuencia", [None, "abc", "0", "-60", "600.5", "+60", " 60", "6_0", "٦٠"]
)
def test_sin_cadencia_no_derivable_no_hay_retraso_ni_estado_retrasado(frecuencia):
    """Solo la forma canónica del programador deriva cadencia (criterio 3 de B57); lo
    que el programador no programaría tampoco se considera vencido aquí."""
    salud = _salud(
        programacion_activa=True,
        frecuencia=frecuencia,
        iniciada=T0,
        terminada=T0 + timedelta(seconds=5),
        resultado="ok_sin_cambios",
        ahora=T0 + timedelta(seconds=10**6),
    )
    assert salud.estado == "ok"
    assert salud.cadencia_segundos is None
    assert salud.retraso_segundos is None


def test_cadencia_segundos_traduce_la_forma_canonica():
    assert cadencia_segundos("60") == 60
    assert cadencia_segundos("600") == 600
    assert cadencia_segundos("3600") == 3600
    assert cadencia_segundos(None) is None
    assert cadencia_segundos("1h") is None


@pytest.mark.parametrize("frecuencia", ["+60", " 60", "6_0", "٦٠"], ids=str)
def test_cadencia_segundos_rechaza_lo_no_canonico_igual_que_el_programador(frecuencia):
    """Criterio 3 de B57: `int()` a pelo aceptaba estos casos que el programador
    (entero_positivo/_DECIMAL) rechaza; la salud no deriva una cadencia que nadie
    programaría (hallazgo 2 de la revisión de B53)."""
    assert cadencia_segundos(frecuencia) is None


def test_un_reloj_atrasado_no_da_retraso_negativo():
    salud = _salud(
        programacion_activa=True,
        frecuencia="600",
        creado_en=T0 + timedelta(seconds=500),  # el alta es posterior al reloj de la consulta
        ahora=T0,
    )
    assert salud.retraso_segundos == 0


def test_la_salud_es_un_registro_inmutable():
    salud = _salud()
    assert isinstance(salud, SaludOrigen)
    with pytest.raises(FrozenInstanceError):
        salud.estado = "ok"  # type: ignore[misc]


@pytest.mark.parametrize(
    ("detalle", "esperado"),
    [
        (None, False),
        ("", False),
        ("entrada vacía: la fuente no devolvió filas; por política no se publica nada", False),
        ("ErrorEstructura: el selector no resolvió ninguna <table>", True),
        ("ErrorEstructura: la cabecera de la tabla tiene columnas duplicadas", True),
        ("xErrorEstructura: pegado delante", False),
        ("fallo previo; luego llegó ErrorEstructura: como subcadena", False),
        ("errorestructura: en minúsculas no es la señal", False),
    ],
)
def test_error_estructural_solo_con_el_prefijo_exacto_al_inicio(detalle, esperado):
    """Contrato de F02 (criterio 3 de B53): por prefijo exacto, nunca por subcadenas."""
    assert es_error_estructural(detalle) is esperado


def test_la_salud_marca_lo_estructural_desde_el_detalle_persistido():
    salud = _salud(resultado="error", detalle_error="ErrorEstructura: tabla ausente")
    assert salud.error_estructural is True
    salud = _salud(resultado="error", detalle_error="RuntimeError: boom")
    assert salud.error_estructural is False
    salud = _salud(resultado="ok_con_cambios")
    assert salud.error_estructural is False


# -- saneado de presentación del último error (B57, criterio 1) ---------------------------


def test_el_detalle_sin_urls_se_presenta_tal_cual():
    """Sin URL no hay nada que sane: la causa queda íntegra, también la estructural."""
    detalle = "ErrorEstructura: el selector no resolvió ninguna <table>"
    assert detalle_error_seguro(detalle) == detalle
    assert detalle_error_seguro(None) is None


def test_el_saneado_quita_credenciales_query_y_fragmento_de_la_url_incrustada():
    """Criterio 1 de B57: toda URL del mensaje —incrustada o no— pierde
    usuario/contraseña, query y fragmento, y el resto del mensaje queda legible."""
    detalle = (
        "ErrorHttp: la API respondió 500 para "
        "https://usuario:secreta@datos.ejemplo.es/api/indicadores?token=secreto&pagina=2#fallo"
    )
    assert detalle_error_seguro(detalle) == (
        "ErrorHttp: la API respondió 500 para https://datos.ejemplo.es/api/indicadores"
    )


def test_el_saneado_conserva_la_url_ya_segura_y_el_puerto_de_la_autoridad():
    """Una URL sin credenciales, query ni fragmento se presenta idéntica; con puerto,
    se conserva junto al host."""
    assert detalle_error_seguro("fallo pidiendo https://datos.ejemplo.es/api") == (
        "fallo pidiendo https://datos.ejemplo.es/api"
    )
    assert detalle_error_seguro("timeout pidiendo https://datos.ejemplo.es:8443/v1: timeout") == (
        "timeout pidiendo https://datos.ejemplo.es:8443/v1: timeout"
    )


def test_el_saneado_trata_todas_las_urls_del_mensaje():
    detalle = (
        "reenvío de https://usuario:secreta@datos.ejemplo.es/a?token=secreto hacia "
        "https://otro.ejemplo.es/b#ancla"
    )
    assert detalle_error_seguro(detalle) == (
        "reenvío de https://datos.ejemplo.es/a hacia https://otro.ejemplo.es/b"
    )


def test_el_saneado_no_explica_la_causa_en_ningun_idioma_solo_quita_lo_sensible():
    """La causa legible se conserva tal cual se persistió (los mensajes de `fuentes` son
    técnicos): el idioma lo pone el catálogo i18n alrededor, no el saneado."""
    detalle = "timeout pidiendo https://usuario:secreta@datos.ejemplo.es/x: se agotó la espera"
    assert detalle_error_seguro(detalle) == (
        "timeout pidiendo https://datos.ejemplo.es/x: se agotó la espera"
    )


@pytest.mark.parametrize(
    ("detalle", "esperado"),
    [
        # los tres casos reproducidos en la ronda 1 (hallazgo 1): comilla simple legal
        # en la query, query partida por un blanco sin codificar y ángulos en la query
        (
            "la API respondió 500 para https://h.es/a?x='y'&token=secreto",
            "la API respondió 500 para https://h.es/a",
        ),
        (
            "la API respondió 500 para https://h.es/a?q=a b&token=secreto",
            "la API respondió 500 para https://h.es/a",
        ),
        (
            "la API respondió 500 para https://h.es/a?token=<x>…",
            "la API respondió 500 para https://h.es/a",
        ),
        # variantes: varias URLs en el mensaje, esquema en mayúsculas y con puerto
        (
            "reenvío de https://usuario:secreta@h.es/a?token=secreto hacia "
            "https://otro.ejemplo.es/b?x=secreto#fallo",
            "reenvío de https://h.es/a hacia https://otro.ejemplo.es/b",
        ),
        (
            "la API respondió 500 para HTTPS://USUARIO:SECRETO@H.ES/A?TOKEN=SECRETO",
            "la API respondió 500 para https://h.es/A",
        ),
        (
            "timeout pidiendo https://h.es:8443/a?token=secreto&x=1",
            "timeout pidiendo https://h.es:8443/a",
        ),
        # ronda 2, hallazgo 8: comillas y ángulos en la RUTA (la clave OData entre
        # comillas que httpx no codifica, una `config.url` cruda) y una contraseña con
        # comilla en el userinfo ya no cortan la URL antes del `?`: la URL es todo lo
        # que va del esquema al siguiente blanco
        (
            "500 para https://h.es/odata/Productos('abc')?$filter=x&token=secreto",
            "500 para https://h.es/odata/Productos('abc')",
        ),
        ("https://h.es/a'b?token=secreto", "https://h.es/a'b"),
        ('https://h.es/a"b?token=secreto', 'https://h.es/a"b'),
        ("https://h.es/a<b>?token=secreto", "https://h.es/a<b>"),
        (
            "con credenciales https://us:pa'ss@h.es/a y sigue",
            "con credenciales https://h.es/a y sigue",
        ),
        # ronda 4, hallazgo 11: la contraseña donde iría el puerto hace saltar el
        # ValueError de urlsplit y el fallback ya no devuelve la autoridad cruda —
        # ni con '/', '?' o '#' dentro del userinfo, ni con un «＠» (U+FF20) que
        # NFKC normaliza a '@': lo que no se puede validar se oculta
        ("https://usuario:secreto/1@h.es/a", "https://usuario/1@h.es/a"),
        ("https://usuario:secreto#1@h.es/a", "https://usuario/"),
        ("https://usuario:secreto?1@h.es/a", "https://usuario/"),
        ("https://u:secreto＠h.es/a", "https://h.es/a"),
    ],
)
def test_la_query_se_descarta_hasta_el_blanco_aun_con_comillas_angulos_o_blancos(detalle, esperado):
    """Hallazgos 1 y 8 de B57: la URL se toma entera, del esquema al siguiente blanco
    (Unicode: también NBSP o salto) — ningún carácter de la ruta, la query o las
    credenciales la corta —, y detectado `?` o `#` se descarta TODO hasta ese blanco,
    también si la query se partió en un blanco sin codificar; ni `token` ni `secreto`
    aparecen en ningún caso."""
    resultado = detalle_error_seguro(detalle)
    assert resultado == esperado
    assert "token" not in resultado and "secreto" not in resultado


def test_limite_documentado_query_con_blanco_sin_codificar_sin_forma_de_parametro():
    """Hallazgo 9 (ronda 2): lo que sigue a un blanco dentro de la URL sin `=` ni `&`
    queda a la vista — la primera parte del valor sí se elimina —; solo ocurre
    interpolando `config.url` cruda, porque httpx codifica el blanco antes de pedir."""
    assert detalle_error_seguro("fallo pidiendo https://h.es/a?token=sec reto fin") == (
        "fallo pidiendo https://h.es/a reto fin"
    )


# Cualquier carácter imprimible no blanco (los mismos que admite `\S` en la detección):
# comillas, ángulos, llaves, `%`, impostores Unicode de '/' o '@'… en la ruta o el
# userinfo.
_CARACTER_NO_BLANCO = st.characters(exclude_categories=("Cc", "Cs", "Zs", "Zl", "Zp"))

# La contraseña además con '/', '?', '#' y '＠' forzados (hallazgo 11, ronda 3): son los
# que rompen el parseo de la autoridad o la parten. El '/' sin codificar queda fuera de
# la parte aleatoria: es exactamente la nota 5 / 11(b) que el PO pospuso (lo que va tras
# ese '/' se trata como camino); el caso forzado «secreto/1» sí se comprueba entero.
_CARACTER_SIN_BARRA = st.characters(
    exclude_categories=("Cc", "Cs", "Zs", "Zl", "Zp"), exclude_characters="/"
)
_CONTRASENA_FORZADA = ("secreto/1", "secreto?1", "secreto#1", "secreto＠1")


@given(
    prefijo=st.text(min_size=1, max_size=30),
    usuario=st.sampled_from(("u", "us", "usuario")),
    contrasena=st.one_of(
        st.text(_CARACTER_SIN_BARRA, min_size=4, max_size=16),
        st.sampled_from(_CONTRASENA_FORZADA),
    ),
    ruta=st.text(_CARACTER_NO_BLANCO, max_size=20),
    secreto=st.text(_CARACTER_NO_BLANCO, min_size=4, max_size=16),
    ancla=st.one_of(st.none(), st.text(_CARACTER_NO_BLANCO, min_size=1, max_size=8)),
    sufijo=st.text(min_size=1, max_size=30),
    sin_credenciales=st.booleans(),
)
def test_ninguna_ruta_ni_credencial_arbitrarias_dejan_ver_ninguno_de_los_secretos(
    prefijo, usuario, contrasena, ruta, secreto, ancla, sufijo, sin_credenciales
):
    """Hallazgos 8 (ronda 3) y 11 (ronda 4) de B57, por propiedades: la URL es todo lo
    que va del esquema al siguiente blanco, caiga lo que caiga en la ruta o en el
    userinfo, así que ni el secreto de la query NI LA CONTRASEÑA sobreviven al saneado
    — también cuando la contraseña rompe el parseo con '?', '#' o '＠' — y el texto que
    rodea a la URL sigue encabezando el mensaje. La contraseña con «/» sin codificar es
    la excepción que el PO pospuso (nota 5 / 11(b)): la parte aleatoria no la genera y
    el caso forzado «secreto/1» sí se comprueba entero. Si esto falla, se corrige la
    regla, no la propiedad."""
    assume("://" not in prefijo and "://" not in sufijo)  # sin otras URLs que sanear
    rodean = (prefijo, usuario, ruta, sufijo) + ((ancla,) if ancla else ())
    assume(all(contrasena not in trozo and secreto not in trozo for trozo in rodean if trozo))
    assume(contrasena != "h.es" and secreto != "h.es" and contrasena not in secreto)
    credenciales = "" if sin_credenciales else f"{usuario}:{contrasena}@"
    fragmento = f"#{ancla}" if ancla else ""
    detalle = f"{prefijo} https://{credenciales}h.es{ruta}?token={secreto}{fragmento} {sufijo}"
    presentado = detalle_error_seguro(detalle)
    assert secreto not in presentado
    assert contrasena not in presentado
    assert presentado.startswith(prefijo)
