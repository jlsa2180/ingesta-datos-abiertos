#!/usr/bin/env python3
"""Seguimiento del proyecto. Solo Python estándar y git; no depende de ninguna plataforma.

Uso (normalmente vía make; `make help` lista todo):
    panel | tablero | estado | metricas | verificar | ids
    nueva-tarjeta "Título" | nuevo-adr "Título"
    inicio-dia | fin-dia
    aprobar BNN [--fusionar] [--subir]   (solo el PO) | commit-diario inicio|fin
    release X.Y.Z | fe-erratas X.Y.Z (notas completas de una versión ya etiquetada) | cierre-fase FNN
    respaldo | probar-restauracion
    ramas [--limpiar]         (ramas integradas frente a vivas; --limpiar borra solo las integradas)
    ganchos [estado]          (activa los ganchos de git en este clon)
    es-gestionado RUTA        (0 si el fichero lo mantiene el kit; lo usa el hook de Claude Code)
    commit-msg FICHERO | gancho-pre-commit | gancho-pre-push   (los llama git)

Configuración: seguimiento.config.json en la raíz del repo.
"""
from __future__ import annotations

import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from seg_base import (ESTADOS, HOY, RAIZ, RX_COMMIT, RX_COMMIT_LIBRE, TIPOS_COMMIT, cfg, fase_actual, git,
                      ids_libres, rel, ruta, slug, tarjetas, vacio)
import seg_diario
import seg_metricas
import seg_ganchos
import seg_panel
from seg_verificar import clasificar_ramas, comprobar as _comprobar

SECCIONES_CAMBIO = ["Añadido", "Cambiado", "Corregido", "Eliminado", "Seguridad"]


def comprobar() -> tuple[list[str], list[str]]:
    return _comprobar(generar_tablero())


# ---------------------------------------------------------------- tablero y estado
def generar_tablero() -> str:
    ts = tarjetas()
    L = ["# Tablero Kanban (GENERADO — no editar)", "",
         "> Se genera con `make tablero` desde [tarjetas/](tarjetas/). Para cambiar algo, edita la tarjeta.",
         "> Qué toca ahora y alertas: [ESTADO.md](ESTADO.md). Límites WIP: "
         + " · ".join(f"{k} ≤ {v}" for k, v in cfg()["wip"].items()) + ".", ""]
    for est in ESTADOS:
        grupo = [t for t in ts if t.estado == est]
        if not grupo and est in {"Bloqueada", "Descartada"}:
            continue
        limite = cfg()["wip"].get(est)
        L += [f"## {est} ({len(grupo)}{'/' + str(limite) if limite else ''})", ""]
        if not grupo:
            L += ["—", ""]
            continue
        L += ["| ID | Tarjeta | Tipo | Fase | Cubre | Pruebas | Modelo | Creada | Inicio | Cierre | Aprobado |",
              "|---|---|---|---|---|---|---|---|---|---|---|"]
        for t in grupo:
            L.append(f"| [{t.id}]({rel(t.fichero)}) | {t.titulo} | {t.tipo} | {t['FASE']} | {t['CUBRE']} | "
                     f"{t['PRUEBAS']} | {t['MODELO']} | {t['CREADA']} | {t['INICIO']} | {t['CIERRE']} | "
                     f"{'✓' if not vacio(t['APROBADO']) else ''} |")
        L.append("")
    hist = ruta("proyecto") / "historico"
    fases = sorted(d.name for d in hist.iterdir() if d.is_dir()) if hist.exists() else []
    L += ["## Histórico", ""] + ([f"- [{f}](historico/{f}/)" for f in fases] or ["—"]) + [""]
    return "\n".join(L)


