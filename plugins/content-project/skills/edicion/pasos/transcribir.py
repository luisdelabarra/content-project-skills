"""Paso 3a · Transcribir con tiempos por palabra (faster-whisper).

Dos modos:
  normal   → texto limpio, para subtítulos.
  --literal → intenta conservar muletillas, repeticiones y frases a medias, para decidir los cortes.

Uso:
  python pasos/transcribir.py --audio trabajo/audio16k.wav --salida trabajo/palabras-normal.json
  python pasos/transcribir.py --audio trabajo/audio16k.wav --salida trabajo/palabras-literal.json --literal
Opciones: --modelo <carpeta o nombre> (por defecto large-v3-turbo, o la variable CP_WHISPER), --idioma es,
--vocab "Claude, Instagram, <tu marca>", --gpu (en Mac con Apple silicon usa la GPU: ~30 % más rápido, pero es experimental;
si falla vuelve sola a la CPU. También con la variable CP_WHISPER_GPU=1).
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import entorno  # noqa: E402,F401  (relanza con el Python de la skill)
import numpy as np  # noqa: E402
from util import Parada, audio_mono, ejecutar, energia_db, guardar_json  # noqa: E402

# Frase de arranque para el modo literal: le enseña al modelo que aquí SÍ se escriben las dudas.
ARRANQUE_LITERAL = ("Eh, bueno, o sea, este... Mmm, a ver, a ver. Lo que, lo que quiero decir es que, eh, "
                    "pues eso, ¿no? Vale, vale.")


def principal():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--audio", required=True)
    ap.add_argument("--salida", required=True)
    ap.add_argument("--literal", action="store_true")
    ap.add_argument("--modelo", default=os.environ.get("CP_WHISPER", "large-v3-turbo"))
    ap.add_argument("--idioma", default="es")
    ap.add_argument("--vocab", default="")
    ap.add_argument("--hilos", type=int, default=0)
    ap.add_argument("--gpu", action="store_true", default=os.environ.get("CP_WHISPER_GPU") == "1")
    ap.add_argument("--max-trozo", type=float, default=15.0, help="segundos máximos por trozo")
    a = ap.parse_args()

    try:
        from faster_whisper import WhisperModel
    except ImportError:
        raise Parada("Falta faster-whisper.", ["pip install faster-whisper (lo comprueba pasos/equipo.py)."])

    import platform
    dispositivo, tipo = "cpu", "int8"
    try:
        import ctranslate2
        if ctranslate2.get_cuda_device_count() > 0:
            dispositivo, tipo = "cuda", "float16"
    except Exception:
        pass
    if a.gpu and dispositivo == "cpu" and sys.platform == "darwin" and platform.machine() == "arm64":
        dispositivo, tipo = "mps", "int8_float16"
    print(f"▶ transcribiendo ({'literal' if a.literal else 'normal'}) con {a.modelo} en {dispositivo} · {platform.machine()}…",
          flush=True)

    def cargar(disp, tp):
        return WhisperModel(a.modelo, device=disp, compute_type=tp, cpu_threads=a.hilos or os.cpu_count() or 4)
    try:
        modelo = cargar(dispositivo, tipo)
    except Exception as e:
        if dispositivo == "cpu":
            raise
        print(f"  ⚠ la GPU ha fallado ({str(e)[:80]}); sigo en la CPU", flush=True)
        dispositivo, tipo = "cpu", "int8"
        modelo = cargar(dispositivo, tipo)

    pista = a.vocab.strip()
    if a.literal:
        pista = (ARRANQUE_LITERAL + (" " + pista if pista else "")).strip()

    # Whisper tiende a «saltarse» las frases repetidas cuando ve el audio entero (cree que ya las escribió).
    # Por eso el audio se trocea en las pausas y cada trozo se transcribe por separado.
    sr = 16000
    muestras = audio_mono(a.audio, sr)
    trozos = trocear(muestras, sr, a.max_trozo)
    palabras = []
    for k, (i0, i1) in enumerate(trozos, 1):
        print(f"  trozo {k}/{len(trozos)} · {i0:.1f}-{i1:.1f} s", flush=True)
        opciones = dict(language=a.idioma, word_timestamps=True, beam_size=5, initial_prompt=pista or None,
                        condition_on_previous_text=False, vad_filter=False, temperature=0.0)
        audio = muestras[int(i0 * sr): int(i1 * sr)]
        try:
            segmentos = list(modelo.transcribe(audio, **opciones)[0])
        except Exception as e:
            if dispositivo == "cpu":
                raise
            print(f"  ⚠ la GPU ha fallado ({str(e)[:80]}); sigo en la CPU", flush=True)
            dispositivo, tipo = "cpu", "int8"
            modelo = cargar(dispositivo, tipo)
            segmentos = list(modelo.transcribe(audio, **opciones)[0])
        for s in segmentos:
            for w in s.words or []:
                t = w.word.strip()
                if t:
                    palabras.append({"w": t, "ini": round(w.start + i0, 3), "fin": round(min(w.end + i0, i1), 3),
                                     "p": round(w.probability, 3)})
    guardar_json(a.salida, {"idioma": a.idioma, "modo": "literal" if a.literal else "normal",
                            "duracion": round(len(muestras) / sr, 3), "palabras": palabras})
    print(f"✓ {len(palabras)} palabras → {a.salida}")


def trocear(muestras, sr, maximo):
    """Trozos de audio que empiezan y acaban en una pausa, de `maximo` segundos como mucho."""
    db = energia_db(muestras, sr, 0.02)
    paso = 0.02
    total = len(muestras) / sr
    umbral = max(np.percentile(db, 20) + 6, -50)  # silencio relativo al ruido de fondo de esta toma
    silencio = db < umbral
    # centros de pausas de al menos 0,25 s
    pausas, ini = [], None
    for j, s in enumerate(silencio):
        if s and ini is None:
            ini = j
        elif not s and ini is not None:
            if (j - ini) * paso >= 0.25:
                pausas.append((ini + j) / 2 * paso)
            ini = None
    cortes, actual = [0.0], 0.0
    while total - actual > maximo:
        candidatas = [p for p in pausas if actual + 4 < p <= actual + maximo]
        siguiente = candidatas[-1] if candidatas else actual + maximo
        cortes.append(siguiente)
        actual = siguiente
    cortes.append(total)
    return list(zip(cortes[:-1], cortes[1:]))


if __name__ == "__main__":
    ejecutar(principal)
