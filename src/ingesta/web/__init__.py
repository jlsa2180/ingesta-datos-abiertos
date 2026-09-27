"""Interfaz web local (FastAPI + Jinja2): registrar y seguir orígenes.

Solo habla con `nucleo` y `catalogo` (regla de dependencia): nada de `almacenamiento`,
`fuentes`, `sqlite3` ni `httpx` bajo este paquete. Importarlo no abre la base, no arranca
hilos ni hace HTTP (criterio 9 de B23); `crear_app` monta la aplicación sobre los puertos
que le inyecte la composición.
"""

from .app import crear_app

__all__ = ["crear_app"]
