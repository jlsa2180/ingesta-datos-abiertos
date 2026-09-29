# Catálogo del plano de control: carpetas. Mitad de ``Repositorio``, extraída a este
# módulo privado por cohesión (mismo patrón que _catalogo y _versiones).

from ._catalogo import _nuevo_id
from .modelos import CarpetaRegistro


class MixinCarpetas:
    """Métodos de ``Repositorio`` para la tabla ``carpeta``.

    El anfitrión aporta ``self._conexion`` y ``self._fila``; las mutaciones de carpetas
    que impone el puerto (B16, `puerto_carpetas.py`) participan de la transacción que
    abre quien llama.
    """

    def crear_carpeta(self, nombre: str, carpeta_padre_id: str | None = None) -> CarpetaRegistro:
        id_carpeta = _nuevo_id()
        self._conexion.execute(
            "INSERT INTO carpeta (id, nombre, carpeta_padre_id, creado_en) VALUES (?, ?, ?, ?)",
            (id_carpeta, nombre, carpeta_padre_id, self._ahora().isoformat()),
        )
        return self.carpeta(id_carpeta)

    def carpeta(self, carpeta_id: str) -> CarpetaRegistro:
        return CarpetaRegistro.desde_fila(self._fila("carpeta", carpeta_id))

    def carpetas(self) -> list[CarpetaRegistro]:
        """Todas las carpetas registradas, sin orden de consulta impuesto.

        La consume el puerto de carpetas (B16), que las devuelve ordenadas de forma
        determinista; aquí el orden SQL no interfiere con ese contrato.
        """
        return [
            self.carpeta(fila["id"]) for fila in self._conexion.execute("SELECT id FROM carpeta")
        ]
