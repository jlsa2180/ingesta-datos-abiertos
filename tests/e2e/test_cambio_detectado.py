# P01 y P13 (conteos): ingesta de punta a punta con una Fuente falsa — cambio detectado,
# paridad entre destinos, estados finales y coordinación atómica con almacenamiento (B21).
# P15 (B56): reintentos de fallos transitorios DENTRO de la fuente con la política real
# de `fuentes` y reloj/espera falsos — sin red ni esperas reales.

from datetime import timedelta

from ingesta.almacenamiento import DestinoSqliteInterna, tabla_datos, tabla_historico
from ingesta.fuentes import CortesiaPorDominio, ErrorRed, PoliticaReintentos
from ingesta.nucleo import clave_canonica, ejecutar_ingesta, hash_archivo, hash_fila


class FuenteFalsa:
    """Fuente falsa: entrega filas fijas; en las pruebas nunca hay red."""

    def __init__(self, filas: list[dict]) -> None:
        self.filas = filas

    def leer(self, origen):
        return iter(self.filas)


class FuenteQueFalla:
    """Fuente falsa que simula una extracción rota."""

    def leer(self, origen):
        raise RuntimeError("la fuente no responde (inyectado)")


class RelojMonotonico:
    """Monótono falso para la política: dormir apunta la espera y avanza el tiempo."""

    def __init__(self) -> None:
        self.momento = 0.0
        self.esperas: list[float] = []

    def ahora(self) -> float:
        return self.momento

    def dormir(self, segundos: float) -> None:
        self.esperas.append(segundos)
        self.momento += segundos


def politica_de_pruebas(reloj: RelojMonotonico) -> PoliticaReintentos:
    """La política real de `fuentes` con reloj/espera falsos: la misma que la
    composición inyecta a los conectores, sin turnos de cortesía que ensucien
    las esperas registradas."""
    return PoliticaReintentos(
        cortesia=CortesiaPorDominio(reloj=reloj.ahora, espera=reloj.dormir),
        espera=reloj.dormir,
        base_segundos=0.5,
        tope_segundos=10.0,
        presupuesto_segundos=60.0,
        reintentos_defecto=2,
    )


class FuenteTransitoria:
    """Fuente falsa que reintenta DENTRO de `leer` con la política real (P15).

    Simula el conector integrado de B56: la petición falla dos veces con un
    error transitorio (`ErrorRed`) y la política la reintenta; a la tercera
    entrega las filas. El núcleo solo ve una lectura sana.
    """

    def __init__(self, filas: list[dict], politica: PoliticaReintentos) -> None:
        self.filas = filas
        self.politica = politica

    def leer(self, origen):
        intentos: list[int] = []

        def accion():
            intentos.append(1)
            if len(intentos) < 3:
                raise ErrorRed("fallo de red transitorio pidiendo la página (inyectado)")
            return iter(self.filas)

        return self.politica.ejecutar(accion, url="https://ejemplo.test/datos")


class FuenteAgotada:
    """Fuente falsa cuyo fallo transitorio persiste: agota los reintentos de la
    política y eleva el último error, como un conector real sin servicio."""

    def __init__(self, politica: PoliticaReintentos) -> None:
        self.politica = politica

    def leer(self, origen):
        def accion():
            raise ErrorRed("el servicio no responde (inyectado)")

        return self.politica.ejecutar(accion, url="https://ejemplo.test/datos")


class DestinoQueCorta(DestinoSqliteInterna):
    """Destino real que simula un corte justo al empezar la escritura de la versión."""

    def abrir_escritura(self, escritura, origen_nombre):
        raise RuntimeError("corte inyectado en el destino")


def crear_origen(
    repo, nombre, *, clave=("pais",), politica="solo_ultima", destino_id=None, versiones_max=None
):
    return repo.crear_origen(
        nombre,
        "json_api",
        url="https://ejemplo.test/datos",
        politica_versiones=politica,
        destino_id=destino_id,
        clave=clave,
        versiones_max=versiones_max,
    )


def fila(pais, poblacion, anio=2023):
    return {"pais": pais, "anio": anio, "poblacion": poblacion}


def hash_de(filas):
    return hash_archivo(hash_fila(f) for f in filas)