def generar_estado(err: list[str], av: list[str], m: dict) -> str:
    ts = tarjetas()
    fase = next((f"{f['fase']} — {f['nombre']}" for f in m["fases"] if f["estado"].lower() == "en curso"), fase_actual())
    dias = sorted((ruta("proyecto") / "diario").glob("????-??-??.md"))
    diario = f"[{dias[-1].stem}](diario/{dias[-1].name})" if dias else "—"

    def lista(estado: str, extra) -> list[str]:
        return [f"- **{t.id}** — {t.titulo} · {extra(t)}" for t in ts if t.estado == estado] or ["- —"]

    L = [f"# Estado del proyecto (GENERADO {HOY} — no editar)", "",
         "> `make estado` lo regenera. Detalle de indicadores: [METRICAS.md](METRICAS.md).", "",
         f"**Fase actual:** {fase} · **Última versión:** {git('describe', '--tags', '--abbrev=0').strip() or '—'}"
         f" · **Último diario:** {diario}", "",
         "## Tarea autorizada actual (En curso)", "",
         *lista("En curso", lambda t: f"{t['MODELO'] or t['RESPONSABLE']} · desde {t['INICIO']} · [tarjeta]({rel(t.fichero)})"),
         "", "## En revisión", "", *lista("En revisión", lambda t: f"ronda {t.rondas + 1}"),
         "", "## Bloqueadas", "", *lista("Bloqueada", lambda t: t["BLOQUEO"]),
         "", "## Siguientes en Listo", "", *lista("Listo", lambda t: f"prioridad {t['PRIORIDAD']}"),
         "", "## Hecho pendiente de publicar (`make release V=X.Y.Z`)", "",
         *([f"- **{t.id}** — {t.titulo}" for t in ts if t.estado == "Hecho" and vacio(t["VERSION"])] or ["- —"]),
         "", "## Indicadores clave", "", *seg_metricas.resumen(m),
         "", "## Errores (bloquean `make verificar`)", "", *([f"- ❌ {e}" for e in err] or ["- ninguno"]),
         "", "## Avisos", "", *([f"- ⚠️ {a}" for a in av] or ["- ninguno"]),
         "", "## Siguientes IDs libres", "", "| Tipo | ID |", "|---|---|",
         *[f"| {k} | {v} |" for k, v in ids_libres().items()], ""]
    return "\n".join(L)


def regenerar() -> tuple[list[str], list[str]]:
    p = ruta("proyecto")
    (p / "backlog.md").write_text(generar_tablero(), encoding="utf-8")
    err, av = comprobar()
    m = seg_metricas.calcular()
    (p / "METRICAS.md").write_text(seg_metricas.informe(m), encoding="utf-8")
    (p / "ESTADO.md").write_text(generar_estado(err, av, m), encoding="utf-8")
    return err, av


# ---------------------------------------------------------------- creación
def desde_plantilla(nombre: str) -> str:
    txt = (ruta("plantillas") / nombre).read_text(encoding="utf-8")
    return re.sub(r"\A<!--.*?-->\n", "", txt, flags=re.S)


def nueva_tarjeta(titulo: str) -> Path:
    nid = ids_libres()["Tarjeta"]
    txt = desde_plantilla("tarjeta.md").replace("BNN", nid).replace("[Título]", titulo)
    txt = txt.replace("CREADA: AAAA-MM-DD", f"CREADA: {HOY}").replace("FASE: F01", f"FASE: {fase_actual()}")
    if titulo.lower().startswith(("bug", "defecto")):
        txt = txt.replace("TIPO: funcionalidad", "TIPO: defecto")
    f = ruta("proyecto") / "tarjetas" / f"{nid}-{slug(titulo)}.md"
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(txt, encoding="utf-8")
    return f


def nuevo_adr(titulo: str) -> Path:
    n = ids_libres()["ADR"].split("-")[1]
    txt = desde_plantilla("adr.md").replace("ADR-NNNN", f"ADR-{n}").replace("[Título de la decisión]", titulo)
    txt = txt.replace("**Fecha:** AAAA-MM-DD", f"**Fecha:** {HOY}", 1)
    txt = txt.replace("propuesta / aceptada / rechazada / sustituida por ADR-XXXX", "propuesta", 1)
    f = ruta("proyecto") / "adr" / f"{n}-{slug(titulo)}.md"
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(txt, encoding="utf-8")
    return f


