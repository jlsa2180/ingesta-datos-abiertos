# Integración del bundle (B15) sobre SQLite real: exportación determinista y selectiva,
# secretos señuelo ausentes, vista previa de solo lectura, importación atómica con
# remapeo y rollback con fallo inyectado, auditoría de rutas y round-trip entre dos
# bases temporales. Ninguna prueba habla con la red: los módulos del bundle no la
# mencionan (test_catalogo_bundle.py lo vigila) y aquí no hay conectores. B25 añade la
# regresión con credenciales REALES cifradas (canarias generadas en la prueba): ni
# exportar ni importar trasladan credenciales, claves, cifrado completo ni texto claro,
# y ningún log del flujo los contiene.

import json
import logging
import secrets
from pathlib import Path

import pytest
from ayudas import huella_opaca

from ingesta.almacenamiento import Repositorio, RepositorioBundle
from ingesta.catalogo import DECISION_SIN_CONFLICTOS, ErrorBundle
from ingesta.config import VARIABLE_CLAVE_CIFRADO, generar_clave

ACTOR = "importador"
MOTIVACION = "traslado de configuración entre instalaciones"
SENUELO_ORIGEN = "senuelo-cred-origen-123"
SENUELO_DESTINO = "senuelo-cred-destino-456"
SENUELO_ERROR = "senuelo-token-operativo-789"


def _puerto(ruta: Path) -> RepositorioBundle:
    """Un puerto por llamada: cada operación abre su conexión nueva (patrón B23/B24/B16)."""
    return RepositorioBundle(lambda: Repositorio(ruta))


def _instalacion_origen(repo: Repositorio):
    """Tres orígenes con valores completos: dos comparten destino csv y carpetas anidadas.

    El tercero va con el destino interno por defecto (así el bundle incluye la
    SQLite interna y su reutilización se puede ejercer). Añade secretos señuelo en
    los huecos donde vivirían credenciales y un error operativo, para demostrar que
    el bundle no los traslada.
    """
    datos = repo.crear_carpeta("Datos")
    publicos = repo.crear_carpeta("Públicos", datos.id)
    destino_csv = repo.crear_destino(
        "csv:exportes",
        "csv",
        configuracion={"carpeta": "exportes"},
        credenciales_ref=SENUELO_DESTINO,
    )
    worldbank = repo.crear_origen(
        "worldbank",
        "json_api",
        url="https://api.worldbank.org/v2",
        descripcion="Indicadores del Banco Mundial",
        carpeta_id=publicos.id,
        destino_id=destino_csv.id,
        configuracion_extraccion={"ruta_registros": "[1]", "parametros": {"formato": "json"}},
        programacion_activa=True,
        frecuencia="3600",
        politica_versiones="historico",
        cortesia={"timeout": 30, "rate_limit": 0.5, "reintentos": 2},
        clave=["codigo"],
        versiones_max=7,
        credenciales_ref=SENUELO_ORIGEN,
    )
    repo.crear_campo(
        worldbank.id,
        "codigo",
        "Código",
        descripcion="Código ISO",
        tipo_dato="texto",
        ruta_extraccion="codigo",
        incluido=True,
        actor="conector",
        motivacion="alta por conector",
        origen_cambio="manual",
    )
    repo.crear_campo(
        worldbank.id,
        "valor",
        "Valor",
        descripcion="",
        tipo_dato="numero",
        ruta_extraccion="valor",
        incluido=False,
        actor="conector",
        motivacion="alta por conector",
        origen_cambio="manual",
    )
    poblacion = repo.crear_origen(
        "poblacion",
        "json_api",
        url="https://api.ejemplo.test/poblacion",
        carpeta_id=datos.id,
        destino_id=destino_csv.id,
    )
    repo.crear_campo(
        poblacion.id,
        "pais",
        "País",
        ruta_extraccion="pais",
        actor="conector",
        motivacion="alta por conector",
        origen_cambio="manual",
    )
    repo.conexion.execute(
        "UPDATE origen SET ultimo_error = ? WHERE id = ?", (SENUELO_ERROR, worldbank.id)
    )
    otras = repo.crear_carpeta("Otras")
    suelto = repo.crear_origen(
        "suelto", "json_api", url="https://ejemplo.test/s", carpeta_id=otras.id
    )  # destino por defecto: la SQLite interna de esta instalación
    return worldbank, poblacion, destino_csv, suelto


def _estado(repo: Repositorio) -> tuple:
    """Fotografía completa del plano de control: detecta cualquier escritura."""
    return tuple(
        tuple(
            tuple(fila) for fila in repo.conexion.execute(f"SELECT * FROM {tabla} ORDER BY rowid")
        )
        for tabla in ("carpeta", "destino", "origen", "campo", "campo_ruta_evento")
    )