def claves_de(filas, campos_clave=("pais",)):
    return {clave_canonica(f, campos_clave) for f in filas}


def ejecuta(repo, origen, filas):
    return ejecutar_ingesta(repo, origen, FuenteFalsa(filas))


def conteos(resumen):
    ejecucion = resumen.ejecucion
    return (
        ejecucion.resultado,
        ejecucion.filas_nuevas,
        ejecucion.filas_cambiadas,
        ejecucion.filas_eliminadas,
    )


def test_un_cambio_en_la_fuente_produce_ok_con_cambios_con_los_conteos_exactos(repo, reloj):
    origen = crear_origen(repo, "p01")
    primeras = [fila("es", 48_000_000), fila("fr", 68_000_000), fila("de", 84_000_000)]

    primera = ejecuta(repo, origen, primeras)

    assert conteos(primera) == ("ok_con_cambios", 3, 0, 0)
    vigente = repo.version_vigente(origen.id)
    assert (vigente.hash_archivo, vigente.n_filas) == (hash_de(primeras), 3)
    assert set(repo.estado_fila(origen.id)) == claves_de(primeras)

    # una fila nueva (it), una cambiada (es) y una eliminada (de); fr sigue igual
    reloj.avanzar(timedelta(minutes=1))
    segundas = [fila("es", 48_500_000), fila("fr", 68_000_000), fila("it", 59_000_000)]
    segunda = ejecuta(repo, origen, segundas)

    assert conteos(segunda) == ("ok_con_cambios", 1, 1, 1)
    vigente = repo.version_vigente(origen.id)
    assert (vigente.hash_archivo, vigente.n_filas) == (hash_de(segundas), 3)
    assert set(repo.estado_fila(origen.id)) == claves_de(segundas)

    # la misma entrada otra vez: sin cambios, no hay versión nueva y la vigente sigue
    reloj.avanzar(timedelta(minutes=1))
    tercera = ejecuta(repo, origen, segundas)

    assert conteos(tercera) == ("ok_sin_cambios", 0, 0, 0)
    assert repo.version_vigente(origen.id).id == vigente.id
    assert len(repo.versiones(origen.id)) == 2
    cerrada = repo.ejecucion(tercera.ejecucion.id)
    assert (cerrada.terminada, cerrada.duracion_ms is not None) == (repo.ahora(), True)


def test_los_mismos_conteos_con_sqlite_interna_y_csv(repo, reloj, tmp_path):
    registro_csv = repo.crear_destino(
        "Carpeta", "csv", configuracion={"carpeta": str(tmp_path / "datos")}
    )
    en_sqlite = crear_origen(repo, "par_sqlite")
    en_csv = crear_origen(repo, "par_csv", destino_id=registro_csv.id)
    pasos = [
        ([fila("es", 1), fila("fr", 2)], ("ok_con_cambios", 2, 0, 0)),
        # es cambiada, fr eliminada, it y pt nuevas
        ([fila("es", 3), fila("it", 4), fila("pt", 5)], ("ok_con_cambios", 2, 1, 1)),
    ]

    for paso, esperado in pasos:
        en_sqlite_resumen = ejecuta(repo, en_sqlite, paso)
        en_csv_resumen = ejecuta(repo, en_csv, paso)
        assert conteos(en_sqlite_resumen) == conteos(en_csv_resumen) == esperado
        assert (
            repo.version_vigente(en_sqlite.id).hash_archivo
            == repo.version_vigente(en_csv.id).hash_archivo
            == hash_de(paso)
        )
        reloj.avanzar(timedelta(minutes=1))

    # mismo estado de filas (clave → hash); la versión de referencia es única de cada origen
    def hashes(origen_id):
        return {
            clave: hash_estado for clave, (hash_estado, _v) in repo.estado_fila(origen_id).items()
        }

    assert hashes(en_sqlite.id) == hashes(en_csv.id)


