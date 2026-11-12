# P10 (B24): cada ejecución queda consultable desde la web, con repositorio real.
# Recorre el flujo web completo: dos orígenes, tres ejecuciones del primero escritas por
# el ejecutor real (con cambios, sin cambios y en error) más una en curso, y una propia
# del segundo. Comprueba el enlace desde el listado, el orden del historial, el filtro,
# el aislamiento entre orígenes y el detalle con sus conteos y su error legible, en
# español y en inglés. Sin red real, sin sleep y sin escribir fuera de los temporales.

from datetime import timedelta

from fastapi.testclient import TestClient

from ingesta.almacenamiento import (
    Repositorio,
    RepositorioAvisos,
    RepositorioCarpetas,
    RepositorioEjecuciones,
    RepositorioOrigenes,
)
from ingesta.config import CLAVE_UMBRAL_RETRASO
from ingesta.nucleo import ejecutar_ingesta
from ingesta.web import crear_app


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


class DespachadorFalso:
    """Doble de ``PuertoDespacho``: la primera ingesta del alta no arranca hilos."""

    def despachar(self, origen_id: str, *, tipo: str = "manual") -> bool:
        return True

    def cerrar(self) -> None:
        pass


def test_el_historial_consulta_las_ejecuciones_que_el_ejecutor_persistio(tmp_path, reloj):
    ruta_bd = tmp_path / "control.sqlite"
    with Repositorio(ruta_bd) as arranque:
        arranque.poner_configuracion("versiones_max", "5")  # retención para publicar (NFR6)
        arranque.poner_configuracion(CLAVE_UMBRAL_RETRASO, "300")  # salud del listado (B57)

    with Repositorio(ruta_bd, reloj=reloj.ahora) as repo:
        origen_a = repo.crear_origen(
            "Población", "json_api", url="https://ejemplo.test/poblacion", clave=("pais",)
        )
        origen_b = repo.crear_origen(
            "Clima", "json_api", url="https://ejemplo.test/clima", clave=("pais",)
        )
        filas = [{"pais": "es", "pob": 48}, {"pais": "fr", "pob": 68}]
        con_cambios = ejecutar_ingesta(
            repo, origen_a, FuenteFalsa(filas)
        ).ejecucion  # 2 filas nuevas
        reloj.avanzar(timedelta(minutes=1))
        sin_cambios = ejecutar_ingesta(repo, origen_a, FuenteFalsa(filas)).ejecucion
        reloj.avanzar(timedelta(minutes=1))
        en_error = ejecutar_ingesta(repo, origen_a, FuenteQueFalla()).ejecucion
        reloj.avanzar(timedelta(minutes=1))
        del_origen_b = ejecutar_ingesta(
            repo, origen_b, FuenteFalsa([{"pais": "es", "temp": 21}])
        ).ejecucion
        en_curso = repo.iniciar_ejecucion(origen_a.id, tipo="programada")  # abierta a propósito

    with TestClient(
        crear_app(
            origenes=RepositorioOrigenes(lambda: Repositorio(ruta_bd)),
            ejecuciones=RepositorioEjecuciones(lambda: Repositorio(ruta_bd)),
            carpetas=RepositorioCarpetas(lambda: Repositorio(ruta_bd)),
            despachador=DespachadorFalso(),
            avisos=RepositorioAvisos(lambda: Repositorio(ruta_bd)),
        )
    ) as client:
        # el listado de orígenes enlaza al historial de cada uno
        r = client.get("/origenes")
        assert r.status_code == 200
        assert f"/origenes/{origen_a.id}/ejecuciones" in r.text
        assert f"/origenes/{origen_b.id}/ejecuciones" in r.text

        # el historial del origen A: reciente primero, en curso incluido, solo el suyo
        r_historial = client.get(f"/origenes/{origen_a.id}/ejecuciones")
        assert r_historial.status_code == 200
        orden = [en_curso.id, en_error.id, sin_cambios.id, con_cambios.id]
        posiciones = [r_historial.text.index(id_ejecucion) for id_ejecucion in orden]
        assert posiciones == sorted(posiciones), "la más reciente debe salir primero"
        assert "En curso" in r_historial.text
        assert "Programada" in r_historial.text
        assert del_origen_b.id not in r_historial.text  # no mezcla ejecuciones de otro origen

        # el historial del origen B solo contiene la suya
        r_b = client.get(f"/origenes/{origen_b.id}/ejecuciones")
        assert del_origen_b.id in r_b.text
        assert con_cambios.id not in r_b.text and en_error.id not in r_b.text

        # el filtro cerrado por resultado
        r_filtro = client.get(f"/origenes/{origen_a.id}/ejecuciones?filtro=error")
        assert en_error.id in r_filtro.text
        assert con_cambios.id not in r_filtro.text and sin_cambios.id not in r_filtro.text

        # un filtro desconocido es un 400 legible en el idioma de la sesión
        r_400_es = client.get(f"/origenes/{origen_a.id}/ejecuciones?filtro=todo")
        r_400_en = client.get(f"/origenes/{origen_a.id}/ejecuciones?filtro=todo&idioma=en")
        assert r_400_es.status_code == r_400_en.status_code == 400
        assert "Filtro desconocido: «todo»." in r_400_es.text
        assert "Unknown filter: “todo”." in r_400_en.text

        # la ejecución de A bajo la URL de B es 404 sin revelar nada de A
        r_ajena = client.get(f"/origenes/{origen_b.id}/ejecuciones/{con_cambios.id}")
        assert r_ajena.status_code == 404
        assert con_cambios.id not in r_ajena.text and "RuntimeError" not in r_ajena.text

        # el detalle de la ejecución con cambios: conteos exactos de B20, en español
        r_detalle = client.get(f"/origenes/{origen_a.id}/ejecuciones/{con_cambios.id}")
        assert r_detalle.status_code == 200
        assert "OK (con cambios)" in r_detalle.text
        assert "<dd>2</dd>" in r_detalle.text  # filas nuevas
        assert "<dd>0</dd>" in r_detalle.text  # cambiadas y eliminadas
        assert "<dd>—</dd>" in r_detalle.text  # sin error que mostrar

        # el detalle de la ejecución en error: resultado y error legible, en inglés
        r_error = client.get(f"/origenes/{origen_a.id}/ejecuciones/{en_error.id}?idioma=en")
        assert r_error.status_code == 200
        assert ">Error<" in r_error.text
        assert "RuntimeError: la fuente no responde (inyectado)" in r_error.text

        # el detalle de la ejecución en curso: no inventa fin, duración ni conteos
        r_curso = client.get(f"/origenes/{origen_a.id}/ejecuciones/{en_curso.id}")
        assert r_curso.status_code == 200
        assert "En curso" in r_curso.text
        assert r_curso.text.count("<dd>—</dd>") == 6

        # ejecución inexistente del origen real: 404 legible, sin datos de ninguna otra
        r_inexistente = client.get(f"/origenes/{origen_a.id}/ejecuciones/no-existe")
        assert r_inexistente.status_code == 404