# ---------------------------------------------------------------- release y cierre de fase
def release(version: str) -> None:
    if not re.fullmatch(r"\d+\.\d+\.\d+", version):
        sys.exit("Versión inválida: usa X.Y.Z")
    nombre = str(cfg().get("nombre_proyecto", "")).strip()
    if vacio(nombre):
        sys.exit("Configura nombre_proyecto en seguimiento.config.json antes de publicar.")
    pend = [t for t in tarjetas() if t.estado == "Hecho" and vacio(t["VERSION"])]
    if not pend:
        sys.exit("No hay tarjetas Hecho pendientes de publicar.")
    grupos: dict[str, list[str]] = {s: [] for s in SECCIONES_CAMBIO}
    for t in pend:
        for sec, texto in t.cambios():
            grupos[sec].append(f"- {texto} ({t.id})")
    bloque = [f"## [{version}] — {HOY}", ""]
    for sec, lineas in grupos.items():
        if lineas:
            bloque += [f"### {sec}", "", *lineas, ""]
    cl = ruta("proyecto") / "CHANGELOG.md"
    txt, marca = cl.read_text(encoding="utf-8"), "<!-- RELEASES -->"
    if marca not in txt:
        sys.exit(f"Falta el marcador {marca} en CHANGELOG.md")
    txt = txt.replace("# Changelog — [Nombre del proyecto]", f"# Changelog — {nombre}", 1)
    txt = txt.replace("**Fecha:** AAAA-MM-DD", f"**Fecha:** {HOY}", 1)
    txt = txt.replace(marca, marca + "\n\n" + "\n".join(bloque).rstrip(), 1).rstrip("\n") + "\n"
    cl.write_text(txt, encoding="utf-8")
    for t in pend:
        t.poner("VERSION", f"v{version}")
    print(f"CHANGELOG actualizado con {len(pend)} tarjeta(s). Después: commit 'chore(v{version}): release' "
          f"y `git tag -a v{version} -m v{version}`")


def fe_erratas(version: str) -> None:
    """Fe de erratas de una versión ya publicada: reúne las entradas completas de §Cambios de
    sus tarjetas (VERSION: vX.Y.Z) en un bloque delimitado del CHANGELOG, sin tocar la entrada
    histórica ni otras versiones. Idempotente: repetirlo regenera el bloque, no lo duplica.
    No reescribe commits ni etiquetas: corrige las notas, no lo publicado."""
    if not re.fullmatch(r"\d+\.\d+\.\d+", version):
        sys.exit("Versión inválida: usa X.Y.Z")
    cl = ruta("proyecto") / "CHANGELOG.md"
    txt = cl.read_text(encoding="utf-8")
    v = f"v{version}"
    if not re.search(rf"^## \[{re.escape(version)}\]", txt, re.M):
        sys.exit(f"{version} no está en {cl.relative_to(RAIZ)}: la fe de erratas corrige versiones ya publicadas.")
    if not git("rev-parse", "--verify", "--quiet", f"{v}^{{commit}}").strip():
        sys.exit(f"No existe la etiqueta {v}: etiqueta la versión antes de corregir sus notas.")
    sel = [t for t in tarjetas(True) if t["VERSION"] == v]
    if not sel:
        sys.exit(f"Ninguna tarjeta con VERSION: {v}.")
    sin_nota = [t.id for t in sel if not t.cambios()]
    if sin_nota:
        sys.exit(f"{', '.join(sin_nota)}: sin nota válida en §Cambios (¿marcador de plantilla?). "
                 "Corrige su tarjeta antes de generar la fe de erratas.")
    grupos: dict[str, list[str]] = {s: [] for s in SECCIONES_CAMBIO}
    for t in sel:
        for sec, texto in t.cambios():
            grupos[sec].append(f"- {texto} ({t.id})")
    bloque = [f"<!-- fe-erratas:{v} inicio (generado por `make fe-erratas V={version}`; no editar) -->",
              f"## Fe de erratas de {version}", "",
              f"> Corrige solo las notas de [{version}], no el contenido publicado en {v}.", ""]
    for sec, lineas in grupos.items():
        if lineas:
            bloque += [f"### {sec}", "", *lineas, ""]
    bloque += [f"<!-- fe-erratas:{v} fin -->"]
    nuevo = "\n".join(bloque)
    abre, cierra = f"<!-- fe-erratas:{v} inicio", f"<!-- fe-erratas:{v} fin -->"
    i = txt.find(abre)
    if i >= 0:  # regenera el bloque existente, sin duplicarlo
        j = txt.index(cierra, i) + len(cierra)
        txt = txt[:i] + nuevo + "\n\n" + txt[j:].lstrip("\n")
    else:       # lo inserta delante de la entrada histórica de esa versión
        m = re.search(rf"(?m)^## \[{re.escape(version)}\]", txt)
        txt = txt[:m.start()] + nuevo + "\n\n" + txt[m.start():]
    cl.write_text(txt, encoding="utf-8")
    print(f"Fe de erratas de {version} en {cl.relative_to(RAIZ)}: {len(sel)} tarjeta(s), "
          f"{sum(len(x) for x in grupos.values())} nota(s). Repetir el comando regenera el bloque sin duplicarlo.")


