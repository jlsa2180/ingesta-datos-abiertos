# Implementación de PuertoBundle (B15) sobre Repositorio: exportación determinista de una
# selección de orígenes, vista previa de solo lectura e importación atómica con remapeo
# de identificadores. Única vía por la que el bundle toca el plano de control; el modelo
# y la validación pura viven en `catalogo.bundle` y el plan sin escrituras en
# `_bundle_plan.py` (compartido por la vista previa y la importación).
#
# La importación NO envuelve las operaciones auditadas del historial de rutas en otra
# transacción: `crear_campo`/`cambiar_ruta_extraccion` abren su propio BEGIN IMMEDIATE y
# no anidan (CONTRACT-historial-rutas-atomico). El lote completo se escribe aquí con las
# mismas INSERT del catálogo dentro de UNA sola transacción, anexando a mano el evento
# inicial de cada campo con origen_cambio="importacion": si cualquier escritura falla,
# el rollback del lote no deja destinos, carpetas, orígenes, campos ni eventos parciales.

import json
from collections.abc import Callable, Iterable

from ingesta.catalogo import (
    DECISION_SIN_CONFLICTOS,
    SCHEMA_VERSION,
    BundleCampo,
    BundleDatos,
    BundleDestino,
    BundleOrigen,
    ErrorBundle,
    ResumenImportacion,
    VistaPreviaBundle,
    bundle_a_dict,
    bundle_de_dict,
    bundle_de_texto,
    serializar_bundle,
    validar_contexto_cambio,
)

from ._bundle_plan import (
    _Plan,
    campo_exportable,
    carpeta_exportable,
    destino_exportable,
    origen_exportable,
    planificar,
)
from ._catalogo import _nuevo_id
from .modelos import OrigenRegistro
from .repositorio import Repositorio


