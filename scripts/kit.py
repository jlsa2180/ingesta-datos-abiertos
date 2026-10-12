#!/usr/bin/env python3
"""Instala y actualiza el kit de inicio de proyecto en un repositorio.

    python3 <kit>/plantillas/repo/scripts/kit.py instalar /ruta/al/repo
    make actualizar-kit            (desde el repo del proyecto; usa el origen de .kit-version)
    make actualizar-kit ORIGEN=/ruta/o/url-git-del-kit
    make registrar-kit             (commit de los ficheros gestionados, saltando el gancho)
    python3 scripts/kit.py version

Gestionado por el kit (se SOBRESCRIBE al actualizar): lo que lista kit.json §gestionados.
Propio del proyecto (se copia una vez al instalar y NUNCA se toca): kit.json §iniciales.
"""
from __future__ import annotations

import datetime as dt
import filecmp
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

AQUI = Path(__file__).resolve()


def es_kit(p: Path) -> bool:
    return (p / "kit.json").exists() and (p / "plantillas" / "repo").exists()


def cargar_manifiesto(kit: Path) -> dict:
    return json.loads((kit / "kit.json").read_text(encoding="utf-8"))


def ficheros(origen: Path, excluir: list[str]) -> list[Path]:
    if origen.is_file():
        return [origen]
    return sorted(f for f in origen.rglob("*") if f.is_file() and "__pycache__" not in f.parts
                  and not any(f.relative_to(origen).as_posix().startswith(e) for e in excluir))


def pares(kit: Path, destino: Path, grupo: str) -> list[tuple[Path, Path]]:
    out = []
    for regla in cargar_manifiesto(kit)[grupo]:
        src, dst = kit / regla["de"], destino / regla["a"]
        for f in ficheros(src, regla.get("excluir", [])):
            out.append((f, dst if src.is_file() else dst / f.relative_to(src)))
    return out


def copiar(src: Path, dst: Path) -> None:
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst)


