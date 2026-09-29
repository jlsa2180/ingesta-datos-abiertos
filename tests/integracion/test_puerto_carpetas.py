# Puerto de carpetas (B16) sobre SQLite real: profundidad mayor que dos, orden
# determinista, colisiones normalizadas entre hermanas, ciclos, movimientos válidos e
# inválidos, borrado atómico que nunca elimina orígenes y conservación de subárboles e
# identificadores. Sin red, sin sleep y solo en temporales.


import pytest

from ingesta.almacenamiento import Repositorio, RepositorioCarpetas, RepositorioOrigenes
from ingesta.catalogo import ErrorCarpeta


@pytest.fixture
def puerto(tmp_path, reloj):
    """El puerto de carpetas sobre SQLite en disco; cada operación abre su conexión."""
    ruta = tmp_path / "control.sqlite"
    with Repositorio(ruta, reloj=reloj.ahora):
        pass
    return RepositorioCarpetas(lambda: Repositorio(ruta, reloj=reloj.ahora))


def _origenes(tmp_path, reloj):
    ruta = tmp_path / "control.sqlite"
    return RepositorioOrigenes(lambda: Repositorio(ruta, reloj=reloj.ahora))


def _repo(tmp_path, reloj):
    return Repositorio(tmp_path / "control.sqlite", reloj=reloj.ahora)


def test_crear_en_la_raiz_y_en_una_subcarpeta_conserva_el_identificador(puerto):
    raiz = puerto.crear("Datos")
    hija = puerto.crear("Públicos", raiz.id)
    assert raiz.carpeta_padre_id is None
    assert hija.carpeta_padre_id == raiz.id
    assert puerto.carpeta(hija.id).nombre == "Públicos"


def test_la_jerarquia_admite_profundidad_mayor_que_dos_y_el_arbol_la_refleja(puerto):
    ids = [puerto.crear("nivel1").id]
    for numero in range(2, 6):  # cinco niveles de profundidad
        ids.append(puerto.crear(f"nivel{numero}", ids[-1]).id)
    arbol = puerto.arbol()
    nodo = arbol[0]
    nombres = ["nivel1"]
    while nodo.subcarpetas:
        nodo = nodo.subcarpetas[0]
        nombres.append(nodo.carpeta.nombre)
    assert nombres == [f"nivel{n}" for n in range(1, 6)]


def test_el_arbol_sale_en_orden_determinista_aunque_se_cree_desordenado(puerto):
    # creación revuelta y acentos: el árbol ordena leyendo (sin diacríticos), no por
    # código de caracteres, y no depende del orden en que se crearon las carpetas
    puerto.crear("zeta")
    beta = puerto.crear("Beta")
    puerto.crear("alfa")
    puerto.crear("áurea")
    puerto.crear("ANA", beta.id)
    arbol = puerto.arbol()
    assert [n.carpeta.nombre for n in arbol] == ["alfa", "áurea", "Beta", "zeta"]
    assert [n.carpeta.nombre for n in arbol[2].subcarpetas] == ["ANA"]


@pytest.mark.parametrize("roto", ["", "   ", "\t"], ids=["vacio", "espacios", "tabulador"])
def test_un_nombre_vacio_no_llega_a_escribirse(puerto, roto):
    with pytest.raises(ErrorCarpeta) as error:
        puerto.crear(roto)
    assert error.value.codigo == "carpetas_error_nombre_vacio"
    assert puerto.arbol() == ()


def test_la_colision_entre_hermanas_es_normalizada_y_no_deja_cambios(puerto):
    puerto.crear("Datos")
    with pytest.raises(ErrorCarpeta) as error:
        puerto.crear("  DATOS  ")
    assert error.value.codigo == "carpetas_error_nombre_colisiona"
    assert error.value.parametros["existente"] == "Datos"
    assert [n.carpeta.nombre for n in puerto.arbol()] == ["Datos"]


def test_el_mismo_nombre_canonico_en_carpetas_distintas_no_colisiona(puerto):
    padre_a = puerto.crear("A")
    padre_b = puerto.crear("B")
    puerto.crear("Datos", padre_a.id)
    hija = puerto.crear("datos", padre_b.id)  # hermanas distintas: aislado, permitido
    assert puerto.carpeta(hija.id).carpeta_padre_id == padre_b.id


def test_renombrar_cambia_el_nombre_y_choca_con_la_hermana_normalizada(puerto):
    padre = puerto.crear("Padre")
    una = puerto.crear("Uno", padre.id)
    puerto.crear("dos", padre.id)
    renombrada = puerto.renombrar(una.id, "UNO")
    assert renombrada.nombre == "UNO"  # variante de sí misma: no colisiona consigo
    with pytest.raises(ErrorCarpeta) as error:
        puerto.renombrar(una.id, " dos ")
    assert error.value.codigo == "carpetas_error_nombre_colisiona"
    assert puerto.carpeta(una.id).nombre == "UNO"  # el rechazo no escribió nada


