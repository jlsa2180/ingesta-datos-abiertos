# Catálogo de textos visibles en español (NFR2). Toda clave nueva debe añadirse también
# en `en.py`: `tests/unit/test_i18n.py` compara ambos catálogos y falla si difieren.

TEXTOS: dict[str, str] = {
    "app_titulo": "Ingesta de datos abiertos",
    "nav_origenes": "Orígenes",
    # -- listado de orígenes
    "origenes_titulo": "Orígenes",
    "origenes_vacio": "Todavía no hay orígenes registrados.",
    "origenes_columna_nombre": "Nombre",
    "origenes_columna_tipo": "Tipo",
    "origenes_columna_destino": "Destino",
    "origenes_columna_estado": "Estado",
    "origenes_boton_nuevo": "Registrar origen",
    "estado_nunca_ejecutado": "Nunca ejecutado",
    "estado_ok": "OK",
    "estado_ok_con_cambios": "OK (con cambios)",
    "estado_error": "Error",
    "estado_pausado": "Pausado",
    "destino_sqlite_interna": "SQLite interna",
    "destino_csv": "CSV",
    # -- alta manual
    "alta_titulo": "Registrar un origen",
    "alta_campo_nombre": "Nombre",
    "alta_campo_descripcion": "Descripción (opcional)",
    "alta_campo_tipo": "Tipo de conector",
    "alta_campo_url": "URL",
    "alta_campo_configuracion": "Configuración de extracción (JSON)",
    "alta_ayuda_configuracion": "Objeto JSON con los parámetros propios del conector elegido.",
    "alta_campo_clave": "Clave de fila (nombres separados por comas)",
    "alta_ayuda_clave": "Déjalo vacío para identificar cada fila por su contenido (hash).",
    "alta_campo_politica_versiones": "Política de versiones",
    "alta_politica_solo_ultima": "Solo la última versión",
    "alta_politica_historico": "Histórico de versiones",
    "alta_campo_destino": "Destino de los datos",
    "alta_campo_destino_carpeta": "Carpeta local del destino CSV",
    "alta_boton_guardar": "Guardar y lanzar la primera ingesta",
    "alta_error_generico": "No se pudo registrar el origen",
    # -- validación del alta: las plantillas de estos mensajes reciben los parámetros
    #    {tipo}, {destino}, {detalle}, {nombre} y {existente} desde ErrorAltaOrigen
    "alta_error_nombre_obligatorio": "El nombre es obligatorio.",
    "alta_error_tipo_obligatorio": "El tipo de conector es obligatorio.",
    "alta_error_url_obligatoria": "La URL es obligatoria.",
    "alta_error_tipo_desconocido": "Tipo de conector desconocido: «{tipo}».",
    "alta_error_configuracion_json_invalido": (
        "La configuración de extracción no es JSON válido ({detalle})."
    ),
    "alta_error_configuracion_no_objeto": (
        "La configuración de extracción debe ser un objeto JSON (clave/valor)."
    ),
    "alta_error_destino_no_soportado": "Tipo de destino no soportado: «{destino}».",
    "alta_error_destino_csv_sin_carpeta": "El destino CSV necesita una carpeta local.",
    "alta_error_nombre_colisiona": (
        "El nombre «{nombre}» colisiona con el origen ya registrado «{existente}»."
    ),
    "alta_error_nombre_no_normalizable": (
        "El nombre «{nombre}» no sirve para derivar su tabla de datos; prueba con letras o números."
    ),
    "alta_error_interno": "Se produjo un error inesperado al registrar el origen.",
    "tipo_json_api": "API JSON",
    "tipo_ckan": "Portal CKAN",
    "tipo_archivo_csv": "Fichero CSV",
    "tipo_archivo_excel": "Fichero Excel",
    "tipo_tabla_html": "Tabla HTML",
}