def cierre_fase(fase: str) -> None:
    """Mueve lo cerrado de la fase a historico/FNN/ (no se lee por defecto) y genera evidencias."""
    p = ruta("proyecto")
    todas = [t for t in tarjetas() if t["FASE"] == fase]
    cerradas = [t for t in todas if t.estado in {"Hecho", "Descartada"}]
    abiertas = [t.id for t in todas if t not in cerradas]
    hist = p / "historico" / fase
    (hist / "tarjetas").mkdir(parents=True, exist_ok=True)
    (hist / "diario").mkdir(parents=True, exist_ok=True)

    mapa = [f"# Mapa de cambios — {fase} (GENERADO {HOY})", "",
            "> Commits y ficheros tocados por cada tarjeta de la fase (`git log --grep`).", ""]
    for t in cerradas:
        salida = git("log", "--name-status", "--format=%h %ad %s", "--date=short",
                     "--extended-regexp", f"--grep=\\([^)]*{t.id}[^)0-9]*\\)")
        mapa += [f"## {t.id} — {t.titulo}", "", "```", salida.strip() or "(sin commits con este ID)", "```", ""]
        shutil.move(str(t.fichero), hist / "tarjetas" / t.fichero.name)
    (hist / "cambios.md").write_text("\n".join(mapa), encoding="utf-8")
    for d in (p / "diario").glob("????-??-??.md"):
        if d.stem < HOY.isoformat():
            shutil.move(str(d), hist / "diario" / d.name)
    (hist / "metricas.md").write_text(seg_metricas.informe(seg_metricas.calcular()), encoding="utf-8")

    acta = p / "fases" / f"{fase}-acta.md"
    acta.parent.mkdir(parents=True, exist_ok=True)
    if not acta.exists():
        txt = desde_plantilla("acta-cierre-fase.md").replace("FNN", fase)
        txt = txt.replace("- Hecho: B01, B02 …", "- Hecho: " + (", ".join(t.id for t in cerradas if t.estado == "Hecho") or "ninguna"))
        txt = txt.replace("- Pasan a la siguiente fase: B…", "- Pasan a la siguiente fase: " + (", ".join(abiertas) or "ninguna"))
        acta.write_text(txt, encoding="utf-8")
    regenerar()
    print(f"{len(cerradas)} tarjeta(s), diarios anteriores, mapa de cambios y métricas en {hist.relative_to(RAIZ)}/; "
          f"borrador de acta en {acta.relative_to(RAIZ)}")
    if abiertas:
        print(f"Aviso: siguen abiertas en {fase}: {', '.join(abiertas)} (cámbialas de FASE o ciérralas)")


