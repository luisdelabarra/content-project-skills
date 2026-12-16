#!/usr/bin/env python3
"""Lanza un paso de la skill y muestra a la persona una barra de progreso con el tiempo que falta (aprox.).

Uso (cualquier paso que haga esperar: preparar, transcribir, cortar, subtítulos, gráficos, montaje, controles):
  python pasos/con_progreso.py --fase "Cortes" --titulo "Reel 1 de 2 · 20261214_10-horas" --trabajo trabajo \
      -- python pasos/cortar.py --trabajo trabajo ...
  python pasos/con_progreso.py --abrir        da la dirección de la página: Claude la abre en SU navegador, al lado del
                                               chat (--sistema: en el navegador del equipo, solo si no hay otro)
  python pasos/con_progreso.py --fin "Listo"  marca todo como terminado

La página (~/.edicion-reels-cp/progreso.html) se actualiza sola cada segundo; --abrir la sirve en http://127.0.0.1:8799. El avance sale de lo que
imprime el paso («3/10», «45 %», el «time=» de ffmpeg) y, si no imprime nada, del tiempo que tardó la última vez
(se aprende en ~/.edicion-reels-cp/tiempos.json, en segundos por segundo de vídeo). La salida del paso se reenvía tal
cual y el código de salida es el del paso.
"""
import argparse
import json
import os
import re
import subprocess
import sys
import threading
import time

CARPETA = os.path.expanduser(os.environ.get("CP_PROGRESO", "~/.edicion-reels-cp"))
PAGINA = os.path.join(CARPETA, "progreso.html")
DATOS = os.path.join(CARPETA, "progreso.js")
TIEMPOS = os.path.join(CARPETA, "tiempos.json")
# segundos de espera por segundo de vídeo, hasta que se aprenden los de este equipo
try:
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from util import herramienta
    FFPROBE = herramienta("ffprobe")
except Exception:
    FFPROBE = "ffprobe"
POR_DEFECTO = {"material": 0.05, "preparar": 0.8, "transcribir": 0.6, "cortes": 0.5, "revisar": 0.6,
               "subtitulos": 0.3, "graficos": 8.0, "animaciones": 8.0, "montaje": 3.0, "controles": 1.2}

CSS = """body{margin:0;background:#0D0B08;color:#F4EDE0;font:16px -apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif}
.w{max-width:640px;margin:48px auto;padding:0 24px}.t{font-size:13px;letter-spacing:.14em;text-transform:uppercase;opacity:.6}
h1{font-size:26px;margin:8px 0 22px}.bar{height:18px;border-radius:9px;background:#2A241B;overflow:hidden}
.in{height:100%;background:#F5C53A;border-radius:9px}.row{display:flex;justify-content:space-between;margin:10px 0 28px;opacity:.85}
.det{font-size:14px;opacity:.6;margin-bottom:26px;min-height:20px}.h li{list-style:none;padding:6px 0;border-top:1px solid #2A241B;font-size:14px}
.h{padding:0;margin:0}.ok{color:#9BE07A}.er{color:#FF5A4E}.ya{color:#F5C53A}"""


def pagina(P):
    """La página se escribe ya pintada (HTML sin scripts, se recarga sola cada segundo): así se ve también en el
    navegador de Claude, que abre los archivos locales con los scripts apagados."""
    from html import escape as x
    m = lambda s: (f"{max(1, round(s))} s" if s < 60 else f"{round(s / 60)} min")  # noqa: E731
    ac = P.get("actual")
    h = f'<div class="t">{x(P.get("titulo") or "Tu reel")}</div>'
    if ac:
        pc = round(ac["pct"] * 100)
        eta = f'quedan ~{m(ac["eta"])}' if ac.get("eta") is not None else "calculando…"
        h += (f'<h1>{x(ac["fase"])}</h1><div class="bar"><div class="in" style="width:{pc}%"></div></div>'
              f'<div class="row"><span>{pc} %</span><span>{eta} · lleva {m(ac.get("lleva", 0))}</span></div>'
              f'<div class="det">{x(ac.get("detalle") or "")}</div>')
    else:
        h += f'<h1 class="ok">{x(P.get("mensaje") or "Listo")}</h1>'
    h += '<ul class="h">' + "".join(
        f'<li><span class="{"ok" if z.get("ok") else "er"}">{"✓" if z.get("ok") else "✕"}</span> {x(z["fase"])} · {m(z.get("dur", 0))}'
        + (f' · <span class="ya">{x(z["titulo"])}</span>' if z.get("titulo") else "") + "</li>"
        for z in list(reversed(P.get("hechas") or []))[:12]) + "</ul>"
    recarga = '<meta http-equiv="refresh" content="1">' if ac else '<meta http-equiv="refresh" content="3">'
    return (f'<!doctype html><html lang="es"><head><meta charset="utf-8">{recarga}<title>Progreso del reel</title>'
            f'<style>{CSS}</style></head><body><div class="w">{h}</div></body></html>')


