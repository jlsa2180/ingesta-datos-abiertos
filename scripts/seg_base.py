# Base compartida del seguimiento: configuración, git, tarjetas e IDs.
from __future__ import annotations

import datetime as dt
import json
import re
import subprocess
import unicodedata
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
HOY = dt.date.today()

POR_DEFECTO = {
    "nombre_proyecto": "",
    "proyecto": "docs/proyecto",
    "atlas": "docs/atlas",
    "plantillas": "docs/plantillas",
    "rama_principal": "main",
    "verificar_commits_desde": "",
    "wip": {"Listo": 5, "En curso": 2, "En revisión": 2},
    "po_autores": [],
    "exigir_firma_po": False,
    "respaldo_remotos": [],
    "avisar_version_kit": True,
    "dias_max_rama": 2,
    "dias_aviso_bloqueo": 3,
    "dias_aviso_adr_propuesta": 14,
    "dias_aviso_doc_vivo": 30,
    "semaforo_spi": [0.95, 0.8],
    "semanas_throughput": 4,
}
ESTADOS = ["En curso", "En revisión", "Bloqueada", "Listo", "Backlog", "Hecho", "Descartada"]
TIPOS_TARJETA = ["funcionalidad", "defecto", "tecnica", "docs"]
TIPOS_COMMIT = "feat|fix|docs|refactor|test|chore|perf|build|ci|style|revert"
ID_COMMIT = r"(?:B\d{2,}|F\d{2}|ADR-\d{4}|v\d+\.\d+\.\d+)"
RX_COMMIT = re.compile(rf"^(?:{TIPOS_COMMIT})\({ID_COMMIT}(?:,\s*{ID_COMMIT})*\)!?: \S.*")
RX_COMMIT_LIBRE = re.compile(r"^(Merge |Revert |fixup! |squash! |chore\(deps\): )")  # deps: Dependabot


def cfg() -> dict:
    f = RAIZ / "seguimiento.config.json"
    c = dict(POR_DEFECTO)
    if f.exists():
        c.update({k: v for k, v in json.loads(f.read_text(encoding="utf-8")).items() if not k.startswith("_")})
    return c


def ruta(clave: str) -> Path:
    return RAIZ / cfg()[clave]


def git(*args: str) -> str:
    r = subprocess.run(["git", *args], cwd=RAIZ, capture_output=True, text=True)
    return r.stdout if r.returncode == 0 else ""


def slug(texto: str) -> str:
    t = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", t).strip("-")[:50] or "sin-titulo"


def fecha(valor: str) -> dt.date | None:
    m = re.search(r"\d{4}-\d{2}-\d{2}", valor or "")
    return dt.date.fromisoformat(m.group()) if m else None


def vacio(valor: str) -> bool:
    """Vacío o todavía con marcadores de plantilla (…, AAAA, [texto])."""
    v = (valor or "").strip()
    return not v or v in {"—", "-"} or "…" in v or "AAAA" in v or re.search(r"\[[^\]]+\](?!\()", v) is not None


def rel(f: Path) -> str:
    return f.relative_to(ruta("proyecto")).as_posix()


# ---------------------------------------------------------------- tarjetas
class Tarjeta:
    def __init__(self, fichero: Path):
        self.fichero = fichero
        self.texto = fichero.read_text(encoding="utf-8")
        cab = re.sub(r"<!--.*?-->", "", self.texto.split("\n## ", 1)[0], flags=re.S)  # la ayuda no son valores
        m = re.search(r"^#\s+(B\d+)\s+—\s+(.+)$", cab, re.M)
        self.id = m.group(1) if m else fichero.stem.split("-")[0]
        self.titulo = m.group(2).strip() if m else fichero.stem
        self.campos = {k: v.strip() for k, v in re.findall(r"^([A-ZÁÉÍÓÚÑ-]+):[ \t]*(.*)$", cab, re.M)}
        self.historica = "historico" in fichero.parts

    def __getitem__(self, k: str) -> str:
        return self.campos.get(k, "")

    @property
    def estado(self) -> str:
        return self["ESTADO"] or "Backlog"

    @property
    def tipo(self) -> str:
        return self["TIPO"] or "funcionalidad"

    @property
    def prioridad(self) -> int:
        try:
            return int(self["PRIORIDAD"])
        except ValueError:
            return 999

    def seccion(self, nombre: str) -> str:
        m = re.search(rf"^## {re.escape(nombre)}\s*\n(.*?)(?=^## |\Z)", self.texto, re.M | re.S)
        return m.group(1).strip() if m else ""

    @property
    def veredictos(self) -> list[str]:
        """Un veredicto por ronda de revisión. El Validador da VISTO BUENO; APROBADO es del PO
        (se acepta como veredicto por compatibilidad con tarjetas anteriores a la v1.9)."""
        crudos = re.findall(r"Veredicto:\s*(VISTO BUENO|APROBADO|CAMBIOS)", self.seccion("Revisión"))
        return ["VISTO BUENO" if v == "APROBADO" else v for v in crudos]

    @property
    def rondas(self) -> int:
        return len(self.veredictos)

    def cambios(self) -> list[tuple[str, str]]:
        """Entradas de §Cambios como pares (tipo, texto). Una entrada empieza en la viñeta
        `- Tipo:` y sus renglones indentados de continuación se le unen hasta la siguiente
        viñeta, encabezado o línea en blanco; el espacio sobrante se normaliza y el Markdown
        inline se conserva. Los marcadores de plantilla (…, AAAA) y las líneas sin entrada
        (campos auxiliares y su detalle, listas de otras secciones) no lo son."""
        txt = re.sub(r"<!--.*?-->", "", self.seccion("Cambios"), flags=re.S)  # la ayuda no son valores
        rx = re.compile(r"^- (Añadido|Cambiado|Corregido|Eliminado|Seguridad):(?:\s+(.*))?$")
        out: list[tuple[str, str]] = []
        entrada: list[str] = []

        def cerrar() -> None:
            if entrada and (m := rx.match(entrada[0])):
                trozos = [m.group(2) or "", *[r.strip() for r in entrada[1:]]]
                texto = re.sub(r"\s+", " ", " ".join(trozos)).strip()
                # marcadores de plantilla; sin la regla de corchetes de vacio(), que en una
                # entrada real es contenido legítimo (p. ej. `[project].dependencies`)
                if texto and texto not in {"—", "-"} and "…" not in texto and "AAAA" not in texto:
                    out.append((m.group(1), texto))
            entrada.clear()

        for ln in txt.splitlines():
            empieza = rx.match(ln)
            corta = not ln.strip() or ln.lstrip()[:1] in {"-", "#"}
            if empieza or (entrada and corta):
                cerrar()
            if empieza or (entrada and not corta):
                entrada.append(ln)
        cerrar()
        return out

    def poner(self, campo: str, valor: str) -> None:
        self.texto = re.sub(rf"^{campo}:.*$", f"{campo}: {valor}", self.texto, count=1, flags=re.M)
        self.fichero.write_text(self.texto, encoding="utf-8")


