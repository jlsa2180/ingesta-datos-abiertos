# Indicadores del proyecto: flujo, avance/retraso por fase, bloqueos, plan diario, calidad, IA y riesgos.
from __future__ import annotations

import datetime as dt
import json
import math
import re
from collections import defaultdict

from seg_base import HOY, Tarjeta, cfg, diarios, fases_roadmap, fecha, ruta, tabla, tarjetas

RX_FOTO = re.compile(r"<!-- foto-(inicio|fin) (\{.*?\}) -->")


def percentil(valores: list[float], p: float) -> float | None:
    if not valores:
        return None
    v = sorted(valores)
    return v[max(0, math.ceil(p / 100 * len(v)) - 1)]


def fmt(x: float | None, suf: str = " d") -> str:
    return "—" if x is None else f"{x:.1f}{suf}" if isinstance(x, float) and not x.is_integer() else f"{int(x)}{suf}"


def hechas(ts: list[Tarjeta]) -> list[Tarjeta]:
    return [t for t in ts if t.estado == "Hecho" and fecha(t["CIERRE"])]


# ---------------------------------------------------------------- flujo
def flujo(ts: list[Tarjeta]) -> dict:
    h = hechas(ts)
    lead = [(fecha(t["CIERRE"]) - fecha(t["CREADA"])).days for t in h if fecha(t["CREADA"])]
    ciclo = [(fecha(t["CIERRE"]) - fecha(t["INICIO"])).days for t in h if fecha(t["INICIO"])]
    semanas = cfg()["semanas_throughput"]
    lunes = HOY - dt.timedelta(days=HOY.weekday())
    por_semana = []
    for i in range(semanas, 0, -1):
        ini = lunes - dt.timedelta(weeks=i)
        por_semana.append((ini, sum(1 for t in h if ini <= fecha(t["CIERRE"]) < ini + dt.timedelta(weeks=1))))
    media = sum(n for _, n in por_semana) / semanas if semanas else 0
    return {"lead_p50": percentil(lead, 50), "lead_p85": percentil(lead, 85),
            "ciclo_p50": percentil(ciclo, 50), "ciclo_p85": percentil(ciclo, 85),
            "throughput": por_semana, "throughput_media": media, "n": len(h)}


# ---------------------------------------------------------------- avance / retraso
def avance_fases(ts: list[Tarjeta], throughput: float) -> list[dict]:
    verde, ambar = cfg()["semaforo_spi"]
    out = []
    for f in fases_roadmap():
        fid = f.get("Fase", "")
        propias = [t for t in ts if t["FASE"] == fid and t.estado != "Descartada"]
        total, hechas_n = len(propias), sum(1 for t in propias if t.estado == "Hecho")
        ini, fin = fecha(f.get("Inicio", "")), fecha(f.get("Fin previsto", ""))
        trabajo = hechas_n / total if total else None
        tiempo = None
        if ini and fin and fin > ini:
            tiempo = min(1.0, max(0.0, (HOY - ini).days / (fin - ini).days))
        spi = trabajo / tiempo if trabajo is not None and tiempo else None
        restantes = total - hechas_n
        prevision = HOY + dt.timedelta(weeks=restantes / throughput) if throughput and restantes else (HOY if total and not restantes else None)
        retraso = (prevision - fin).days if prevision and fin else None
        if f.get("Estado", "").lower() not in {"en curso", "pendiente"}:
            semaforo = "⚪"
        elif spi is None:
            semaforo = "⚪ sin datos"
        else:
            semaforo = "🟢" if spi >= verde else "🟡" if spi >= ambar else "🔴"
        out.append({"fase": fid, "nombre": f.get("Nombre", ""), "estado": f.get("Estado", ""), "total": total,
                    "hechas": hechas_n, "trabajo": trabajo, "tiempo": tiempo, "spi": spi, "fin": fin,
                    "prevision": prevision, "retraso": retraso, "semaforo": semaforo})
    return out


# ---------------------------------------------------------------- diarios: bloqueos, WIP y plan
def fotos() -> list[tuple[str, dict]]:
    out = []
    for f in diarios():
        for tipo, js in RX_FOTO.findall(f.read_text(encoding="utf-8")):
            out.append((f.stem, json.loads(js)))
    return out


