# Verificaciones del seguimiento: DoR/DoD, WIP, IDs, cobertura, aprobaciones, commits, ramas y respaldo.
from __future__ import annotations

import json
import os
import re
import subprocess
from pathlib import Path

from seg_base import (ESTADOS, HOY, RAIZ, RX_COMMIT, RX_COMMIT_LIBRE, TIPOS_TARJETA, Tarjeta, cfg, diarios, fecha,
                      git, ids_en, rel, ruta, tarjetas, vacio)


def comprobar(tablero_esperado: str) -> tuple[list[str], list[str]]:
    c, p = cfg(), ruta("proyecto")
    err, av = [], []
    ts, todos = tarjetas(), tarjetas(True)

    tablero = p / "backlog.md"
    if not tablero.exists() or tablero.read_text(encoding="utf-8") != tablero_esperado:
        err.append("backlog.md desactualizado: ejecuta `make tablero`")

    vistos: dict[str, Path] = {}
    for t in todos:
        if t.id in vistos:
            err.append(f"ID de tarjeta duplicado {t.id}: {rel(t.fichero)} y {rel(vistos[t.id])}")
        vistos[t.id] = t.fichero
        if not t.fichero.name.startswith(t.id):
            err.append(f"{t.fichero.name}: el nombre no empieza por su ID {t.id}")

    for est, lim in c["wip"].items():
        n = sum(1 for t in ts if t.estado == est)
        if n > lim:
            err.append(f"WIP excedido en '{est}': {n} > {lim}")
    for t in ts:
        err += dor_dod(t)
        if t.estado == "Bloqueada":
            desde = fecha(t["BLOQUEO"])
            if desde and (HOY - desde).days >= c["dias_aviso_bloqueo"]:
                av.append(f"{t.id}: bloqueada hace {(HOY - desde).days} días — {t['BLOQUEO']}")
        if t.estado == "Hecho" and not t.cambios() and "sin cambios visibles" not in t.seccion("Cambios"):
            av.append(f"{t.id}: Hecho sin línea de changelog en §Cambios (o 'sin cambios visibles')")

    e, a = referencias_y_cobertura(ts, todos)
    err, av = err + e, av + a
    e, a = aprobaciones(ts)
    err, av = err + e, av + a
    av += avisos_documentos()
    av += ramas_largas()
    av += ramas_integradas()
    av += respaldo_pendiente()
    av += version_kit()
    av += ganchos_inactivos()
    err += comprobar_commits()
    return err, av


def dor_dod(t: Tarjeta) -> list[str]:
    err = []
    if t.estado not in ESTADOS:
        err.append(f"{t.id}: ESTADO '{t.estado}' no válido ({', '.join(ESTADOS)})")
    if t.tipo not in TIPOS_TARJETA:
        err.append(f"{t.id}: TIPO '{t.tipo}' no válido ({', '.join(TIPOS_TARJETA)})")
    if t.estado in {"Listo", "En curso", "En revisión", "Hecho"}:
        brief = t.seccion("Brief")
        for campo in ["Objetivo", "Criterios de aceptación", "Cómo probar"]:
            m = re.search(rf"\*\*{campo}:\*\*(.*?)(?=\n- \*\*|\Z)", brief, re.S)
            if not m or vacio(m.group(1).strip()):
                err.append(f"{t.id}: en '{t.estado}' sin '{campo}' (Definición de Listo)")
        if vacio(t["CUBRE"]) and t["CUBRE"].strip() != "—":
            err.append(f"{t.id}: CUBRE vacío (pon IDs o '—' si es técnica)")
    if t.estado in {"En curso", "En revisión", "Hecho"} and vacio(t["INICIO"]):
        err.append(f"{t.id}: en '{t.estado}' sin fecha de INICIO")
    if t.estado in {"En revisión", "Hecho"} and vacio(t["MODELO"]):
        err.append(f"{t.id}: sin MODELO (quién implementó: persona o IA + versión)")
    if t.estado == "Hecho":
        if vacio(t["APROBADO"]):
            err.append(f"{t.id}: Hecho sin APROBADO (PO · fecha · commit)")
        if vacio(t["CIERRE"]):
            err.append(f"{t.id}: Hecho sin fecha de CIERRE")
        if not t.veredictos or t.veredictos[-1] != "VISTO BUENO":
            err.append(f"{t.id}: Hecho sin el VISTO BUENO del Validador en §Revisión")
    if t.estado == "Bloqueada" and vacio(t["BLOQUEO"]):
        err.append(f"{t.id}: Bloqueada sin motivo en BLOQUEO")
    return err


