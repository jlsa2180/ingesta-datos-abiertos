# Panel del PO: lo único que necesita ver para decidir, y el comando que ejecuta cada decisión.
# No sustituye a ESTADO.md ni a METRICAS.md: los resume en clave de "qué te toca decidir hoy".
from __future__ import annotations

import re

import seg_metricas
from seg_base import HOY, cfg, fecha, ruta, tarjetas, vacio

CORTE_DECISIONES = 8

# Los avisos llegan como texto suelto: aquí se agrupan por tipo para que 39 avisos no se lean como
# un número. Los marcados con decision=True suben a "Te toca decidir"; los ocultos ya tienen su
# propia entrada allí y no se repiten aquí.
GRUPOS = [
    {"rx": r"ninguna tarjeta lo cubre$", "decision": True,
     "titulo": "{n} objetivo(s)/criterio(s) del charter sin tarjeta que los cubra",
     "cmd": "dime si faltan tarjetas o falta el campo CUBRE; lo preparo con el Coordinador"},
    {"rx": r"lo verifica$", "decision": True,
     "titulo": "{n} criterio(s)/NFR sin caso del plan de pruebas que los verifique",
     "cmd": "dime cuáles se prueban y en qué fase; añado los casos P"},
    {"rx": r"sin integrar", "decision": True,
     "titulo": "{n} rama(s) demasiado tiempo sin integrar",
     "cmd": "decides: partir la tarjeta o integrarla ya"},
    {"rx": r"sin respaldar|respaldo_remotos|sin main", "decision": True,
     "titulo": "respaldo pendiente ({n})", "cmd": "make respaldo"},
    {"rx": r"en el origen: `make actualizar-kit`", "decision": True,
     "titulo": "hay una versión nueva del kit", "cmd": "make actualizar-kit && make registrar-kit"},
    {"rx": r"ganchos de git inactivos", "decision": True,
     "titulo": "los ganchos de git no están activos en este clon", "cmd": "make ganchos"},
    {"rx": r"día abierto sin", "decision": True,
     "titulo": "{n} día(s) sin cerrar en el diario", "cmd": "make fin-dia"},
    {"rx": r"documento vivo sin actualizar", "decision": False,
     "titulo": "{n} documento(s) vivo(s) sin revisar", "cmd": ""},
    {"rx": r"sin línea de changelog|aprobación todavía sin commit|po_autores vacío", "decision": False,
     "titulo": "{n} aviso(s) de trazabilidad", "cmd": ""},
    {"rx": r"bloqueada hace|en 'propuesta' desde hace", "decision": False, "oculto": True,
     "titulo": "", "cmd": ""},
]


def agrupar(av: list) -> list:
    """[(grupo, avisos)] en el orden de GRUPOS, más un grupo final con lo no clasificado."""
    cajas: dict = {}
    otros = []
    for a in av:
        for g in GRUPOS:
            if re.search(g["rx"], a):
                cajas.setdefault(id(g), []).append(a)
                break
        else:
            otros.append(a)
    fuera = [(g, cajas[id(g)]) for g in GRUPOS if id(g) in cajas]
    if otros:
        fuera.append(({"titulo": "{n} aviso(s) sin clasificar", "decision": False, "cmd": ""}, otros))
    return fuera


def estado_dia() -> str:
    f = ruta("proyecto") / "diario" / f"{HOY}.md"
    if not f.exists():
        return "sin abrir → `make inicio-dia`"
    return "abierto" if "<!-- foto-fin" not in f.read_text(encoding="utf-8") else "cerrado"