def desde_diarios() -> dict:
    dias_bloq: dict[str, set[str]] = defaultdict(set)
    wip = []
    for dia, fo in fotos():
        estados = fo.get("tarjetas", {})
        for tid, est in estados.items():
            if est == "Bloqueada":
                dias_bloq[tid].add(dia)
        wip.append(sum(1 for e in estados.values() if e in {"En curso", "En revisión"}))
    plan_ok = plan_total = 0
    for f in diarios()[-10:]:
        bloque = f.read_text(encoding="utf-8").split("### Plan vs realizado", 1)
        if len(bloque) == 2:
            lineas = [ln for ln in bloque[1].split("###", 1)[0].splitlines() if re.match(r"^- (✅|⛔|↩️|➖) B\d+", ln)]
            plan_total += len(lineas)
            plan_ok += sum(1 for ln in lineas if ln.startswith("- ✅"))
    return {"dias_bloqueo": {k: len(v) for k, v in dias_bloq.items()},
            "wip_medio": sum(wip) / len(wip) if wip else None,
            "plan": (plan_ok, plan_total), "dias_registrados": len({d for d, _ in fotos()})}


# ---------------------------------------------------------------- calidad, IA, riesgos
def calidad(ts: list[Tarjeta]) -> dict:
    h = hechas(ts)
    con_rondas = [t for t in h if t.rondas]
    retrabajo = sum(1 for t in con_rondas if t.rondas > 1) / len(con_rondas) if con_rondas else None
    defectos = [t for t in ts if t.tipo == "defecto"]
    casos = tabla(ruta("proyecto") / "plan-pruebas.md", "4. Casos de prueba")
    por_estado: dict[str, int] = defaultdict(int)
    for c in casos:
        if re.match(r"P\d+", c.get("ID", "")):
            por_estado[c.get("Estado", "").split("/")[0].strip() or "sin estado"] += 1
    return {"retrabajo": retrabajo,
            "rondas_media": sum(t.rondas for t in con_rondas) / len(con_rondas) if con_rondas else None,
            "defectos_abiertos": sum(1 for t in defectos if t.estado not in {"Hecho", "Descartada"}),
            "defectos_cerrados": sum(1 for t in defectos if t.estado == "Hecho"),
            "casos": dict(por_estado)}


def por_modelo(ts: list[Tarjeta]) -> list[tuple]:
    grupos: dict[str, list[Tarjeta]] = defaultdict(list)
    for t in hechas(ts):
        grupos[t["MODELO"] or "sin MODELO"].append(t)
    filas = []
    for m, g in sorted(grupos.items()):
        ciclo = [(fecha(t["CIERRE"]) - fecha(t["INICIO"])).days for t in g if fecha(t["INICIO"])]
        rond = [t.rondas for t in g if t.rondas]
        filas.append((m, len(g), sum(rond) / len(rond) if rond else None,
                      sum(1 for r in rond if r > 1) / len(rond) if rond else None, percentil(ciclo, 50)))
    return filas


def riesgos() -> dict:
    filas = [f for f in tabla(ruta("proyecto") / "riesgos.md", None) if re.match(r"R\d+", f.get("ID", ""))]
    abiertos = [f for f in filas if f.get("Estado", "").strip().startswith("abierto")]
    exp = []
    for f in abiertos:
        try:
            exp.append(int(f.get("P", 0)) * int(f.get("I", 0)))
        except ValueError:
            pass
    return {"abiertos": len(abiertos), "altos": sum(1 for e in exp if e >= 6), "exposicion": sum(exp)}


# ---------------------------------------------------------------- informes
def pct(x: float | None) -> str:
    return "—" if x is None else f"{x * 100:.0f} %"


def num(x: float | None) -> str:
    return "—" if x is None else f"{x:.2f}"


def desvio(dias: int | None) -> str:
    return "—" if dias is None else f"{dias:+d} d"


def calcular() -> dict:
    todos = tarjetas(True)
    fl = flujo(todos)
    return {"flujo": fl, "fases": avance_fases(todos, fl["throughput_media"]), "diario": desde_diarios(),
            "calidad": calidad(todos), "modelos": por_modelo(todos), "riesgos": riesgos(),
            "bloqueadas": [t for t in tarjetas() if t.estado == "Bloqueada"]}