def test_renombrar_con_nombre_vacio_se_rechaza(puerto):
    carpeta = puerto.crear("Datos")
    with pytest.raises(ErrorCarpeta):
        puerto.renombrar(carpeta.id, "  ")
    assert puerto.carpeta(carpeta.id).nombre == "Datos"


def test_mover_una_carpeta_a_otra_rama_y_a_la_raiz(puerto):
    a = puerto.crear("A")
    b = puerto.crear("B")
    hija = puerto.crear("Hija", a.id)
    movida = puerto.mover(hija.id, b.id)
    assert movida.carpeta_padre_id == b.id
    de_vuelta = puerto.mover(hija.id, None)
    assert de_vuelta.carpeta_padre_id is None


def test_mover_al_mismo_padre_es_un_no_op(puerto):
    a = puerto.crear("A")
    hija = puerto.crear("Hija", a.id)
    assert puerto.mover(hija.id, a.id).id == hija.id
    assert [n.carpeta.nombre for n in puerto.arbol()[0].subcarpetas] == ["Hija"]


@pytest.mark.parametrize("rotulo", ["si-misma", "hijo-directo", "nieto-profundo"])
def test_mover_a_si_misma_o_a_un_descendiente_se_rechaza_sin_cambios(puerto, rotulo):
    a = puerto.crear("A")
    b = puerto.crear("B", a.id)
    c = puerto.crear("C", b.id)
    d = puerto.crear("D", c.id)
    antes = [(n.carpeta.id, n.carpeta.carpeta_padre_id) for n in puerto.arbol()]
    objetivo = {"si-misma": a.id, "hijo-directo": b.id, "nieto-profundo": d.id}[rotulo]
    with pytest.raises(ErrorCarpeta) as error:
        puerto.mover(a.id, objetivo)
    assert error.value.codigo == "carpetas_error_movimiento_invalido"
    despues = [(n.carpeta.id, n.carpeta.carpeta_padre_id) for n in puerto.arbol()]
    assert despues == antes, "el movimiento rechazado no dejó cambios parciales"


def test_mover_con_colision_de_hermana_en_el_destino_se_rechaza(puerto):
    a = puerto.crear("A")
    b = puerto.crear("B")
    puerto.crear("Común", a.id)
    comun_en_b = puerto.crear("común", b.id)
    with pytest.raises(ErrorCarpeta):
        puerto.mover(comun_en_b.id, a.id)
    assert puerto.carpeta(comun_en_b.id).carpeta_padre_id == b.id


def test_eliminar_reubica_hijos_y_origenes_en_el_padre_conservando_subarbol_e_ids(
    puerto, tmp_path, reloj
):
    raiz = puerto.crear("Raíz")
    victima = puerto.crear("Víctima", raiz.id)
    hija = puerto.crear("Hija", victima.id)
    nieta = puerto.crear("Nieta", hija.id)
    with _repo(tmp_path, reloj) as repo:
        repo.crear_origen("Directo", "json_api", url="https://x", carpeta_id=victima.id)
        repo.crear_origen("Anidado", "json_api", url="https://x", carpeta_id=hija.id)

    resumen = puerto.eliminar(victima.id)
    assert (resumen.origenes_reubicados, resumen.subcarpetas_reubicadas) == (1, 1)
    assert resumen.carpeta_padre_id == raiz.id

    # la carpeta eliminada ya no existe y su contenido cuelga ahora del padre
    with pytest.raises(KeyError):
        puerto.carpeta(victima.id)
    arbol_raiz = puerto.arbol()[0]
    assert [n.carpeta.nombre for n in arbol_raiz.subcarpetas] == ["Hija"]
    nueva_hija = arbol_raiz.subcarpetas[0]
    assert nueva_hija.carpeta.id == hija.id, "la subcarpeta conserva su identificador"
    assert [n.carpeta.nombre for n in nueva_hija.subcarpetas] == ["Nieta"]
    assert nueva_hija.subcarpetas[0].carpeta.id == nieta.id

    # ningún origen se eliminó: el directo fue al padre, el anidado siguió a su carpeta
    listado = {o.nombre: o for o in _origenes(tmp_path, reloj).listar()}
    assert set(listado) == {"Directo", "Anidado"}
    assert listado["Directo"].carpeta_id == raiz.id
    assert listado["Anidado"].carpeta_id == hija.id


