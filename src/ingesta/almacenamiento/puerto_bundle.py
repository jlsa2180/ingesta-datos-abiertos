# Implementación de PuertoBundle (B15) sobre Repositorio: exportación determinista de una
# selección de orígenes, vista previa de solo lectura e importación atómica con remapeo
# de identificadores. Única vía por la que el bundle toca el plano de control; el modelo
# y la validación pura viven en `catalogo.bundle`.
#
# La importación NO envuelve las operaciones auditadas del historial de rutas en otra
# transacción: `crear_campo`/`cambiar_ruta_extraccion` abren su propio BEGIN IMMEDIATE y
# no anidan (CONTRACT-historial-rutas-atomico). El lote completo se escribe aquí con las
# mismas INSERT del catálogo dentro de UNA sola transacción, anexando a mano el evento
# inicial de cada campo con origen_cambio="importacion": si cualquier escritura falla,
# el rollback del lote no deja destinos, carpetas, orígenes, campos ni eventos parciales.

import json
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass

from ingesta.catalogo import (
    DECISION_SIN_CONFLICTOS,
    SCHEMA_VERSION,
    AltaPrevista,
    BundleCampo,
    BundleCarpeta,
    BundleDatos,
    BundleDestino,
    BundleOrigen,
    ConflictoBundle,
    ErrorBundle,
    ResumenImportacion,
    ReutilizacionPrevista,
    VistaPreviaBundle,
    bundle_a_dict,
    bundle_de_dict,
    bundle_de_texto,
    cortesia_exportable,
    exigir_url_sin_credenciales,
    forma_canonica_carpeta,
    serializar_bundle,
    validar_contexto_cambio,
)

