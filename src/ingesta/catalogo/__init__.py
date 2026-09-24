"""Modelo de datos y consultas del catálogo: orígenes, campos, ejecuciones y versiones.

También genera el bundle de exportación de configuración; publica el puerto del
historial de rutas de extracción (INTF-catalogo-rutas-extraccion) que consume B09.
"""

from .rutas import (
    ORIGENES_CAMBIO,
    EventoRutaExtraccion,
    PuertoRutasExtraccion,
    validar_contexto_cambio,
)

__all__ = [
    "ORIGENES_CAMBIO",
    "EventoRutaExtraccion",
    "PuertoRutasExtraccion",
    "validar_contexto_cambio",
]