class RepositorioBundle:
    """Adaptación de `Repositorio` al `PuertoBundle` (B15): exportar, previsualizar, importar.

    Misma disciplina que los puertos de B23/B24/B16: abre una conexión nueva por llamada
    (`repositorio_fabrica` inyectada). La vista previa solo lee; la importación rehace el
    plan DENTRO del `BEGIN IMMEDIATE` (nadie se cuela entre la detección de colisiones y
    la escritura) y exige la decisión explícita sin conflictos.
    """

    def __init__(self, repositorio_fabrica: Callable[[], Repositorio]) -> None:
        self._fabrica = repositorio_fabrica

    def exportar(self, ids_origenes: Iterable[str]) -> bytes:
        """El bundle del esquema 1 con solo los orígenes pedidos, en JSON UTF-8 determinista.

        Incluye únicamente los destinos referenciados, las carpetas necesarias con todos
        sus ancestros, los campos de cada origen y su configuración exportable; nunca
        credenciales, ejecuciones, versiones, salud ni fechas operativas. La salida pasa
        por la misma validación del esquema 1 que después exigirá el importador.
        """
        with self._fabrica() as repo:
            datos = self._recolectar(repo, ids_origenes)
        return serializar_bundle(datos)

    def vista_previa(self, contenido: bytes | str) -> VistaPreviaBundle:
        """Qué haría la importación: altas, reutilizaciones compatibles y conflictos.

        Solo lectura: valida el bundle y lo contrasta contra el catálogo con las mismas
        reglas canónicas (`_bundle_plan.planificar`) sin escribir nada, ni hacer HTTP ni
        programar trabajos.
        """
        datos = bundle_de_texto(contenido)
        with self._fabrica() as repo:
            return planificar(repo, datos).vista

    def importar(
        self, contenido: bytes | str, *, actor: str, motivacion: str, decision: str
    ) -> ResumenImportacion:
        """Crea todo el lote en una única operación atómica, o nada.

        Exige el bundle ya validado (se revalida aquí) y la decisión explícita
        `DECISION_SIN_CONFLICTOS`: un conflicto aborta sin escribir. Remapea los
        identificadores del bundle a locales, reutiliza el destino SQLite interno y los
        csv idénticos, conserva el árbol y la asignación de cada origen, y audita el alta
        inicial de cada campo con actor, motivación y `origen_cambio="importacion"`.
        """
        validar_contexto_cambio(actor, motivacion, "importacion")
        if decision != DECISION_SIN_CONFLICTOS:
            raise ErrorBundle("bundle_error_decision", decision=decision)
        datos = bundle_de_texto(contenido)
        with self._fabrica() as repo, repo.transaccion():
            plan = planificar(repo, datos)  # dentro del BEGIN IMMEDIATE: sin carreras
            if not plan.vista.sin_conflictos:
                conflicto = plan.vista.conflictos[0]
                raise ErrorBundle(
                    "bundle_error_conflictos",
                    entidad=conflicto.entidad,
                    nombre=conflicto.nombre,
                    existente=conflicto.existente,
                )
            return self._ejecutar(repo, plan, actor=actor, motivacion=motivacion)

    # -- exportación

    def _recolectar(self, repo: Repositorio, ids_origenes: Iterable[str]) -> BundleDatos:
        """Lee la selección y levanta el bundle: solo lo referenciado y exportable."""
        elegidos: dict[str, OrigenRegistro] = {}
        for id_origen in ids_origenes:
            if id_origen not in elegidos:
                elegidos[id_origen] = repo.origen(id_origen)  # KeyError si no existe
        destinos: dict[str, object] = {}
        carpetas: dict[str, object] = {}
        campos: list[BundleCampo] = []
        for origen in elegidos.values():
            destino = repo.destino(origen.destino_id)
            destinos[destino.id] = destino
            id_carpeta = origen.carpeta_id
            while id_carpeta is not None and id_carpeta not in carpetas:
                carpeta = repo.carpeta(id_carpeta)
                carpetas[carpeta.id] = carpeta
                id_carpeta = carpeta.carpeta_padre_id
            campos.extend(campo_exportable(c) for c in repo.campos_de(origen.id))
        bruto = BundleDatos(
            schema_version=SCHEMA_VERSION,
            destinos=tuple(
                sorted(
                    (destino_exportable(d) for d in destinos.values()),  # type: ignore[arg-type]
                    key=lambda d: d.id,
                )
            ),
            carpetas=tuple(
                carpeta_exportable(c)
                for c in carpetas.values()  # type: ignore[arg-type]
            ),
            origenes=tuple(origen_exportable(o) for o in elegidos.values()),
            campos=tuple(campos),
        )
        # lo exportado se autovalida contra el mismo esquema 1 que exigirá el importador:
        # una configuración no canónica (URL con credenciales, frecuencia extraña, un csv
        # sin carpeta) nunca produce un bundle que luego no se pueda importar
        return bundle_de_dict(bundle_a_dict(bruto))

    # -- importación

    def _ejecutar(
        self, repo: Repositorio, plan: _Plan, *, actor: str, motivacion: str
    ) -> ResumenImportacion:
        carpeta_local = dict(plan.local_carpeta_de)
        for carpeta in plan.altas_carpeta:  # ancestros primero: el padre ya está resuelto
            if carpeta.carpeta_padre_id is None:
                padre = None
            else:
                # el plan solo da de alta con el padre ya local: reutilizado (viene en
                # local_carpeta_de) o alta previa de este mismo bucle; nunca una raíz
                padre = carpeta_local[carpeta.carpeta_padre_id]
            carpeta_local[carpeta.id] = self._insertar_carpeta(repo, carpeta, padre)
        destino_local = dict(plan.local_destino_de)
        for destino in plan.altas_destino:
            destino_local[destino.id] = self._insertar_destino(repo, destino)
        campos_creados = 0
        for origen in plan.altas_origen:
            origen_local = self._insertar_origen(
                repo,
                origen,
                destino_local[origen.destino_id],
                carpeta_local.get(origen.carpeta_id),
            )
            for campo in plan.campos_de[origen.id]:
                self._insertar_campo(repo, campo, origen_local, actor=actor, motivacion=motivacion)
                campos_creados += 1
        return ResumenImportacion(
            carpetas_creadas=len(plan.altas_carpeta),
            destinos_creados=len(plan.altas_destino),
            destinos_reutilizados=plan.destinos_reutilizados,
            origenes_creados=len(plan.altas_origen),
            campos_creados=campos_creados,
        )

    def _insertar_carpeta(self, repo: Repositorio, carpeta, carpeta_padre_id: str | None) -> str:
        id_local = _nuevo_id()
        repo.conexion.execute(
            "INSERT INTO carpeta (id, nombre, carpeta_padre_id, creado_en) VALUES (?, ?, ?, ?)",
            (id_local, carpeta.nombre, carpeta_padre_id, repo.ahora().isoformat()),
        )
        return id_local

    def _insertar_destino(self, repo: Repositorio, destino: BundleDestino) -> str:
        id_local = _nuevo_id()
        repo.conexion.execute(
            "INSERT INTO destino (id, nombre, tipo, configuracion, credenciales_ref, por_defecto)"
            " VALUES (?, ?, ?, ?, NULL, 0)",
            (
                id_local,
                destino.nombre,
                destino.tipo,
                json.dumps(dict(destino.configuracion), ensure_ascii=False),
            ),
        )
        return id_local

    def _insertar_origen(
        self, repo: Repositorio, origen: BundleOrigen, destino_id: str, carpeta_id: str | None
    ) -> str:
        id_local = _nuevo_id()
        instante = repo.ahora().isoformat()
        repo.conexion.execute(
            """INSERT INTO origen (id, nombre, descripcion, carpeta_id, tipo, url,
                   configuracion_extraccion, programacion_activa, frecuencia,
                   politica_versiones, cortesia, destino_id, clave, versiones_max,
                   credenciales_ref, creado_en, actualizado_en, ultimo_error)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, NULL, ?, ?, NULL)""",
            (
                id_local,
                origen.nombre,
                origen.descripcion,
                carpeta_id,
                origen.tipo,
                origen.url,
                json.dumps(dict(origen.configuracion_extraccion), ensure_ascii=False),
                int(origen.programacion_activa),
                origen.frecuencia,
                origen.politica_versiones,
                json.dumps(dict(origen.cortesia), ensure_ascii=False),
                destino_id,
                json.dumps(list(origen.clave), ensure_ascii=False),
                origen.versiones_max,
                instante,
                instante,
            ),
        )
        return id_local

    def _insertar_campo(
        self,
        repo: Repositorio,
        campo: BundleCampo,
        origen_id: str,
        *,
        actor: str,
        motivacion: str,
    ) -> str:
        id_local = _nuevo_id()
        repo.conexion.execute(
            """INSERT INTO campo (id, origen_id, nombre_tecnico, nombre_visible, descripcion,
                   tipo_dato, ruta_extraccion, incluido)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                id_local,
                origen_id,
                campo.nombre_tecnico,
                campo.nombre_visible,
                campo.descripcion,
                campo.tipo_dato,
                campo.ruta_extraccion,
                int(campo.incluido),
            ),
        )
        # el alta inicial queda auditada como importación: misma secuencia y fecha UTC
        # que anexaría `crear_campo` (CONTRACT-historial-rutas-atomico), sin reescribir
        # el historial de la instalación origen
        repo._anexar_evento_ruta(
            campo_id=id_local,
            origen_id=origen_id,
            ruta_anterior=None,
            ruta_nueva=campo.ruta_extraccion,
            actor=actor,
            motivacion=motivacion,
            origen_cambio="importacion",
        )
        return id_local
