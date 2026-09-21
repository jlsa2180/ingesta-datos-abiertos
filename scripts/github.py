#!/usr/bin/env python3
"""Capa OPCIONAL de GitHub para el kit (el kit funciona sin ella).

    make github-activar                          copia CI, plantilla de PR, CODEOWNERS y Dependabot a .github/
    make github-configurar REPO=usuario/nombre   crea o conecta el repo, sube el código, protege main y lo usa como respaldo
    (por defecto el repo se crea PRIVADO)
    make github-configurar REPO=… PUBLICO=1      solo si se quiere expresamente un repo público
    make github-configurar REPO=… SIMULAR=1      muestra lo que haría, sin tocar nada
    make github-estado                           remoto, reglas de main y últimas ejecuciones del CI

Requiere la CLI de GitHub (`brew install gh` y `gh auth login`) salvo con SIMULAR=1.
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
PLANTILLAS = RAIZ / "docs" / "plantillas" / "github"
DESTINO = RAIZ / ".github"
GESTIONADOS = {"workflows/verificar.yml"}  # se sobrescriben siempre; el resto solo si no existe

REGLA_INTOCABLE = {  # nadie la salta: sin force-push ni borrado de main
    "name": "main-intocable", "target": "branch", "enforcement": "active",
    "conditions": {"ref_name": {"include": ["~DEFAULT_BRANCH"], "exclude": []}},
    "rules": [{"type": "deletion"}, {"type": "non_fast_forward"}],
}
REGLA_PR = {  # PR + CI verde; el administrador (PO) la puede saltar para diario y release
    "name": "main-por-pr", "target": "branch", "enforcement": "active",
    "bypass_actors": [{"actor_id": 5, "actor_type": "RepositoryRole", "bypass_mode": "always"}],
    "conditions": {"ref_name": {"include": ["~DEFAULT_BRANCH"], "exclude": []}},
    "rules": [
        {"type": "pull_request", "parameters": {
            "required_approving_review_count": 0,  # la aprobación real es el commit APROBADO del PO (lo verifica el CI)
            "dismiss_stale_reviews_on_push": False, "require_code_owner_review": False,
            "require_last_push_approval": False, "required_review_thread_resolution": False}},
        {"type": "required_status_checks", "parameters": {
            "strict_required_status_checks_policy": True,
            "required_status_checks": [{"context": "verificar"}]}},
    ],
}
AJUSTES_REPO = {"allow_squash_merge": "false", "allow_merge_commit": "true", "allow_rebase_merge": "true",
                "delete_branch_on_merge": "true"}


class Ejecutor:
    def __init__(self, simular: bool):
        self.simular = simular

    def __call__(self, *cmd: str, entrada: str | None = None, puede_fallar: bool = False) -> subprocess.CompletedProcess:
        print(f"$ {' '.join(cmd)}")
        if self.simular:
            return subprocess.CompletedProcess(cmd, 0, "", "")
        r = subprocess.run(cmd, cwd=RAIZ, capture_output=True, text=True, input=entrada)
        if r.returncode != 0 and not puede_fallar:
            sys.exit(f"Falló: {' '.join(cmd)}\n{r.stderr.strip()}")
        return r


def activar(login: str | None = None, simular: bool = False) -> list[str]:
    if not PLANTILLAS.exists():
        sys.exit(f"No encuentro {PLANTILLAS.relative_to(RAIZ)}: ejecuta `make actualizar-kit`.")
    hechos = []
    for src in sorted(p for p in PLANTILLAS.rglob("*") if p.is_file()):
        rel = src.relative_to(PLANTILLAS).as_posix()
        dst = DESTINO / rel
        if dst.exists() and rel not in GESTIONADOS:
            continue
        if not simular:
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
        hechos.append(f".github/{rel}")
    co = DESTINO / "CODEOWNERS"
    plantilla_co = not co.exists() or "@PO" in co.read_text(encoding="utf-8")
    if simular and login and plantilla_co:
        hechos.append(f".github/CODEOWNERS → @{login}")
    elif login and co.exists() and "@PO" in co.read_text(encoding="utf-8"):
        co.write_text(co.read_text(encoding="utf-8").replace("@PO", f"@{login}"), encoding="utf-8")
        hechos.append(f".github/CODEOWNERS → @{login}")
    return hechos


def añadir_respaldo(remoto: str) -> bool:
    f = RAIZ / "seguimiento.config.json"
    c = json.loads(f.read_text(encoding="utf-8"))
    if remoto in c.get("respaldo_remotos", []):
        return False
    c.setdefault("respaldo_remotos", []).append(remoto)
    f.write_text(json.dumps(c, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return True


def configurar(repo: str, publico: bool, simular: bool) -> int:
    if "/" not in repo:
        sys.exit("Indica REPO=usuario/nombre")
    origin = subprocess.run(["git", "remote", "get-url", "origin"], cwd=RAIZ, capture_output=True, text=True).stdout.strip()
    if origin and not origin.rstrip("/").removesuffix(".git").lower().endswith(repo.lower()):
        sys.exit(f"'origin' ya apunta a {origin} y pediste REPO={repo}.\n"
                 "Para reconfigurar el mismo repo usa su nombre; para cambiar de repo: git remote remove origin.")
    run = Ejecutor(simular)
    if not simular and not shutil.which("gh"):
        sys.exit("Falta la CLI de GitHub: brew install gh && gh auth login")
    if not simular and run("gh", "auth", "status", puede_fallar=True).returncode != 0:
        sys.exit("No hay sesión en GitHub: gh auth login")
    login = repo.split("/")[0] if simular else run("gh", "api", "user", "--jq", ".login").stdout.strip()

    print("\n1) Ficheros de .github/")
    for h in activar(login, simular):
        print(f"   + {h}")

    print("\n2) Repositorio y remoto 'origin'")
    tiene_origin = subprocess.run(["git", "remote", "get-url", "origin"], cwd=RAIZ, capture_output=True).returncode == 0
    existe = run("gh", "repo", "view", repo, puede_fallar=True).returncode == 0 and not simular
    if not existe:
        run("gh", "repo", "create", repo, "--public" if publico else "--private",
            "--description", "Proyecto gestionado con el kit de inicio de proyecto")
    if not tiene_origin:
        run("git", "remote", "add", "origin", f"https://github.com/{repo}.git")

    print("\n3) Subir ramas y etiquetas")
    run("git", "push", "-u", "origin", "--all")
    run("git", "push", "origin", "--tags")

    print("\n4) Ajustes: sin squash (preserva la autoría de APROBADO), borrar ramas al fusionar")
    run("gh", "api", "-X", "PATCH", f"repos/{repo}", *[a for k, v in AJUSTES_REPO.items() for a in ("-F", f"{k}={v}")])

    print("\n5) Reglas de main")
    respuesta = [] if simular else json.loads(run("gh", "api", f"repos/{repo}/rulesets", puede_fallar=True).stdout or "[]")
    if not isinstance(respuesta, list):  # p. ej. 403 en repos privados del plan Free
        print(f"   ⚠️  GitHub: {respuesta.get('message', 'reglas no disponibles')}\n"
              "      En el plan Free las reglas solo existen en repos públicos. El CI se ejecuta igual y la\n"
              "      protección sigue siendo el hook pre-push local. Para activarlas: PUBLICO=1 o GitHub Pro.")
    existentes = {r["name"] for r in respuesta} if isinstance(respuesta, list) else None
    for regla in (REGLA_INTOCABLE, REGLA_PR) if existentes is not None else ():
        if regla["name"] in existentes:
            print(f"   = {regla['name']} ya existe")
            continue
        r = run("gh", "api", "-X", "POST", f"repos/{repo}/rulesets", "--input", "-",
                entrada=json.dumps(regla), puede_fallar=True)
        if r.returncode != 0:
            print("   ⚠️  GitHub no aceptó las reglas. En repos PRIVADOS del plan Free no están disponibles:\n"
                  "      haz el repo público (PUBLICO=1), usa GitHub Pro/Team, o confía en el hook pre-push local.")
            break

    print("\n6) GitHub como respaldo")
    if simular:
        print("   (simulado) 'origin' se añadiría a respaldo_remotos")
    elif añadir_respaldo("origin"):
        print("   + 'origin' añadido a respaldo_remotos en seguimiento.config.json")

    print(f"\nListo: https://github.com/{repo}\nSiguiente: git add -A && git commit -m \"chore(F00): activar GitHub\" && git push")
    return 0


def estado() -> int:
    if not shutil.which("gh"):
        print("Falta la CLI de GitHub: brew install gh && gh auth login")
        return 1
    url = subprocess.run(["git", "remote", "get-url", "origin"], cwd=RAIZ, capture_output=True, text=True).stdout.strip()
    print(f"origin: {url or '(sin configurar)'}")
    if not url:
        return 1
    for cmd in (["gh", "api", "repos/{owner}/{repo}/rulesets", "--jq", ".[].name"],
                ["gh", "run", "list", "--limit", "5"]):
        r = subprocess.run(cmd, cwd=RAIZ, capture_output=True, text=True)
        print(r.stdout.strip() or r.stderr.strip())
    return 0


def main() -> int:
    a = sys.argv[1:]
    orden = a[0] if a else ""
    if orden == "activar":
        hechos = activar()
        print("\n".join(f"+ {h}" for h in hechos) or "Nada que copiar: .github/ ya está al día.")
        print("Sustituye @PO en .github/CODEOWNERS por tu usuario (o usa make github-configurar).")
        return 0
    if orden == "configurar" and len(a) > 1:
        return configurar(a[1], "--publico" in a, "--simular" in a)
    if orden == "estado":
        return estado()
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main())