def _anonimizar(objeto, renombres):
    """Proyección semántica: los identificadores del bundle pasan a correlativos de aparición.

    Dos bundles semánticamente equivalentes —la misma configuración con identificadores
    distintos— proyectan al mismo diccionario; las fechas ya no viajan en el bundle.
    """
    if isinstance(objeto, dict):
        return {
            clave: _anonimizar(valor, renombres)
            if not (clave == "id" or clave.endswith("_id"))
            else _renombrar(valor, renombres)
            for clave, valor in objeto.items()
        }
    if isinstance(objeto, list):
        return [_anonimizar(item, renombres) for item in objeto]
    return objeto


def _renombrar(valor, renombres):
    if valor is None:
        return None
    if valor not in renombres:
        renombres[valor] = f"#{len(renombres) + 1}"
    return renombres[valor]


# -- exportación: determinista, selectiva y sin secretos


def test_exportar_produce_json_utf8_determinista_con_version_1(repo, tmp_path):
    worldbank, poblacion, _, _ = _instalacion_origen(repo)
    puerto = _puerto(tmp_path / "control.sqlite")
    primera = puerto.exportar([worldbank.id, poblacion.id])
    segunda = puerto.exportar([poblacion.id, worldbank.id])  # el orden de selección no cuenta
    assert primera == segunda
    texto = primera.decode("utf-8")  # el JSON es UTF-8 válido
    assert json.loads(texto)["schema_version"] == 1


def test_la_seleccion_exporta_solo_lo_referenciado(repo, tmp_path):
    worldbank, poblacion, _, suelto = _instalacion_origen(repo)
    puerto = _puerto(tmp_path / "control.sqlite")
    datos = json.loads(puerto.exportar([worldbank.id]).decode("utf-8"))
    assert [o["nombre"] for o in datos["origenes"]] == ["worldbank"]
    assert [c["nombre_tecnico"] for c in datos["campos"]] == ["codigo", "valor"]
    assert [d["tipo"] for d in datos["destinos"]] == ["csv"]  # el destino referenciado
    assert [c["nombre"] for c in datos["carpetas"]] == ["Datos", "Públicos"]  # con ancestros
    assert "Otras" not in {c["nombre"] for c in datos["carpetas"]}  # ajena a la selección
    todos = json.loads(puerto.exportar([worldbank.id, poblacion.id, suelto.id]).decode("utf-8"))
    assert sorted(o["nombre"] for o in todos["origenes"]) == [
        "poblacion",
        "suelto",
        "worldbank",
    ]
    assert sorted(d["tipo"] for d in todos["destinos"]) == ["csv", "sqlite_interna"]


def test_los_destinos_compartidos_aparecen_una_sola_vez(repo, tmp_path):
    worldbank, poblacion, destino_csv, _ = _instalacion_origen(repo)
    puerto = _puerto(tmp_path / "control.sqlite")
    datos = json.loads(puerto.exportar([worldbank.id, poblacion.id]).decode("utf-8"))
    assert len(datos["destinos"]) == 1
    assert datos["destinos"][0] == {
        "id": destino_csv.id,
        "nombre": destino_csv.nombre,
        "tipo": "csv",
        "configuracion": {"carpeta": "exportes"},
    }


def test_el_bundle_no_contiene_los_secretos_senuelo(repo, tmp_path):
    worldbank, poblacion, _, _ = _instalacion_origen(repo)
    puerto = _puerto(tmp_path / "control.sqlite")
    texto = puerto.exportar([worldbank.id, poblacion.id]).decode("utf-8")
    senuelos = (SENUELO_ORIGEN, SENUELO_DESTINO, SENUELO_ERROR)
    for senuelo in (*senuelos, "credenciales_ref", "ultimo_error"):
        assert senuelo not in texto


def test_el_origen_exportado_conserva_todo_lo_configurado_y_nada_operativo(repo, tmp_path):
    worldbank, _, _, _ = _instalacion_origen(repo)
    puerto = _puerto(tmp_path / "control.sqlite")
    datos = json.loads(puerto.exportar([worldbank.id]).decode("utf-8"))
    origen = datos["origenes"][0]
    assert origen == {
        "id": worldbank.id,
        "nombre": "worldbank",
        "descripcion": "Indicadores del Banco Mundial",
        "tipo": "json_api",
        "url": "https://api.worldbank.org/v2",
        "configuracion_extraccion": {
            "ruta_registros": "[1]",
            "parametros": {"formato": "json"},
        },
        "programacion_activa": True,
        "frecuencia": "3600",
        "politica_versiones": "historico",
        "cortesia": {"timeout": 30, "rate_limit": 0.5, "reintentos": 2},
        "destino_id": worldbank.destino_id,
        "carpeta_id": worldbank.carpeta_id,
        "clave": ["codigo"],
        "versiones_max": 7,
    }


def test_un_origen_con_url_con_credenciales_no_se_exporta(repo, tmp_path):
    repo.crear_origen("roto", "json_api", url="https://usuario:secreto@ejemplo.test/x")
    puerto = _puerto(tmp_path / "control.sqlite")
    origen = repo.origenes()[0]
    with pytest.raises(ErrorBundle) as capturado:
        puerto.exportar([origen.id])
    assert capturado.value.codigo == "bundle_error_url_con_credenciales"