def tarjetas(incluir_historico: bool = False) -> list[Tarjeta]:
    p = ruta("proyecto")
    ficheros = list((p / "tarjetas").glob("B*.md"))
    if incluir_historico:
        ficheros += list((p / "historico").glob("F*/tarjetas/B*.md"))
    return sorted((Tarjeta(f) for f in ficheros), key=lambda t: (t.prioridad, t.id))


def diarios() -> list[Path]:
    """Diarios activos e históricos, ordenados por fecha."""
    p = ruta("proyecto")
    fs = list((p / "diario").glob("????-??-??.md")) + list((p / "historico").glob("F*/diario/????-??-??.md"))
    return sorted(fs, key=lambda f: f.stem)


# ---------------------------------------------------------------- IDs y tablas
def ids_en(fichero: Path, prefijo: str) -> list[str]:
    if not fichero.exists():
        return []
    return re.findall(rf"^\|\s*({prefijo}\d+)\s*\|", fichero.read_text(encoding="utf-8"), re.M)


def tabla(fichero: Path, seccion: str | None) -> list[dict[str, str]]:
    """Filas de la primera tabla bajo '## <seccion>' (o del fichero, si None) como diccionarios por cabecera."""
    if not fichero.exists():
        return []
    txt = fichero.read_text(encoding="utf-8")
    patron = rf"^## {re.escape(seccion)}.*?\n(\|.*?)(?:\n\n|\Z)" if seccion else r"^(\|.*?)(?:\n\n|\Z)"
    m = re.search(patron, txt, re.M | re.S)
    if not m:
        return []
    lineas = [ln for ln in m.group(1).splitlines() if ln.startswith("|")]
    cab = [c.strip() for c in lineas[0].strip("|").split("|")]
    filas = []
    for ln in lineas[2:]:
        celdas = [c.strip() for c in ln.strip("|").split("|")]
        filas.append(dict(zip(cab, celdas)))
    return filas


def siguiente(prefijo: str, existentes: list[str], ancho: int) -> str:
    nums = [int(re.sub(r"\D", "", x)) for x in existentes if re.sub(r"\D", "", x)]
    return f"{prefijo}{(max(nums) + 1) if nums else 1:0{ancho}d}"


def ids_libres() -> dict[str, str]:
    p = ruta("proyecto")
    adrs = [f.name[:4] for f in (p / "adr").glob("[0-9][0-9][0-9][0-9]-*.md")]
    return {
        "Tarjeta": siguiente("B", [t.id for t in tarjetas(True)], 2),
        "ADR": "ADR-" + siguiente("", adrs, 4),
        "Decisión": siguiente("D", ids_en(p / "definicion-tecnica.md", "D"), 1),
        "Objetivo": siguiente("O", ids_en(p / "charter.md", "O"), 1),
        "Criterio de éxito": siguiente("CE", ids_en(p / "charter.md", "CE"), 1),
        "NFR": siguiente("NFR", ids_en(p / "charter.md", "NFR"), 1),
        "Riesgo": siguiente("R", ids_en(p / "riesgos.md", "R"), 1),
        "Caso de prueba": siguiente("P", ids_en(p / "plan-pruebas.md", "P"), 2),
    }


def fases_roadmap() -> list[dict[str, str]]:
    return tabla(ruta("proyecto") / "roadmap.md", "Resumen")


def fase_actual() -> str:
    for f in fases_roadmap():
        if f.get("Estado", "").lower() == "en curso":
            return f.get("Fase", "F00")
    return "F00"
