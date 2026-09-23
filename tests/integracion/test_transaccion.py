# P07: un corte a mitad de ingesta deja la versión anterior intacta y no arrastra a otros orígenes.

from datetime import timedelta

import pytest
from ayudas import origen_simple, version_de

from ingesta.almacenamiento import (
    Destino,
    EscrituraDestino,
    VersionAEscribir,
    abrir_destino,
    publicar_version,
    tabla_datos,
)

COLUMNAS = ("pais", "poblacion")


class EscrituraQueCorta(EscrituraDestino):
    """Envuelve una escritura real y corta la ingesta justo después de aplicar los cambios."""

    def __init__(self, escritura: VersionAEscribir, real: EscrituraDestino) -> None:
        super().__init__(escritura)
        self._real = real

    def _preparar(self) -> None:
        self._real._preparar()

    def aplicar(self) -> None:
        self._real.aplicar()
        raise RuntimeError("corte a mitad de la ingesta (inyectado)")

    def _confirmar(self) -> None:
        self._real._confirmar()

    def _descartar(self) -> None:
        self._real._descartar()


class DestinoQueCorta(Destino):
    """El mismo destino de producción, con un fallo inyectado a mitad de la escritura.

    Conserva el ``tipo`` real: el corte debe ejercitar la rama de confirmación que
    ``publicar_version`` elige para ese tipo.
    """

    def __init__(self, real: Destino) -> None:
        super().__init__(real.id)
        self._real = real
        self.tipo = real.tipo

    def abrir_escritura(self, escritura, origen_nombre) -> EscrituraDestino:
        return EscrituraQueCorta(escritura, self._real.abrir_escritura(escritura, origen_nombre))

    def exportar(self, origen_nombre, ruta_csv) -> int:
        return self._real.exportar(origen_nombre, ruta_csv)

    def eliminar_version(self, origen_nombre, version_id) -> None:
        self._real.eliminar_version(origen_nombre, version_id)

    def ubicacion_vigente(self, origen_nombre) -> str:
        return self._real.ubicacion_vigente(origen_nombre)


def publicar_ok(repo, origen, version_id):
    destino = abrir_destino(repo.destino(origen.destino_id), repo)
    escritura = version_de(origen, f"{origen.nombre}-{version_id}", COLUMNAS, ["es", "fr"])
    return publicar_version(repo, destino, escritura)


def publicar_con_corte(repo, origen, version_id):
    destino = DestinoQueCorta(abrir_destino(repo.destino(origen.destino_id), repo))
    escritura = version_de(origen, f"{origen.nombre}-{version_id}", COLUMNAS, ["de", "it"])
    return publicar_version(repo, destino, escritura)


def versiones_en_tabla(repo, tabla):
    return [f["_version"] for f in repo.conexion.execute(f'SELECT * FROM "{tabla}"')]


def test_corte_en_sqlite_deja_la_version_anterior_intacta(repo, reloj):
    origen = origen_simple(repo, "corte_sqlite")
    publicar_ok(repo, origen, "v1")
    estado_antes = repo.estado_fila(origen.id)
    version_antes = repo.version_vigente(origen.id)
    reloj.avanzar(timedelta(minutes=1))

    with pytest.raises(RuntimeError, match="corte"):
        publicar_con_corte(repo, origen, "v2")

    assert repo.version_vigente(origen.id).id == version_antes.id
    assert repo.estado_fila(origen.id) == estado_antes
    assert versiones_en_tabla(repo, tabla_datos(origen.nombre)) == [version_antes.id] * 2
    assert len(repo.versiones(origen.id)) == 1  # v2 ni siquiera quedó registrada
    # la conexión queda limpia para el siguiente origen
    assert repo.conexion.in_transaction is False


def test_el_fallo_de_un_origen_no_altera_a_los_demas(repo, reloj):
    fallido = origen_simple(repo, "fallido")
    sano = origen_simple(repo, "sano")
    publicar_ok(repo, fallido, "v1")
    publicar_ok(repo, sano, "v1")
    reloj.avanzar(timedelta(minutes=1))

    with pytest.raises(RuntimeError, match="corte"):
        publicar_con_corte(repo, fallido, "v2")

    # el origen fallido conserva su v1…
    assert repo.version_vigente(fallido.id).hash_archivo == "hash-fallido-v1"
    assert set(repo.estado_fila(fallido.id)) == {"es", "fr"}
    # …y el que no participó en el fallo, también
    vigente_sano = repo.version_vigente(sano.id).id
    assert repo.estado_fila(sano.id) == {"es": ("h-es", vigente_sano), "fr": ("h-fr", vigente_sano)}


def test_corte_en_csv_elimina_el_temporal_y_no_sustituye_vigente(tmp_path, repo, reloj):
    destino_registro = repo.crear_destino(
        "Carpeta CSV", "csv", configuracion={"carpeta": str(tmp_path / "datos")}
    )
    origen = origen_simple(repo, "corte_csv", destino_id=destino_registro.id, politica="historico")
    publicar_ok(repo, origen, "v1")
    carpeta_origen = tmp_path / "datos" / "corte_csv"
    vigente_antes = (carpeta_origen / "vigente.csv").read_text(encoding="utf-8")
    reloj.avanzar(timedelta(minutes=1))

    with pytest.raises(RuntimeError, match="corte"):
        publicar_con_corte(repo, origen, "v2")

    assert (carpeta_origen / "vigente.csv").read_text(encoding="utf-8") == vigente_antes
    assert list(carpeta_origen.rglob("*.tmp")) == []
    assert set(repo.estado_fila(origen.id)) == {"es", "fr"}
    assert [v.hash_archivo for v in repo.versiones(origen.id)] == ["hash-corte_csv-v1"]
    # la versión histórica v1 sobrevive; no hay rastro de v2
    assert [f.name for f in (carpeta_origen / "versiones").iterdir()] == ["corte_csv_v1.csv"]
