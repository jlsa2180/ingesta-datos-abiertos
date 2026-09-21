# Daily: diario/AAAA-MM-DD.md con foto de inicio y de cierre de la jornada.
from __future__ import annotations

import datetime as dt
import json
import re
import sys
from pathlib import Path

from seg_base import HOY, RAIZ, Tarjeta, diarios, fase_actual, git, ruta, tarjetas
from seg_metricas import RX_FOTO

ORDEN_FLUJO = {"Backlog": 0, "Listo": 1, "En curso": 2, "En revisión": 3, "Hecho": 4}


def foto() -> dict:
    return {"momento": dt.datetime.now().isoformat(timespec="seconds"),
            "tarjetas": {t.id: t.estado for t in tarjetas()}}


def ultima_foto(antes_de: dt.date) -> dict | None:
    for f in reversed(diarios()):
        if f.stem >= antes_de.isoformat():
            continue
        fotos = {k: json.loads(v) for k, v in RX_FOTO.findall(f.read_text(encoding="utf-8"))}
        if fotos:
            return fotos.get("fin") or fotos.get("inicio")
    return None


def movimientos(antes: dict, despues: dict) -> list[str]:
    a, d = antes.get("tarjetas", {}), despues.get("tarjetas", {})
    return [f"| {tid} | {a.get(tid, '(nueva)')} | {d.get(tid, '(archivada)')} |"
            for tid in sorted(set(a) | set(d)) if a.get(tid) != d.get(tid)]


def commits_desde(momento: str) -> list[str]:
    corte = dt.datetime.fromisoformat(momento)
    filas = git("log", f"--since={momento}", "--format=%h|%cI|%s").splitlines()
    return [f"- `{h} {f[11:16]} {s}`" for h, f, s in (ln.split("|", 2) for ln in filas)
            if dt.datetime.fromisoformat(f).replace(tzinfo=None) >= corte]


def avance(antes: str | None, despues: str | None) -> str:
    if despues == "Bloqueada":
        return "⛔"
    if despues is None:
        return "✅"
    a, d = ORDEN_FLUJO.get(antes or "", -1), ORDEN_FLUJO.get(despues, -1)
    return "✅" if d > a else "↩️" if d < a else "➖"


def linea(t: Tarjeta) -> str:
    extra = f" · bloqueo: {t['BLOQUEO']}" if t.estado == "Bloqueada" else ""
    return f"**{t.id}** — {t.titulo} ({t.estado}{extra})"


def inicio_dia(err: list[str], av: list[str], indicadores: list[str]) -> Path:
    carpeta = ruta("proyecto") / "diario"
    carpeta.mkdir(parents=True, exist_ok=True)
    f = carpeta / f"{HOY.isoformat()}.md"
    if f.exists() and "<!-- foto-inicio" in f.read_text(encoding="utf-8"):
        sys.exit(f"El día ya está abierto: {f.relative_to(RAIZ)}")
    ahora, previa = foto(), ultima_foto(HOY)
    ts = tarjetas()
    en_curso = [t for t in ts if t.estado in {"En curso", "En revisión"}]
    listas = [t for t in ts if t.estado == "Listo"][:3]
    L = [f"# Diario {HOY.isoformat()} — {fase_actual()}", "",
         f"> **Fecha:** {HOY.isoformat()} · **Estado:** abierto · **Ámbito:** proyecto",
         "> Generado por `make inicio-dia` / `make fin-dia`. Solo se escriben a mano las líneas marcadas ✍️.", "",
         f"## Inicio ({ahora['momento'][11:16]})", ""]
    if previa:
        mov = movimientos(previa, ahora)
        L += [f"### Cambios desde el último registro ({previa['momento'][:16].replace('T', ' ')})", "",
              *(["| Tarjeta | Antes | Ahora |", "|---|---|---|", *mov] if mov else ["- Sin movimientos de tarjetas."]),
              "", *(commits_desde(previa["momento"]) or ["- Sin commits nuevos."]), ""]
    L += ["### Situación", "",
          *([f"- {linea(t)}" for t in en_curso] or ["- Nada en curso."]),
          *[f"- ⛔ {linea(t)}" for t in ts if t.estado == "Bloqueada"],
          f"- `make verificar`: {len(err)} error(es), {len(av)} aviso(s)" + (" — ver ESTADO.md" if err or av else ""), "",
          "### Indicadores", "", *indicadores, "",
          "### Plan del día ✍️ (ajusta: quita, añade, ordena)", "",
          *[f"- [ ] {t.id} — {t.titulo} ({t.estado})" for t in en_curso + listas], "- [ ] …", "",
          f"<!-- foto-inicio {json.dumps(ahora, ensure_ascii=False)} -->", ""]
    f.write_text("\n".join(L), encoding="utf-8")
    return f


def fin_dia(err: list[str], av: list[str]) -> Path:
    f = ruta("proyecto") / "diario" / f"{HOY.isoformat()}.md"
    if not f.exists():
        sys.exit("No hay diario de hoy: ejecuta primero `make inicio-dia`.")
    txt = f.read_text(encoding="utf-8")
    if "<!-- foto-fin" in txt:
        sys.exit("El día ya está cerrado.")
    inicio = {k: json.loads(v) for k, v in RX_FOTO.findall(txt)}["inicio"]
    ahora = foto()
    ts = tarjetas()
    plan = re.findall(r"^- \[[ x]\] (B\d+)", txt, re.M)
    mov = movimientos(inicio, ahora)
    manana = ([f"- {linea(t)}" for t in ts if t.estado in {"En curso", "En revisión"}]
              + [f"- {linea(t)}" for t in ts if t.estado == "Listo"][:2])
    L = [f"## Fin ({ahora['momento'][11:16]})", "", "### Movimientos del día", "",
         *(["| Tarjeta | Al inicio | Al cierre |", "|---|---|---|", *mov] if mov else ["- Ninguna tarjeta cambió de estado."]),
         "", "### Commits del día", "", *(commits_desde(inicio["momento"]) or ["- Ninguno."]), "",
         "### Plan vs realizado", "",
         *([f"- {avance(inicio['tarjetas'].get(b), ahora['tarjetas'].get(b))} {b}: "
            f"{inicio['tarjetas'].get(b, '—')} → {ahora['tarjetas'].get(b, 'archivada')}" for b in plan]
           or ["- (sin tarjetas en el plan)"]),
         "", "Leyenda: ✅ avanzó · ⛔ bloqueada · ↩️ retrocedió · ➖ sin cambios", "",
         "### Bloqueos al cierre", "", *([f"- ⛔ {linea(t)}" for t in ts if t.estado == "Bloqueada"] or ["- Ninguno."]),
         f"- `make verificar`: {len(err)} error(es), {len(av)} aviso(s)", "",
         "### Mañana", "", *(manana or ["- …"]), "",
         "### Notas ✍️ (qué avancé · qué bloquea · qué sigue)", "", "- …", "",
         f"<!-- foto-fin {json.dumps(ahora, ensure_ascii=False)} -->", ""]
    txt = txt.replace("**Estado:** abierto", "**Estado:** cerrado", 1).rstrip() + "\n\n" + "\n".join(L)
    f.write_text(txt, encoding="utf-8")
    return f
