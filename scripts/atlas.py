#!/usr/bin/env python3
"""Genera el inventario automático del atlas de código (docs/atlas/generado/).

Solo biblioteca estándar. Salida determinista (ordenada, sin fechas) para que el
CI pueda comprobar que el inventario está al día con `--check`.

Uso:
    python3 scripts/atlas.py            # regenera docs/atlas/generado/
    python3 scripts/atlas.py --check    # falla si está desactualizado o incoherente
    python3 scripts/atlas.py --cambios [REF]  # rutas cambiadas desde REF (def. origin/main) agrupadas por subsistema

Configuración: atlas.config.json en la raíz del repo.
"""
from __future__ import annotations

import fnmatch
import json
import os
import re
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
CONFIG = RAIZ / "atlas.config.json"

# Comentario de cabecera por extensión: la 1.ª línea con este prefijo es la responsabilidad.
COMENTARIO = {
    ".py": "#", ".rb": "#", ".sh": "#", ".r": "#", ".yml": "#", ".yaml": "#", ".toml": "#",
    ".js": "//", ".jsx": "//", ".ts": "//", ".tsx": "//", ".mjs": "//", ".go": "//",
    ".java": "//", ".kt": "//", ".cs": "//", ".c": "//", ".h": "//", ".cpp": "//",
    ".hpp": "//", ".cc": "//", ".rs": "//", ".swift": "//", ".php": "//", ".dart": "//",
    ".scala": "//", ".sql": "--", ".lua": "--",
}

# Símbolos públicos por lenguaje: (regex, tipo). Grupo 1 = nombre.
SIMBOLOS = {
    ".py": [(r"^class\s+([A-Za-z_]\w*)", "clase"), (r"^(?:async\s+)?def\s+([A-Za-z]\w*)", "funcion")],
    ".ts": [(r"^export\s+(?:default\s+)?(?:abstract\s+)?class\s+(\w+)", "clase"),
            (r"^export\s+interface\s+(\w+)", "interfaz"),
            (r"^export\s+type\s+(\w+)", "tipo"),
            (r"^export\s+(?:default\s+)?(?:async\s+)?function\s+(\w+)", "funcion"),
            (r"^export\s+const\s+(\w+)", "constante")],
    ".go": [(r"^type\s+([A-Z]\w*)\s+interface", "interfaz"), (r"^type\s+([A-Z]\w*)\s+struct", "clase"),
            (r"^func\s+(?:\([^)]*\)\s+)?([A-Z]\w*)", "funcion")],
    ".java": [(r"^\s*public\s+(?:abstract\s+|final\s+)*(?:class|record|enum)\s+(\w+)", "clase"),
              (r"^\s*public\s+interface\s+(\w+)", "interfaz")],
    ".cs": [(r"^\s*public\s+(?:abstract\s+|sealed\s+|static\s+|partial\s+)*(?:class|record|struct|enum)\s+(\w+)", "clase"),
            (r"^\s*public\s+interface\s+(\w+)", "interfaz")],
    ".rs": [(r"^pub\s+struct\s+(\w+)", "clase"), (r"^pub\s+enum\s+(\w+)", "clase"),
            (r"^pub\s+trait\s+(\w+)", "interfaz"), (r"^pub\s+(?:async\s+)?fn\s+(\w+)", "funcion")],
    ".hpp": [(r"^\s*(?:class|struct)\s+(\w+)\s*(?:final\s*)?[:{]", "clase"), (r"^\s*enum\s+(?:class\s+)?(\w+)", "enum")],
    ".php": [(r"^\s*(?:abstract\s+|final\s+)?class\s+(\w+)", "clase"), (r"^\s*interface\s+(\w+)", "interfaz")],
    ".rb": [(r"^\s*class\s+([A-Z]\w*)", "clase"), (r"^\s*module\s+([A-Z]\w*)", "modulo")],
    ".kt": [(r"^\s*(?:data\s+|abstract\s+|open\s+|sealed\s+)*class\s+(\w+)", "clase"), (r"^\s*interface\s+(\w+)", "interfaz")],
}
SIMBOLOS[".tsx"] = SIMBOLOS[".js"] = SIMBOLOS[".jsx"] = SIMBOLOS[".mjs"] = SIMBOLOS[".ts"]
SIMBOLOS[".h"] = SIMBOLOS[".hpp"]