def referencias_y_cobertura(ts: list[Tarjeta], todos: list[Tarjeta]) -> tuple[list[str], list[str]]:
    p = ruta("proyecto")
    err, av = [], []
    definidos = set(ids_en(p / "charter.md", "O") + ids_en(p / "charter.md", "CE")
                    + ids_en(p / "charter.md", "NFR") + ids_en(p / "riesgos.md", "R"))
    casos = set(ids_en(p / "plan-pruebas.md", "P"))
    for t in ts:
        for ref in re.findall(r"\b(?:O|CE|NFR|R)\d+\b", t["CUBRE"]):
            if ref not in definidos:
                err.append(f"{t.id}: CUBRE cita {ref}, que no existe en charter/riesgos")
        for ref in re.findall(r"\bP\d+\b", t["PRUEBAS"]):
            if ref not in casos:
                err.append(f"{t.id}: PRUEBAS cita {ref}, que no existe en plan-pruebas.md")
    cubiertos = {r for t in todos for r in re.findall(r"\b(?:O|CE|NFR)\d+\b", t["CUBRE"])}
    plan = (p / "plan-pruebas.md").read_text(encoding="utf-8") if (p / "plan-pruebas.md").exists() else ""
    verificados = set(re.findall(r"\b(?:CE|NFR)\d+\b", plan))
    for x in sorted(definidos):
        if x.startswith(("O", "CE", "NFR")) and x not in cubiertos:
            av.append(f"{x}: ninguna tarjeta lo cubre")
        if x.startswith(("CE", "NFR")) and x not in verificados:
            av.append(f"{x}: ningún caso del plan de pruebas lo verifica")
    return err, av


def aprobaciones(ts: list[Tarjeta]) -> tuple[list[str], list[str]]:
    """La línea APROBADO debe haberla introducido un commit de un autor PO (y firmado, si se exige)."""
    c = cfg()
    err, av = [], []
    autores = [a.lower() for a in c["po_autores"]]
    for t in ts:
        valor = t["APROBADO"]
        if vacio(valor):
            continue
        if not autores:
            av.append("po_autores vacío en seguimiento.config.json: las aprobaciones no se pueden verificar")
            break
        linea = f"APROBADO: {valor}"
        commits = git("log", "--format=%H %ae %G?", "-S", linea, "--", str(t.fichero.relative_to(RAIZ))).splitlines()
        if not commits:
            av.append(f"{t.id}: aprobación todavía sin commit")
            continue
        _, email, firma = commits[-1].split(" ")  # el más antiguo es el que la introdujo
        if email.lower() not in autores:
            err.append(f"{t.id}: APROBADO escrito por {email}, que no está en po_autores")
        elif c["exigir_firma_po"] and firma != "G":
            err.append(f"{t.id}: el commit de aprobación no tiene firma válida (git commit -S)")
    return err, sorted(set(av), key=av.index)


def avisos_documentos() -> list[str]:
    c, p = cfg(), ruta("proyecto")
    av = []
    for f in sorted((p / "adr").glob("*.md")):
        txt = f.read_text(encoding="utf-8")
        if re.search(r"\*\*Estado:\*\*\s*propuesta\b", txt) and "**Fecha:**" in txt:
            d = fecha(re.search(r"\*\*Fecha:\*\*([^·\n]*)", txt).group(1))
            if d and (HOY - d).days >= c["dias_aviso_adr_propuesta"]:
                av.append(f"{f.name}: en 'propuesta' desde hace {(HOY - d).days} días")
    for f in sorted(p.glob("*.md")):
        txt = f.read_text(encoding="utf-8")[:400]
        if "**Estado:** vivo" in txt and "**Fecha:**" in txt:
            d = fecha(txt.split("**Fecha:**", 1)[-1][:20])
            if d and (HOY - d).days >= c["dias_aviso_doc_vivo"]:
                av.append(f"{f.name}: documento vivo sin actualizar desde hace {(HOY - d).days} días")
    for f in diarios():
        if f.stem < HOY.isoformat() and "<!-- foto-fin" not in f.read_text(encoding="utf-8"):
            av.append(f"diario {f.stem}: día abierto sin `make fin-dia`")
    return av


def ganchos_inactivos() -> list[str]:
    """Los ganchos de git son por clon: sin ellos, las reglas solo las cumple quien las recuerda."""
    if not (RAIZ / "ganchos").is_dir() or os.environ.get("CI"):
        return []
    if git("config", "core.hooksPath").strip() == "ganchos":
        return []
    return ["ganchos de git inactivos en este clon: `make ganchos` (protegen commits y push de cualquier agente)"]


def version_kit() -> list[str]:
    """Avisa si el origen del kit tiene una versión más nueva que la instalada.

    Consulta el origen como mucho una vez al día y nunca en CI; si no hay red, calla.
    """
    vf = RAIZ / ".kit-version"
    if not vf.exists() or os.environ.get("CI") or not cfg().get("avisar_version_kit", True):
        return []
    actual = json.loads(vf.read_text(encoding="utf-8"))
    cache = RAIZ / ".git" / "kit-ultima-comprobacion.json"
    hoy = HOY.isoformat()
    disponible = ""
    if cache.exists():
        guardado = json.loads(cache.read_text(encoding="utf-8"))
        if guardado.get("fecha") == hoy:
            disponible = guardado.get("version", "")
    if not disponible:
        disponible = version_en_origen(actual.get("origen", ""))
        cache.parent.mkdir(parents=True, exist_ok=True)
        cache.write_text(json.dumps({"fecha": hoy, "version": disponible}), encoding="utf-8")
    if not disponible:
        return []
    def n(v: str) -> tuple:
        try:
            return tuple(int(x) for x in v.split("."))
        except ValueError:
            return (0,)
    if n(disponible) > n(actual.get("version", "0.0.0")):
        return [f"kit {actual['version']} instalado; hay {disponible} en el origen: `make actualizar-kit`"]
    return []