def test_exportar_un_origen_desconocido_falla(repo, tmp_path):
    _instalacion_origen(repo)
    puerto = _puerto(tmp_path / "control.sqlite")
    with pytest.raises(KeyError):
        puerto.exportar(["id-inexistente"])


# -- vista previa: solo lectura y enumeración completa


def test_la_vista_previa_enumera_altas_y_reutiliza_el_destino_interno(repo, tmp_path):
    _instalacion_origen(repo)
    texto = _puerto(tmp_path / "control.sqlite").exportar([o.id for o in repo.origenes()])
    receptora = _puerto(tmp_path / "destino.sqlite")
    antes = _estado(receptora_repo := Repositorio(tmp_path / "destino.sqlite"))
    vista = receptora.vista_previa(texto)
    assert vista.sin_conflictos
    altas = [(a.entidad, a.nombre) for a in vista.altas]
    assert ("carpeta", "Datos") in altas and ("carpeta", "Públicos") in altas
    assert ("destino", "csv:exportes") in altas
    assert ("origen", "worldbank") in altas and ("origen", "poblacion") in altas
    assert ("campo", "codigo") in altas and ("campo", "pais") in altas
    assert len([a for a in vista.altas if a.entidad == "campo"]) == 3
    reutilizaciones = [(r.entidad, r.nombre) for r in vista.reutilizaciones]
    assert ("destino", "SQLite interna") in reutilizaciones  # el destino interno de esta base
    assert all(r.entidad != "origen" for r in vista.reutilizaciones)
    despues = _estado(receptora_repo)
    assert antes == despues  # la vista previa no escribió nada


def test_la_vista_previa_detecta_reutilizaciones_compatibles(repo, tmp_path):
    _instalacion_origen(repo)
    texto = _puerto(tmp_path / "control.sqlite").exportar([o.id for o in repo.origenes()])
    receptora = Repositorio(tmp_path / "destino.sqlite")
    receptora.crear_carpeta("datos")  # «Datos» en forma canónica, distinto nombre exacto
    receptora.crear_destino("csv:exportes", "csv", configuracion={"carpeta": "exportes"})
    puerto = _puerto(tmp_path / "destino.sqlite")
    vista = puerto.vista_previa(texto)
    assert vista.sin_conflictos
    reutilizaciones = [(r.entidad, r.nombre) for r in vista.reutilizaciones]
    assert ("carpeta", "datos") in reutilizaciones
    assert ("destino", "csv:exportes") in reutilizaciones
    assert ("destino", "SQLite interna") in reutilizaciones
    altas = {(a.entidad, a.nombre) for a in vista.altas}
    assert ("carpeta", "Datos") not in altas and ("destino", "csv:exportes") not in altas
    assert ("carpeta", "Públicos") in altas  # la hija sí se crea bajo la carpeta reutilizada


def test_la_vista_previa_detecta_colisiones_de_origen(repo, tmp_path):
    _instalacion_origen(repo)
    texto = _puerto(tmp_path / "control.sqlite").exportar([o.id for o in repo.origenes()])
    receptora = Repositorio(tmp_path / "destino.sqlite")
    receptora.crear_origen("WorldBank", "json_api", url="https://ejemplo.test/wb")  # misma forma
    vista = _puerto(tmp_path / "destino.sqlite").vista_previa(texto)
    assert not vista.sin_conflictos
    conflicto = vista.conflictos[0]
    assert (conflicto.entidad, conflicto.nombre, conflicto.existente) == (
        "origen",
        "worldbank",
        "WorldBank",
    )


def test_json_invalido_version_y_referencias_no_tocan_la_instalacion(repo, tmp_path):
    _instalacion_origen(repo)
    receptora = _puerto(tmp_path / "destino.sqlite")
    casos = [
        ("{json roto", "bundle_error_json_invalido"),
        ('{"schema_version": 2}', "bundle_error_version_no_soportada"),
    ]
    buen_bundle = json.loads(
        _puerto(tmp_path / "control.sqlite")
        .exportar([o.id for o in repo.origenes()])
        .decode("utf-8")
    )
    futuro = {**buen_bundle, "schema_version": 2}
    casos.append((json.dumps(futuro), "bundle_error_version_no_soportada"))
    colgante = {
        **buen_bundle,
        "origenes": [{**buen_bundle["origenes"][0], "destino_id": "d-fantasma"}],
        "destinos": [],
    }
    casos.append((json.dumps(colgante), "bundle_error_referencia"))
    externa = {
        **buen_bundle,
        "destinos": [
            {"id": "d-x", "nombre": "x", "tipo": "bd_externa", "configuracion": {"dsn": "x"}}
        ],
    }
    casos.append((json.dumps(externa), "bundle_error_valor_no_valido"))
    with Repositorio(tmp_path / "destino.sqlite") as repo_receptor:
        antes = _estado(repo_receptor)
        for contenido, codigo in casos:
            with pytest.raises(ErrorBundle) as capturado:
                receptora.vista_previa(contenido)
            assert capturado.value.codigo == codigo
            with pytest.raises(ErrorBundle) as capturado:
                receptora.importar(
                    contenido, actor=ACTOR, motivacion=MOTIVACION, decision=DECISION_SIN_CONFLICTOS
                )
            assert capturado.value.codigo == codigo
        assert _estado(repo_receptor) == antes  # nada escrito en ningún caso