# ---------------------------------------------- salud de orígenes (B57, criterio 2: P17)


class ErrorHttp(Exception):
    """La forma del fallo HTTP de `json_api` (B50): el ejecutor persiste su nombre."""


class ErrorEstructura(Exception):
    """La rotura estructural de B52: el contrato la reconoce por su nombre al inicio."""


class FuenteConError:
    """Fuente falsa que lanza el error dado: el ejecutor lo persiste «Tipo: mensaje»."""

    def __init__(self, error: Exception) -> None:
        self._error = error

    def leer(self, origen):
        raise self._error


def test_la_salud_p17_cubre_fallo_estructural_retraso_recuperacion_pausa_y_reinicio(
    tmp_path, reloj
):
    """P17 (criterio 2 de B57): fallo HTTP con URL real, fallo estructural reconocido
    solo por `detalle_error.startswith("ErrorEstructura:")`, entrada vacía no
    estructural, retraso/misfire, recuperación, pausa y reinicio — con reloj controlado,
    sin red ni sleep, y toda la salud derivada solo de evidencia persistida."""
    ruta_bd = tmp_path / "salud-p17.sqlite"
    with Repositorio(ruta_bd) as arranque:
        arranque.poner_configuracion("versiones_max", "5")
        arranque.poner_configuracion(CLAVE_UMBRAL_RETRASO, "300")

    def montar() -> TestClient:
        """Una app nueva sobre el mismo fichero: cerrar y reabrir la aplicación."""
        return TestClient(
            crear_app(
                origenes=RepositorioOrigenes(lambda: Repositorio(ruta_bd, reloj=reloj.ahora)),
                ejecuciones=RepositorioEjecuciones(lambda: Repositorio(ruta_bd, reloj=reloj.ahora)),
                carpetas=RepositorioCarpetas(lambda: Repositorio(ruta_bd, reloj=reloj.ahora)),
                despachador=DespachadorFalso(),
                avisos=RepositorioAvisos(lambda: Repositorio(ruta_bd, reloj=reloj.ahora)),
            )
        )

    def puerto() -> RepositorioOrigenes:
        return RepositorioOrigenes(lambda: Repositorio(ruta_bd, reloj=reloj.ahora))

    def salud_del_origen():
        (salud,) = [s for s in puerto().salud() if s.origen_id == origen.id]
        return salud

    with Repositorio(ruta_bd, reloj=reloj.ahora) as repo:
        origen = repo.crear_origen("Indicadores", "json_api", url="https://datos.ejemplo.es/api")
        repo.cambiar_programacion(origen.id, programacion_activa=True, frecuencia="600")

    # sin ejecuciones: nunca_ejecutado — la ausencia de ejecuciones jamás se ve como éxito
    with montar() as client:
        assert "Nunca ejecutado" in client.get("/origenes").text

    # fallo HTTP: el mensaje real de json_api lleva la URL con sus parámetros; el HTML
    # la presenta saneada (ni «token» ni «secreto») y la evidencia queda intacta
    with Repositorio(ruta_bd, reloj=reloj.ahora) as repo:
        ejecutar_ingesta(
            repo,
            origen,
            FuenteConError(
                ErrorHttp(
                    "la API respondió 500 para "
                    "https://uscriptor:palabra_secreta@datos.ejemplo.es/api?token=secreto"
                )
            ),
        )
    (salud,) = [s for s in puerto().salud() if s.origen_id == origen.id]
    assert salud.estado == "error"
    assert "token=secreto" in salud.detalle_error  # lo persistido no se toca
    with montar() as client:
        r = client.get("/origenes")
        assert ">Error<" in r.text
        assert "token" not in r.text and "secreto" not in r.text
        assert "palabra_secreta" not in r.text
        assert "https://datos.ejemplo.es/api" in r.text  # la causa sigue legible

    # entrada vacía: error genérico del ejecutor, SIN la categoría estructural
    with Repositorio(ruta_bd, reloj=reloj.ahora) as repo:
        ejecutar_ingesta(repo, origen, FuenteFalsa([]))
    (salud,) = [s for s in puerto().salud() if s.origen_id == origen.id]
    assert salud.estado == "error"
    assert salud.detalle_error.startswith("entrada vacía")
    assert salud.error_estructural is False

    # fallo estructural: SOLO el prefijo exacto al inicio recibe la categoría
    with Repositorio(ruta_bd, reloj=reloj.ahora) as repo:
        ejecutar_ingesta(
            repo,
            origen,
            FuenteConError(ErrorEstructura("el selector no resolvió ninguna <table>")),
        )
    (salud,) = [s for s in puerto().salud() if s.origen_id == origen.id]
    assert salud.estado == "error"
    assert salud.detalle_error.startswith("ErrorEstructura:")
    assert salud.error_estructural is True

    # retraso/misfire: la cadencia (600) más el umbral (300) vencen sin nueva ejecución
    reloj.avanzar(timedelta(seconds=901))
    assert salud_del_origen().estado == "retrasado"
    with montar() as client:
        r = client.get("/origenes")
        assert "Retrasado" in r.text
        assert "Overdue" in client.get("/origenes?idioma=en").text
        assert "el selector no resolvió ninguna" in r.text

    # reinicio con el reloj ya vencido: la misma salud se reproduce desde lo persistido
    with montar() as client:
        assert "Retrasado" in client.get("/origenes").text
    assert salud_del_origen().estado == "retrasado"

    # recuperación: una extracción con cambios renueva la evidencia y despeja el retraso
    filas = [{"pais": "es", "pob": 48}]
    with Repositorio(ruta_bd, reloj=reloj.ahora) as repo:
        ejecutar_ingesta(repo, origen, FuenteFalsa(filas))
    assert salud_del_origen().estado == "ok_con_cambios"
    with montar() as client:
        assert "OK (con cambios)" in client.get("/origenes").text

    # pausa: gana a cualquier retraso y no deriva retraso, aunque pase un mes
    with Repositorio(ruta_bd, reloj=reloj.ahora) as repo:
        repo.cambiar_programacion(origen.id, programacion_activa=False, frecuencia="600")
    reloj.avanzar(timedelta(days=30))
    salud = salud_del_origen()
    assert salud.estado == "pausado"
    assert salud.retraso_segundos is None

    # reinicio final: la pausa y la última evidencia siguen ahí, solo desde la SQLite
    with montar() as client:
        r = client.get("/origenes")
        assert r.status_code == 200
        assert "Pausado" in r.text
        assert "OK (con cambios)" in r.text
    assert salud_del_origen().estado == "pausado"
