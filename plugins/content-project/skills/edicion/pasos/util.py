"""Funciones compartidas por los pasos de edicion-reels-alumnos.

Todo lo que toca vídeo o audio pasa por ffmpeg/ffprobe. Los errores que la persona
o Claude deben corregir se lanzan como `Parada` y el script sale con código 3.
"""
import json
import os
import shutil
import subprocess
import sys

import numpy as np

SKILL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CODIGO_PARADA = 3


class Parada(Exception):
    """Un control ha fallado: hay que corregir algo antes de seguir."""

    def __init__(self, motivo, que_hacer=None):
        super().__init__(motivo)
        self.motivo = motivo
        self.que_hacer = que_hacer or []


def ejecutar(principal):
    """Envuelve el main de cada paso: imprime las paradas de forma legible."""
    try:
        principal()
    except Parada as p:
        print(f"\n✋ PARADA: {p.motivo}", file=sys.stderr)
        for linea in p.que_hacer:
            print(f"   → {linea}", file=sys.stderr)
        sys.exit(CODIGO_PARADA)


def herramienta(nombre):
    ruta = shutil.which(nombre)
    if not ruta:
        raise Parada(f"No encuentro «{nombre}» en este equipo.", ["Lanza pasos/equipo.py para ver qué falta."])
    return ruta


def ff(*args, capturar=False):
    """Lanza ffmpeg en silencio. Devuelve stdout (bytes) si capturar=True."""
    cmd = [herramienta("ffmpeg"), "-hide_banner", "-v", "error", "-y", *map(str, args)]
    r = subprocess.run(cmd, capture_output=True)
    if r.returncode != 0:
        raise Parada("ffmpeg ha fallado.", [r.stderr.decode(errors="replace")[-600:]])
    return r.stdout if capturar else None


def sonda(ruta):
    """Datos básicos de un vídeo: ancho, alto, fps, duración, si tiene audio."""
    r = subprocess.run([herramienta("ffprobe"), "-v", "error", "-show_entries",
                        "stream=codec_type,width,height,avg_frame_rate,r_frame_rate:format=duration",
                        "-of", "json", ruta], capture_output=True, text=True)
    if r.returncode != 0:
        raise Parada(f"No puedo leer {ruta}.")
    d = json.loads(r.stdout)
    v = next((s for s in d["streams"] if s["codec_type"] == "video"), None)
    a = any(s["codec_type"] == "audio" for s in d["streams"])
    fps = 0.0
    if v:
        num, _, den = (v.get("avg_frame_rate") or v.get("r_frame_rate") or "0/1").partition("/")
        fps = float(num) / float(den or 1) if float(den or 1) else 0.0
    return {"ancho": int(v["width"]) if v else 0, "alto": int(v["height"]) if v else 0, "fps": fps,
            "duracion": float(d["format"].get("duration", 0)), "audio": a}


def leer_json(ruta, defecto=None):
    if not os.path.isfile(ruta):
        return defecto
    with open(ruta, encoding="utf-8") as f:
        return json.load(f)


def guardar_json(ruta, datos):
    os.makedirs(os.path.dirname(os.path.abspath(ruta)), exist_ok=True)
    with open(ruta, "w", encoding="utf-8") as f:
        json.dump(datos, f, ensure_ascii=False, indent=1)


def audio_mono(ruta, sr=16000, ini=None, fin=None):
    """Audio como array float32 mono."""
    args = []
    if ini is not None:
        args += ["-ss", f"{ini:.3f}"]
    if fin is not None:
        args += ["-to", f"{fin:.3f}"]
    crudo = ff(*args, "-i", ruta, "-ac", 1, "-ar", sr, "-f", "f32le", "-", capturar=True)
    return np.frombuffer(crudo, dtype=np.float32)


def energia_db(muestras, sr=16000, ventana=0.01):
    """Energía (dBFS) en ventanas de `ventana` segundos."""
    n = max(1, int(sr * ventana))
    m = len(muestras) // n
    if m == 0:
        return np.array([-120.0])
    bloques = muestras[: m * n].reshape(m, n)
    rms = np.sqrt(np.mean(bloques ** 2, axis=1) + 1e-12)
    return 20 * np.log10(rms + 1e-12)


def normaliza(palabra):
    """Palabra en minúsculas, sin tildes ni puntuación (para comparar)."""
    import unicodedata
    p = unicodedata.normalize("NFD", palabra.lower())
    p = "".join(c for c in p if unicodedata.category(c) != "Mn")
    return "".join(c for c in p if c.isalnum())