def test_eliminar_en_la_raiz_reubica_el_contenido_en_la_raiz(puerto, tmp_path, reloj):
    victima = puerto.crear("Víctima")
    puerto.crear("Hija", victima.id)
    with _repo(tmp_path, reloj) as repo:
        repo.crear_origen("Directo", "json_api", url="https://x", carpeta_id=victima.id)

    resumen = puerto.eliminar(victima.id)
    assert resumen.carpeta_padre_id is None
    assert [n.carpeta.nombre for n in puerto.arbol()] == ["Hija"]
    assert _origenes(tmp_path, reloj).listar()[0].carpeta_id is None


def test_eliminar_una_hoja_no_toca_nada_mas(puerto):
    a = puerto.crear("A")
    hoja = puerto.crear("Hoja", a.id)
    resumen = puerto.eliminar(hoja.id)
    assert (resumen.origenes_reubicados, resumen.subcarpetas_reubicadas) == (0, 0)
    assert [n.carpeta.nombre for n in puerto.arbol()] == ["A"]


def test_un_fallo_al_borrar_hace_rollback_y_no_deja_reubicacion_a_medias(
    puerto, tmp_path, reloj
):
    raiz = puerto.crear("Raíz")
    victima = puerto.crear("Víctima", raiz.id)
    puerto.crear("Hija", victima.id)
    with _repo(tmp_path, reloj) as repo:
        repo.crear_origen("Directo", "json_api", url="https://x", carpeta_id=victima.id)

    def fabrica_saboteada():
        nuevo = _repo(tmp_path, reloj)
        real = nuevo._conexion

        class ConexionSaboteada:
            # delega todo en la propia conexión de esta operación, salvo el DELETE final:
            # simula un fallo de la base justo entre la reubicación y el borrado
            def execute(self, sql, *parametros):
                if "DELETE FROM carpeta" in sql:
                    raise RuntimeError("fallo inyectado antes del DELETE")
                return real.execute(sql, *parametros)

            def __getattr__(self, nombre):
                return getattr(real, nombre)

        nuevo._conexion = ConexionSaboteada()
        return nuevo

    with pytest.raises(RuntimeError, match="inyectado"):
        RepositorioCarpetas(fabrica_saboteada).eliminar(victima.id)

    # la carpeta sigue ahí, con su hija y su origen en el sitio original: nada a medias
    assert puerto.carpeta(victima.id).nombre == "Víctima"
    arbol_raiz = puerto.arbol()[0]
    assert [n.carpeta.nombre for n in arbol_raiz.subcarpetas] == ["Víctima"]
    assert _origenes(tmp_path, reloj).listar()[0].carpeta_id == victima.id


def test_mover_origen_entre_cualquier_carpeta_y_la_raiz(puerto, tmp_path, reloj):
    a = puerto.crear("A")
    b = puerto.crear("B", a.id)
    with _repo(tmp_path, reloj) as repo:
        origen = repo.crear_origen("Movil", "json_api", url="https://x")

    puerto.mover_origen(origen.id, b.id)
    assert _origenes(tmp_path, reloj).listar()[0].carpeta_id == b.id
    puerto.mover_origen(origen.id, None)
    assert _origenes(tmp_path, reloj).listar()[0].carpeta_id is None


def test_origen_o_carpeta_inexistentes_salen_como_keyerror(puerto):
    a = puerto.crear("A")
    with pytest.raises(KeyError):
        puerto.carpeta("no-existe")
    with pytest.raises(KeyError):
        puerto.contenido("no-existe")
    with pytest.raises(KeyError):
        puerto.renombrar("no-existe", "Lo que sea")
    with pytest.raises(KeyError):
        puerto.mover("no-existe", None)
    with pytest.raises(KeyError):
        puerto.eliminar("no-existe")
    with pytest.raises(KeyError):
        puerto.mover_origen("origen-fantasma", None)
    with pytest.raises(KeyError):
        puerto.crear("Nueva", "padre-fantasma")
    with pytest.raises(KeyError):
        puerto.mover(a.id, "padre-fantasma")
    with pytest.raises(KeyError):
        puerto.mover_origen("origen-fantasma", a.id)


def test_el_contenido_cuenta_solo_los_afectados_directos(puerto, tmp_path, reloj):
    victima = puerto.crear("Víctima")
    puerto.crear("Hija", victima.id)
    nieta = puerto.crear("Nieta", None)  # en la raíz: no es afectada directa
    with _repo(tmp_path, reloj) as repo:
        repo.crear_origen("Directo", "json_api", url="https://x", carpeta_id=victima.id)
        repo.crear_origen("Lejano", "json_api", url="https://x", carpeta_id=nieta.id)
    contenido = puerto.contenido(victima.id)
    assert contenido.origenes_directos == 1
    assert contenido.subcarpetas == 1