def test_un_corte_al_publicar_deja_la_version_anterior_y_registra_error(repo, reloj):
    origen = crear_origen(repo, "corte")
    ejecuta(repo, origen, [fila("es", 1), fila("fr", 2)])
    vigente_antes = repo.version_vigente(origen.id)
    estado_antes = repo.estado_fila(origen.id)
    reloj.avanzar(timedelta(minutes=1))

    resumen = ejecutar_ingesta(
        repo, origen, FuenteFalsa([fila("es", 9)]), destino=DestinoQueCorta(repo.conexion, "corte")
    )

    assert resumen.ejecucion.resultado == "error"
    assert "corte inyectado" in resumen.ejecucion.detalle_error
    assert (resumen.ejecucion.filas_nuevas, resumen.ejecucion.filas_cambiadas) == (None, None)
    assert repo.version_vigente(origen.id).id == vigente_antes.id
    assert repo.estado_fila(origen.id) == estado_antes


def test_un_fallo_de_extraccion_registra_error_y_no_publica_nada(repo):
    origen = crear_origen(repo, "extraccion_rota")

    resumen = ejecutar_ingesta(repo, origen, FuenteQueFalla())

    assert resumen.ejecucion.resultado == "error"
    assert "inyectado" in resumen.ejecucion.detalle_error
    assert resumen.ejecucion.filas_eliminadas is None
    assert repo.versiones(origen.id) == []
    # el error no envenena el origen: la siguiente ejecución funciona
    assert conteos(ejecuta(repo, origen, [fila("es", 1)])) == ("ok_con_cambios", 1, 0, 0)


def test_un_fallo_transitorio_recuperado_deja_una_sola_ejecucion_y_publicacion(repo):
    """P15: la política reintenta DENTRO de la fuente y el núcleo ve una lectura
    sana: UNA ejecución `ok_con_cambios` y UNA versión publicada."""
    reloj = RelojMonotonico()
    origen = crear_origen(repo, "transitorio")
    filas = [fila("es", 1), fila("fr", 2)]

    resumen = ejecutar_ingesta(repo, origen, FuenteTransitoria(filas, politica_de_pruebas(reloj)))

    assert conteos(resumen) == ("ok_con_cambios", 2, 0, 0)
    assert len(repo.versiones(origen.id)) == 1  # una sola publicación, no una por intento
    assert repo.version_vigente(origen.id).hash_archivo == hash_de(filas)
    # los dos reintentos esperaron el backoff real (0,5 y 1 s), sin dormir de verdad
    assert reloj.esperas == [0.5, 1.0]


def test_agotados_los_reintentos_queda_una_ejecucion_error_segura_y_otros_siguen(repo):
    """P15: el agotamiento deja UNA ejecución `error` con categoría (tipo) y último
    motivo seguros, sin conteos parciales ni versión nueva; la versión vigente no
    se altera y el fallo no detiene a otros orígenes."""
    origen = crear_origen(repo, "agotado")
    ejecuta(repo, origen, [fila("es", 1)])
    vigente_antes = repo.version_vigente(origen.id)
    estado_antes = repo.estado_fila(origen.id)
    monotonico = RelojMonotonico()

    resumen = ejecutar_ingesta(repo, origen, FuenteAgotada(politica_de_pruebas(monotonico)))

    assert resumen.ejecucion.resultado == "error"
    # categoría y último motivo seguros: el tipo del error y su mensaje, sin cuerpos
    assert resumen.ejecucion.detalle_error.startswith("ErrorRed:")
    assert "no responde" in resumen.ejecucion.detalle_error
    assert resumen.ejecucion.filas_nuevas is None  # sin conteos parciales
    assert repo.version_vigente(origen.id).id == vigente_antes.id  # la vigente sigue
    assert repo.estado_fila(origen.id) == estado_antes
    assert len(repo.versiones(origen.id)) == 1
    assert monotonico.esperas == [0.5, 1.0]  # los backoff del agotamiento

    # el fallo de un origen no detiene a los demás
    otro = crear_origen(repo, "sano")
    assert conteos(ejecuta(repo, otro, [fila("es", 1)])) == ("ok_con_cambios", 1, 0, 0)