def resumen(m: dict) -> list[str]:
    """Bloque corto para ESTADO.md."""
    fase = next((f for f in m["fases"] if f["estado"].lower() == "en curso"), None)
    L = ["| Indicador | Valor |", "|---|---|"]
    if fase:
        L += [f"| Avance {fase['fase']} (trabajo / tiempo) | {pct(fase['trabajo'])} / {pct(fase['tiempo'])} |",
              f"| Semáforo (SPI) | {fase['semaforo']} {num(fase['spi'])} |",
              f"| Fin previsto → previsión | {fase['fin'] or '—'} → {fase['prevision'] or '—'} "
              f"({desvio(fase['retraso'])}) |"]
    fl, d, c = m["flujo"], m["diario"], m["calidad"]
    ok, tot = d["plan"]
    L += [f"| Throughput (media {cfg()['semanas_throughput']} sem.) | {fl['throughput_media']:.1f} tarjetas/sem |",
          f"| Cycle time p50 / p85 | {fmt(fl['ciclo_p50'])} / {fmt(fl['ciclo_p85'])} |",
          f"| Bloqueadas ahora | {len(m['bloqueadas'])} |",
          f"| Cumplimiento del plan diario (10 días) | {pct(ok / tot if tot else None)} |",
          f"| Retrabajo (tarjetas con >1 ronda) | {pct(c['retrabajo'])} |",
          f"| Defectos abiertos | {c['defectos_abiertos']} |",
          f"| Riesgos abiertos (altos) | {m['riesgos']['abiertos']} ({m['riesgos']['altos']}) |"]
    return L


def informe(m: dict) -> str:
    fl, d, c = m["flujo"], m["diario"], m["calidad"]
    L = [f"# Indicadores del proyecto (GENERADO {HOY} — no editar)", "",
         "> `make metricas` lo regenera. Definiciones: `docs/proceso/indicadores.md`.", "",
         "## Avance y retraso por fase", "",
         "| Fase | Estado | Tarjetas | Trabajo | Tiempo | SPI | Fin previsto | Previsión | Desvío | Semáforo |",
         "|---|---|---|---|---|---|---|---|---|---|"]
    for f in m["fases"]:
        L.append(f"| {f['fase']} {f['nombre']} | {f['estado']} | {f['hechas']}/{f['total']} | {pct(f['trabajo'])} | "
                 f"{pct(f['tiempo'])} | {num(f['spi'])} | {f['fin'] or '—'} | "
                 f"{f['prevision'] or '—'} | {desvio(f['retraso'])} | {f['semaforo']} |")
    L += ["", "## Flujo", "", "| Indicador | p50 | p85 |", "|---|---|---|",
          f"| Lead time (creada → cierre) | {fmt(fl['lead_p50'])} | {fmt(fl['lead_p85'])} |",
          f"| Cycle time (inicio → cierre) | {fmt(fl['ciclo_p50'])} | {fmt(fl['ciclo_p85'])} |", "",
          f"WIP medio (según diarios): {fmt(d['wip_medio'], '')} · Tarjetas cerradas en total: {fl['n']}", "",
          "| Semana (lunes) | Cerradas |", "|---|---|",
          *[f"| {ini} | {'█' * n} {n} |" for ini, n in fl["throughput"]], "",
          "## Bloqueos", "", "| Tarjeta | Días bloqueada (diarios) | Ahora |", "|---|---|---|",
          *([f"| {tid} | {n} | {'⛔' if any(t.id == tid for t in m['bloqueadas']) else ''} |"
             for tid, n in sorted(d["dias_bloqueo"].items(), key=lambda x: -x[1])] or ["| — | — | — |"]), "",
          "## Plan diario", "",
          f"Cumplimiento (últimos 10 diarios): {d['plan'][0]}/{d['plan'][1]} = {pct(d['plan'][0] / d['plan'][1] if d['plan'][1] else None)} "
          f"· Días registrados: {d['dias_registrados']}", "",
          "## Calidad", "", "| Indicador | Valor |", "|---|---|",
          f"| Retrabajo (tarjetas con >1 ronda de revisión) | {pct(c['retrabajo'])} |",
          f"| Rondas de revisión por tarjeta (media) | {fmt(c['rondas_media'], '')} |",
          f"| Defectos abiertos / cerrados | {c['defectos_abiertos']} / {c['defectos_cerrados']} |",
          f"| Casos de prueba por estado | {', '.join(f'{k}: {v}' for k, v in sorted(c['casos'].items())) or '—'} |", "",
          "## Por implementador (persona / modelo de IA)", "",
          "| MODELO | Tarjetas | Rondas medias | Retrabajo | Cycle p50 |", "|---|---|---|---|---|",
          *([f"| {mo} | {n} | {fmt(r, '')} | {pct(rt)} | {fmt(cy)} |" for mo, n, r, rt, cy in m["modelos"]]
            or ["| — | 0 | — | — | — |"]), "",
          "## Riesgos", "",
          f"Abiertos: {m['riesgos']['abiertos']} · Altos (P×I ≥ 6): {m['riesgos']['altos']} · "
          f"Exposición total: {m['riesgos']['exposicion']}", ""]
    return "\n".join(L)