def test_importar_exige_la_decision_explicita(repo, tmp_path):
    _instalacion_origen(repo)
    texto = _puerto(tmp_path / "control.sqlite").exportar([o.id for o in repo.origenes()])
    receptora = _puerto(tmp_path / "destino.sqlite")
    with Repositorio(tmp_path / "destino.sqlite") as repo_receptor:
        antes = _estado(repo_receptor)
        with pytest.raises(ErrorBundle) as capturado:
            receptora.importar(texto, actor=ACTOR, motivacion=MOTIVACION, decision="ya veremos")
        assert capturado.value.codigo == "bundle_error_decision"
        assert _estado(repo_receptor) == antes


def test_importar_con_conflictos_no_escribe_nada(repo, tmp_path):
    _instalacion_origen(repo)
    texto = _puerto(tmp_path / "control.sqlite").exportar([o.id for o in repo.origenes()])
    receptora_repo = Repositorio(tmp_path / "destino.sqlite")
    receptora_repo.crear_origen("worldbank", "json_api", url="https://ejemplo.test/wb")
    antes = _estado(receptora_repo)
    puerto = _puerto(tmp_path / "destino.sqlite")
    with pytest.raises(ErrorBundle) as capturado:
        puerto.importar(texto, actor=ACTOR, motivacion=MOTIVACION, decision=DECISION_SIN_CONFLICTOS)
    assert capturado.value.codigo == "bundle_error_conflictos"
    assert _estado(receptora_repo) == antes


# -- importación: remapeo, reutilización, auditoría y atomicidad


def test_importar_crea_el_lote_completo_remappeando_identificadores(repo, tmp_path):
    worldbank, poblacion, _, _ = _instalacion_origen(repo)
    ids_origen = {worldbank.id, poblacion.id}
    texto = _puerto(tmp_path / "control.sqlite").exportar([o.id for o in repo.origenes()])
    bundle = json.loads(texto.decode("utf-8"))
    receptora_repo = Repositorio(tmp_path / "destino.sqlite")
    resumen = _puerto(tmp_path / "destino.sqlite").importar(
        texto, actor=ACTOR, motivacion=MOTIVACION, decision=DECISION_SIN_CONFLICTOS
    )
    assert resumen.carpetas_creadas == 3  # Datos, Públicos y Otras
    assert resumen.destinos_creados == 1  # el csv
    assert resumen.destinos_reutilizados == 1  # la SQLite interna local
    assert resumen.origenes_creados == 3
    assert resumen.campos_creados == 3

    importados = {o.nombre: o for o in receptora_repo.origenes()}
    assert set(importados) == {"worldbank", "poblacion", "suelto"}
    assert all(o.id not in ids_origen for o in importados.values())  # ids remapeados
    assert all(
        c.id not in {x["id"] for x in bundle["campos"]}
        for c in receptora_repo.campos_de(importados["worldbank"].id)
    )

    worldbank_local = importados["worldbank"]
    assert worldbank_local.descripcion == "Indicadores del Banco Mundial"
    assert worldbank_local.url == "https://api.worldbank.org/v2"
    assert worldbank_local.configuracion_extraccion == {
        "ruta_registros": "[1]",
        "parametros": {"formato": "json"},
    }
    assert worldbank_local.programacion_activa is True
    assert worldbank_local.frecuencia == "3600"
    assert worldbank_local.politica_versiones == "historico"
    assert worldbank_local.cortesia == {"timeout": 30, "rate_limit": 0.5, "reintentos": 2}
    assert worldbank_local.clave == ("codigo",)
    assert worldbank_local.versiones_max == 7
    assert worldbank_local.credenciales_ref is None  # las credenciales no viajan

    # organización conservada: worldbank en «Públicos» bajo «Datos»; poblacion en «Datos»
    nombre_de_carpeta = {c.id: c.nombre for c in receptora_repo.carpetas()}
    padre_de = {c.id: c.carpeta_padre_id for c in receptora_repo.carpetas()}
    assert nombre_de_carpeta[worldbank_local.carpeta_id] == "Públicos"
    assert nombre_de_carpeta[padre_de[worldbank_local.carpeta_id]] == "Datos"
    assert nombre_de_carpeta[importados["poblacion"].carpeta_id] == "Datos"

    # destino: el csv compartido por ambos, con su carpeta; el interno solo aparece si viaja
    destino = receptora_repo.destino(worldbank_local.destino_id)
    assert destino.tipo == "csv" and destino.configuracion == {"carpeta": "exportes"}
    assert destino.credenciales_ref is None
    assert importados["poblacion"].destino_id == destino.id
    # el destino interno del bundle es la SQLite interna LOCAL (tipo lógico, nada local viaja)
    assert importados["suelto"].destino_id == receptora_repo.destino_por_defecto().id

    # campos: identidad visible, tipo, inclusión y ruta de extracción conservadas
    campos = {c.nombre_tecnico: c for c in receptora_repo.campos_de(worldbank_local.id)}
    assert set(campos) == {"codigo", "valor"}
    assert campos["codigo"].nombre_visible == "Código"
    assert campos["codigo"].descripcion == "Código ISO"
    assert campos["codigo"].tipo_dato == "texto"
    assert campos["codigo"].incluido is True
    assert campos["codigo"].ruta_extraccion == "codigo"
    assert campos["valor"].incluido is False