def escribir_version(destino: Path, version: str, origen: str, gestionados: list[str]) -> None:
    """Guarda también la lista exacta de ficheros gestionados: los ganchos la usan para no
    confundir `scripts/seg_base.py` (del kit) con `scripts/despliegue.sh` (del proyecto)."""
    (destino / ".kit-version").write_text(json.dumps(
        {"version": version, "origen": origen, "actualizado": dt.date.today().isoformat(),
         "gestionados": sorted(gestionados)},
        ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def lista_gestionados(kit: Path, destino: Path) -> list[str]:
    return [dst.relative_to(destino).as_posix() for _, dst in pares(kit, destino, "gestionados")]


def origen_de(kit: Path) -> str:
    """La URL del repositorio del kit si la tiene; si no, su ruta. Una URL sobrevive a mover
    la carpeta o a cambiar de equipo; una ruta local, no."""
    url = subprocess.run(["git", "-C", str(kit), "remote", "get-url", "origin"],
                         capture_output=True, text=True).stdout.strip()
    return url or str(kit)


def instalar(kit: Path, destino: Path) -> int:
    destino.mkdir(parents=True, exist_ok=True)
    if (destino / ".kit-version").exists():
        print("Este repo ya tiene el kit: usa `make actualizar-kit`.")
        return 1
    n = 0
    for src, dst in pares(kit, destino, "gestionados"):
        copiar(src, dst)
        n += 1
    for src, dst in pares(kit, destino, "iniciales"):
        if not dst.exists():
            copiar(src, dst)
            n += 1
    version = cargar_manifiesto(kit)["version"]
    escribir_version(destino, version, origen_de(kit), lista_gestionados(kit, destino))
    activar_ganchos(destino)
    print(f"Kit {version} instalado en {destino} ({n} ficheros).\nSiguiente: cd {destino} && make setup && "
          "make ganchos && make atlas tablero && git add -A && git commit -m \"chore(F00): instalar kit\"")
    return 0


def activar_ganchos(destino: Path) -> None:
    """Los ganchos de git son por clon: se configuran aquí y con `make ganchos` en cada copia nueva."""
    if not (destino / "ganchos").is_dir() or not (destino / ".git").exists():
        return
    for g in (destino / "ganchos").iterdir():
        if g.is_file():
            g.chmod(0o755)
    subprocess.run(["git", "config", "core.hooksPath", "ganchos"], cwd=destino, check=False)


def registrar(destino: Path) -> int:
    """Commit de los ficheros que gestiona el kit (el gancho pre-commit los protege del resto)."""
    vf = destino / ".kit-version"
    if not vf.exists():
        print("Este repo no tiene el kit instalado.")
        return 1
    version = json.loads(vf.read_text(encoding="utf-8"))["version"]
    entorno = {**os.environ, "KIT_SIN_GANCHOS": "1"}
    activar_ganchos(destino)
    subprocess.run(["git", "add", "-A"], cwd=destino, check=True)
    if subprocess.run(["git", "diff", "--cached", "--quiet"], cwd=destino).returncode == 0:
        print("Nada que registrar.")
        return 0
    fase = "F00"
    try:
        sys.path.insert(0, str(destino / "scripts"))
        from seg_base import fase_actual
        fase = fase_actual()
    except Exception:
        pass
    subprocess.run(["git", "commit", "-q", "-m", f"chore({fase}): kit {version}"], cwd=destino,
                   env=entorno, check=True)
    print(f"Kit {version} registrado (chore({fase}): kit {version}). Revisa con `git show` y sube con `git push`.")
    return 0


def obtener_kit(origen: str, tmp: Path) -> Path:
    if re.match(r"^(https?://|git@|ssh://|file://)", origen) or origen.endswith(".git"):
        subprocess.run(["git", "clone", "--quiet", "--depth", "1", origen, str(tmp / "kit")], check=True)
        return tmp / "kit"
    return Path(origen).expanduser().resolve()


def notas_entre(kit: Path, desde: str) -> list[str]:
    cl = kit / "CHANGELOG-KIT.md"
    if not cl.exists():
        return []
    bloques = re.split(r"^(?=## \[)", cl.read_text(encoding="utf-8"), flags=re.M)
    clave = lambda v: tuple(int(x) for x in v.split("."))
    out = []
    for b in bloques:
        m = re.match(r"## \[(\d+\.\d+\.\d+)\]", b)
        if m and clave(m.group(1)) > clave(desde):
            out.append(b.strip())
    return out


def actualizar(destino: Path, origen: str | None) -> int:
    vf = destino / ".kit-version"
    actual = json.loads(vf.read_text(encoding="utf-8")) if vf.exists() else {"version": "0.0.0", "origen": ""}
    origen = origen or actual.get("origen")
    if not origen:
        print("Indica ORIGEN=/ruta/o/url-del-kit")
        return 1
    with tempfile.TemporaryDirectory() as t:
        kit = obtener_kit(origen, Path(t))
        if not es_kit(kit):
            print(f"{origen} no parece el kit (falta kit.json)")
            return 1
        nueva = cargar_manifiesto(kit)["version"]
        nuevos, cambiados = [], []
        for src, dst in pares(kit, destino, "gestionados"):
            if not dst.exists():
                nuevos.append(dst)
            elif not filecmp.cmp(src, dst, shallow=False):
                cambiados.append(dst)
            else:
                continue
            copiar(src, dst)
        wf, wf_kit = destino / ".github/workflows/verificar.yml", kit / "plantillas/github/workflows/verificar.yml"
        if wf.exists() and wf_kit.exists() and not filecmp.cmp(wf_kit, wf, shallow=False):  # GitHub activado
            copiar(wf_kit, wf)
            cambiados.append(wf)
        for src, dst in pares(kit, destino, "iniciales"):  # ficheros iniciales nuevos en esta versión
            if not dst.exists():
                copiar(src, dst)
                nuevos.append(dst)
        escribir_version(destino, nueva, origen, lista_gestionados(kit, destino))
        notas = notas_entre(kit, actual["version"])
    print(f"Kit {actual['version']} → {nueva}: {len(nuevos)} nuevo(s), {len(cambiados)} actualizado(s).")
    for f in nuevos:
        print(f"  + {f.relative_to(destino)}")
    for f in cambiados:
        print(f"  ~ {f.relative_to(destino)}")
    if notas:
        print("\nNovedades:\n\n" + "\n\n".join(notas))
    activar_ganchos(destino)
    print(f"\nRevisa con `git diff`, ejecuta `make verificar` y registra con `make registrar-kit`.")
    return 0


def main() -> int:
    a = sys.argv[1:]
    orden = a[0] if a else "version"
    kit_local = AQUI.parents[3] if es_kit(AQUI.parents[3]) else None
    if orden == "instalar" and len(a) > 1:
        if not kit_local:
            print("Ejecuta `instalar` desde la copia del kit (plantillas/repo/scripts/kit.py).")
            return 1
        return instalar(kit_local, Path(a[1]).expanduser().resolve())
    if orden == "registrar":
        return registrar(AQUI.parents[1])
    if orden == "actualizar":
        return actualizar(AQUI.parents[1], a[1] if len(a) > 1 else None)
    if orden == "version":
        vf = AQUI.parents[1] / ".kit-version"
        if kit_local:
            print(f"kit (fuente) {cargar_manifiesto(kit_local)['version']}")
        elif vf.exists():
            v = json.loads(vf.read_text(encoding="utf-8"))
            print(f"kit {v['version']} · origen {v['origen']} · actualizado {v['actualizado']}")
        else:
            print("Este repo no tiene .kit-version")
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main())
