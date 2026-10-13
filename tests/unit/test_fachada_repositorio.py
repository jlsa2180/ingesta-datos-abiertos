# La fachada Repositorio conserva su ruta de importación, constructor y superficie pública
# (B29), y el paquete expone el puerto del bundle con su superficie (B15).

import inspect

import ingesta.almacenamiento as paquete
import ingesta.almacenamiento.repositorio as modulo_repositorio
from ingesta.almacenamiento import Repositorio, RepositorioBundle, RepositorioOrigenes
from ingesta.catalogo import PuertoOrigenes

SUPERFICIE_PUBLICA = {
    "ahora",
    "campo",
    "campos_de",
    "cambiar_programacion",
    "cambiar_ruta_extraccion",
    "carpeta",
    "carpetas",
    "cerrar_ejecucion",
    "close",
    "conexion",
    "configuracion",
    "crear_campo",
    "crear_carpeta",
    "crear_destino",
    "crear_origen",
    "destino",
    "destino_por_defecto",
    "destinos",
    "estado_fila",
    "ejecucion",
    "ejecuciones_de",
    "guardar_credenciales",
    "historial_rutas_extraccion",
    "iniciar_ejecucion",
    "leer_credenciales",
    "origen",
    "origenes",
    "poner_configuracion",
    "reemplazar_estado_fila",
    "registrar_version",
    "revertir_publicacion",
    "transaccion",
    "ultima_ejecucion_completada",
    "version",
    "version_vigente",
    "versiones",
    "versiones_max_de",
}


def test_la_fachada_es_la_misma_clase_en_paquete_y_modulo():
    assert paquete.Repositorio is Repositorio
    assert modulo_repositorio.Repositorio is Repositorio


def test_la_superficie_publica_no_cambia():
    assert {n for n in dir(Repositorio) if not n.startswith("_")} == SUPERFICIE_PUBLICA


def test_el_constructor_mantiene_su_firma():
    firma = inspect.signature(Repositorio.__init__)
    assert list(firma.parameters) == ["self", "ruta", "reloj"]
    assert firma.parameters["reloj"].kind is inspect.Parameter.KEYWORD_ONLY


def test_los_modulos_privados_no_entraron_en_la_api_del_paquete():
    assert not any(n.startswith("_") for n in paquete.__all__)


def test_el_puerto_del_bundle_esta_expuesto_con_su_superficie():
    assert "RepositorioBundle" in paquete.__all__
    metodos = {n for n in dir(RepositorioBundle) if not n.startswith("_")}
    assert metodos == {"exportar", "vista_previa", "importar"}
    firma = inspect.signature(RepositorioBundle.__init__)
    assert list(firma.parameters) == ["self", "repositorio_fabrica"]
    assert list(inspect.signature(RepositorioBundle.importar).parameters) == [
        "self",
        "contenido",
        "actor",
        "motivacion",
        "decision",
    ]


def test_el_puerto_de_origenes_declara_la_misma_superficie_que_su_implementacion():
    """Criterio 4 de B57: el protocolo y `RepositorioOrigenes` no vuelven a divergir
    (en B53 `salud()` existió solo en la implementación, fuera del `PuertoOrigenes`)."""
    assert {n for n in dir(RepositorioOrigenes) if not n.startswith("_")} == {
        n for n in dir(PuertoOrigenes) if not n.startswith("_")
    }
