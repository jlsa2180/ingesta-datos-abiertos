# Reglas puras del puerto de carpetas (B16): nombres y colisiones canónicas, detección de
# ciclos, construcción y orden determinista del árbol, y búsqueda/camino para la web.
# Sin SQLite: todo lo que aquí se prueba no toca la base (el adaptador tiene sus pruebas
# de integración con SQLite real).

from datetime import UTC, datetime

import pytest

from ingesta.catalogo import (
    CarpetaConsulta,
    ErrorCarpeta,
    NodoCarpeta,
    PuertoCarpetas,
    buscar_nodo,
    camino_hasta,
    construir_arbol,
    forma_canonica_carpeta,
    forma_ciclo,
    validar_nombre_carpeta,
)

INSTANTE = datetime(2026, 9, 28, tzinfo=UTC)


def carpeta(id_carpeta: str, nombre: str, padre: str | None = None) -> CarpetaConsulta:
    return CarpetaConsulta(id=id_carpeta, nombre=nombre, carpeta_padre_id=padre, creado_en=INSTANTE)


# -- forma canónica y nombres -------------------------------------------------------


@pytest.mark.parametrize(
    ("uno", "otro"),
    [
        ("Datos", "datos"),
        ("Datos", "  datos "),
        ("DATOS", "Datos"),
        ("Mis  Carpetas", "Mis Carpetas"),
        ("Mis Carpetas", "mis\tcarpetas"),
    ],
    ids=["mayusculas", "espacios", "todo-mayusculas", "doble-espacio", "tabulador"],
)
def test_dos_nombres_con_la_misma_forma_canonica_colisionan(uno, otro):
    assert forma_canonica_carpeta(uno) == forma_canonica_carpeta(otro)


def test_nombres_que_solo_se_distinguen_por_acentos_no_colisionan():
    # la colisión de carpetas es de escritura cómoda (mayúsculas/espacios), no de
    # identificadores SQL: «Canción» y «Cancion» son carpetas distintas legítimas
    assert forma_canonica_carpeta("Canción") != forma_canonica_carpeta("Cancion")


def test_un_nombre_solo_de_espacios_se_rechaza():
    with pytest.raises(ErrorCarpeta) as error:
        validar_nombre_carpeta("   ")
    assert error.value.codigo == "carpetas_error_nombre_vacio"
    assert error.value.parametros == {}


@pytest.mark.parametrize("vacío", ["", None], ids=["cadena-vacia", "none"])
def test_un_nombre_ausente_se_rechaza_con_el_mismo_codigo(vacío):
    with pytest.raises(ErrorCarpeta) as error:
        validar_nombre_carpeta(vacío)
    assert error.value.codigo == "carpetas_error_nombre_vacio"


def test_un_nombre_valido_se_devuelve_recortado():
    assert validar_nombre_carpeta("  Datos Públicos  ") == "Datos Públicos"


def test_el_error_de_carpeta_explica_el_codigo_y_es_valueerror():
    assert issubclass(ErrorCarpeta, ValueError)
    error = ErrorCarpeta("carpetas_error_nombre_colisiona", nombre="B", existente="A")
    assert error.codigo == "carpetas_error_nombre_colisiona"
    assert error.parametros == {"nombre": "B", "existente": "A"}


# -- ciclos -------------------------------------------------------------------------


def test_mover_una_carpeta_a_si_misma_es_un_ciclo():
    assert forma_ciclo("a", "a", {"a": None})


def test_mover_una_carpeta_bajo_su_descendiente_es_un_ciclo():
    padres = {"a": None, "b": "a", "c": "b", "d": "c"}
    assert forma_ciclo("a", "d", padres), "mover a bajo d dejaría el subárbol sin raíz"
    assert forma_ciclo("a", "b", padres), "el hijo directo también es descendiente"


def test_mover_una_carpeta_a_una_rama_ajena_no_es_un_ciclo():
    padres = {"a": None, "b": "a", "c": "a", "d": "c"}
    assert not forma_ciclo("b", "d", padres)


def test_mover_una_carpeta_a_la_raiz_nunca_es_un_ciclo():
    assert not forma_ciclo("d", None, {"a": None, "d": "a"})