def leer(ruta, defecto):
    try:
        with open(ruta, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return defecto


def escribir_estado(estado):
    os.makedirs(CARPETA, exist_ok=True)
    tmp_p = PAGINA + ".tmp"
    with open(tmp_p, "w", encoding="utf-8") as f:
        f.write(pagina(estado))
    os.replace(tmp_p, PAGINA)
    tmp = DATOS + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write("window.P = " + json.dumps(estado, ensure_ascii=False) + ";")
    os.replace(tmp, DATOS)


def estado_actual():
    try:
        with open(DATOS, encoding="utf-8") as f:
            return json.loads(f.read()[len("window.P = "):].rstrip(";"))
    except Exception:
        return {"hechas": []}


def duracion_video(trabajo):
    for n in ("cortado.mp4", "toma.mp4"):
        r = os.path.join(trabajo or "", n)
        if os.path.isfile(r):
            try:
                s = subprocess.run([FFPROBE, "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", r],
                                   capture_output=True, text=True).stdout
                return float(s.strip())
            except Exception:
                pass
    return 0.0


def clave(fase):
    f = fase.lower()
    for k in POR_DEFECTO:
        if k[:5] in f:
            return k
    return re.sub(r"[^a-z]", "", f)[:12] or "paso"


PUERTO = int(os.environ.get("CP_PROGRESO_PUERTO", "8799"))


def servir():
    """Mini servidor solo en este equipo (127.0.0.1) para la carpeta de la página: el navegador de Claude muestra los
    archivos locales como una copia fija, y por http se recarga sola cada segundo. Se queda en marcha entre pasos."""
    import socket
    with socket.socket() as so:
        so.settimeout(0.3)
        libre = so.connect_ex(("127.0.0.1", PUERTO)) != 0
    if libre:
        kw = {"stdout": subprocess.DEVNULL, "stderr": subprocess.DEVNULL, "stdin": subprocess.DEVNULL}
        if os.name == "nt":
            kw["creationflags"] = 0x00000008 | 0x00000200          # DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP
        else:
            kw["start_new_session"] = True
        subprocess.Popen([sys.executable, "-m", "http.server", str(PUERTO), "--bind", "127.0.0.1", "--directory", CARPETA], **kw)
        time.sleep(0.6)
    return f"http://127.0.0.1:{PUERTO}/progreso.html"


def abrir(sistema=False):
    """Por defecto NO abre el navegador de la persona: Claude abre la página en su propio navegador, al lado del chat
    (herramienta del navegador de Claude, «navigate» a la dirección file:// que se imprime). --sistema la abre en el
    navegador del equipo (solo si el de Claude no está disponible)."""
    escribir_estado(estado_actual())
    url = servir()
    if not sistema:
        print(f"Barra de progreso: {url}\n→ Claude: ábrela en TU navegador, al lado del chat (navigate a esa dirección),"
              " no en el navegador de la persona.")
        return 0
    if sys.platform == "darwin":
        subprocess.run(["open", url])
    elif os.name == "nt":
        os.startfile(url)  # noqa
    else:
        subprocess.run(["xdg-open", url])
    print(f"Barra de progreso: {url}")


def principal():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--fase", default="Trabajando")
    ap.add_argument("--titulo", default="")
    ap.add_argument("--trabajo", default="")
    ap.add_argument("--dur", type=float, default=0, help="segundos de vídeo (si no, se miden en --trabajo)")
    ap.add_argument("--abrir", action="store_true")
    ap.add_argument("--sistema", action="store_true", help="con --abrir: abrirla en el navegador del equipo")
    ap.add_argument("--fin", default=None)
    ap.add_argument("orden", nargs=argparse.REMAINDER)
    a = ap.parse_args()
    if a.abrir:
        return abrir(a.sistema)
    if a.fin is not None:
        e = estado_actual(); e.pop("actual", None); e["mensaje"] = a.fin or "Listo"; escribir_estado(e)
        return 0
    orden = a.orden[1:] if a.orden[:1] == ["--"] else a.orden
    if not orden:
        ap.error("falta el paso que hay que lanzar (después de --)")

    dur_v = a.dur or duracion_video(a.trabajo)
    k = clave(a.fase)
    tiempos = leer(TIEMPOS, {})
    previsto = (tiempos.get(k) or POR_DEFECTO.get(k, 1.0)) * max(dur_v, 10)
    e = estado_actual()
    e.pop("mensaje", None)
    e["titulo"] = a.titulo or e.get("titulo") or ""
    inicio = time.time()
    medido = {"pct": None, "detalle": ""}
    PCT = re.compile(r"(\d{1,3}(?:[.,]\d+)?)\s?%")
    FRAC = re.compile(r"\b(\d{1,5})\s?/\s?(\d{1,5})\b")
    TIME = re.compile(r"time=(\d+):(\d+):(\d+(?:\.\d+)?)")

    def pinta(fin=False):
        lleva = time.time() - inicio
        p_t = min(0.97, lleva / max(previsto, 1))
        p = medido["pct"] if medido["pct"] is not None else p_t
        if medido["pct"] is not None and p > 0.05:
            eta = lleva * (1 - p) / p
        else:
            eta = max(0.0, previsto - lleva) if previsto else None
        e["actual"] = {"fase": a.fase, "pct": 1.0 if fin else round(min(p, 0.99), 3), "eta": None if fin else eta,
                       "lleva": lleva, "detalle": medido["detalle"][:140]}
        escribir_estado(e)

    pinta()
    proc = subprocess.Popen(orden, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1,
                            encoding="utf-8", errors="replace")
    parar = threading.Event()

    def latido():
        while not parar.wait(1.0):
            pinta()
    threading.Thread(target=latido, daemon=True).start()
    for linea in proc.stdout:
        sys.stdout.write(linea); sys.stdout.flush()
        for trozo in re.split(r"\r", linea):
            t = trozo.strip()
            if not t:
                continue
            m = TIME.search(t)
            if m and dur_v:
                medido["pct"] = min(0.99, (int(m[1]) * 3600 + int(m[2]) * 60 + float(m[3])) / dur_v)
                continue
            m = PCT.search(t)
            if m and float(m[1].replace(",", ".")) <= 100:
                medido["pct"] = float(m[1].replace(",", ".")) / 100
            else:
                m = FRAC.search(t)
                if m and 0 < int(m[2]) <= 5000 and int(m[1]) <= int(m[2]):
                    medido["pct"] = max(medido["pct"] or 0, (int(m[1]) - 0.5) / int(m[2]))
            if t[:1] in "▶✓→⚠✋" or len(t) < 120:
                medido["detalle"] = t
    codigo = proc.wait()
    parar.set()
    lleva = time.time() - inicio
    if codigo == 0 and dur_v:
        viejo = tiempos.get(k)
        nuevo = lleva / max(dur_v, 10)
        tiempos[k] = round(nuevo if viejo is None else 0.6 * viejo + 0.4 * nuevo, 3)
        os.makedirs(CARPETA, exist_ok=True)
        with open(TIEMPOS, "w", encoding="utf-8") as f:
            json.dump(tiempos, f, indent=1)
    pinta(fin=True)
    e.pop("actual", None)
    e.setdefault("hechas", []).append({"fase": a.fase, "titulo": a.titulo, "dur": round(lleva, 1), "ok": codigo == 0})
    e["hechas"] = e["hechas"][-14:]
    e["mensaje"] = f"{a.fase}: listo" if codigo == 0 else f"{a.fase}: se paró (mira el chat)"
    escribir_estado(e)
    return codigo


if __name__ == "__main__":
    sys.exit(principal() or 0)