# ---------------------------------------------------------------- aprobar (PO)
def aprobar(tid: str, fusionar: bool, subir: bool = False) -> int:
    """Cierra una tarjeta: APROBADO/CIERRE/Hecho, tablero, commit del PO y (opcional) fusión."""
    ts = {t.id: t for t in tarjetas()}
    t = ts.get(tid.upper())
    if not t:
        sys.exit(f"No encuentro la tarjeta {tid} (¿ya está en el histórico?)")
    if not t.veredictos or t.veredictos[-1] != "VISTO BUENO":
        sys.exit(f"{t.id}: la última ronda de §Revisión no tiene el VISTO BUENO del Validador. "
                 "El PO aprueba después de que el Validador lo dé.")
    autor = git("config", "user.email").strip()
    if autor.lower() not in [a.lower() for a in cfg()["po_autores"]]:
        sys.exit(f"Tu identidad de git ({autor or 'sin configurar'}) no está en po_autores: la aprobación no valdría.")
    rama = git("rev-parse", "--abbrev-ref", "HEAD").strip()
    t.poner("ESTADO", "Hecho")
    t.poner("CIERRE", str(HOY))
    t.poner("APROBADO", f"PO · {HOY}")
    (ruta("proyecto") / "backlog.md").write_text(generar_tablero(), encoding="utf-8")
    subprocess.run(["git", "add", "-A"], cwd=RAIZ, check=True)
    subprocess.run(["git", "commit", "-q", "-m", f"docs({t.id}): PO aprueba"], cwd=RAIZ, check=True)
    print(f"{t.id} aprobada en la rama {rama}.")
    if not fusionar:
        print(f"Para fusionar: git checkout {cfg()['rama_principal']} && "
              f"git merge --no-ff {rama} -m \"feat({t.id}): fusionar\" && make verificar && git push")
        return 0
    principal = cfg()["rama_principal"]
    subprocess.run(["git", "checkout", "-q", principal], cwd=RAIZ, check=True)
    if subprocess.run(["git", "merge", "--no-ff", rama, "-m", f"feat({t.id}): fusionar"],
                      cwd=RAIZ, capture_output=True).returncode != 0:
        sys.exit("Conflicto al fusionar: resuélvelo a mano.")
    err, _ = regenerar()
    if err:
        sys.exit("`make verificar` falla tras la fusión: revísalo antes de subir.")
    if not subir:
        print(f"Fusionada en {principal}. Sube con: git push && make respaldo")
        return 0
    subprocess.run(["git", "add", "-A"], cwd=RAIZ, check=True)
    if subprocess.run(["git", "diff", "--cached", "--quiet"], cwd=RAIZ).returncode != 0:
        subprocess.run(["git", "commit", "-q", "-m", f"docs({t.id}): tablero tras fusionar"], cwd=RAIZ, check=True)
    if subprocess.run(["git", "push", "--quiet"], cwd=RAIZ).returncode != 0:
        sys.exit("Fusionada, pero el push ha fallado: revisa el remoto.")
    respaldo()
    print(f"Fusionada en {principal}, subida y respaldada.")
    return 0