def test_el_alta_inicial_de_cada_ruta_queda_auditada_como_importacion(repo, tmp_path):
    _instalacion_origen(repo)
    texto = _puerto(tmp_path / "control.sqlite").exportar([o.id for o in repo.origenes()])
    receptora_repo = Repositorio(tmp_path / "destino.sqlite")
    _puerto(tmp_path / "destino.sqlite").importar(
        texto, actor=ACTOR, motivacion=MOTIVACION, decision=DECISION_SIN_CONFLICTOS
    )
    eventos = [
        evento
        for origen in receptora_repo.origenes()
        for campo in receptora_repo.campos_de(origen.id)
        for evento in receptora_repo.historial_rutas_extraccion(campo.id)
    ]
    assert len(eventos) == 3
    for evento in eventos:
        assert evento.origen_cambio == "importacion"
        assert evento.actor == ACTOR and evento.actor.strip()
        assert evento.motivacion == MOTIVACION
        assert evento.ruta_anterior is None  # alta inicial: sin historial previo reescrito
        campo = receptora_repo.campo(evento.campo_id)
        assert evento.ruta_nueva == campo.ruta_extraccion


def test_reutiliza_carpetas_y_destinos_compatibles(repo, tmp_path):
    _instalacion_origen(repo)
    texto = _puerto(tmp_path / "control.sqlite").exportar([o.id for o in repo.origenes()])
    receptora_repo = Repositorio(tmp_path / "destino.sqlite")
    carpeta_local = receptora_repo.crear_carpeta("datos")  # «Datos» con otro nombre exacto
    csv_local = receptora_repo.crear_destino(
        "csv:exportes", "csv", configuracion={"carpeta": "exportes"}
    )
    resumen = _puerto(tmp_path / "destino.sqlite").importar(
        texto, actor=ACTOR, motivacion=MOTIVACION, decision=DECISION_SIN_CONFLICTOS
    )
    assert resumen.carpetas_creadas == 2  # «Públicos» y «Otras»; «Datos» se reutilizó
    assert resumen.destinos_creados == 0
    assert resumen.destinos_reutilizados == 2  # la SQLite interna y el csv idéntico
    importados = {o.nombre: o for o in receptora_repo.origenes()}
    hija_local = receptora_repo.carpeta(importados["worldbank"].carpeta_id)
    assert hija_local.nombre == "Públicos"  # nueva, bajo la «datos» reutilizada
    assert hija_local.carpeta_padre_id == carpeta_local.id
    assert importados["poblacion"].carpeta_id == carpeta_local.id  # directo a la reutilizada
    assert importados["worldbank"].destino_id == csv_local.id
    assert importados["poblacion"].destino_id == csv_local.id
    assert importados["suelto"].destino_id == receptora_repo.destino_por_defecto().id


def test_dos_origenes_del_bundle_que_chocan_entre_si_bloquean_la_importacion(repo, tmp_path):
    _instalacion_origen(repo)
    texto = _puerto(tmp_path / "control.sqlite").exportar([o.id for o in repo.origenes()])
    bundle = json.loads(texto.decode("utf-8"))
    indice = next(i for i, o in enumerate(bundle["origenes"]) if o["nombre"] == "poblacion")
    bundle["origenes"][indice]["nombre"] = "WorldBank"  # choca con «worldbank» al normalizar
    receptora_repo = Repositorio(tmp_path / "destino.sqlite")
    antes = _estado(receptora_repo)
    vista = _puerto(tmp_path / "destino.sqlite").vista_previa(json.dumps(bundle))
    assert not vista.sin_conflictos
    # el señalado depende del orden de proceso, pero el par es siempre el mismo
    assert len(vista.conflictos) == 1
    conflicto = vista.conflictos[0]
    assert conflicto.entidad == "origen"
    assert {conflicto.nombre, conflicto.existente} == {"worldbank", "WorldBank"}
    with pytest.raises(ErrorBundle) as capturado:
        _puerto(tmp_path / "destino.sqlite").importar(
            json.dumps(bundle), actor=ACTOR, motivacion=MOTIVACION, decision=DECISION_SIN_CONFLICTOS
        )
    assert capturado.value.codigo == "bundle_error_conflictos"
    assert _estado(receptora_repo) == antes


