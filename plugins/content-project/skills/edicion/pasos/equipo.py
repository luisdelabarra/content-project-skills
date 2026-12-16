"""Paso 1 · Comprobar (e instalar) lo que necesita la skill.

Uso:
  python3 pasos/equipo.py              → informe de lo que hay y lo que falta (sale con 0 si está listo, 3 si no)
  python3 pasos/equipo.py --instalar   → crea el entorno de la skill e instala lo que falte (pide permiso antes)

La skill trabaja con su propio entorno de Python (por defecto ~/.edicion-reels-cp/venv; otra carpeta con la variable
CP_VENV), creado con un Python 3.10 o más nuevo del equipo. Así no depende del Python del sistema, que en Mac suele
ser viejo y no deja instalar librerías. Este script funciona con cualquier Python 3: no necesita librerías.
Instala también puppeteer-core en pasos/node_modules (para las animaciones del banco).
Lo que no instala: ffmpeg, Node y Google Chrome (Mac: brew install ffmpeg node · Windows: winget install Gyan.FFmpeg OpenJS.NodeJS.LTS). HyperFrames se usa con npx. El modelo de Whisper
se descarga la primera vez que se transcribe (~1,6 GB), salvo que se indique uno con --modelo o CP_WHISPER.
"""
import argparse
import glob
import json
import os
import shutil
import subprocess
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(AQUI)
sys.path.insert(0, AQUI)
os.environ["CP_SIN_RELANZAR"] = "1"          # este script no se relanza: inspecciona el entorno desde fuera
import entorno  # noqa: E402

PAQUETES = {"numpy": "numpy", "cv2": "opencv-python-headless<5", "faster_whisper": "faster-whisper"}


def chrome():
    """Ruta de Google Chrome (o Chromium), o None."""
    for c in (os.environ.get("CHROME_PATH"), "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
              "/Applications/Chromium.app/Contents/MacOS/Chromium",
              r"C:\Program Files\Google\Chrome\Application\chrome.exe",
              r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
              os.path.join(os.environ.get("LOCALAPPDATA", ""), "Google", "Chrome", "Application", "chrome.exe"),
              "/usr/bin/google-chrome", "/usr/bin/chromium"):
        if c and os.path.isfile(c):
            return c
    return None


def version(cmd):
    try:
        # Windows: npx y npm son npx.cmd y npm.cmd; sin la ruta completa, subprocess no los encuentra.
        cmd = [shutil.which(cmd[0]) or cmd[0], *cmd[1:]]
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
        return (r.stdout or r.stderr).strip().splitlines()[0] if r.returncode == 0 else None
    except Exception:
        return None


def version_python(ruta):
    """(mayor, menor) de un ejecutable de Python, o None."""
    v = version([ruta, "-c", "import sys; print('%d.%d' % sys.version_info[:2])"])
    try:
        return tuple(int(x) for x in v.split(".")) if v else None
    except ValueError:
        return None


def python_valido():
    """El Python 3.10+ que haya en el equipo para crear el entorno (preferido: el más nuevo hasta 3.12)."""
    candidatos = []
    for nombre in ("python3.13", "python3.12", "python3.11", "python3.10", "python3"):
        if shutil.which(nombre):
            candidatos.append(shutil.which(nombre))
    for carpeta in ("/opt/homebrew/bin", "/usr/local/bin", "/Library/Frameworks/Python.framework/Versions/*/bin"):
        candidatos += sorted(glob.glob(os.path.join(carpeta, "python3.1[0-9]")), reverse=True)
    if os.name == "nt":                                   # Windows: el lanzador «py» y las instalaciones normales
        r = subprocess.run(["py", "-3", "-c", "import sys; print(sys.executable)"], capture_output=True, text=True) \
            if shutil.which("py") else None
        if r and r.returncode == 0:
            candidatos.append(r.stdout.strip())
        candidatos += sorted(glob.glob(os.path.expandvars(r"%LOCALAPPDATA%\Programs\Python\Python31*\python.exe")),
                             reverse=True)
        candidatos.append(shutil.which("python") or "")
    candidatos = [c for c in candidatos if c]
    # No el más nuevo a ciegas: en un Python recién salido (3.14, 3.15…) faltan ruedas de av/ctranslate2 y pip intenta
    # compilarlas y falla. Primero el más nuevo hasta 3.12, luego hasta 3.13, y solo si no hay otro, el que haya.
    def orden(v):
        return (v <= entorno.VERSION_PREFERIDA, v <= (3, 13), v)
    mejor = None
    for c in dict.fromkeys(candidatos):
        v = version_python(c)
        if v and v >= entorno.VERSION_MINIMA and (mejor is None or orden(v) > orden(mejor[1])):
            mejor = (c, v)
    return mejor[0] if mejor else None


