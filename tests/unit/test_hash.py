# P12: invariantes del hash con Hypothesis — determinismo, orden irrelevante y cambio de celda.

import pytest
from hypothesis import given
from hypothesis import strategies as st

from ingesta.nucleo import clave_canonica, detectar_cambios, hash_archivo, hash_fila

COLUMNAS = ("pais", "anio", "poblacion")
PAISES = ("es", "fr", "de", "it", "pt")

paises_distintos = st.lists(st.sampled_from(PAISES), unique=True, min_size=1, max_size=5)
pares_columna_valor = st.lists(
    st.tuples(st.sampled_from(COLUMNAS), st.integers()), unique_by=lambda par: par[0], max_size=3
)


def filas_con(paises: list[str]) -> list[dict]:
    return [
        {"pais": pais, "anio": 2026, "poblacion": indice * 1000}
        for indice, pais in enumerate(paises)
    ]


@given(pares=pares_columna_valor)
def test_el_mismo_contenido_da_el_mismo_hash_de_fila(pares):
    fila = dict(pares)
    misma_fila_otro_orden = dict(reversed(pares))

    assert hash_fila(fila) == hash_fila(dict(fila)) == hash_fila(misma_fila_otro_orden)


@given(
    par=paises_distintos.flatmap(
        lambda paises: st.tuples(st.just(filas_con(paises)), st.permutations(filas_con(paises)))
    )
)
def test_el_hash_de_archivo_no_depende_del_orden_de_las_filas(par):
    filas, barajadas = par

    assert hash_archivo(hash_fila(fila) for fila in filas) == hash_archivo(
        hash_fila(fila) for fila in barajadas
    )


@given(paises=paises_distintos, indice=st.integers(0, 99))
def test_cambiar_una_celda_da_otro_hash_de_fila_y_se_detecta_como_cambiada(paises, indice):
    filas = filas_con(paises)
    objetivo = filas[indice % len(filas)]
    estado = detectar_cambios(filas, {}, campos_clave=("pais",))

    cambiada = {**objetivo, "poblacion": objetivo["poblacion"] + 1}
    segunda = detectar_cambios(
        [cambiada if fila is objetivo else fila for fila in filas],
        {fila.clave: (fila.hash, "v1") for fila in estado.filas},
        campos_clave=("pais",),
    )

    assert hash_fila(cambiada) != hash_fila(objetivo)
    assert (segunda.nuevas, segunda.cambiadas, segunda.eliminadas) == (0, 1, 0)
    assert segunda.hash_archivo != estado.hash_archivo


@given(paises=paises_distintos)
def test_dos_detecciones_de_la_misma_entrada_son_iguales(paises):
    filas = filas_con(paises)

    primera = detectar_cambios(filas, {}, campos_clave=("pais",))
    segunda = detectar_cambios(filas, {}, campos_clave=("pais",))

    assert primera == segunda


@given(paises=paises_distintos, columna=st.sampled_from(("anio", "poblacion")))
def test_la_clave_canonica_sale_de_los_campos_declarados_y_no_de_una_constante(paises, columna):
    filas = filas_con(paises)
    con_otra_celda = [{**fila, columna: fila[columna] + 1} for fila in filas]
    con_otra_clave = [{**fila, "pais": fila["pais"] + "x"} for fila in filas]

    # mismo valor de los campos de clave con contenido distinto: la clave no cambia, el hash sí
    assert clave_canonica(filas[0], ("pais",)) == clave_canonica(con_otra_celda[0], ("pais",))
    assert hash_fila(filas[0]) != hash_fila(con_otra_celda[0])
    # cambiando el campo declarado, la clave sí cambia
    assert clave_canonica(filas[0], ("pais",)) != clave_canonica(con_otra_clave[0], ("pais",))


def test_sin_clave_el_hash_hace_de_clave_y_no_hay_cambiadas():
    estado = detectar_cambios([{"pais": "es", "valor": 1}], {}, campos_clave=())
    fila_vieja = estado.filas[0]

    segunda = detectar_cambios(
        [{"pais": "es", "valor": 2}],
        {fila_vieja.clave: (fila_vieja.hash, "v1")},
        campos_clave=(),
    )

    assert (segunda.nuevas, segunda.cambiadas, segunda.eliminadas) == (1, 0, 1)


def test_una_fila_sin_el_campo_de_clave_declarado_se_rechaza():
    with pytest.raises(ValueError, match="campo de clave"):
        clave_canonica({"otro": 1}, ("pais",))


def test_las_claves_duplicadas_se_rechazan_listandolas():
    entrada = [
        {"pais": "es", "valor": 1},
        {"pais": "es", "valor": 2},
        {"pais": "fr", "valor": 3},
    ]
    clave_repetida = clave_canonica(entrada[0], ("pais",))

    with pytest.raises(ValueError, match=f"Claves duplicadas.*{clave_repetida}"):
        detectar_cambios(entrada, {}, campos_clave=("pais",))


def test_hasta_las_filas_identicas_repetidas_se_rechazan():
    fila = {"pais": "es", "valor": 1}

    with pytest.raises(ValueError, match="duplicadas"):
        detectar_cambios([fila, dict(fila)], {}, campos_clave=("pais",))


def test_valores_no_serializables_se_rechazan_en_lugar_de_colisionar():
    with pytest.raises(TypeError):
        hash_fila({"pais": "es", "cuando": object()})