# Importaciones internas: regex cuyo grupo 1 es el destino tal como aparece en el código.
IMPORTS = {
    ".py": [r"^\s*from\s+([\w.]+)\s+import", r"^\s*import\s+([\w.]+)"],
    ".ts": [r"""from\s+['"]([^'"]+)['"]""", r"""require\(\s*['"]([^'"]+)['"]\s*\)"""],
    ".go": [r'^\s*(?:import\s+)?"([^"]+)"'],
    ".java": [r"^import\s+(?:static\s+)?([\w.]+);"],
    ".cs": [r"^using\s+([\w.]+);"],
    ".rs": [r"^\s*use\s+(?:crate::)?([\w:]+)"],
    ".hpp": [r'^\s*#include\s+"([^"]+)"'],
    ".php": [r"^use\s+([\w\\]+);"],
    ".kt": [r"^import\s+([\w.]+)"],
}
for e in (".tsx", ".js", ".jsx", ".mjs"):
    IMPORTS[e] = IMPORTS[".ts"]
for e in (".h", ".c", ".cpp", ".cc"):
    IMPORTS[e] = IMPORTS[".hpp"]
SIMBOLOS.setdefault(".cpp", [])
C_FAMILIA = {".c", ".h", ".cc", ".cpp", ".hpp"}


def cargar_config() -> dict:
    if not CONFIG.exists():
        sys.exit(f"Falta {CONFIG.name}. Copia la plantilla del kit a la raíz del repo.")
    return json.loads(CONFIG.read_text(encoding="utf-8"))


def archivos_git() -> list[str]:
    """Ficheros versionados + no ignorados (respeta .gitignore)."""
    out = subprocess.run(["git", "ls-files", "--cached", "--others", "--exclude-standard"],
                         cwd=RAIZ, capture_output=True, text=True, check=True).stdout
    return sorted(p for p in out.splitlines() if (RAIZ / p).is_file())


def coincide(ruta: str, patrones: list[str]) -> bool:
    return any(fnmatch.fnmatch(ruta, p) for p in patrones)


def clasificar(ruta: str, reglas: list[dict]) -> str:
    for r in reglas:
        if coincide(ruta, r["globs"]):
            return r["nombre"]
    return "SIN-ASIGNAR"


def leer(ruta: str) -> list[str]:
    try:
        return (RAIZ / ruta).read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return []


def responsabilidad(ruta: str, lineas: list[str]) -> str:
    pref = COMENTARIO.get(Path(ruta).suffix.lower())
    for ln in lineas[:15]:
        s = ln.strip()
        if s.startswith("#!") or not s:
            continue
        if pref and s.startswith(pref):
            return s[len(pref):].strip(" -*/")[:140] or "sin-descripcion"
        if s.startswith(('"""', "'''")):
            return s.strip("\"' ")[:140] or "sin-descripcion"
        if s.startswith("/*"):
            return s.strip("/* ")[:140] or "sin-descripcion"
        break
    return "sin-descripcion"


def tsv(filas: list[list[str]]) -> str:
    return "\n".join("\t".join(str(c).replace("\t", " ") for c in f) for f in filas) + "\n"


def generar(cfg: dict) -> dict[str, str]:
    excluir = cfg.get("excluir", [])
    codigo = cfg.get("codigo", ["src/**"])
    pruebas = cfg.get("pruebas", ["tests/**"])
    reglas = cfg.get("subsistemas", [])
    rutas = [p for p in archivos_git() if not coincide(p, excluir)]
    fuentes = [p for p in rutas if coincide(p, codigo) or coincide(p, pruebas)]
    stems = {Path(p).stem: p for p in fuentes if coincide(p, codigo)}
    rutas_codigo = [p for p in fuentes if coincide(p, codigo)]

    archivos = [["ruta", "subsistema", "tipo", "lineas", "responsabilidad"]]
    simbolos = [["simbolo", "tipo", "ruta", "linea", "subsistema"]]
    deps = [["origen", "destino", "subsistema_origen", "subsistema_destino"]]
    tests = [["prueba", "subsistema", "prueba_a"]]
    sin_desc, sin_asignar = [], []

    for ruta in fuentes:
        ext = Path(ruta).suffix.lower()
        lineas = leer(ruta)
        sub = clasificar(ruta, reglas)
        es_test = coincide(ruta, pruebas)
        resp = responsabilidad(ruta, lineas)
        archivos.append([ruta, sub, "prueba" if es_test else "codigo", len(lineas), resp])
        if sub == "SIN-ASIGNAR":
            sin_asignar.append(ruta)
        if resp == "sin-descripcion" and not es_test and ext in COMENTARIO:
            sin_desc.append(ruta)
        for n, ln in enumerate(lineas, 1):
            for rx, tipo in SIMBOLOS.get(ext, []):
                m = re.match(rx, ln)
                if m and not es_test:
                    simbolos.append([m.group(1), tipo, ruta, n, sub])
        vistos = set()
        for ln in lineas:
            for rx in IMPORTS.get(ext, []):
                m = re.search(rx, ln)
                if not m:
                    continue
                destino = resolver_import(ruta, m.group(1), stems, rutas_codigo)
                if destino and destino != ruta and destino not in vistos:
                    vistos.add(destino)
                    if es_test:
                        tests.append([ruta, sub, destino])
                    else:
                        deps.append([ruta, destino, sub, clasificar(destino, reglas)])

    simbolos[1:] = sorted(simbolos[1:], key=lambda f: (f[0].lower(), f[2], f[3]))
    deps[1:] = sorted(deps[1:])
    tests[1:] = sorted(tests[1:])

    limite = cfg.get("max_lineas_fichero", 400)
    grandes = [(f[0], f[3]) for f in archivos[1:] if f[2] == "codigo" and int(f[3]) > limite]
    resumen = resumen_md(archivos, simbolos, deps, tests, sin_desc, sin_asignar, cfg, grandes)
    return {
        "ARCHIVOS.tsv": tsv(archivos),
        "SIMBOLOS.tsv": tsv(simbolos),
        "DEPENDENCIAS-INTERNAS.tsv": tsv(deps),
        "PRUEBAS.tsv": tsv(tests),
        "RESUMEN.md": resumen,
    }


