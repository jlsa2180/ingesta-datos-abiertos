# Implementación de PuertoEjecuciones (B24, INTF-catalogo-ejecuciones) sobre Repositorio:
# única vía por la que `web`, a través de `catalogo`, consulta el historial de ejecuciones
# sin SQL propio y sin importar este subsistema.
#
# Misma propiedad de conexiones que RepositorioOrigenes (B23): abre una conexión nueva por
# llamada (``repositorio_fabrica``) porque el hilo que atiende una petición ASGI (uvicorn
# o `TestClient`) no tiene por qué ser el que montó la composición.

from collections.abc import Callable

from ingesta.catalogo import EjecucionConsulta, validar_filtro_ejecucion

from .modelos import EjecucionRegistro
from .repositorio import Repositorio


class RepositorioEjecuciones:
    """Adaptación de `Repositorio` al `PuertoEjecuciones` que consume `web` (B24).

    Solo consulta: las salidas son DTO congelados de `catalogo` con exactamente los datos
    auditables que B20 escribió (sin recalcular conteos ni resultados), y ninguna
    operación de este puerto escribe el historial.

    Todo lo que la interfaz debe responder 404 sale como ``KeyError`` —origen inexistente,
    ejecución inexistente o ejecución de otro origen—, sin distinguir cuál de los tres fue:
    así la consulta no revela la existencia de ejecuciones ajenas (criterio 3 de B24).
    """

    def __init__(self, repositorio_fabrica: Callable[[], Repositorio]) -> None:
        self._fabrica = repositorio_fabrica

    def listar(self, origen_id: str, filtro: str | None = None) -> list[EjecucionConsulta]:
        filtro_valido = validar_filtro_ejecucion(filtro)  # 400 antes de abrir la base
        with self._fabrica() as repo:
            repo.origen(origen_id)  # KeyError → 404: el origen de la URL no existe
            return [self._consulta(r) for r in repo.ejecuciones_de(origen_id, filtro_valido)]

    def detalle(self, origen_id: str, ejecucion_id: str) -> EjecucionConsulta:
        with self._fabrica() as repo:
            repo.origen(origen_id)
            ejecucion = repo.ejecucion(ejecucion_id)  # KeyError → 404: no existe
            if ejecucion.origen_id != origen_id:
                raise KeyError(  # existe, pero de otro origen: mismo 404, sin revelar nada
                    f"No existe la ejecución {ejecucion_id!r} en el origen {origen_id!r}"
                )
            return self._consulta(ejecucion)

    @staticmethod
    def _consulta(registro: EjecucionRegistro) -> EjecucionConsulta:
        """El registro privado convertido al DTO público del puerto, campo a campo."""
        return EjecucionConsulta(
            id=registro.id,
            tipo=registro.tipo,
            iniciada=registro.iniciada,
            terminada=registro.terminada,
            duracion_ms=registro.duracion_ms,
            resultado=registro.resultado,
            detalle_error=registro.detalle_error,
            filas_nuevas=registro.filas_nuevas,
            filas_cambiadas=registro.filas_cambiadas,
            filas_eliminadas=registro.filas_eliminadas,
        )
