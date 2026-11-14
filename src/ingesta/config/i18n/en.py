# English catalog of visible texts (NFR2). Any new key must also be added to `es.py`:
# `tests/unit/test_i18n.py` compares both catalogs and fails if they differ.

TEXTOS: dict[str, str] = {
    "app_titulo": "Open data ingestion",
    "nav_origenes": "Sources",
    "nav_avisos": "Alerts",
    # -- source listing
    "origenes_titulo": "Sources",
    "origenes_vacio": "No sources registered yet.",
    "origenes_columna_nombre": "Name",
    "origenes_columna_tipo": "Type",
    "origenes_columna_destino": "Destination",
    "origenes_columna_estado": "Status",
    "origenes_columna_ultima_ejecucion": "Last run",
    "origenes_columna_resultado": "Result",
    "origenes_columna_ultimo_error": "Last error",
    "origenes_columna_frecuencia": "Frequency",
    "origenes_columna_cadencia": "Expected cadence",
    "origenes_columna_historial": "Executions",
    "origenes_enlace_historial": "View executions",
    "origenes_boton_nuevo": "Register source",
    "estado_nunca_ejecutado": "Never run",
    "estado_ok": "OK",
    "estado_ok_sin_cambios": "OK (no changes)",
    "estado_ok_con_cambios": "OK (with changes)",
    "estado_error": "Error",
    "estado_pausado": "Paused",
    "estado_retrasado": "Overdue",
    "estado_en_curso": "In progress",
    "destino_sqlite_interna": "Internal SQLite",
    "destino_csv": "CSV",
    # -- manual sign-up
    "alta_titulo": "Register a source",
    "alta_campo_nombre": "Name",
    "alta_campo_descripcion": "Description (optional)",
    "alta_campo_tipo": "Connector type",
    "alta_campo_url": "URL",
    "alta_campo_configuracion": "Extraction configuration (JSON)",
    "alta_ayuda_configuracion": "JSON object with the parameters of the chosen connector.",
    "alta_campo_clave": "Row key (comma-separated field names)",
    "alta_ayuda_clave": "Leave it empty to identify each row by its content (hash).",
    "alta_campo_politica_versiones": "Version policy",
    "alta_politica_solo_ultima": "Latest version only",
    "alta_politica_historico": "Version history",
    "alta_campo_destino": "Data destination",
    "alta_campo_destino_carpeta": "Local folder of the CSV destination",
    "alta_boton_guardar": "Save and launch the first ingestion",
    "alta_error_generico": "The source could not be registered",
    # -- sign-up validation: these message templates receive the {tipo}, {destino},
    #    {detalle}, {nombre} and {existente} parameters from ErrorAltaOrigen
    "alta_error_nombre_obligatorio": "The name is required.",
    "alta_error_tipo_obligatorio": "The connector type is required.",
    "alta_error_url_obligatoria": "The URL is required.",
    "alta_error_tipo_desconocido": "Unknown connector type: “{tipo}”.",
    "alta_error_configuracion_json_invalido": (
        "The extraction configuration is not valid JSON ({detalle})."
    ),
    "alta_error_configuracion_no_objeto": (
        "The extraction configuration must be a JSON object (key/value)."
    ),
    "alta_error_destino_no_soportado": "Unsupported destination type: “{destino}”.",
    "alta_error_destino_csv_sin_carpeta": "The CSV destination needs a local folder.",
    "alta_error_nombre_colisiona": (
        "The name “{nombre}” collides with the already registered source “{existente}”."
    ),
    "alta_error_nombre_no_normalizable": (
        "The name “{nombre}” cannot be used to derive its data table; try letters or digits."
    ),
    "alta_error_interno": "An unexpected error occurred while registering the source.",
    "tipo_json_api": "JSON API",
    "tipo_ckan": "CKAN portal",
    "tipo_archivo_csv": "CSV file",
    "tipo_archivo_excel": "Excel file",
    "tipo_tabla_html": "HTML table",
    "tipo_manual": "Manual",
    "tipo_programada": "Scheduled",
    # -- execution history (B24)
    "ejecuciones_titulo": "Execution history",
    "ejecuciones_de_origen": "Executions of source “{nombre}”",
    "ejecuciones_vacio": "This source has no executions yet.",
    "ejecuciones_filtro_etiqueta": "Filter:",
    "ejecuciones_filtro_todas": "All",
    "ejecuciones_columna_tipo": "Type",
    "ejecuciones_columna_inicio": "Started",
    "ejecuciones_columna_fin": "Finished",
    "ejecuciones_columna_duracion": "Duration",
    "ejecuciones_columna_resultado": "Result",
    "ejecuciones_columna_detalle": "Detail",
    "ejecuciones_enlace_detalle": "Detail",
    "ejecucion_titulo": "Execution detail",
    "ejecucion_filas_nuevas": "New rows",
    "ejecucion_filas_cambiadas": "Changed rows",
    "ejecucion_filas_eliminadas": "Deleted rows",
    "ejecucion_detalle_error": "Error detail",
    "ejecucion_volver_historial": "Back to the history",
    # -- this error message receives the {filtro} parameter from ErrorFiltroEjecucion
    "ejecuciones_error_filtro": "Unknown filter: “{filtro}”.",
    "error_titulo": "This page could not be shown",
    "error_no_encontrado": "What you are looking for does not exist or belongs to another source.",
    "valor_no_aplica": "—",
    "unidad_milisegundos": "ms",
    "unidad_segundos": "s",
    # -- folders and subfolders (B16): tree, forms and deletion confirmation
    "carpetas_titulo": "Folders",
    "carpetas_raiz": "Root",
    "carpetas_subcarpetas": "Subfolders",
    "carpetas_vacias": "No subfolders.",
    "carpetas_origenes_carpeta": "Sources in this folder",
    "carpetas_origenes_raiz": "Sources at the root",
    "carpetas_crear_campo_nombre": "New folder name",
    "carpetas_boton_crear": "Create folder",
    "carpetas_accion_abrir": "Open",
    "carpetas_accion_renombrar": "Rename",
    "carpetas_accion_mover": "Move",
    "carpetas_accion_eliminar": "Delete",
    "carpetas_mover_hacia": "Move to:",
    "carpetas_opcion_raiz": "Root (no folder)",
    "carpetas_origenes_mover_boton": "Move source",
    "carpetas_confirmar_titulo": "Delete folder “{nombre}”",
    "carpetas_confirmar_aviso": (
        "No source is deleted: its direct sources and its subfolders move to the "
        "parent folder with all their contents."
    ),
    "carpetas_confirmar_afectados": (
        "Direct sources affected: {origenes} · Subfolders affected: {subcarpetas}"
    ),
    "carpetas_confirmar_pregunta": "Do you confirm the deletion and the relocation?",
    "carpetas_confirmar_boton": "Yes, delete it",
    "carpetas_confirmar_cancelar": "Cancel",
    # -- these error messages receive parameters from ErrorCarpeta
    "carpetas_error_nombre_vacio": "The folder name is required.",
    "carpetas_error_nombre_colisiona": (
        "A folder named “{existente}” already exists in that same place: the name "
        "“{nombre}” matches when case and spaces are ignored."
    ),
    "carpetas_error_movimiento_invalido": (
        "“{nombre}” cannot be moved inside itself or into one of its subfolders."
    ),
    "carpetas_error_confirmacion": (
        "Explicit confirmation is missing: tick the checkbox to delete the folder."
    ),
    "carpetas_error_interno": "An unexpected error occurred while operating on folders.",
    # -- alerts section (B61): open and history, with their closed categories.
    #    Delivery state is never shown: F02's silent channel is not a read signal.
    "avisos_titulo": "Alerts",
    "avisos_abiertos": "Open alerts",
    "avisos_abiertos_vacio": "There are no open alerts.",
    "avisos_historial": "Alert history",
    "avisos_historial_vacio": "No alerts have been recorded yet.",
    "avisos_columna_origen": "Source",
    "avisos_columna_categoria": "Category",
    "avisos_columna_detalle": "Detail",
    "avisos_columna_ocurrencias": "Occurrences",
    "avisos_columna_primera": "First occurrence",
    "avisos_columna_ultima": "Last occurrence",
    "avisos_columna_cerrado": "Closed",
    "avisos_columna_evidencia": "Evidence",
    "avisos_enlace_evidencia": "View execution",
    "categoria_fallo": "Failure",
    "categoria_rotura_estructural": "Structural break",
    "categoria_retraso": "Delay",
}