def decisiones(ts: list, m: dict, err: list[str], av: list[str]) -> list[dict]:
    c = cfg()
    d: list[dict] = []

    for t in ts:
        if t.estado == "En revisión" and t.veredictos and t.veredictos[-1] == "VISTO BUENO" and vacio(t["APROBADO"]):
            d.append({"que": f"Aprobar {t.id} — {t.titulo}",
                      "porque": f"VISTO BUENO del Validador en la ronda {t.rondas}; solo tú puedes cerrarla.",
                      "cmd": f"make aprobar B={t.id} FUSIONAR=1 SUBIR=1"})

    if not any(t.estado == "En curso" for t in ts):
        listas = [t for t in ts if t.estado == "Listo"][:3]
        if listas:
            d.append({"que": "Elegir qué entra En curso",
                      "porque": "nadie está trabajando: " + " · ".join(f"{t.id} ({t.titulo}, prioridad "
                                                                      f"{t['PRIORIDAD']})" for t in listas),
                      "cmd": "me lo dices y preparo el mensaje para el Desarrollador"})

    pend = [t for t in ts if t.estado == "Hecho" and vacio(t["VERSION"])]
    if len(pend) >= 3:
        d.append({"que": f"Publicar versión ({len(pend)} tarjetas Hecho sin publicar)",
                  "porque": ", ".join(t.id for t in pend),
                  "cmd": "make release V=X.Y.Z"})

    fase = next((f for f in m["fases"] if f["estado"].lower() == "en curso"), None)
    if fase:
        if fase["total"] and fase["hechas"] == fase["total"]:
            d.append({"que": f"Cerrar la fase {fase['fase']}",
                      "porque": "todas sus tarjetas están cerradas; falta el acta y congelar el histórico.",
                      "cmd": f"make cierre-fase F={fase['fase']}"})
        elif (fase["retraso"] is not None and fase["retraso"] > 0 and fase["spi"] is not None
              and fase["tiempo"] and fase["tiempo"] >= 0.25):  # antes de eso la previsión es ruido
            d.append({"que": f"Replanificar {fase['fase']}: recortar alcance o mover la fecha",
                      "porque": f"al ritmo real la fase acaba el {fase['prevision']}, "
                                f"{fase['retraso']} día(s) después del {fase['fin']} previsto "
                                f"({fase['semaforo']} SPI {seg_metricas.num(fase['spi'])}).",
                      "cmd": "decides tú; lo anoto en el roadmap y en el acta de la fase"})

    for f in sorted((ruta("proyecto") / "adr").glob("*.md")):
        txt = f.read_text(encoding="utf-8")
        mt = re.search(r"\*\*Fecha:\*\*([^·\n]*)", txt)
        if re.search(r"\*\*Estado:\*\*\s*propuesta\b", txt) and mt:
            dias = (HOY - fecha(mt.group(1))).days if fecha(mt.group(1)) else 0
            if dias >= c["dias_aviso_adr_propuesta"]:
                d.append({"que": f"Decidir {f.stem[:4]} — {f.stem[5:].replace('-', ' ')}",
                          "porque": f"lleva {dias} días en 'propuesta' y el equipo construye sobre ella.",
                          "cmd": "aceptada o rechazada; yo actualizo el ADR"})

    for t in ts:
        desde = fecha(t["BLOQUEO"])
        if t.estado == "Bloqueada" and desde and (HOY - desde).days >= c["dias_aviso_bloqueo"]:
            d.append({"que": f"Desbloquear {t.id} — {t.titulo}",
                      "porque": f"{(HOY - desde).days} días parada: {t['BLOQUEO']}",
                      "cmd": "decides: esperar, cambiar el enfoque o descartarla"})

    for g, avisos in agrupar(av):
        if g.get("decision"):
            d.append({"que": g["titulo"].format(n=len(avisos)),
                      "porque": avisos[0] + (f" (+{len(avisos) - 1} más)" if len(avisos) > 1 else ""),
                      "cmd": g["cmd"]})

    if err:
        d.append({"que": f"Arreglar {len(err)} error(es) del portero",
                  "porque": err[0] + (f" (+{len(err) - 1} más)" if len(err) > 1 else ""),
                  "cmd": "make verificar  (lo corrijo yo si me lo pides)"})
    return d


def panel() -> str:
    import seguimiento
    ts = tarjetas()
    err, av = seguimiento.comprobar()
    m = seg_metricas.calcular()
    fase = next((f for f in m["fases"] if f["estado"].lower() == "en curso"), None)
    wip = cfg()["wip"]

    L = [f"# Panel del PO — {HOY}", ""]
    if fase:
        L.append(f"**{fase['fase']} {fase['nombre']}** · {fase['semaforo']} SPI {seg_metricas.num(fase['spi'])} · "
                 f"avance {seg_metricas.pct(fase['trabajo'])} del trabajo en {seg_metricas.pct(fase['tiempo'])} "
                 f"del plazo · fin {fase['fin'] or '—'} → previsión {fase['prevision'] or '—'} "
                 f"({seg_metricas.desvio(fase['retraso'])})")
    L += [f"Día: {estado_dia()} · En curso {sum(1 for t in ts if t.estado == 'En curso')}/{wip['En curso']} · "
          f"En revisión {sum(1 for t in ts if t.estado == 'En revisión')}/{wip['En revisión']} · "
          f"Portero: {len(err)} error(es), {len(av)} aviso(s)", ""]

    ds = decisiones(ts, m, err, av)
    L += [f"## Te toca decidir ({len(ds)})", ""]
    if not ds:
        L += ["Nada pendiente de ti: el equipo puede seguir.", ""]
    for i, x in enumerate(ds[:CORTE_DECISIONES], 1):
        L += [f"{i}. **{x['que']}**", f"   - Por qué: {x['porque']}", f"   - Ejecutar: `{x['cmd']}`"]
    if len(ds) > CORTE_DECISIONES:
        L.append(f"… y {len(ds) - CORTE_DECISIONES} más (`make estado` las lista todas)")
    L.append("")

    grupos = [(g, xs) for g, xs in agrupar(av) if not g.get("oculto")]
    if grupos:
        L += [f"## Avisos ({len(av)}) — detalle con `make verificar`", ""]
        L += [f"- {g['titulo'].format(n=len(xs))}" + ("" if g.get("decision") else f": {xs[0]}"
              + (f" (+{len(xs) - 1} más)" if len(xs) > 1 else "")) for g, xs in grupos]
        L.append("")

    L += ["## En marcha (sin decisión tuya)", ""]
    marcha = []
    for t in ts:
        if t.estado == "En curso":
            marcha.append(f"- {t.id} en curso · {t['MODELO'] or t['RESPONSABLE'] or '—'} · desde {t['INICIO']}")
        elif t.estado == "En revisión" and not (t.veredictos and t.veredictos[-1] == "VISTO BUENO"):
            ultimo = t.veredictos[-1] if t.veredictos else "sin veredicto"
            marcha.append(f"- {t.id} en revisión · ronda {t.rondas + (ultimo == 'CAMBIOS')} · {ultimo}")
    L += (marcha or ["- —"]) + [""]
    return "\n".join(L)
