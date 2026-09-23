# Humo del esqueleto: el paquete y sus seis subsistemas se importan y las utilidades base funcionan.

import importlib
from datetime import timedelta

import httpx
import pytest

import ingesta

SUBSISTEMAS = ["fuentes", "nucleo", "almacenamiento", "catalogo", "web", "config"]


def test_paquete_raiz_importable():
    assert importlib.import_module("ingesta") is ingesta


@pytest.mark.parametrize("nombre", SUBSISTEMAS)
def test_subsistema_importable(nombre):
    assert importlib.import_module(f"ingesta.{nombre}") is not None


def test_reloj_avanza_solo_cuando_la_prueba_lo_pide(reloj):
    antes = reloj.ahora()
    reloj.avanzar(timedelta(minutes=5))
    assert reloj.ahora() - antes == timedelta(minutes=5)


def test_respx_simula_http_sin_red_real(respx_mock):
    respx_mock.get("https://ejemplo.test/datos").respond(json={"estado": "ok"})
    with httpx.Client() as cliente:
        respuesta = cliente.get("https://ejemplo.test/datos")
    assert respuesta.json() == {"estado": "ok"}
