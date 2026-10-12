#!/usr/bin/env python3
"""Despacha un mensaje a un rol de IA por línea de comandos, con tope de tiempo y registro.

    make despachar R=desarrollador P=.git/despachos/B19.txt MODELO=GLM-5.3-Flash
    make despachar R=desarrollador P=… MODO=grande   MODELO=GLM-5.3
    make despachar R=validador     P=… MODO=completa MODELO=claude-opus-5-5
    make despachar R=coordinador   P=… MODELO=gpt-5.6-sol
    make despachar R=desarrollador P=… SIMULAR=1    # enseña el comando exacto, sin ejecutar

Lo usa el Asistente del PO después de que el PO apruebe el mensaje (una aprobación por tarjeta).
MODELO es obligatorio al despachar de verdad: el PO confirma siempre a qué modelo se envía, y si el
nombre no coincide con el que resolvería la configuración, no se envía nada.
Los despachos van en serie: mientras uno corre, otro no arranca.
Configuración: agentes.config.json. Nunca se despacha aprobar, fusionar, publicar ni cerrar fase.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from seg_base import RAIZ, cfg, git

REGISTRO = RAIZ / ".git" / "despachos"
CERROJO = REGISTRO / "en-curso.lock"


def agentes() -> dict:
    f = RAIZ / "agentes.config.json"
    if not f.exists():
        sys.exit("Falta agentes.config.json: no sé cómo llamar a cada rol.")
    return {k: v for k, v in json.loads(f.read_text(encoding="utf-8")).items() if not k.startswith("_")}


def modelo_de(rol: str, conf: dict, modo: str) -> str:
    """Sin MODO, el modelo base; con MODO=x, el campo modelo_x. Un MODO que no existe no se envía:
    así una errata nunca acaba mandando la tarjeta a un modelo que el PO no confirmó."""
    if not modo:
        return conf.get("modelo", "")
    if not conf.get("modelo_forzable", True):
        sys.exit(f"'{rol}' usa una herramienta que no permite elegir el modelo, así que MODO={modo} no "
                 f"haría nada: cambiarlo ahí es solo una etiqueta. {conf.get('_como_cambiar_de_modelo', '')}".strip())
    clave = f"modelo_{modo}"
    if clave not in conf:
        modos = sorted(k[7:] for k in conf if k.startswith("modelo_"))
        sys.exit(f"El rol '{rol}' no tiene MODO={modo} (tiene: {', '.join(modos) or 'ninguno'}). "
                 "Sin MODO se usa su modelo por defecto.")
    return conf[clave]


def comando(rol: str, prompt: Path, modo: str) -> tuple[list[str], dict]:
    a = agentes()
    if rol not in a:
        sys.exit(f"Rol '{rol}' no está en agentes.config.json ({', '.join(a)}).")
    conf = a[rol]
    plantilla = conf.get("comando") or []
    if not plantilla:
        sys.exit(f"El rol '{rol}' no se despacha por CLI: {conf.get('_comentario', 'mírate agentes.config.json')}")
    modelo = modelo_de(rol, conf, modo)
    cmd = [p.replace("{prompt}", str(prompt)).replace("{modelo}", modelo).replace("{cwd}", str(RAIZ))
           for p in plantilla]
    return cmd, conf


def registro_de(conf: dict) -> tuple[Path, int]:
    """Fichero donde la herramienta anota el modelo que usa, y su tamaño ahora: así después se leen
    solo las líneas nuevas. Sirve para comprobar el modelo efectivo cuando no se puede elegir."""
    r = conf.get("registro_modelo") or {}
    if not r.get("fichero"):
        return None, 0
    f = Path(str(r["fichero"]).replace("{fecha}", dt.date.today().isoformat())).expanduser()
    return f, (f.stat().st_size if f.exists() else 0)


def modelo_efectivo(conf: dict, f: Path, desde: int) -> list[str]:
    patron = (conf.get("registro_modelo") or {}).get("patron")
    if not (f and patron and f.exists()):
        return []
    with f.open("r", encoding="utf-8", errors="replace") as fh:
        fh.seek(desde)
        nuevo = fh.read()
    vistos = []
    for m in re.findall(patron, nuevo):
        if m not in vistos:
            vistos.append(m)
    return vistos


def resolver(valor: str) -> str | None:
    """'${VAR}' se toma del entorno; '!orden' ejecuta esa orden y usa su salida (así una clave puede
    venir del llavero y no depender de cómo se arrancó la sesión); cualquier otra cosa es literal."""
    if valor.startswith("!"):
        try:
            r = subprocess.run(shlex.split(valor[1:]), capture_output=True, text=True, timeout=15)
        except (OSError, ValueError, subprocess.TimeoutExpired):
            return None
        return r.stdout.strip() or None
    for nombre in re.findall(r"\$\{([A-Z0-9_]+)\}", valor):
        if not os.environ.get(nombre):
            return None
        valor = valor.replace("${" + nombre + "}", os.environ[nombre])
    return valor


def entorno_de(conf: dict) -> tuple[dict, list[str]]:
    """Variables de entorno del rol. El valor puede ser uno o una lista de alternativas: se usa la
    primera que se resuelva. Las claves nunca se guardan en el repositorio."""
    env, faltan = dict(os.environ), []
    for k, v in (conf.get("entorno") or {}).items():
        candidatos = v if isinstance(v, list) else [v]
        valor = next((r for r in (resolver(str(c)) for c in candidatos) if r), None)
        if valor is None:
            faltan.append(f"{k} (ninguna fuente dio valor: {', '.join(str(c) for c in candidatos)})")
        else:
            env[k] = valor
    return env, faltan


def comprobaciones(conf: dict, cmd: list[str], simular: bool, modelo: str, confirmado: str) -> None:
    """Al simular se avisa; al despachar de verdad se para."""
    problemas = []
    faltan = entorno_de(conf)[1]
    if faltan:
        problemas.append("No puedo resolver " + "; ".join(faltan)
                         + f". Este rol lo necesita: {conf.get('_entorno_ayuda', 'mírate agentes.config.json')}")
    if not confirmado:
        problemas.append(f"Falta MODELO: el PO confirma siempre a qué modelo se envía "
                         f"(aquí sería '{modelo}'). Añade MODELO={modelo}.")
    elif confirmado.lower() != modelo.lower():
        problemas.append(f"El modelo confirmado ('{confirmado}') no es el que usaría este rol "
                         f"('{modelo}'). No envío nada: confírmalo con el PO o corrige agentes.config.json.")
    if CERROJO.exists():
        problemas.append(f"Hay otro despacho en curso ({CERROJO.read_text(encoding='utf-8').strip()}). "
                         "Los agentes van en serie: espera a que termine o borra el cerrojo si murió.")
    if not shutil.which(cmd[0]):
        problemas.append(f"No encuentro '{cmd[0]}' en el PATH: instálalo o corrige agentes.config.json.")
    rama = git("rev-parse", "--abbrev-ref", "HEAD").strip()
    if conf.get("exigir_rama_propia") and rama == cfg()["rama_principal"]:
        problemas.append(f"Estás en {rama}: un agente sin supervisión no trabaja en la rama principal. "
                         "Cambia a la rama de la tarjeta primero.")
    if not problemas:
        return
    for p in problemas:
        print(("Aviso: " if simular else "") + p, file=sys.stdout if simular else sys.stderr)
    if not simular:
        sys.exit(1)


def despachar(rol: str, prompt: Path, modo: str, simular: bool, confirmado: str) -> int:
    if not prompt.exists():
        sys.exit(f"No encuentro el mensaje {prompt}.")
    cmd, conf = comando(rol, prompt, modo)
    texto = prompt.read_text(encoding="utf-8")
    cmd = [p.replace("@" + str(prompt), texto) for p in cmd]   # el prompt va como argumento, no como ruta
    modelo = modelo_de(rol, conf, modo)
    comprobaciones(conf, cmd, simular, modelo, confirmado)

    visible = [("<mensaje de %d líneas>" % len(texto.splitlines())) if p == texto else p for p in cmd]
    print(f"Rol: {rol} · modelo: {modelo} · "
          f"tope: {conf.get('tope_minutos', 30)} min · rama: {git('rev-parse', '--abbrev-ref', 'HEAD').strip()}")
    print("Comando: " + " ".join(visible))
    if not conf.get("modelo_forzable", True):
        print(f"OJO: {cmd[0]} no acepta elegir el modelo por línea de comandos. '{modelo}' es lo que el "
              "PO confirmó y lo que queda registrado, pero el efectivo es el que tenga configurado la "
              "herramienta. Compruébalo en su interfaz antes de encadenar varias tarjetas.")
    if simular:
        print("\n--- mensaje que se enviaría ---\n" + texto)
        print("--- fin del mensaje (SIMULAR=1: no se ha ejecutado) ---")
        return 0

    REGISTRO.mkdir(parents=True, exist_ok=True)
    sello = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    log = REGISTRO / f"{sello}-{rol}.log"
    CERROJO.write_text(f"{rol} · {modelo} · desde {sello}", encoding="utf-8")
    t0 = time.time()
    reg, desde = registro_de(conf)
    try:
        codigo = ejecutar(cmd, conf, log, texto, visible)
    finally:
        CERROJO.unlink(missing_ok=True)
    minutos = (time.time() - t0) / 60
    cola = log.read_text(encoding="utf-8").splitlines()[-15:]
    print(f"\n{'✓' if codigo == 0 else '✗'} {rol} ({modelo}) terminó con código {codigo} en "
          f"{minutos:.1f} min · registro: {log.relative_to(RAIZ)}")
    print("Últimas líneas:\n  " + "\n  ".join(cola))
    efectivo = modelo_efectivo(conf, reg, desde)
    if efectivo:
        coincide = any(e.lower() == modelo.lower() for e in efectivo)
        print(f"{'✓' if coincide else '✗'} Modelo efectivo según el registro de la herramienta: "
              f"{', '.join(efectivo)}" + ("" if coincide else f" — NO es el confirmado ({modelo}). "
              "Corrígelo en la herramienta o dile al PO con qué se hizo de verdad."))
        with log.open("a", encoding="utf-8") as fh:
            fh.write(f"\n## Modelo efectivo\n\n{', '.join(efectivo)} (confirmado: {modelo})\n")
    if codigo == 124:
        print("Cortado por tiempo: la tarjeta es demasiado grande o el agente se atascó. Pártela.")
    return codigo


def ejecutar(cmd: list[str], conf: dict, log: Path, texto: str, visible: list[str]) -> int:
    with log.open("w", encoding="utf-8") as fh:
        fh.write(f"# {' '.join(visible)}\n\n## Mensaje\n\n{texto}\n\n## Salida\n\n")
        fh.flush()
        try:
            return subprocess.run(cmd, cwd=RAIZ, stdout=fh, stderr=subprocess.STDOUT,
                                  env=entorno_de(conf)[0],
                                  timeout=conf.get("tope_minutos", 30) * 60).returncode
        except subprocess.TimeoutExpired:
            fh.write(f"\n\n[CORTADO por el tope de {conf.get('tope_minutos', 30)} min]\n")
            return 124


def main() -> int:
    a = sys.argv[1:]
    if len(a) < 2:
        print(__doc__)
        return 2
    modelo = ""
    if "--modelo" in a and len(a) > a.index("--modelo") + 1:
        modelo = a[a.index("--modelo") + 1]
    modo = ""
    if "--modo" in a and len(a) > a.index("--modo") + 1:
        modo = a[a.index("--modo") + 1]
    return despachar(a[0], Path(a[1]), modo, "--simular" in a, modelo)


if __name__ == "__main__":
    sys.exit(main())