def informe():
    datos, faltan = {"entorno": entorno.VENV}, []
    py = entorno.PYTHON if os.path.isfile(entorno.PYTHON) else None
    if not py:
        faltan.append(f"entorno de la skill en {entorno.VENV}")
    else:
        v = version_python(py)
        datos["python"] = ".".join(map(str, v)) if v else "?"
        if not v or v < entorno.VERSION_MINIMA:
            faltan.append("entorno con Python 3.10 o más nuevo (bórralo y repite --instalar)")
        # cada librería en su propio proceso: OpenCV y faster-whisper traen copias distintas de las librerías de
        # vídeo de macOS y, cargadas juntas, llenan la terminal de avisos «objc … implemented in both».
        for mod, pip in PAQUETES.items():
            r = subprocess.run([py, "-c", f"import {mod}; print(getattr({mod}, '__version__', 'ok'))"],
                               capture_output=True, text=True)
            if r.returncode != 0:
                faltan.append(f"pip:{pip}")
                continue
            datos[mod] = r.stdout.strip().splitlines()[-1]
            if mod == "cv2":
                r = subprocess.run([py, "-c", "import cv2, os; print(os.path.isfile(os.path.join("
                                    "cv2.data.haarcascades, 'haarcascade_frontalface_default.xml')))"],
                                   capture_output=True, text=True)
                if "True" not in r.stdout:
                    faltan.append(f"pip:{pip} (la versión instalada no trae el detector de caras)")
    for prog in ("ffmpeg", "ffprobe", "node", "npx"):
        datos[prog] = version([prog, "-version" if prog.startswith("ff") else "--version"]) if shutil.which(prog) else None
        if not datos[prog]:
            faltan.append(prog)
    if datos.get("ffmpeg"):
        cods = subprocess.run(["ffmpeg", "-hide_banner", "-codecs"], capture_output=True, text=True).stdout
        if "libvpx-vp9" not in cods:
            faltan.append("ffmpeg con libvpx (para leer la capa transparente de gráficos)")
    if shutil.which("npx"):
        datos["hyperframes"] = version(["npx", "-y", "hyperframes@latest", "--version"])
        if not datos["hyperframes"]:
            faltan.append("HyperFrames (npx hyperframes)")
    # animaciones del banco (tipo "banco"): se pintan con Chrome a través de puppeteer-core
    datos["puppeteer-core"] = os.path.isdir(os.path.join(AQUI, "node_modules", "puppeteer-core"))
    if not datos["puppeteer-core"]:
        faltan.append("puppeteer-core (para las animaciones del banco: se instala con --instalar)")
    datos["chrome"] = chrome()
    if not datos["chrome"]:
        faltan.append("Google Chrome (para las animaciones del banco: instálalo desde google.com/chrome)")
    modelo = os.environ.get("CP_WHISPER")
    if not modelo:
        datos["whisper"] = "se descargará la primera vez (~1,6 GB)"
    elif os.path.isfile(os.path.join(os.path.expanduser(modelo), "model.bin")):
        datos["whisper"] = modelo
    else:
        datos["whisper"] = f"CP_WHISPER apunta a {modelo}, pero ahí no hay model.bin"
        faltan.append("modelo de Whisper de CP_WHISPER")
    if py and not os.path.isfile(os.path.join(SKILL, "sonidos", "whoosh.wav")):
        subprocess.run([py, os.path.join(SKILL, "sonidos", "generar.py")])
    datos["faltan"] = faltan
    datos["listo"] = not faltan
    return datos


def instalar():
    if not os.path.isfile(entorno.PYTHON):
        base = python_valido()
        if not base:
            print("✋ No hay ningún Python 3.10 o más nuevo en este equipo. Mac: brew install python@3.12 · "
                  "Windows: winget install Python.Python.3.12", file=sys.stderr)
            return
        print(f"▶ creando el entorno de la skill en {entorno.VENV} con {base}", flush=True)
        subprocess.run([base, "-m", "venv", entorno.VENV], check=True)
        subprocess.run([entorno.PYTHON, "-m", "pip", "install", "-q", "--upgrade", "pip"], check=False)
    print("▶ instalando librerías: " + ", ".join(PAQUETES.values()), flush=True)
    subprocess.run([entorno.PYTHON, "-m", "pip", "install", "-q", "-r", os.path.join(SKILL, "requirements.txt")],
                   check=False)
    if shutil.which("npm") and not os.path.isdir(os.path.join(AQUI, "node_modules", "puppeteer-core")):
        print("▶ instalando puppeteer-core (pinta las animaciones del banco con Chrome)", flush=True)
        subprocess.run([shutil.which("npm"), "install", "--silent", "--no-audit", "--no-fund", "--prefix", AQUI, "puppeteer-core"],
                       check=False, shell=(os.name == "nt"))
    otros = [p for p in ("ffmpeg", "node") if not shutil.which(p)]
    if otros:
        if os.name == "nt":
            ids = {"ffmpeg": "Gyan.FFmpeg", "node": "OpenJS.NodeJS.LTS"}
            print("Esto no lo instala la skill. En Windows: winget install " + " ".join(ids[p] for p in otros) +
                  " (después cierra y vuelve a abrir Claude)")
        else:
            print("Esto no lo instala la skill. En Mac con Homebrew: brew install " + " ".join(otros))


def principal():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--instalar", action="store_true")
    a = ap.parse_args()
    if a.instalar:
        instalar()
    datos = informe()
    print(json.dumps(datos, ensure_ascii=False, indent=1))
    print("✓ Equipo listo" if datos["listo"] else f"✗ Falta: {', '.join(datos['faltan'])}")
    sys.exit(0 if datos["listo"] else 3)


if __name__ == "__main__":
    principal()
