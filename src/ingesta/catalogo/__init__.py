"""Modelo de datos y consultas del catálogo: orígenes, campos, ejecuciones y versiones.

También genera el bundle de exportación de configuración; publica el puerto del
historial de rutas de extracción (INTF-catalogo-rutas-extraccion) que consume B09, el
puerto de alta/listado de orígenes (INTF-catalogo-origenes) que consume B23 y el puerto
de consulta del historial de ejecuciones (INTF-catalogo-ejecuciones) que consume B24.
"""

from .ejecuciones import (
    FILTRO_EN_CURSO,
    FILTROS_EJECUCION,
    RESULTADOS_FILTRO,
    EjecucionConsulta,
    ErrorFiltroEjecucion,
    PuertoEjecuciones,
    validar_filtro_ejecucion,
)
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
    "FILTRO_EN_CURSO",
    "FILTROS_EJECUCION",
    "ORIGENES_CAMBIO",
    "RESULTADOS_FILTRO",
    "TIPOS_DESTINO_DISPONIBLES",
    "TIPOS_ORIGEN_DISPONIBLES",
    "ErrorAltaOrigen",
    "ErrorFiltroEjecucion",
    "EjecucionConsulta",
    "EventoRutaExtraccion",
    "PuertoEjecuciones",
    "PuertoOrigenes",
    "PuertoRutasExtraccion",
    "ResumenOrigen",
    "SolicitudAltaOrigen",
    "SolicitudDestino",
    "calcular_estado_origen",
    "validar_configuracion_extraccion",
    "validar_contexto_cambio",
    "validar_filtro_ejecucion",
]