def resolver_import(origen: str, destino: str, stems: dict[str, str], rutas: list[str] | None = None) -> str | None:
    """Devuelve la ruta interna a la que apunta un import, o None si es externo."""
    if destino.startswith("."):  # relativo (JS/TS)
        base = os.path.normpath(os.path.join(os.path.dirname(origen), destino))
        for cand in stems.values():
            if os.path.splitext(cand)[0] == base or os.path.splitext(cand)[0] == base + "/index":
                return cand
        return None
    base = destino.rstrip("/")
    if Path(origen).suffix.lower() in C_FAMILIA and Path(base).suffix.lower() in C_FAMILIA:
        # #include "a/b/c.hpp": primero por sufijo de ruta (evita colisiones de nombre), después por nombre
        cands = [p for p in (rutas or []) if p == base or p.endswith("/" + base)]
        if len(cands) == 1:
            return cands[0]
        base = base[: -len(Path(base).suffix)]  # quitar la extensión ANTES de partir por puntos
    ultimo = re.split(r"[./:\\]", base)[-1]
    return stems.get(ultimo)


def resumen_md(archivos, simbolos, deps, tests, sin_desc, sin_asignar, cfg, grandes) -> str:
    por_sub: dict[str, list[int]] = {}
    for _, sub, tipo, _, _ in archivos[1:]:
        c = por_sub.setdefault(sub, [0, 0])
        c[0 if tipo == "codigo" else 1] += 1
    cruces: dict[tuple[str, str], int] = {}
    for _, _, so, sd in deps[1:]:
        if so != sd:
            cruces[(so, sd)] = cruces.get((so, sd), 0) + 1
    prohibidas = [(r["de"], r["a"]) for r in cfg.get("dependencias_prohibidas", [])]
    L = ["# Resumen del inventario (GENERADO — no editar)", "",
         "> Regenerar con `make atlas`. El CI falla si este directorio no coincide con el código.", "",
         "## Ficheros por subsistema", "", "| Subsistema | Código | Pruebas |", "|---|---|---|"]
    L += [f"| {s} | {c[0]} | {c[1]} |" for s, c in sorted(por_sub.items())]
    L += ["", f"Símbolos públicos: {len(simbolos) - 1} · Dependencias internas: {len(deps) - 1}"
          f" · Relaciones prueba→código: {len(tests) - 1}", "",
          "## Dependencias entre subsistemas", "", "| Origen | Destino | Nº imports | Permitida |", "|---|---|---|---|"]
    L += [f"| {o} | {d} | {n} | {'NO' if (o, d) in prohibidas else 'sí'} |" for (o, d), n in sorted(cruces.items())]
    L += ["", "## Pendientes de higiene", "",
          f"- Ficheros sin subsistema asignado: {len(sin_asignar)}",
          *[f"  - `{p}`" for p in sin_asignar],
          f"- Ficheros de código sin comentario de responsabilidad en la 1.ª línea: {len(sin_desc)}",
          *[f"  - `{p}`" for p in sin_desc],
          f"- Ficheros de más de {cfg.get('max_lineas_fichero', 400)} líneas (partir: cuestan más a personas e IAs): {len(grandes)}",
          *[f"  - `{p}` ({n})" for p, n in grandes], ""]
    return "\n".join(L)


