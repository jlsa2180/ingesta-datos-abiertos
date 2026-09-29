# Puerto de consulta del historial de ejecuciones (B24, INTF-catalogo-ejecuciones): DTOs
# inmutables con exactamente lo que B20 escribió en cada `Ejecucion`, un filtro cerrado y
# el protocolo de acceso, sin SQL ni HTTP. `almacenamiento` lo implementa sobre
# `Repositorio`; `web` solo conoce este módulo (regla de dependencias de B23/B24).

from dataclasses import dataclass
from datetime import datetime
from typing import Protocol, runtime_checkable

# Resultados finales que el listado acepta como filtro explícito (criterio 2 de B24): los
# mismos literales que la tabla `ejecucion` admite en `resultado` (CHECK de la migración 1
# y RESULTADOS_EJECUCION de almacenamiento.modelos). Se repiten aquí a propósito: ni este
# puerto ni `web` pueden importar `almacenamiento`.
RESULTADOS_FILTRO = ("ok", "ok_sin_cambios", "ok_con_cambios", "error")

# Opción de filtro para las ejecuciones todavía abiertas (resultado aún nulo).
FILTRO_EN_CURSO = "en_curso"

# El conjunto cerrado completo que `validar_filtro_ejecucion` acepta.
FILTROS_EJECUCION = (*RESULTADOS_FILTRO, FILTRO_EN_CURSO)


class ErrorFiltroEjecucion(ValueError):
    """El filtro pedido no está entre los cerrados del puerto (criterio 2 de B24).

    Igual que `ErrorAltaOrigen`, no transporta texto por idioma: ``codigo`` es una clave
    estable de los catálogos i18n que `web` presentará con un 400, y ``parametros``
    aporta los valores para interpolar en la plantilla de cada idioma.
    """

    def __init__(self, codigo: str, /, **parametros: str) -> None:
        super().__init__(codigo)
        self.codigo = codigo
        self.parametros: dict[str, str] = {clave: str(valor) for clave, valor in parametros.items()}


@dataclass(frozen=True)
class EjecucionConsulta:
    """Una ejecución lista para presentar: exactamente lo que B20 persistió, nada más.

    ``resultado`` es None mientras la ejecución sigue en curso; en ese caso la duración,
    el fin y los conteos también son None: la consulta no recalcula ni inventa datos
    (criterio 5 de B24). Congelado: por este puerto el historial no se puede modificar.
    """

    id: str
    tipo: str
    iniciada: datetime
    terminada: datetime | None
    duracion_ms: int | None
    resultado: str | None
    detalle_error: str | None
    filas_nuevas: int | None
    filas_cambiadas: int | None
    filas_eliminadas: int | None


@runtime_checkable
class PuertoEjecuciones(Protocol):
    """Lo que `web` consume para consultar las ejecuciones de un origen (B24).

    Todo lo que la interfaz debe responder 404 sale como ``KeyError``: origen inexistente,
    ejecución inexistente o ejecución que no pertenece al origen pedido. El mismo error
    para los tres casos es deliberado: ningún consumidor puede distinguirlos y así la
    consulta no revela ejecuciones de otro origen (criterio 3 de B24).
    """

    def listar(self, origen_id: str, filtro: str | None = None) -> list[EjecucionConsulta]: ...

    def detalle(self, origen_id: str, ejecucion_id: str) -> EjecucionConsulta: ...


def validar_filtro_ejecucion(filtro: str | None) -> str | None:
    """El filtro normalizado (None = todas) o `ErrorFiltroEjecucion` si es desconocido.

    Vacío o solo espacios equivale a no filtrar. Un valor fuera del conjunto cerrado se
    rechaza aquí, antes de tocar la base: nunca se convierte en SQL libre (criterio 2
    de B24); la consulta solo acepta estos literales.
    """
    if filtro is None:
        return None
    filtro = filtro.strip()
    if not filtro:
        return None
    if filtro not in FILTROS_EJECUCION:
        raise ErrorFiltroEjecucion("ejecuciones_error_filtro", filtro=filtro)
    return filtro
