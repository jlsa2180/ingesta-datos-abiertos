# P05: es/en tienen exactamente las mismas claves, la resolución de idioma es determinista
# con fallback documentado y ninguna plantilla web deja un texto visible en duro.

import re
from pathlib import Path

import pytest

from ingesta.config.i18n import (
    IDIOMA_POR_DEFECTO,
    ErrorTextoNoTraducido,
    catalogo,
    en,
    es,
    resolver_idioma,
    texto,
)

_PLANTILLAS = Path(__file__).parents[2] / "src" / "ingesta" / "web" / "plantillas"
# ``t("clave")`` o ``t("prefijo" + variable)``: el segundo caso no puede compararse contra
# el catálogo estáticamente, así que solo se exige que la clave use un prefijo conocido.
_LLAMADA_T_LITERAL = re.compile(r't\(\s*"([a-z_]+)"\s*\)')
_LLAMADA_T_CONCATENADA = re.compile(r't\(\s*"([a-z_]+_)"\s*\+')
_PREFIJOS_DINAMICOS_VALIDOS = ("tipo_", "destino_", "estado_", "categoria_")


def test_es_y_en_tienen_exactamente_las_mismas_claves():
    assert set(es.TEXTOS) == set(en.TEXTOS)


def test_ningun_texto_esta_vacio():
    for idioma, modulo in (("es", es), ("en", en)):
        for clave, valor in modulo.TEXTOS.items():
            assert valor.strip(), f"{idioma}.{clave} está vacío"


def test_catalogo_devuelve_el_diccionario_del_idioma():
    assert catalogo("es") is es.TEXTOS
    assert catalogo("en") is en.TEXTOS


def test_catalogo_de_idioma_no_soportado_falla_explicando_cual():
    with pytest.raises(ErrorTextoNoTraducido):
        catalogo("fr")


def test_texto_de_clave_inexistente_falla():
    with pytest.raises(ErrorTextoNoTraducido):
        texto("es", "clave_que_no_existe")


@pytest.mark.parametrize("clave", list(es.TEXTOS))
def test_texto_resuelve_igual_que_el_catalogo(clave):
    assert texto("es", clave) == es.TEXTOS[clave]
    assert texto("en", clave) == en.TEXTOS[clave]


def test_resolver_idioma_soportado_se_conserva():
    assert resolver_idioma("es") == "es"
    assert resolver_idioma("en") == "en"


def test_resolver_idioma_desconocido_o_ausente_cae_al_por_defecto():
    assert resolver_idioma(None) == IDIOMA_POR_DEFECTO
    assert resolver_idioma("") == IDIOMA_POR_DEFECTO
    assert resolver_idioma("fr") == IDIOMA_POR_DEFECTO


# Módulos que lanzan errores con un código estable (criterio 8 de B23; B24; B16): el
# código es una clave de catálogo, así que si alguno falta aquí la web fallaría con 500.
_FUENTES_DE_CODIGOS_DE_ERROR = [
    Path(__file__).parents[2] / "src" / "ingesta" / "catalogo" / "origenes.py",
    Path(__file__).parents[2] / "src" / "ingesta" / "catalogo" / "ejecuciones.py",
    Path(__file__).parents[2] / "src" / "ingesta" / "catalogo" / "carpetas.py",
    Path(__file__).parents[2] / "src" / "ingesta" / "almacenamiento" / "puerto_origenes.py",
    Path(__file__).parents[2] / "src" / "ingesta" / "almacenamiento" / "puerto_carpetas.py",
    Path(__file__).parents[2] / "src" / "ingesta" / "web" / "formularios.py",
]
_CODIGO_ERROR = re.compile(r'Error(?:AltaOrigen|FiltroEjecucion|Carpeta)\(\s*"([a-z0-9_]+)"')


def test_todos_los_codigos_de_error_existen_en_ambos_catalogos():
    codigos = {
        coincidencia
        for ruta in _FUENTES_DE_CODIGOS_DE_ERROR
        for coincidencia in _CODIGO_ERROR.findall(ruta.read_text(encoding="utf-8"))
    }
    assert codigos, "no se encontró ningún código de error: ¿cambió la sintaxis?"
    for codigo in sorted(codigos):
        assert codigo in es.TEXTOS, f"el código de error {codigo} no está en el catálogo es"
        assert codigo in en.TEXTOS, f"el código de error {codigo} no está en el catálogo en"


def _plantillas_html() -> list[Path]:
    return sorted(_PLANTILLAS.glob("*.html"))


def test_hay_plantillas_que_revisar():
    # si esto falla, la ruta de plantillas cambió y el resto de este módulo no comprueba nada
    assert _plantillas_html()


@pytest.mark.parametrize("plantilla", _plantillas_html(), ids=lambda p: p.name)
def test_las_claves_literales_de_la_plantilla_existen_en_ambos_catalogos(plantilla):
    contenido = plantilla.read_text(encoding="utf-8")
    claves = _LLAMADA_T_LITERAL.findall(contenido)
    assert claves, f"{plantilla.name} no usa t(...) con ninguna clave literal"
    for clave in claves:
        assert clave in es.TEXTOS, f"{plantilla.name} usa t('{clave}'), ausente en es"
        assert clave in en.TEXTOS, f"{plantilla.name} usa t('{clave}'), ausente en en"


@pytest.mark.parametrize("plantilla", _plantillas_html(), ids=lambda p: p.name)
def test_las_claves_dinamicas_de_la_plantilla_usan_un_prefijo_conocido(plantilla):
    contenido = plantilla.read_text(encoding="utf-8")
    for prefijo in _LLAMADA_T_CONCATENADA.findall(contenido):
        assert prefijo in _PREFIJOS_DINAMICOS_VALIDOS, (
            f"{plantilla.name} concatena t('{prefijo}' + ...) con un prefijo sin catalogar"
        )


_PATRON_TEXTO_VISIBLE_EN_DURO = re.compile(r">\s*[A-Za-zÁÉÍÓÚáéíóúñÑ]{3,}[^{<]*<")


@pytest.mark.parametrize("plantilla", _plantillas_html(), ids=lambda p: p.name)
def test_la_plantilla_no_tiene_texto_visible_en_duro_fuera_de_t(plantilla):
    """Todo texto entre etiquetas debe venir de ``{{ t(...) }}``, nunca tecleado a mano.

    Se recorren los nodos de texto simples (sin Jinja de por medio); cualquier letra
    suelta ahí es una fuga de NFR2. Las plantillas de B23 solo tienen contenido dentro de
    bloques ``{{ }}``/``{% %}`` o en atributos, así que no hace falta un parser HTML completo.
    """
    contenido = plantilla.read_text(encoding="utf-8")
    lineas_con_texto_libre = []
    for numero, linea in enumerate(contenido.splitlines(), start=1):
        sin_llaves = re.sub(r"\{\{.*?\}\}", "", linea)
        sin_control = re.sub(r"\{%.*?%\}", "", sin_llaves)
        if _PATRON_TEXTO_VISIBLE_EN_DURO.search(sin_control):
            lineas_con_texto_libre.append((numero, linea.strip()))
    assert not lineas_con_texto_libre, (
        f"{plantilla.name} tiene texto fuera de t(...): {lineas_con_texto_libre}"
    )
