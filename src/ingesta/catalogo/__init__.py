"""Modelo de datos y consultas del catálogo: orígenes, campos, ejecuciones y versiones.

También genera el bundle de exportación de configuración; publica el puerto del
historial de rutas de extracción (INTF-catalogo-rutas-extraccion) que consume B09 y el
puerto de alta/listado de orígenes (INTF-catalogo-origenes) que consume B23.
"""

from .origenes import (
    ESTADOS_ORIGEN,
    TIPOS_DESTINO_DISPONIBLES,
    TIPOS_ORIGEN_DISPONIBLES,
    ErrorAltaOrigen,
    PuertoOrigenes,
    ResumenOrigen,
    SolicitudAltaOrigen,
    SolicitudDestino,
    calcular_estado_origen,
    validar_configuracion_extraccion,
)
from .rutas import (
    ORIGENES_CAMBIO,
    EventoRutaExtraccion,
    PuertoRutasExtraccion,
    validar_contexto_cambio,
)

__all__ = [
    "ESTADOS_ORIGEN",
    "ORIGENES_CAMBIO",
    "TIPOS_DESTINO_DISPONIBLES",
    "TIPOS_ORIGEN_DISPONIBLES",
    "ErrorAltaOrigen",
    "EventoRutaExtraccion",
    "PuertoOrigenes",
    "PuertoRutasExtraccion",
    "ResumenOrigen",
    "SolicitudAltaOrigen",
    "SolicitudDestino",
    "calcular_estado_origen",
    "validar_configuracion_extraccion",
    "validar_contexto_cambio",
]