from ._catalogo import _nuevo_id
from .identificadores import SUFIJO_HISTORICO, normalizar_identificador
from .modelos import CampoRegistro, CarpetaRegistro, DestinoRegistro, OrigenRegistro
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

        Solo lectura: valida el bundle, lo contrasta contra el catálogo con las mismas
        reglas canónicas (normalización de orígenes, forma canónica de carpetas hermanas,
        reutilización del destino interno y del csv con configuración idéntica) y no
        escribe nada, ni hace HTTP ni programa trabajos.
        """
        datos = bundle_de_texto(contenido)
        with self._fabrica() as repo:
            return _planificar(repo, datos).vista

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
            plan = _planificar(repo, datos)  # dentro del BEGIN IMMEDIATE: sin carreras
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
        destinos: dict[str, DestinoRegistro] = {}
        carpetas: dict[str, CarpetaRegistro] = {}
        campos: list[BundleCampo] = []
        for origen in elegidos.values():
            destino = repo.destino(origen.destino_id)
            destinos[destino.id] = destino
            id_carpeta = origen.carpeta_id
            while id_carpeta is not None and id_carpeta not in carpetas:
                carpeta = repo.carpeta(id_carpeta)
                carpetas[carpeta.id] = carpeta
                id_carpeta = carpeta.carpeta_padre_id
            campos.extend(_campo_de(c) for c in repo.campos_de(origen.id))
        bruto = BundleDatos(
            schema_version=SCHEMA_VERSION,
            destinos=tuple(sorted((_destino_de(d) for d in destinos.values()), key=lambda d: d.id)),
            carpetas=tuple(_carpeta_de(c) for c in carpetas.values()),
            origenes=tuple(_origen_de(o) for o in elegidos.values()),
            campos=tuple(campos),
        )
        # lo exportado se autovalida contra el mismo esquema 1 que exigirá el importador:
        # una configuración no canónica (URL con credenciales, frecuencia extraña, un csv
        # sin carpeta) nunca produce un bundle que luego no se pueda importar
        return bundle_de_dict(bundle_a_dict(bruto))

    # -- importación

    def _ejecutar(
        self, repo: Repositorio, plan: "_Plan", *, actor: str, motivacion: str
    ) -> ResumenImportacion:
        carpeta_local = dict(plan.local_carpeta_de)
        for carpeta in plan.altas_carpeta:  # ancestros primero: el padre ya está resuelto
            padre = (
                carpeta_local.get(carpeta.carpeta_padre_id) if carpeta.carpeta_padre_id else None
            )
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

    def _insertar_carpeta(
        self, repo: Repositorio, carpeta: BundleCarpeta, carpeta_padre_id: str | None
    ) -> str:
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


@dataclass(frozen=True)
class _Plan:
    """Lo que la importación haría contra el estado actual del catálogo."""

    vista: VistaPreviaBundle
    altas_carpeta: tuple[BundleCarpeta, ...]
    local_carpeta_de: Mapping[str, str]
    altas_destino: tuple[BundleDestino, ...]
    local_destino_de: Mapping[str, str]
    destinos_reutilizados: int
    altas_origen: tuple[BundleOrigen, ...]
    campos_de: Mapping[str, tuple[BundleCampo, ...]]


def _primer_choque_de(
    forma: str, pares: list[tuple[str, str]] | list[tuple[str, str | None]]
) -> str | None:
    """El nombre de la forma que ya está tomada, con las reglas de `crear_origen`.

    Chocan la forma idéntica y la reserva del sufijo ``__historico`` en cualquiera de
    los dos órdenes: la tabla de datos de uno sería la tabla histórica del otro.
    """
    return next(
        (
            nombre
            for nombre, forma_local in pares
            if forma_local is not None
            and (
                forma == forma_local
                or forma == forma_local + SUFIJO_HISTORICO
                or forma_local == forma + SUFIJO_HISTORICO
            )
        ),
        None,
    )


def _planificar(repo: Repositorio, datos: BundleDatos) -> _Plan:
    """Clasifica cada entidad del bundle contra el catálogo sin escribir nada.

    Reutilizaciones compatibles: el destino SQLite interno (siempre el de esta
    instalación) y todo csv ya registrado con la misma carpeta (la regla canónica de
    reutilización del alta de orígenes, B23); carpetas existentes con la misma forma
    canónica bajo el mismo padre (la regla de hermanas de B16). Conflictos: orígenes
    cuyo nombre normalizado choca con uno existente u ocupa su tabla histórica
    reservada (las mismas reglas de `crear_origen`), o con otro origen del propio
    bundle. Todo lo demás se daría de alta.
    """
    reutilizaciones: list[ReutilizacionPrevista] = []
    conflictos: list[ConflictoBundle] = []

    local_destino_de: dict[str, str] = {}
    altas_destino: list[BundleDestino] = []
    for destino in datos.destinos:
        if destino.tipo == "sqlite_interna":
            por_defecto = repo.destino_por_defecto()
            local_destino_de[destino.id] = por_defecto.id
            reutilizaciones.append(
                ReutilizacionPrevista("destino", por_defecto.nombre, "destino interno local")
            )
            continue
        carpeta_csv = str(destino.configuracion["carpeta"])
        existente = next(
            (
                d
                for d in repo.destinos()
                if d.tipo == "csv" and d.configuracion.get("carpeta") == carpeta_csv
            ),
            None,
        )
        if existente is not None:
            local_destino_de[destino.id] = existente.id
            reutilizaciones.append(
                ReutilizacionPrevista("destino", existente.nombre, f"csv en {carpeta_csv}")
            )
        else:
            altas_destino.append(destino)

    carpetas_locales = repo.carpetas()
    local_carpeta_de: dict[str, str] = {}
    altas_carpeta: list[BundleCarpeta] = []
    for carpeta in datos.carpetas:  # ancestros primero (orden canónico de `bundle_de_dict`)
        padre_local = (
            local_carpeta_de.get(carpeta.carpeta_padre_id) if carpeta.carpeta_padre_id else None
        )
        forma = forma_canonica_carpeta(carpeta.nombre)
        existente = next(
            (
                c
                for c in carpetas_locales
                if c.carpeta_padre_id == padre_local and forma_canonica_carpeta(c.nombre) == forma
            ),
            None,
        )
        if existente is not None:
            local_carpeta_de[carpeta.id] = existente.id
            reutilizaciones.append(
                ReutilizacionPrevista("carpeta", existente.nombre, "misma forma canónica")
            )
        else:
            altas_carpeta.append(carpeta)

    formas_locales = [
        (origen.nombre, normalizar_identificador(origen.nombre)) for origen in repo.origenes()
    ]
    formas_bundle: list[tuple[str, str]] = []  # (nombre, forma), igual que las locales
    altas_origen: list[BundleOrigen] = []
    campos_de: dict[str, tuple[BundleCampo, ...]] = {}
    for origen in datos.origenes:
        try:
            forma = normalizar_identificador(origen.nombre)
        except ValueError:
            raise ErrorBundle(
                "bundle_error_valor_no_valido",
                campo="origenes.nombre",
                entidad="origenes",
                detalle=f"el nombre {origen.nombre!r} no deriva identificador",
            ) from None
        choque = _primer_choque_de(forma, formas_locales)
        if choque is None:  # dos orígenes del propio bundle que chocan entre sí
            choque = _primer_choque_de(forma, formas_bundle)
        if choque is not None:
            conflictos.append(ConflictoBundle("origen", origen.nombre, choque))
            continue
        formas_bundle.append((origen.nombre, forma))
        altas_origen.append(origen)
        campos_de[origen.id] = tuple(c for c in datos.campos if c.origen_id == origen.id)

    nombre_de_origen = {origen.id: origen.nombre for origen in datos.origenes}
    nombre_de_carpeta = {carpeta.id: carpeta.nombre for carpeta in datos.carpetas}
    altas = [
        *(
            AltaPrevista(
                "carpeta",
                carpeta.nombre,
                "raíz"
                if carpeta.carpeta_padre_id is None
                else f"bajo {nombre_de_carpeta.get(carpeta.carpeta_padre_id, '?')}",
            )
            for carpeta in altas_carpeta
        ),
        *(AltaPrevista("destino", d.nombre, d.tipo) for d in altas_destino),
        *(AltaPrevista("origen", o.nombre, o.tipo) for o in altas_origen),
        *(
            AltaPrevista("campo", campo.nombre_tecnico, f"de {nombre_de_origen[campo.origen_id]}")
            for origen in altas_origen
            for campo in campos_de[origen.id]
        ),
    ]
    vista = VistaPreviaBundle(
        altas=tuple(altas),
        reutilizaciones=tuple(reutilizaciones),
        conflictos=tuple(conflictos),
    )
    return _Plan(
        vista=vista,
        altas_carpeta=tuple(altas_carpeta),
        local_carpeta_de=local_carpeta_de,
        altas_destino=tuple(altas_destino),
        local_destino_de=local_destino_de,
        destinos_reutilizados=len(local_destino_de),
        altas_origen=tuple(altas_origen),
        campos_de=campos_de,
    )


def _destino_de(destino: DestinoRegistro) -> BundleDestino:
    """El destino exportable: el interno solo como tipo lógico; nunca credenciales."""
    return BundleDestino(
        id=destino.id,
        nombre=destino.nombre,
        tipo=destino.tipo,
        configuracion={} if destino.tipo == "sqlite_interna" else dict(destino.configuracion),
    )


def _carpeta_de(carpeta: CarpetaRegistro) -> BundleCarpeta:
    return BundleCarpeta(
        id=carpeta.id, nombre=carpeta.nombre, carpeta_padre_id=carpeta.carpeta_padre_id
    )


def _origen_de(origen: OrigenRegistro) -> BundleOrigen:
    """El origen exportable: todo lo configurado, nada operativo ni credencial."""
    return BundleOrigen(
        id=origen.id,
        nombre=origen.nombre,
        descripcion=origen.descripcion,
        tipo=origen.tipo,
        url=exigir_url_sin_credenciales(origen.url),
        configuracion_extraccion=dict(origen.configuracion_extraccion),
        programacion_activa=origen.programacion_activa,
        frecuencia=origen.frecuencia,
        politica_versiones=origen.politica_versiones,
        cortesia=cortesia_exportable(origen.cortesia),
        destino_id=origen.destino_id,
        carpeta_id=origen.carpeta_id,
        clave=tuple(origen.clave),
        versiones_max=origen.versiones_max,
    )


def _campo_de(campo: CampoRegistro) -> BundleCampo:
    return BundleCampo(
        id=campo.id,
        origen_id=campo.origen_id,
        nombre_tecnico=campo.nombre_tecnico,
        nombre_visible=campo.nombre_visible,
        descripcion=campo.descripcion,
        tipo_dato=campo.tipo_dato,
        ruta_extraccion=campo.ruta_extraccion,
        incluido=campo.incluido,
    )
