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
    RepositorioCarpetas,
    RepositorioEjecuciones,
    RepositorioOrigenes,
)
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