def test_la_reserva_del_sufijo_historico_es_conflicto(repo, tmp_path):
    _instalacion_origen(repo)
    texto = _puerto(tmp_path / "control.sqlite").exportar([o.id for o in repo.origenes()])
    bundle = json.loads(texto.decode("utf-8"))
    indice = next(i for i, o in enumerate(bundle["origenes"]) if o["nombre"] == "poblacion")
    bundle["origenes"][indice]["nombre"] = "poblacion__historico"  # la histórica reservada
    receptora_repo = Repositorio(tmp_path / "destino.sqlite")
    receptora_repo.crear_origen("poblacion", "json_api", url="https://ejemplo.test/pob")
    vista = _puerto(tmp_path / "destino.sqlite").vista_previa(json.dumps(bundle))
    assert [(c.entidad, c.nombre, c.existente) for c in vista.conflictos] == [
        ("origen", "poblacion__historico", "poblacion")
    ]


def test_el_fallo_inyectado_en_un_campo_profundo_revierte_el_lote(repo, tmp_path, monkeypatch):
    _instalacion_origen(repo)
    texto = _puerto(tmp_path / "control.sqlite").exportar([o.id for o in repo.origenes()])
    receptora_repo = Repositorio(tmp_path / "destino.sqlite")

    original = RepositorioBundle._insertar_campo

    def con_fallo(self, repo_receptor, campo, origen_id, *, actor, motivacion):
        if campo.nombre_tecnico == "pais":  # el último campo del lote, en el segundo origen
            raise RuntimeError("fallo inyectado a mitad de la importación")
        return original(self, repo_receptor, campo, origen_id, actor=actor, motivacion=motivacion)

    monkeypatch.setattr(RepositorioBundle, "_insertar_campo", con_fallo)
    antes = _estado(receptora_repo)
    with pytest.raises(RuntimeError):
        _puerto(tmp_path / "destino.sqlite").importar(
            texto, actor=ACTOR, motivacion=MOTIVACION, decision=DECISION_SIN_CONFLICTOS
        )
    assert _estado(receptora_repo) == antes  # ni carpetas, ni destinos, ni orígenes parciales


# -- regresión ronda 1: jerarquía bajo altas y colisión de nombre de destino


def test_un_hijo_de_carpeta_nueva_no_se_reutiliza_contra_una_raiz_local(repo, tmp_path):
    """Hallazgo 1: A/B en el bundle y solo una «B» raíz preexistente en la receptora.

    El hijo de un alta es alta bajo su padre lógico: la raíz local homónima no se
    reutiliza; la importación deja A/B con el origen dentro y la B raíz sigue separada.
    """
    a = repo.crear_carpeta("A")
    b = repo.crear_carpeta("B", a.id)
    origen = repo.crear_origen("origen", "json_api", url="https://ejemplo.test/o", carpeta_id=b.id)
    texto = _puerto(tmp_path / "control.sqlite").exportar([origen.id])

    receptora_repo = Repositorio(tmp_path / "destino.sqlite")
    raiz_b = receptora_repo.crear_carpeta("B")  # homónima, pero raíz: no es compatible
    puerto = _puerto(tmp_path / "destino.sqlite")

    vista = puerto.vista_previa(texto)
    assert vista.sin_conflictos
    altas_carpeta = [
        (x.entidad, x.nombre, x.detalle) for x in vista.altas if x.entidad == "carpeta"
    ]
    assert ("carpeta", "A", "raíz") in altas_carpeta
    assert ("carpeta", "B", "bajo A") in altas_carpeta

    resumen = puerto.importar(
        texto, actor=ACTOR, motivacion=MOTIVACION, decision=DECISION_SIN_CONFLICTOS
    )
    assert resumen.carpetas_creadas == 2
    nuevas = {c.nombre: c for c in receptora_repo.carpetas() if c.id != raiz_b.id}
    assert set(nuevas) == {"A", "B"}
    assert nuevas["A"].carpeta_padre_id is None
    assert nuevas["B"].carpeta_padre_id == nuevas["A"].id
    assert raiz_b.carpeta_padre_id is None  # la B raíz preexistente permanece separada
    importado = receptora_repo.origenes()[0]
    assert importado.carpeta_id == nuevas["B"].id  # el origen queda dentro de A/B

    reexportado = json.loads(puerto.exportar([importado.id]).decode("utf-8"))
    arbol = [(c["nombre"], c["carpeta_padre_id"]) for c in reexportado["carpetas"]]
    id_de = {c["nombre"]: c["id"] for c in reexportado["carpetas"]}
    assert arbol == [("A", None), ("B", id_de["A"])]  # la reexportación conserva A/B
    assert reexportado["origenes"][0]["carpeta_id"] == id_de["B"]