def ramas(limpiar: bool) -> int:
    """Separa lo que se puede borrar de lo que es trabajo pendiente. Nunca toca el remoto: borrar allí
    lo decide el PO (y los ganchos lo impiden a los agentes)."""
    r = clasificar_ramas()
    print(f"Rama principal: {r['principal']}\n")
    print(f"## Vivas ({len(r['vivas'])}) — tienen commits que {r['principal']} no tiene")
    limite = cfg()["dias_max_rama"]
    for f in r["vivas"] or []:
        alerta = " ⚠️ pásala o pártela" if f["dias"] is not None and f["dias"] > limite else ""
        print(f"  {f['rama']:55} {f['delante']:3} commit(s) · último {f['ultimo']}{alerta}")
    if not r["vivas"]:
        print("  —")
    print(f"\n## Integradas ({len(r['integradas'])}) — no aportan nada que no esté en {r['principal']}")
    for f in r["integradas"] or []:
        print(f"  {f['rama']:55} último {f['ultimo']}")
    if not r["integradas"]:
        print("  —")
    if not limpiar:
        if r["integradas"]:
            print(f"\nPara borrar las {len(r['integradas'])} integradas: make ramas LIMPIAR=1")
            print("En el remoto las borras tú, una a una: git push origin --delete <rama>")
        return 0
    actual = git("rev-parse", "--abbrev-ref", "HEAD").strip()
    borradas = 0
    for f in r["integradas"]:
        if f["rama"] == actual:
            print(f"  ! {f['rama']}: es la rama en la que estás; cámbiate y repite")
            continue
        if subprocess.run(["git", "branch", "-d", f["rama"]], cwd=RAIZ, capture_output=True).returncode == 0:
            borradas += 1
        else:
            print(f"  ! {f['rama']}: git se ha negado a borrarla; míralo a mano")
    print(f"\n{borradas} rama(s) borradas en local. El remoto no se toca: "
          "git push origin --delete <rama> cuando estés seguro.")
    return 0


def commit_diario(momento: str) -> int:
    """Registra el diario del día con el mensaje correcto y lo sube."""
    subprocess.run(["git", "add", cfg()["proyecto"]], cwd=RAIZ, check=True)
    if subprocess.run(["git", "diff", "--cached", "--quiet"], cwd=RAIZ).returncode == 0:
        print("Nada que registrar.")
        return 0
    subprocess.run(["git", "commit", "-q", "-m", f"docs({fase_actual()}): diario {HOY} {momento}"], cwd=RAIZ, check=True)
    if cfg()["respaldo_remotos"]:
        respaldo()
    print(f"Diario de {HOY} ({momento}) registrado y respaldado.")
    return 0


# ---------------------------------------------------------------- respaldo
def respaldo() -> int:
    remotos = cfg()["respaldo_remotos"]
    if not remotos:
        print("Configura respaldo_remotos en seguimiento.config.json (p. ej. un bare repo en otro disco/NAS):\n"
              "  git init --bare /Volumes/NAS/proyecto.git && git remote add respaldo /Volumes/NAS/proyecto.git")
        return 1
    fallos = 0
    for r in remotos:
        ok = all(subprocess.run(["git", "push", "--quiet", *a, r], cwd=RAIZ).returncode == 0
                 for a in (["--all"], ["--tags"]))
        print(f"{'✓' if ok else '✗'} respaldo en '{r}'")
        fallos += not ok
    return 1 if fallos else 0


def probar_restauracion() -> int:
    remotos = cfg()["respaldo_remotos"]
    if not remotos:
        print("Sin respaldo_remotos configurados.")
        return 1
    registro = ruta("proyecto") / "respaldo.md"
    if not registro.exists():
        registro.write_text("# Pruebas de restauración (GENERADO)\n\n| Fecha | Remoto | Commit | Resultado |\n"
                            "|---|---|---|---|\n", encoding="utf-8")
    res = 0
    for r in remotos:
        url = git("remote", "get-url", r).strip() or r
        with tempfile.TemporaryDirectory() as tmp:
            clon = subprocess.run(["git", "clone", "--quiet", url, tmp], capture_output=True, text=True)
            ok = clon.returncode == 0 and (Path(tmp) / "scripts" / "seguimiento.py").exists()
            if ok:
                ok = subprocess.run([sys.executable, "scripts/seguimiento.py", "ids"], cwd=tmp,
                                    capture_output=True).returncode == 0
            commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=tmp, capture_output=True,
                                    text=True).stdout.strip() if clon.returncode == 0 else "—"
        with registro.open("a", encoding="utf-8") as fh:
            fh.write(f"| {HOY} | {r} | {commit} | {'✓ restaurado y operativo' if ok else '✗ FALLO'} |\n")
        print(f"{'✓' if ok else '✗'} restauración desde '{r}' ({commit})")
        res |= not ok
    return res


