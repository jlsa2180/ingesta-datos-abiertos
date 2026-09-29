# La fachada Repositorio conserva su ruta de importación, constructor y superficie pública (B29).

import inspect

import ingesta.almacenamiento as paquete
import ingesta.almacenamiento.repositorio as modulo_repositorio
from ingesta.almacenamiento import Repositorio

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
    "historial_rutas_extraccion",
    "iniciar_ejecucion",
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