def test_un_arbol_profundo_bajo_un_alta_se_crea_completo(repo, tmp_path):
    """Variante de profundidad: A/B/C en el bundle con una «C» raíz preexistente.

    Ninguno de los tres niveles reutiliza la raíz homónima: el árbol se crea entero
    y el origen cuelga de la C profunda, no de la C raíz local.
    """
    a = repo.crear_carpeta("A")
    b = repo.crear_carpeta("B", a.id)
    c = repo.crear_carpeta("C", b.id)
    origen = repo.crear_origen("origen", "json_api", url="https://ejemplo.test/o", carpeta_id=c.id)
    texto = _puerto(tmp_path / "control.sqlite").exportar([origen.id])

    receptora_repo = Repositorio(tmp_path / "destino.sqlite")
    raiz_c = receptora_repo.crear_carpeta("C")
    resumen = _puerto(tmp_path / "destino.sqlite").importar(
        texto, actor=ACTOR, motivacion=MOTIVACION, decision=DECISION_SIN_CONFLICTOS
    )
    assert resumen.carpetas_creadas == 3
    creadas = {
        carpeta.nombre: carpeta for carpeta in receptora_repo.carpetas() if carpeta.id != raiz_c.id
    }
    assert set(creadas) == {"A", "B", "C"}
    assert creadas["A"].carpeta_padre_id is None
    assert creadas["B"].carpeta_padre_id == creadas["A"].id
    assert creadas["C"].carpeta_padre_id == creadas["B"].id
    assert receptora_repo.origenes()[0].carpeta_id == creadas["C"].id
    assert raiz_c.carpeta_padre_id is None  # intacta y sin orígenes desviados


def test_una_raiz_autentica_compatible_si_puede_reutilizarse(repo, tmp_path):
    """El otro extremo del hallazgo 1: una raíz REAL del bundle sí reutiliza la local."""
    b = repo.crear_carpeta("B")  # raíz auténtica en el origen
    origen = repo.crear_origen("origen", "json_api", url="https://ejemplo.test/o", carpeta_id=b.id)
    texto = _puerto(tmp_path / "control.sqlite").exportar([origen.id])

    receptora_repo = Repositorio(tmp_path / "destino.sqlite")
    b_local = receptora_repo.crear_carpeta("b")  # misma forma canónica que «B»
    puerto = _puerto(tmp_path / "destino.sqlite")
    vista = puerto.vista_previa(texto)
    assert vista.sin_conflictos
    assert ("carpeta", "b") in [(r.entidad, r.nombre) for r in vista.reutilizaciones]
    assert not [x for x in vista.altas if x.entidad == "carpeta"]
    resumen = puerto.importar(
        texto, actor=ACTOR, motivacion=MOTIVACION, decision=DECISION_SIN_CONFLICTOS
    )
    assert resumen.carpetas_creadas == 0
    assert receptora_repo.origenes()[0].carpeta_id == b_local.id


def test_destino_csv_con_mismo_nombre_y_configuracion_identica_se_reutiliza(repo, tmp_path):
    """Hallazgo 2, caso compatible: mismo nombre y misma configuración, se reutiliza."""
    destino = repo.crear_destino("csv:x", "csv", configuracion={"carpeta": "uno"})
    repo.crear_origen("origen", "json_api", url="https://ejemplo.test/o", destino_id=destino.id)
    texto = _puerto(tmp_path / "control.sqlite").exportar([o.id for o in repo.origenes()])

    receptora_repo = Repositorio(tmp_path / "destino.sqlite")
    csv_local = receptora_repo.crear_destino("csv:x", "csv", configuracion={"carpeta": "uno"})
    puerto = _puerto(tmp_path / "destino.sqlite")
    vista = puerto.vista_previa(texto)
    assert vista.sin_conflictos
    assert ("destino", "csv:x") in [(r.entidad, r.nombre) for r in vista.reutilizaciones]
    resumen = puerto.importar(
        texto, actor=ACTOR, motivacion=MOTIVACION, decision=DECISION_SIN_CONFLICTOS
    )
    assert resumen.destinos_creados == 0
    assert resumen.destinos_reutilizados == 1
    assert receptora_repo.origenes()[0].destino_id == csv_local.id


