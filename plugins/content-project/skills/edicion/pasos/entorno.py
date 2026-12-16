"""Elige el Python de la skill antes de cargar nada más.

La skill vive en su propio entorno (por defecto ~/.edicion-reels-cp/venv, o la carpeta de la variable CP_VENV) para no
depender del Python del sistema, que en Mac suele ser viejo (y en Windows puede no estar) y no deja instalar librerías. Cada paso importa este
módulo lo primero: si no se está ejecutando ya con ese entorno y el entorno existe, se relanza con él, con los mismos
argumentos. Así basta con escribir `python3 pasos/<paso>.py …` (en Windows, `py pasos\\<paso>.py …`) en cualquier equipo.
"""
import os
import sys

VENV = os.path.expanduser(os.environ.get("CP_VENV", "~/.edicion-reels-cp/venv"))
PYTHON = os.path.join(VENV, "Scripts", "python.exe") if os.name == "nt" else os.path.join(VENV, "bin", "python")
VERSION_MINIMA = (3, 10)
VERSION_PREFERIDA = (3, 12)   # la más nueva con ruedas para todo (faster-whisper → av, ctranslate2)

# Windows abre la consola en cp1252 y los mensajes llevan ▶ ✓ ✗ →: sin esto, el primer print revienta.
os.environ.setdefault("PYTHONUTF8", "1")
os.environ.setdefault("PYTHONIOENCODING", "utf-8")
for _flujo in (sys.stdout, sys.stderr):
    try:
        _flujo.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass


def en_el_entorno():
    return os.path.realpath(sys.prefix) == os.path.realpath(VENV)


def relanzar():
    """Relanza el script actual con el Python del entorno si existe y no lo estamos usando ya."""
    if en_el_entorno() or os.environ.get("CP_SIN_RELANZAR"):
        return
    if os.path.isfile(PYTHON):
        os.environ["CP_SIN_RELANZAR"] = "1"      # evita bucles si algo va mal
        if os.name == "nt":                      # en Windows execv no sustituye el proceso: se lanza y se espera
            import subprocess
            sys.exit(subprocess.call([PYTHON, *sys.argv]))
        os.execv(PYTHON, [PYTHON, *sys.argv])
    if sys.version_info < VERSION_MINIMA:
        print(f"✋ PARADA: este Python es {sys.version.split()[0]} y la skill necesita 3.10 o más, y no existe su "
              f"entorno en {VENV}.\n   → Lanza pasos/equipo.py --instalar.", file=sys.stderr)
        sys.exit(3)


relanzar()