def version_en_origen(origen: str) -> str:
    """Versión del kit en su origen: kit.json si es una ruta local, etiquetas si es una URL git."""
    if not origen:
        return ""
    local = Path(origen).expanduser() / "kit.json"
    if local.exists():
        return json.loads(local.read_text(encoding="utf-8")).get("version", "")
    try:
        salida = subprocess.run(["git", "ls-remote", "--tags", "--refs", origen], capture_output=True,
                                text=True, timeout=8).stdout
    except (subprocess.TimeoutExpired, OSError):
        return ""
    versiones = re.findall(r"refs/tags/v(\d+\.\d+\.\d+)$", salida, re.M)
    return max(versiones, key=lambda v: tuple(int(x) for x in v.split("."))) if versiones else ""


def ramas_largas() -> list[str]:
    c = cfg()
    principal, av = c["rama_principal"], []
    if not git("rev-parse", "--verify", principal):
        return av
    for rama in git("for-each-ref", "--format=%(refname:short)", "refs/heads").split():
        if rama == principal:
            continue
        primero = git("log", f"{principal}..{rama}", "--reverse", "--format=%cs").split()
        if primero and (HOY - fecha(primero[0])).days > c["dias_max_rama"]:
            av.append(f"rama {rama}: {(HOY - fecha(primero[0])).days} días sin integrar "
                      f"(máx. {c['dias_max_rama']}); parte la tarjeta o intégrala")
    return av


def clasificar_ramas() -> dict:
    """Ramas locales: integradas (nada que main no tenga) frente a vivas. Las integradas se pueden
    borrar sin perder nada; las vivas son trabajo pendiente de fusionar."""
    c = cfg()
    principal = c["rama_principal"]
    fuera = {"integradas": [], "vivas": [], "principal": principal}
    if not git("rev-parse", "--verify", principal):
        return fuera
    for rama in git("for-each-ref", "--format=%(refname:short)", "refs/heads").split():
        if rama == principal:
            continue
        delante = git("rev-list", "--count", f"{principal}..{rama}").strip() or "0"
        ultimo = fecha(git("log", "-1", "--format=%cs", rama).strip())
        dias = (HOY - ultimo).days if ultimo else None
        fila = {"rama": rama, "delante": int(delante), "ultimo": ultimo, "dias": dias}
        fuera["integradas" if fila["delante"] == 0 else "vivas"].append(fila)
    fuera["integradas"].sort(key=lambda f: f["ultimo"] or HOY)
    fuera["vivas"].sort(key=lambda f: f["ultimo"] or HOY)
    return fuera


def ramas_integradas() -> list[str]:
    n = len(clasificar_ramas()["integradas"])
    if n >= 5:
        return [f"{n} ramas locales ya integradas en main ocupan sitio: `make ramas` las lista, "
                "`make ramas LIMPIAR=1` las borra (solo las integradas)"]
    return []


def respaldo_pendiente() -> list[str]:
    c = cfg()
    remotos = c["respaldo_remotos"]
    if not remotos:
        return ["respaldo_remotos vacío: el repo no tiene copia fuera de este equipo (`make respaldo`)"]
    av = []
    principal = c["rama_principal"]
    for r in remotos:
        if not git("rev-parse", "--verify", f"{r}/{principal}"):
            av.append(f"remoto de respaldo '{r}' sin {principal}: ejecuta `make respaldo`")
            continue
        n = git("rev-list", "--count", f"{r}/{principal}..{principal}").strip()
        if n and n != "0":
            av.append(f"{n} commit(s) de {principal} sin respaldar en '{r}': `make respaldo`")
    return av


def rango_commits() -> str:
    c = cfg()
    base_pr = os.environ.get("GITHUB_BASE_REF")  # CI de un PR en GitHub: solo los commits del PR
    if base_pr and git("rev-parse", "--verify", f"origin/{base_pr}"):
        return f"origin/{base_pr}..HEAD"
    rama = git("rev-parse", "--abbrev-ref", "HEAD").strip()
    principal = c["rama_principal"]
    if rama and rama != principal and git("rev-parse", "--verify", principal):
        return f"{principal}..HEAD"
    desde = c["verificar_commits_desde"]
    return f"{desde}..HEAD" if desde else "HEAD"


def comprobar_commits() -> list[str]:
    if not git("rev-parse", "--verify", "HEAD"):
        return []
    err = []
    for ln in git("log", "--format=%h %s", rango_commits()).splitlines():
        h, _, asunto = ln.partition(" ")
        if not (RX_COMMIT.match(asunto) or RX_COMMIT_LIBRE.match(asunto)):
            err.append(f"commit {h} sin formato 'tipo(ID): descripción': {asunto[:70]}")
    return err