def comprobar(cfg: dict, generado: dict[str, str]) -> list[str]:
    errores = []
    destino = RAIZ / cfg.get("salida", "docs/atlas/generado")
    for nombre, contenido in generado.items():
        f = destino / nombre
        if not f.exists() or f.read_text(encoding="utf-8") != contenido:
            errores.append(f"{f.relative_to(RAIZ)} desactualizado: ejecuta `make atlas` y sube el resultado")
    if "SIN-ASIGNAR" in generado["ARCHIVOS.tsv"]:
        errores.append("hay ficheros sin subsistema: añade su glob en atlas.config.json")
    prohibidas = {(r["de"], r["a"]) for r in cfg.get("dependencias_prohibidas", [])}
    for fila in generado["DEPENDENCIAS-INTERNAS.tsv"].splitlines()[1:]:
        o, d, so, sd = fila.split("\t")
        if (so, sd) in prohibidas:
            errores.append(f"dependencia prohibida {so} → {sd}: {o} importa {d}")
    errores += comprobar_fichas(cfg)
    return errores


def comprobar_fichas(cfg: dict) -> list[str]:
    """Las fichas manuales solo pueden citar rutas que existan, e IDs únicos."""
    errores, ids = [], {}
    atlas = RAIZ / cfg.get("atlas", "docs/atlas")
    for md in sorted(atlas.rglob("*.md")):
        if "generado" in md.parts or md.name.startswith("_"):
            continue
        for n, ln in enumerate(md.read_text(encoding="utf-8").splitlines(), 1):
            m = re.match(r"^(?:- )?ID:\s*(\S+)", ln)
            if m and "[" not in m.group(1):
                if m.group(1) in ids:
                    errores.append(f"ID duplicado {m.group(1)} en {md.name}:{n} y {ids[m.group(1)]}")
                ids[m.group(1)] = f"{md.name}:{n}"
            m = re.match(r"^(?:- )?RUTA:\s*(.+)$", ln)
            if m:
                for r in re.split(r"[,;]\s*", m.group(1)):
                    r = r.strip().strip("`").split(":")[0]
                    if r and not re.search(r"[*…\[]", r) and not (RAIZ / r).exists():
                        errores.append(f"{md.relative_to(RAIZ)}:{n} cita una ruta inexistente: {r}")
    return errores


def cambios(cfg: dict, ref: str) -> None:
    out = subprocess.run(["git", "diff", "--name-status", f"{ref}...HEAD"], cwd=RAIZ,
                         capture_output=True, text=True).stdout
    out += subprocess.run(["git", "status", "--porcelain"], cwd=RAIZ, capture_output=True, text=True).stdout
    grupos: dict[str, set[str]] = {}
    for ln in out.splitlines():
        partes = ln.split()
        if len(partes) >= 2:
            ruta = partes[-1]
            grupos.setdefault(clasificar(ruta, cfg.get("subsistemas", [])), set()).add(f"{partes[0]} {ruta}")
    for sub in sorted(grupos):
        print(f"## {sub}")
        for x in sorted(grupos[sub]):
            print(f"  {x}")


def main() -> int:
    cfg = cargar_config()
    args = sys.argv[1:]
    if args[:1] == ["--cambios"]:
        cambios(cfg, args[1] if len(args) > 1 else "origin/main")
        return 0
    generado = generar(cfg)
    if args[:1] == ["--check"]:
        errores = comprobar(cfg, generado)
        limite = cfg.get("max_lineas_fichero", 400)
        for fila in generado["ARCHIVOS.tsv"].splitlines()[1:]:
            ruta_f, _, tipo, n, _ = fila.split("\t")
            if tipo == "codigo" and int(n) > limite:
                print(f"AVISO ATLAS: {ruta_f} tiene {n} líneas (> {limite}); conviene partirlo")
        for e in errores:
            print(f"ATLAS: {e}", file=sys.stderr)
        print("ATLAS: OK" if not errores else f"ATLAS: {len(errores)} problema(s)")
        return 1 if errores else 0
    destino = RAIZ / cfg.get("salida", "docs/atlas/generado")
    destino.mkdir(parents=True, exist_ok=True)
    for nombre, contenido in generado.items():
        (destino / nombre).write_text(contenido, encoding="utf-8")
    print(f"Atlas generado en {destino.relative_to(RAIZ)}/")
    return 0


if __name__ == "__main__":
    sys.exit(main())