def test_un_mapa_de_padres_ya_corrupto_se_trata_como_ciclo_y_no_bucle_infinito():
    corrupto = {"a": "b", "b": "a"}
    assert forma_ciclo("a", "b", corrupto)


# -- árbol determinista --------------------------------------------------------------


def _arbol_sencillo() -> tuple[NodoCarpeta, ...]:
    # creadas en orden revuelto a propósito: el árbol no debe depender del orden de llegada
    return construir_arbol(
        [
            carpeta("3", "zeta"),
            carpeta("2", "Beta", "1"),
            carpeta("1", "alfa"),
            carpeta("5", "áurea"),
            carpeta("4", "beta", "1"),
        ]
    )


def test_las_hermanas_se_ordenan_por_nombre_con_casefold_y_desempate_exacto():
    arbol = _arbol_sencillo()
    raices = [nodo.carpeta.nombre for nodo in arbol]
    assert raices == ["alfa", "áurea", "zeta"], "casefold: áurea va entre alfa y zeta"
    hijas_alfa = [nodo.carpeta.nombre for nodo in arbol[0].subcarpetas]
    assert hijas_alfa == ["Beta", "beta"], "a igual casefold, el nombre exacto desempata"


def test_el_arbol_es_independiente_del_orden_en_que_lleguen_las_carpetas():
    datos = [carpeta("3", "zeta"), carpeta("2", "Beta", "1"), carpeta("1", "alfa")]
    assert construir_arbol(datos) == construir_arbol(list(reversed(datos)))


def test_la_profundidad_es_mayor_que_dos_y_cada_nivel_aparece_anidado():
    datos = [
        carpeta("1", "nivel1"),
        carpeta("2", "nivel2", "1"),
        carpeta("3", "nivel3", "2"),
        carpeta("4", "nivel4", "3"),
        carpeta("5", "nivel5", "4"),
    ]
    arbol = construir_arbol(datos)
    nodo = arbol[0]
    profundidad = 1
    while nodo.subcarpetas:
        nodo = nodo.subcarpetas[0]
        profundidad += 1
    assert profundidad == 5, "la jerarquía admite profundidad ilimitada"


def test_los_nodos_del_arbol_estan_congelados():
    arbol = _arbol_sencillo()
    with pytest.raises(Exception):  # noqa: B017 — FrozenInstanceError no es ValueError
        arbol[0].subcarpetas = ()  # type: ignore[misc]


def test_un_padre_ausente_es_corrupcion_y_no_un_arbol_mudo():
    with pytest.raises(ValueError, match="padre inexistente"):
        construir_arbol([carpeta("1", "huerfana", "padre-fantasma")])


def test_un_ciclo_ya_persistido_es_corrupcion_y_no_cuelga_la_construccion():
    with pytest.raises(ValueError, match="Ciclo"):
        construir_arbol([carpeta("1", "a", "2"), carpeta("2", "b", "1")])


# -- búsqueda y camino para la web ---------------------------------------------------


def test_buscar_nodo_encuentra_tambien_en_subarboles_profundos():
    arbol = _arbol_sencillo()
    nodo = buscar_nodo(arbol, "4")
    assert nodo is not None
    assert nodo.carpeta.nombre == "beta"
    assert buscar_nodo(arbol, "no-existe") is None


def test_camino_hasta_devuelve_la_ruta_desde_la_raiz_inclusive():
    arbol = _arbol_sencillo()
    camino = camino_hasta(arbol, "4")
    assert [paso.nombre for paso in camino] == ["alfa", "beta"]
    assert camino_hasta(arbol, "no-existe") == ()


def test_el_puerto_es_un_protocolo_comprobable_en_tiempo_de_ejecucion():
    class DobleConforme:
        def arbol(self):
            return ()

        def carpeta(self, carpeta_id):
            return None

        def contenido(self, carpeta_id):
            return None

        def crear(self, nombre, carpeta_padre_id=None):
            return None

        def renombrar(self, carpeta_id, nombre_nuevo):
            return None

        def mover(self, carpeta_id, nuevo_padre_id):
            return None

        def eliminar(self, carpeta_id):
            return None

        def mover_origen(self, origen_id, carpeta_id):
            return None

    assert isinstance(DobleConforme(), PuertoCarpetas)