def test_destino_csv_con_mismo_nombre_y_otra_configuracion_bloquea_la_importacion(repo, tmp_path):
    """Hallazgo 2: mismo nombre con otra configuración es conflicto, no IntegrityError.

    La vista previa registra el ConflictoBundle de destino, confirmar aborta con el
    error estable de catálogo (ningún sqlite3.IntegrityError expuesto) y la instalación
    queda intacta: la transacción revierte sin dejar ninguna escritura.
    """
    destino = repo.crear_destino("csv:x", "csv", configuracion={"carpeta": "uno"})
    repo.crear_origen("origen", "json_api", url="https://ejemplo.test/o", destino_id=destino.id)
    texto = _puerto(tmp_path / "control.sqlite").exportar([o.id for o in repo.origenes()])

    receptora_repo = Repositorio(tmp_path / "destino.sqlite")
    csv_local = receptora_repo.crear_destino("csv:x", "csv", configuracion={"carpeta": "otra"})
    puerto = _puerto(tmp_path / "destino.sqlite")

    vista = puerto.vista_previa(texto)
    assert not vista.sin_conflictos
    assert [(c.entidad, c.nombre, c.existente) for c in vista.conflictos] == [
        ("destino", "csv:x", "csv:x")
    ]
    assert not [a for a in vista.altas if a.entidad == "destino"]  # el alta no se propone

    antes = _estado(receptora_repo)
    with pytest.raises(ErrorBundle) as capturado:  # un IntegrityError crudo ya no escapa
        puerto.importar(texto, actor=ACTOR, motivacion=MOTIVACION, decision=DECISION_SIN_CONFLICTOS)
    assert capturado.value.codigo == "bundle_error_conflictos"
    assert _estado(receptora_repo) == antes  # rollback: instalación intacta
    assert receptora_repo.destino(csv_local.id).configuracion == {"carpeta": "otra"}


# -- round-trip entre dos SQLite temporales


def test_un_origen_con_credenciales_reales_se_traslada_sin_ningun_secreto(repo, tmp_path, caplog):
    """B25: credenciales cifradas de verdad (canarias generadas aquí) en el origen;
    exportar e importar las deja fuera del bundle, de la instalación receptora y de
    los logs, sin cambiar el contrato del bundle para transportar secretos."""
    clave_hex = generar_clave()
    clave = bytes.fromhex(clave_hex)
    credenciales = {
        "api_token": secrets.token_urlsafe(24),
        "usuario": f"canaria-{secrets.token_hex(4)}",
    }
    with caplog.at_level(logging.DEBUG):
        origen = repo.crear_origen(
            "con-credenciales", "json_api", url="https://api.ejemplo.test/v1", clave=["codigo"]
        )
        sobre = repo.guardar_credenciales(origen.id, credenciales, clave=clave).credenciales_ref
        assert sobre and sobre.startswith("credencial.v1:"), (
            f"prefijo ausente; opaco {huella_opaca(sobre)}"
        )  # precondición: van cifradas
        texto = _puerto(tmp_path / "control.sqlite").exportar([origen.id])

        datos = json.loads(texto.decode("utf-8"))
        assert "credenciales_ref" not in datos["origenes"][0]  # ni el hueco del opaco

        receptora = Repositorio(tmp_path / "destino.sqlite")
        _puerto(tmp_path / "destino.sqlite").importar(
            texto, actor=ACTOR, motivacion=MOTIVACION, decision=DECISION_SIN_CONFLICTOS
        )
        importado = receptora.origenes()[0]
        assert importado.credenciales_ref is None  # la receptora nace sin credenciales
        assert receptora.destino(importado.destino_id).credenciales_ref is None

    texto_plano = texto.decode("utf-8")
    superficies = (texto_plano, caplog.text)
    for secreto in (
        *credenciales.values(),
        clave_hex,
        sobre,
        "credenciales_ref",
        "api_token",
        VARIABLE_CLAVE_CIFRADO,
    ):
        for superficie in superficies:
            assert secreto not in superficie, (
                f"secreto canario visible en una superficie: {huella_opaca(secreto)}"
            )


def test_round_trip_entre_dos_bases_y_reexportacion_equivalente(repo, tmp_path):
    _instalacion_origen(repo)  # dos orígenes que comparten destino y carpetas anidadas
    puerto_origen = _puerto(tmp_path / "control.sqlite")
    primer_bundle = puerto_origen.exportar([o.id for o in repo.origenes()])

    _puerto(tmp_path / "destino.sqlite").importar(
        primer_bundle, actor=ACTOR, motivacion=MOTIVACION, decision=DECISION_SIN_CONFLICTOS
    )
    with Repositorio(tmp_path / "destino.sqlite") as receptora_repo:
        importados = {o.nombre: o for o in receptora_repo.origenes()}
    assert {o.nombre for o in repo.origenes()} == set(importados)  # la configuración llegó
    puerto_destino = _puerto(tmp_path / "destino.sqlite")
    segundo_bundle = puerto_destino.exportar([importados[o.nombre].id for o in repo.origenes()])

    # identificadores remapeados: los del segundo bundle son los locales del receptor
    primeros = json.loads(primer_bundle.decode("utf-8"))
    segundos = json.loads(segundo_bundle.decode("utf-8"))
    assert {o["id"] for o in primeros["origenes"]}.isdisjoint(
        {o["id"] for o in segundos["origenes"]}
    )

    # semánticamente equivalentes salvo identificadores (y sin fechas operativas que difieran)
    renombres_primeros: dict = {}
    renombres_segundos: dict = {}
    assert _anonimizar(primeros, renombres_primeros) == _anonimizar(segundos, renombres_segundos)