# ---------------------------------------------------------------- CLI
def main() -> int:
    a = sys.argv[1:]
    orden = a[0] if a else "estado"
    p = ruta("proyecto")
    if orden in {"tablero", "estado", "metricas"}:
        if orden == "tablero":
            (p / "backlog.md").write_text(generar_tablero(), encoding="utf-8")
        else:
            regenerar()
        print(f"{orden} generado en {cfg()['proyecto']}/")
    elif orden == "panel":
        print(seg_panel.panel())
    elif orden == "ganchos":
        return seg_ganchos.estado() if len(a) > 1 and a[1] == "estado" else seg_ganchos.instalar()
    elif orden == "es-gestionado" and len(a) > 1:
        return 0 if seg_ganchos.es_gestionado(a[1]) else 1
    elif orden == "gancho-pre-commit":
        return seg_ganchos.pre_commit()
    elif orden == "gancho-pre-push":
        return seg_ganchos.pre_push(sys.stdin.read().splitlines())
    elif orden == "verificar":
        err, av = comprobar()
        for x in av:
            print(f"AVISO: {x}")
        for x in err:
            print(f"ERROR: {x}", file=sys.stderr)
        print(f"Seguimiento: {len(err)} error(es), {len(av)} aviso(s)")
        return 1 if err else 0
    elif orden == "ids":
        for k, v in ids_libres().items():
            print(f"{k:18} {v}")
    elif orden == "nueva-tarjeta" and len(a) > 1:
        f = nueva_tarjeta(" ".join(a[1:]))
        (p / "backlog.md").write_text(generar_tablero(), encoding="utf-8")
        print(f"Creada {f.relative_to(RAIZ)}")
    elif orden == "nuevo-adr" and len(a) > 1:
        print(f"Creado {nuevo_adr(' '.join(a[1:])).relative_to(RAIZ)}")
    elif orden in {"inicio-dia", "fin-dia"}:
        (p / "backlog.md").write_text(generar_tablero(), encoding="utf-8")
        err, av = comprobar()
        if orden == "inicio-dia":
            f = seg_diario.inicio_dia(err, av, seg_metricas.resumen(seg_metricas.calcular()))
        else:
            f = seg_diario.fin_dia(err, av)
        regenerar()
        print(f"{f.relative_to(RAIZ)} listo. Completa las líneas ✍️ y registra con:\n"
              f"  git add {cfg()['proyecto']} && git commit -m \"docs({fase_actual()}): diario {HOY} "
              f"{'inicio' if orden == 'inicio-dia' else 'fin'}\"" + ("" if orden == "inicio-dia" else " && make respaldo"))
    elif orden == "commit-msg" and len(a) > 1:
        asunto = Path(a[1]).read_text(encoding="utf-8").splitlines()[0] if Path(a[1]).exists() else ""
        if RX_COMMIT.match(asunto) or RX_COMMIT_LIBRE.match(asunto):
            return 0
        print("Commit rechazado: el asunto debe ser 'tipo(ID): descripción'\n"
              f"  tipos: {TIPOS_COMMIT.replace('|', ', ')}\n"
              "  ID: tarjeta B07 · fase F01 · ADR-0003 · versión v0.1.0 (varios: B07,B08)\n"
              "  ejemplo: feat(B07): calcular total del pedido", file=sys.stderr)
        return 1
    elif orden == "release" and len(a) > 1:
        release(a[1])
    elif orden == "fe-erratas" and len(a) > 1:
        fe_erratas(a[1])
    elif orden == "cierre-fase" and len(a) > 1:
        cierre_fase(a[1])
    elif orden == "aprobar" and len(a) > 1:
        return aprobar(a[1], "--fusionar" in a, "--subir" in a)
    elif orden == "commit-diario" and len(a) > 1:
        return commit_diario(a[1])
    elif orden == "ramas":
        return ramas("--limpiar" in a)
    elif orden == "respaldo":
        return respaldo()
    elif orden == "probar-restauracion":
        return probar_restauracion()
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
