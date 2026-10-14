# Migraciones versionadas del plano de control SQLite; siembra el destino por defecto.

import sqlite3
from collections.abc import Callable
from contextlib import contextmanager

MIGRACIONES: tuple[tuple[int, tuple[str, ...]], ...] = (
    (
        1,
        (
            """CREATE TABLE destino (
                id TEXT PRIMARY KEY,
                nombre TEXT NOT NULL UNIQUE,
                tipo TEXT NOT NULL CHECK (tipo IN ('sqlite_interna','csv','bd_externa')),
                configuracion TEXT NOT NULL DEFAULT '{}',
                credenciales_ref TEXT,
                por_defecto INTEGER NOT NULL DEFAULT 0 CHECK (por_defecto IN (0,1))
            )""",
            """CREATE TABLE carpeta (
                id TEXT PRIMARY KEY,
                nombre TEXT NOT NULL,
                carpeta_padre_id TEXT REFERENCES carpeta(id),
                creado_en TEXT NOT NULL
            )""",
            """CREATE TABLE origen (
                id TEXT PRIMARY KEY,
                nombre TEXT NOT NULL UNIQUE,
                descripcion TEXT NOT NULL DEFAULT '',
                carpeta_id TEXT REFERENCES carpeta(id),
                tipo TEXT NOT NULL,
                url TEXT NOT NULL DEFAULT '',
                configuracion_extraccion TEXT NOT NULL DEFAULT '{}',
                programacion_activa INTEGER NOT NULL DEFAULT 0,
                frecuencia TEXT,
                politica_versiones TEXT NOT NULL DEFAULT 'solo_ultima'
                    CHECK (politica_versiones IN ('solo_ultima','historico')),
                cortesia TEXT NOT NULL DEFAULT '{}',
                destino_id TEXT NOT NULL REFERENCES destino(id),
                clave TEXT NOT NULL DEFAULT '[]',
                versiones_max INTEGER,
                credenciales_ref TEXT,
                creado_en TEXT NOT NULL,
                actualizado_en TEXT NOT NULL,
                ultimo_error TEXT
            )""",
            """CREATE TABLE campo (
                id TEXT PRIMARY KEY,
                origen_id TEXT NOT NULL REFERENCES origen(id) ON DELETE CASCADE,
                nombre_tecnico TEXT NOT NULL,
                nombre_visible TEXT NOT NULL,
                descripcion TEXT NOT NULL DEFAULT '',
                tipo_dato TEXT,
                ruta_extraccion TEXT,
                incluido INTEGER NOT NULL DEFAULT 1,
                UNIQUE (origen_id, nombre_tecnico)
            )""",
            """CREATE TABLE ejecucion (
                id TEXT PRIMARY KEY,
                origen_id TEXT NOT NULL REFERENCES origen(id) ON DELETE CASCADE,
                tipo TEXT NOT NULL CHECK (tipo IN ('programada','manual')),
                iniciada TEXT NOT NULL,
                terminada TEXT,
                duracion_ms INTEGER,
                resultado TEXT CHECK (resultado IN
                    ('ok','ok_sin_cambios','ok_con_cambios','error')),
                detalle_error TEXT,
                filas_nuevas INTEGER,
                filas_cambiadas INTEGER,
                filas_eliminadas INTEGER
            )""",
            """CREATE TABLE version_datos (
                id TEXT PRIMARY KEY,
                origen_id TEXT NOT NULL REFERENCES origen(id) ON DELETE CASCADE,
                fecha TEXT NOT NULL,
                hash_archivo TEXT NOT NULL,
                n_filas INTEGER NOT NULL,
                destino_id TEXT NOT NULL REFERENCES destino(id),
                ubicacion TEXT NOT NULL,
                vigente INTEGER NOT NULL DEFAULT 1
            )""",
            """CREATE TABLE estado_fila (
                origen_id TEXT NOT NULL REFERENCES origen(id) ON DELETE CASCADE,
                clave TEXT NOT NULL,
                hash TEXT NOT NULL,
                version_id TEXT NOT NULL REFERENCES version_datos(id),
                PRIMARY KEY (origen_id, clave)
            )""",
            "CREATE TABLE configuracion (clave TEXT PRIMARY KEY, valor TEXT NOT NULL)",
            "CREATE INDEX idx_ejecucion_origen ON ejecucion(origen_id, iniciada)",
            "CREATE INDEX idx_version_origen ON version_datos(origen_id, fecha)",
            """INSERT INTO destino (id, nombre, tipo, configuracion, credenciales_ref, por_defecto)
               VALUES ('sqlite-interna', 'SQLite interna', 'sqlite_interna', '{}', NULL, 1)""",
        ),
    ),
    (
        2,
        (
            # B30: historial inmutable de Campo.ruta_extraccion (CONTRACT-historial-rutas-atomico).
            # `secuencia` ordena los eventos de un campo sin depender del rowid (que SQLite no
            # promete conservar en VACUUM para tablas sin clave entera).
            """CREATE TABLE campo_ruta_evento (
                id TEXT PRIMARY KEY,
                campo_id TEXT NOT NULL REFERENCES campo(id),
                origen_id TEXT NOT NULL REFERENCES origen(id),
                ruta_anterior TEXT,
                ruta_nueva TEXT,
                fecha TEXT NOT NULL,
                actor TEXT NOT NULL CHECK (length(trim(actor)) > 0),
                motivacion TEXT NOT NULL DEFAULT '',
                origen_cambio TEXT NOT NULL
                    CHECK (origen_cambio IN ('manual','importacion','sistema')),
                secuencia INTEGER NOT NULL,
                UNIQUE (campo_id, secuencia)
            )""",
            "CREATE INDEX idx_campo_ruta_evento ON campo_ruta_evento(campo_id, fecha)",
            # Un INSERT OR REPLACE que choque por PK no dispara los triggers de DELETE
            # (recursive_triggers off por defecto) y reescribiría el evento: el único
            # punto de corte es el propio INSERT. Bloquea también la colisión por
            # (campo_id, secuencia), que REPLACE resolvería borrando el evento previo.
            """CREATE TRIGGER campo_ruta_evento_no_reemplazar
               BEFORE INSERT ON campo_ruta_evento
               WHEN EXISTS (
                   SELECT 1 FROM campo_ruta_evento
                   WHERE id = NEW.id
                      OR (campo_id = NEW.campo_id AND secuencia = NEW.secuencia)
               )
               BEGIN
                   SELECT RAISE(ABORT, 'campo_ruta_evento es append-only: no se permite REPLACE');
               END""",
            """CREATE TRIGGER campo_ruta_evento_no_actualizar
               BEFORE UPDATE ON campo_ruta_evento
               BEGIN
                   SELECT RAISE(ABORT, 'campo_ruta_evento es inmutable: no se permite UPDATE');
               END""",
            """CREATE TRIGGER campo_ruta_evento_no_borrar
               BEFORE DELETE ON campo_ruta_evento
               BEGIN
                   SELECT RAISE(ABORT, 'campo_ruta_evento es append-only: no se permite DELETE');
               END""",
        ),
    ),
    (
        3,
        (
            # B22: job store de APScheduler sobre esta misma SQLite interna
            # (AlmacenTrabajosSQLite). `estado` es el estado serializado del Job (la
            # función por ruta de importación y argumentos primitivos, nunca objetos con
            # conexiones); `proxima_ejecucion` es marca temporal UTC (época) para las
            # consultas de vencidos; NULL solo si un trabajo queda pausado, que B22 no hace.
            """CREATE TABLE job_programado (
                id TEXT PRIMARY KEY,
                proxima_ejecucion REAL,
                estado BLOB NOT NULL
            )""",
            "CREATE INDEX idx_job_proxima ON job_programado(proxima_ejecucion)",
        ),
    ),
    (
        4,
        (
            # B54: núcleo persistente de avisos. `detalle` ya llega saneado por
            # `catalogo.detalle_error_seguro` (evidencia mínima: sin credenciales, URLs
            # con secretos ni filas de datos). `ejecucion_id` es un ENLACE de evidencia
            # deliberadamente sin FOREIGN KEY: la ejecución enlazada puede depurarse en
            # fases futuras sin romper el historial de avisos. `cerrado_en` registra la
            # recuperación (NULL = abierto): la recuperación no es una cuarta categoría.
            # El estado de entrega vive aquí mismo (criterio 2 de B54): 'fallida' es el
            # pendiente de reintento; sin cola ni migración separadas.
            """CREATE TABLE aviso (
                id TEXT PRIMARY KEY,
                origen_id TEXT NOT NULL REFERENCES origen(id) ON DELETE CASCADE,
                categoria TEXT NOT NULL
                    CHECK (categoria IN ('fallo','rotura_estructural','retraso')),
                detalle TEXT,
                ejecucion_id TEXT,
                primera_ocurrencia TEXT NOT NULL,
                ultima_ocurrencia TEXT NOT NULL,
                ocurrencias INTEGER NOT NULL CHECK (ocurrencias > 0),
                cerrado_en TEXT,
                estado_entrega TEXT NOT NULL DEFAULT 'pendiente'
                    CHECK (estado_entrega IN ('pendiente','entregado','fallida')),
                intentos_entrega INTEGER NOT NULL DEFAULT 0,
                ultimo_intento_entrega TEXT
            )""",
            # Deduplicación por transición garantizada por el esquema: a lo sumo UN
            # aviso abierto por (origen, categoría); las repeticiones se absorben en él.
            "CREATE UNIQUE INDEX idx_aviso_abierto ON aviso(origen_id, categoria) "
            "WHERE cerrado_en IS NULL",
            "CREATE INDEX idx_aviso_origen ON aviso(origen_id, ultima_ocurrencia)",
        ),
    ),
)


@contextmanager
def transaccion(conexion: sqlite3.Connection):
    """Transacción manual en autocommit: confirma al salir sin error, revierte si no."""
    conexion.execute("BEGIN IMMEDIATE")
    try:
        yield conexion
    except BaseException:
        if conexion.in_transaction:
            conexion.execute("ROLLBACK")
        raise
    else:
        conexion.execute("COMMIT")


def aplicar_migraciones(conexion: sqlite3.Connection, ahora: Callable[[], str]) -> list[int]:
    """Aplica en orden las migraciones pendientes y devuelve las versiones aplicadas ahora."""
    conexion.execute(
        "CREATE TABLE IF NOT EXISTS _migracion ("
        "version INTEGER PRIMARY KEY, aplicada TEXT NOT NULL)"
    )
    aplicadas = {fila[0] for fila in conexion.execute("SELECT version FROM _migracion")}
    nuevas: list[int] = []
    for version, sentencias in MIGRACIONES:
        if version in aplicadas:
            continue
        with transaccion(conexion):
            for sentencia in sentencias:
                conexion.execute(sentencia)
            conexion.execute(
                "INSERT INTO _migracion (version, aplicada) VALUES (?, ?)", (version, ahora())
            )
        nuevas.append(version)
    return nuevas
