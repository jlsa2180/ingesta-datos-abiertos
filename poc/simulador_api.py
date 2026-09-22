# PoC B02 · API JSON simulada local: paginada, con enlace "siguiente" y un 503 transitorio en la primera petición.
"""Sirve /registros (paginado) y /salud. La primera petición a /registros falla con 503
para ejercitar los reintentos de los clientes; el resto responde 200 con los datos del
fichero indicado en --datos."""

import json
import sys
from argparse import ArgumentParser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

FILAS: list[dict] = []
PRIMER_CONSUMO = True


class Manejador(BaseHTTPRequestHandler):
    def do_GET(self) -> None:  # el nombre lo impone http.server
        ruta = urlparse(self.path)
        global PRIMER_CONSUMO
        if ruta.path == "/salud":
            self._responder(200, {"estado": "ok"})
            return
        if ruta.path == "/registros":
            if PRIMER_CONSUMO:
                PRIMER_CONSUMO = False
                self._responder(503, {"error": "transitorio", "reintentar": True})
                return
            consulta = parse_qs(ruta.query)
            pagina = int(consulta.get("pagina", ["1"])[0])
            por_pagina = int(consulta.get("por_pagina", ["5"])[0])
            total = len(FILAS)
            paginas = max(1, -(-total // por_pagina))
            if pagina < 1 or pagina > paginas:
                self._responder(404, {"error": "pagina fuera de rango"})
                return
            tramo = FILAS[(pagina - 1) * por_pagina : pagina * por_pagina]
            siguiente = (
                f"http://127.0.0.1:{self.server.server_port}/registros"
                f"?pagina={pagina + 1}&por_pagina={por_pagina}"
                if pagina < paginas
                else None
            )
            self._responder(
                200,
                {
                    "metadatos": {
                        "pagina": pagina,
                        "por_pagina": por_pagina,
                        "paginas_totales": paginas,
                        "total": total,
                        "siguiente": siguiente,
                    },
                    "resultados": tramo,
                },
            )
            return
        self._responder(404, {"error": "ruta desconocida"})

    def _responder(self, codigo: int, cuerpo: dict) -> None:
        datos = json.dumps(cuerpo, ensure_ascii=False).encode("utf-8")
        self.send_response(codigo)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(datos)))
        self.end_headers()
        self.wfile.write(datos)

    def log_message(self, formato: str, *args: object) -> None:
        print(f"[simulador] {self.address_string()} {formato % args}", flush=True)


def main() -> None:
    analizador = ArgumentParser(description=__doc__)
    analizador.add_argument(
        "--datos", type=Path, required=True, help="JSON array de filas a servir"
    )
    analizador.add_argument("--puerto", type=int, default=8960)
    argumentos = analizador.parse_args()
    global FILAS
    FILAS = json.loads(argumentos.datos.read_text(encoding="utf-8"))
    servidor = ThreadingHTTPServer(("127.0.0.1", argumentos.puerto), Manejador)
    print(
        f"[simulador] escuchando en 127.0.0.1:{argumentos.puerto} con {len(FILAS)} filas",
        flush=True,
    )
    servidor.serve_forever()


if __name__ == "__main__":
    sys.exit(main())
