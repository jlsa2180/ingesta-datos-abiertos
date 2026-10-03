# Ganchos de git: hacen cumplir las reglas del kit en CUALQUIER herramienta (IA, editor o terminal).
# Lo que en Claude Code impide .claude/hooks/proteger.sh, aquí lo impide git para todos los agentes.
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from pathlib import Path

from seg_base import RAIZ, Tarjeta, cfg, git, vacio

GANCHOS = ["commit-msg", "pre-commit", "pre-push"]
DIR_GANCHOS = "ganchos"
# Ficheros que gestiona el kit: se cambian en el repo del kit y llegan con `make actualizar-kit`.
# La lista exacta la escribe el instalador en .kit-version; esto es el respaldo para instalaciones
# anteriores a la v1.17.0 (deliberadamente amplio: más vale avisar de más que dejar pasar un cambio).
GESTIONADO = re.compile(r"^(docs/proceso/|scripts/seg_|scripts/(atlas|kit|github|seguimiento)\.py$"
                        r"|ganchos/|kit\.mk$|\.kit-version$)")
LIBRE = "KIT_SIN_GANCHOS"  # lo pone el propio kit al instalar o actualizar


def es_gestionado(ruta: str) -> bool:
    """¿Lo mantiene el kit? Se responde con la lista de .kit-version, no con la carpeta: un proyecto
    puede tener sus propios scripts en scripts/ y debe poder cambiarlos."""
    ruta = ruta.lstrip("./")
    vf = RAIZ / ".kit-version"
    if vf.exists():
        try:
            lista = json.loads(vf.read_text(encoding="utf-8")).get("gestionados")
        except (ValueError, OSError):
            lista = None
        if lista:
            return ruta in set(lista)
    return GESTIONADO.match(ruta) is not None


def instalado() -> bool:
    return git("config", "core.hooksPath").strip() == DIR_GANCHOS


def instalar() -> int:
    d = RAIZ / DIR_GANCHOS
    if not d.is_dir():
        print(f"No encuentro {DIR_GANCHOS}/: actualiza el kit (`make actualizar-kit`).")
        return 1
    for g in GANCHOS:
        f = d / g
        if f.exists():
            f.chmod(0o755)
    subprocess.run(["git", "config", "core.hooksPath", DIR_GANCHOS], cwd=RAIZ, check=True)
    print(f"Ganchos activos ({', '.join(GANCHOS)}). Se aplican a todo el mundo en este clon: "
          "personas, IAs y editores. Cada clon nuevo los activa con `make ganchos`.")
    return 0


def estado() -> int:
    print(f"core.hooksPath = {git('config', 'core.hooksPath').strip() or '(sin configurar)'} "
          f"→ {'✓ activos' if instalado() else '✗ inactivos: ejecuta make ganchos'}")
    return 0 if instalado() else 1


# ---------------------------------------------------------------- pre-commit
def preparados(filtro: str = "ACMR") -> list[str]:
    return [f for f in git("diff", "--cached", "--name-only", f"--diff-filter={filtro}").splitlines() if f]


def pre_commit() -> int:
    if os.environ.get(LIBRE):
        return 0
    proy = cfg()["proyecto"]
    fs = preparados()
    fallos = []

    # Solo las modificaciones: instalar el kit y traer ficheros nuevos de una versión son altas.
    for f in preparados("MRD"):
        if es_gestionado(f):
            fallos.append(f"{f}: lo gestiona el kit. Cámbialo en el repo del kit y trae la versión "
                          "con `make actualizar-kit` (y regístralo con `make registrar-kit`).")

    if any(f.startswith(f"{proy}/tarjetas/") for f in fs):
        import seguimiento
        esperado = seguimiento.generar_tablero()
        if git("show", f":{proy}/backlog.md") != esperado:
            fallos.append(f"{proy}/backlog.md no coincide con las tarjetas: ejecuta `make tablero` "
                          "y añádelo al commit (no se edita a mano).")

    añadidos = [m.group(1) for m in re.finditer(r"^\+APROBADO:(.*)$", git("diff", "--cached", "-U0"), re.M)]
    if any(not vacio(v) for v in añadidos):
        autor = git("config", "user.email").strip().lower()
        autores = [a.lower() for a in cfg()["po_autores"]]
        if not autores:
            fallos.append("Este commit escribe APROBADO pero po_autores está vacío en "
                          "seguimiento.config.json: la aprobación no se podría auditar.")
        elif autor not in autores:
            fallos.append(f"APROBADO solo lo escribe el PO. Tu identidad de git es {autor or '(sin configurar)'}, "
                          "que no está en po_autores. El PO lo hace con `make aprobar B=BNN`.")

    for f in fs:
        if f.startswith(f"{proy}/tarjetas/") and f.endswith(".md") and (RAIZ / f).exists():
            t = Tarjeta(RAIZ / f)
            if t.estado == "Hecho" and (not t.veredictos or t.veredictos[-1] != "VISTO BUENO"):
                fallos.append(f"{t.id}: pasa a Hecho sin el VISTO BUENO del Validador en §Revisión.")
            if t.estado == "Hecho" and vacio(t["APROBADO"]):
                fallos.append(f"{t.id}: pasa a Hecho sin APROBADO del PO (`make aprobar B={t.id}`).")

    return informar(fallos, "commit")


# ---------------------------------------------------------------- pre-push
def pre_push(lineas: list[str]) -> int:
    if os.environ.get(LIBRE):
        return 0
    principal = cfg()["rama_principal"]
    fallos, sube_principal = [], False
    for ln in lineas:
        partes = ln.split()
        if len(partes) != 4:
            continue
        _, local, remoto_ref, remoto = partes
        rama = remoto_ref.rsplit("/", 1)[-1]
        if local.strip("0") == "":
            fallos.append(f"{rama}: borrar una rama del remoto borra su rastro. Si de verdad toca, hazlo tú "
                          "a mano y déjalo dicho en el diario.")
            continue
        if remoto.strip("0") != "" and subprocess.run(
                ["git", "merge-base", "--is-ancestor", remoto, local], cwd=RAIZ).returncode != 0:
            fallos.append(f"{rama}: el remoto tiene commits que no están en tu rama (push forzado, rebase o "
                          "reset). Prohibido reescribir la historia compartida: integra con merge.")
        sube_principal |= rama == principal

    if sube_principal and not os.environ.get("CI"):
        import seguimiento
        err, _ = seguimiento.comprobar()
        if err:
            fallos.append(f"{principal} no se sube con el portero en rojo: {len(err)} error(es) en "
                          "`make verificar` (el primero: " + err[0] + ").")
    return informar(fallos, "push")


def informar(fallos: list[str], que: str) -> int:
    if not fallos:
        return 0
    print(f"\n{que.capitalize()} bloqueado por los ganchos del kit:\n", file=sys.stderr)
    for f in fallos:
        print(f"  ✗ {f}", file=sys.stderr)
    print("\nReglas: docs/proceso/marco-trabajo.md y docs/proceso/trazabilidad-auditoria.md.\n"
          "Saltárselo (--no-verify) deja rastro: el CI y `make verificar` lo vuelven a comprobar.\n",
          file=sys.stderr)
    return 1