def test_la_entrada_vacia_se_registra_como_error_y_no_elimina_lo_ingerido(repo, reloj):
    origen = crear_origen(repo, "vacias")
    ejecuta(repo, origen, [fila("es", 1), fila("fr", 2)])
    vigente_antes = repo.version_vigente(origen.id)
    reloj.avanzar(timedelta(minutes=1))

    resumen = ejecuta(repo, origen, [])

    # política explícita: vacío se trata como fallo de extracción, no como todo eliminado
    assert resumen.ejecucion.resultado == "error"
    assert "entrada vacía" in resumen.ejecucion.detalle_error
    assert resumen.ejecucion.filas_eliminadas is None
    assert len(repo.estado_fila(origen.id)) == 2
    assert repo.version_vigente(origen.id).id == vigente_antes.id

    # también la primera ingesta vacía termina en error y no publica versión
    otro = crear_origen(repo, "vacia_inicial")
    primera = ejecuta(repo, otro, [])
    assert primera.ejecucion.resultado == "error"
    assert repo.versiones(otro.id) == []


def test_las_claves_duplicadas_se_rechazan_y_se_registran_en_la_ejecucion(repo):
    origen = crear_origen(repo, "duplicadas")

    resumen = ejecuta(repo, origen, [fila("es", 1), fila("fr", 2), fila("es", 3)])

    assert resumen.ejecucion.resultado == "error"
    assert "duplicadas" in resumen.ejecucion.detalle_error
    assert repo.versiones(origen.id) == []
    assert repo.estado_fila(origen.id) == {}


def test_sin_clave_no_existe_la_categoria_cambiada(repo, reloj):
    origen = crear_origen(repo, "sin_clave", clave=())
    ejecuta(repo, origen, [fila("es", 1), fila("fr", 2)])
    reloj.avanzar(timedelta(minutes=1))

    # una celda de es cambia: sin clave su hash es la clave → nueva es' y eliminada es vieja
    resumen = ejecuta(repo, origen, [fila("es", 99), fila("fr", 2), fila("it", 3)])

    assert conteos(resumen) == ("ok_con_cambios", 2, 0, 1)


def test_el_hash_de_archivo_queda_registrado_con_solo_ultima(repo, reloj):
    origen = crear_origen(repo, "solo_ultima")
    primeras = [fila("es", 1)]
    segundas = [fila("es", 2)]

    ejecuta(repo, origen, primeras)
    reloj.avanzar(timedelta(minutes=1))
    ejecuta(repo, origen, segundas)

    hashes = [v.hash_archivo for v in repo.versiones(origen.id)]
    assert hashes == [hash_de(primeras), hash_de(segundas)]
    vigentes = [v for v in repo.versiones(origen.id) if v.vigente]
    assert len(vigentes) == 1 and vigentes[0].hash_archivo == hash_de(segundas)
    # el destino solo conserva lo vigente (retención de solo_ultima, responsabilidad de B21)
    en_destino = repo.conexion.execute(
        f'SELECT COUNT(*) AS n FROM "{tabla_datos(origen.nombre)}"'
    ).fetchone()
    assert en_destino["n"] == 1


def test_historico_delega_la_retencion_y_registra_los_hashes(repo, reloj):
    origen = crear_origen(repo, "historico", politica="historico", versiones_max=2)
    entradas = [[fila("es", 1)], [fila("es", 2)], [fila("es", 3)]]
    ids_vigentes = []

    # la primera ingesta trae la fila como nueva; las siguientes, misma clave con otro
    # contenido, la detectan como cambiada (con clave declarada sí existe esa categoría)
    esperados = [
        ("ok_con_cambios", 1, 0, 0),
        ("ok_con_cambios", 0, 1, 0),
        ("ok_con_cambios", 0, 1, 0),
    ]
    for entrada, resultado in zip(entradas, esperados, strict=True):
        assert conteos(ejecuta(repo, origen, entrada)) == resultado
        ids_vigentes.append(repo.version_vigente(origen.id).id)
        reloj.avanzar(timedelta(minutes=1))

    # el plano de control registra las tres versiones con su hash de archivo
    assert [v.hash_archivo for v in repo.versiones(origen.id)] == [hash_de(e) for e in entradas]
    assert repo.version_vigente(origen.id).id == ids_vigentes[-1]
    # la retención versiones_max la aplicó la publicación (B21): del destino cayó la más antigua
    historico = {
        f["_version"]
        for f in repo.conexion.execute(
            f'SELECT DISTINCT _version FROM "{tabla_historico(origen.nombre)}"'
        )
    }
    assert historico == {ids_vigentes[1], ids_vigentes[2]}
