# Implementación de PuertoOrigenes (B23, INTF-catalogo-origenes) sobre Repositorio: única
# vía por la que `web`, a través de `catalogo`, da de alta y lista orígenes sin SQL propio.
#
# Abre una conexión nueva por llamada (``repositorio_fabrica``) en vez de compartir una
# sola: sqlite3 exige que cada conexión se use desde el hilo que la creó, y el hilo que
# atiende una petición ASGI (uvicorn o `TestClient`) no tiene por qué ser el que montó la
# composición. Es el mismo patrón que ya usa el despachador (nucleo/despachador.py).

from collections.abc import Callable

from ingesta.catalogo import (
    TIPOS_DESTINO_DISPONIBLES,
    TIPOS_ORIGEN_DISPONIBLES,
    ErrorAltaOrigen,
    ResumenOrigen,
    SaludOrigen,
    SolicitudAltaOrigen,
    SolicitudDestino,
    calcular_estado_origen,
    calcular_salud,
    validar_configuracion_extraccion,
)
from ingesta.config import leer_umbral_retraso

from .identificadores import normalizar_identificador
from .modelos import ErrorNombreColisiona, OrigenRegistro
from .repositorio import Repositorio


class RepositorioOrigenes:
    """Adaptación de `Repositorio` al `PuertoOrigenes` que consume `web` (criterio 4 de B23).

    Cada alta válida es una única operación del catálogo: si el destino es `csv` y no
    existe uno ya registrado con esa carpeta, se registra antes del origen; si el alta
    del origen falla después (p. ej. nombre duplicado), ese destino csv queda disponible
    para un intento posterior con la misma carpeta en vez de perderse.

    Los rechazos del formulario salen como `ErrorAltaOrigen` con código estable de i18n
    (criterio 8 de B23): aquí no se compone ningún texto visible.
    """

    def __init__(self, repositorio_fabrica: Callable[[], Repositorio]) -> None:
        self._fabrica = repositorio_fabrica

    def listar(self) -> list[ResumenOrigen]:
        with self._fabrica() as repo:
            return [self._resumen(repo, origen) for origen in repo.origenes()]

    def salud(self) -> list[SaludOrigen]:
        """La salud persistida de todos los orígenes (B53), sin migración nueva.

        Solo evidencia existente: `origen` (``creado_en``, ``programacion_activa``,
        ``frecuencia``), su última ejecución COMPLETADA (una abierta no cuenta, como en
        ``listar``) y `umbral_retraso_segundos` de Configuracion (NFR6: sin la clave,
        el error la nombra; nada en duro). El reloj es el del `Repositorio` de esta
        llamada — inyectable en pruebas —, así que el mismo estado se reproduce tras
        cerrar y reabrir la aplicación: no hay memoria entre llamadas.
        """
        with self._fabrica() as repo:
            umbral = leer_umbral_retraso(repo.configuracion)
            ahora = repo.ahora()
            return [
                calcular_salud(
                    origen_id=origen.id,
                    programacion_activa=origen.programacion_activa,
                    frecuencia=origen.frecuencia,
                    creado_en=origen.creado_en,
                    iniciada=ultima.iniciada if ultima else None,
                    terminada=ultima.terminada if ultima else None,
                    resultado=ultima.resultado if ultima else None,
                    detalle_error=ultima.detalle_error if ultima else None,
                    ahora=ahora,
                    umbral_retraso=umbral,
                )
                for origen in repo.origenes()
                for ultima in (repo.ultima_ejecucion_completada(origen.id),)
            ]

    def dar_de_alta(self, solicitud: SolicitudAltaOrigen) -> ResumenOrigen:
        if solicitud.tipo not in TIPOS_ORIGEN_DISPONIBLES:
            raise ErrorAltaOrigen("alta_error_tipo_desconocido", tipo=solicitud.tipo)
        configuracion = validar_configuracion_extraccion(solicitud.configuracion_extraccion_json)
        # antes de crear destino alguno: un nombre del que no se puede derivar tabla o
        # carpeta nunca llegará a registrarse
        try:
            normalizar_identificador(solicitud.nombre)
        except ValueError:
            raise ErrorAltaOrigen(
                "alta_error_nombre_no_normalizable", nombre=solicitud.nombre
            ) from None
        with self._fabrica() as repo:
            destino_id = self._resolver_destino(repo, solicitud.destino)
            try:
                origen = repo.crear_origen(
                    solicitud.nombre,
                    solicitud.tipo,
                    url=solicitud.url,
                    descripcion=solicitud.descripcion,
                    configuracion_extraccion=configuracion,
                    politica_versiones=solicitud.politica_versiones,
                    destino_id=destino_id,
                    clave=solicitud.clave,
                )
            except ErrorNombreColisiona as error:
                raise ErrorAltaOrigen(
                    "alta_error_nombre_colisiona",
                    nombre=error.nombre,
                    existente=error.existente,
                ) from error
            return self._resumen(repo, origen)

    def _resolver_destino(self, repo: Repositorio, destino: SolicitudDestino) -> str:
        if destino.tipo not in TIPOS_DESTINO_DISPONIBLES:
            raise ErrorAltaOrigen("alta_error_destino_no_soportado", destino=destino.tipo)
        if destino.tipo == "sqlite_interna":
            return repo.destino_por_defecto().id
        carpeta = (destino.carpeta or "").strip()
        if not carpeta:
            raise ErrorAltaOrigen("alta_error_destino_csv_sin_carpeta")
        for existente in repo.destinos():
            if existente.tipo == "csv" and existente.configuracion.get("carpeta") == carpeta:
                return existente.id
        nuevo = repo.crear_destino(f"csv:{carpeta}", "csv", configuracion={"carpeta": carpeta})
        return nuevo.id

    def _resumen(self, repo: Repositorio, origen: OrigenRegistro) -> ResumenOrigen:
        destino = repo.destino(origen.destino_id)
        ultima = repo.ultima_ejecucion_completada(origen.id)
        estado = calcular_estado_origen(
            programacion_activa=origen.programacion_activa,
            frecuencia=origen.frecuencia,
            resultado_ultima_ejecucion=ultima.resultado if ultima else None,
        )
        return ResumenOrigen(
            id=origen.id,
            nombre=origen.nombre,
            tipo=origen.tipo,
            destino_tipo=destino.tipo,
            estado=estado,
            carpeta_id=origen.carpeta_id,
        )
