# Regresión B31: los tipos de las anotaciones de abrir_destino (DestinoRegistro,
# Repositorio) solo se importan bajo TYPE_CHECKING; en Python 3.12, si la anotación
# se evalúa al importar, el fallo es NameError y no de tipo. Esta prueba importa la
# fachada y el módulo afectado de forma explícita, sin depender de la colección
# incidental de otras pruebas.

import importlib


def test_importa_fachada_almacenamiento():
    assert importlib.import_module("ingesta.almacenamiento") is not None


def test_importa_modulo_destino():
    assert importlib.import_module("ingesta.almacenamiento.destino") is not None
