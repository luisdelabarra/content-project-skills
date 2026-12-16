"""Paso 2 (Cortar) · Repeticiones escondidas: escuchar cada frase que se queda por separado.

Whisper, cuando oye la toma entera, mezcla dos intentos seguidos de la misma frase en una sola frase que parece normal
(«el problema no es que el editor no tiene el editor»). Si cada trozo que se queda se transcribe SOLO, sale su texto
de verdad y se ven los restos de tomas repetidas.

Dos pasos:
  1) python3 pasos/islas.py --trabajo trabajo --preparar
     → trabajo/islas.wav (cada tramo de tramos.json separado por 2 s de silencio) y trabajo/islas.json
  2) python3 pasos/transcribir.py --audio trabajo/islas.wav --salida trabajo/palabras-islas.json --literal --vocab "<…>"
  3) python3 pasos/islas.py --trabajo trabajo --revisar
     → el texto de cada tramo y los sospechosos. Sale con código 3 si encuentra alguno.

Un tramo es sospechoso si:
  · empieza igual que un tramo posterior (mismas 2-4 primeras palabras): es un intento anterior;
  · es una palabra o fragmento suelto (1-2 palabras) justo antes de otro tramo que empieza igual;
  · su texto repite 4 palabras seguidas de un tramo cercano.
Regla: en una cadena de intentos se queda SOLO el último bloque continuo; nunca se pega una palabra de un intento
anterior a la última toma. Si un sospechoso es una frase real y completa (repetición a propósito), acéptalo con
--aceptar N (número de tramo).
"""
import argparse
import os
import sys
import wave

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import entorno  # noqa: E402,F401  (relanza con el Python de la skill)
import numpy as np  # noqa: E402
from util import Parada, audio_mono, ejecutar, guardar_json, leer_json, normaliza  # noqa: E402

SR = 16000
INICIO, HUECO = 1.0, 2.0


def preparar(T):
    tramos = (leer_json(T("tramos.json")) or {}).get("tramos")
    if not tramos:
        raise Parada("Falta trabajo/tramos.json.", ["Lanza antes pasos/cortar.py."])
    x = audio_mono(T("audio16k.wav"), SR)
    partes, mapa, t = [np.zeros(int(INICIO * SR), np.float32)], [], INICIO
    for n, tr in enumerate(tramos, 1):
        trozo = x[int(tr["toma_ini"] * SR): int(tr["toma_fin"] * SR)]
        partes += [trozo, np.zeros(int(HUECO * SR), np.float32)]
        mapa.append({"n": n, "ini": round(t, 3), "fin": round(t + len(trozo) / SR, 3),
                     "toma_ini": tr["toma_ini"], "toma_fin": tr["toma_fin"]})
        t += len(trozo) / SR + HUECO
    pcm = (np.clip(np.concatenate(partes), -1, 1) * 32767).astype("<i2")
    with wave.open(T("islas.wav"), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())
    guardar_json(T("islas.json"), {"islas": mapa})
    print(f"✓ {T('islas.wav')} · {len(mapa)} tramos")
    print(f"  Siguiente: transcribir.py --audio {T('islas.wav')} --salida {T('palabras-islas.json')} --literal")


def revisar(T, aceptados):
    mapa = (leer_json(T("islas.json")) or {}).get("islas")
    palabras = (leer_json(T("palabras-islas.json")) or {}).get("palabras")
    if not mapa or palabras is None:
        raise Parada("Faltan islas.json o palabras-islas.json.", ["Haz antes --preparar y la transcripción."])
    for isla in mapa:
        isla["palabras"] = []
    for w in palabras:            # cada palabra va a la isla donde empieza (o a la más cercana)
        isla = min(mapa, key=lambda i: 0 if i["ini"] - 0.15 <= w["ini"] <= i["fin"] + 0.15
                   else min(abs(w["ini"] - i["ini"]), abs(w["ini"] - i["fin"])))
        isla["palabras"].append(w["w"])
    norm = [[normaliza(p) for p in i["palabras"] if normaliza(p)] for i in mapa]
    sospechosos = []
    for k, isla in enumerate(mapa):
        a = norm[k]
        if not a:
            sospechosos.append((isla, "no se entiende ninguna palabra (¿ruido o respiración?)"))
            continue
        for j in range(k + 1, min(len(mapa), k + 4)):
            b = norm[j]
            if not b:
                continue
            n = min(len(a), len(b), 4)
            if n >= 2 and a[:n] == b[:n]:
                sospechosos.append((isla, f"empieza igual que el tramo {j + 1}: es un intento anterior"))
                break
            if len(a) <= 2 and b[: len(a)] == a:
                sospechosos.append((isla, f"palabra suelta que se repite al empezar el tramo {j + 1}"))
                break
            grams = {tuple(b[i:i + 4]) for i in range(len(b) - 3)}
            if any(tuple(a[i:i + 4]) in grams for i in range(len(a) - 3)):
                sospechosos.append((isla, f"repite 4 palabras seguidas del tramo {j + 1}"))
                break
    print("Texto de cada tramo (lo que suena de verdad):")
    for isla in mapa:
        print(f"  {isla['n']:>3} · toma {isla['toma_ini']:7.2f}-{isla['toma_fin']:7.2f} · {' '.join(isla['palabras'])}")
    sospechosos = [s for s in sospechosos if s[0]["n"] not in aceptados]
    guardar_json(T("islas-revision.json"), {"tramos": [{k: i[k] for k in ("n", "toma_ini", "toma_fin", "palabras")}
                                                       for i in mapa],
                                            "sospechosos": [{"n": i["n"], "motivo": m} for i, m in sospechosos]})
    if sospechosos:
        raise Parada("Hay tramos que parecen restos de tomas repetidas.",
                     [f"tramo {i['n']} (toma {i['toma_ini']:.2f}-{i['toma_fin']:.2f}): {m}" for i, m in sospechosos] +
                     ["Quítalos en cortes.json («quedar»: false o quitar_inicio/quitar_final) y vuelve a cortar.",
                      "Si es una repetición a propósito y la frase está completa: --aceptar N."])
    print("✓ Sin restos de tomas repetidas.")


def principal():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--trabajo", default="trabajo")
    modo = ap.add_mutually_exclusive_group(required=True)
    modo.add_argument("--preparar", action="store_true")
    modo.add_argument("--revisar", action="store_true")
    ap.add_argument("--aceptar", type=int, nargs="*", default=[], help="tramos revisados que sí se quedan")
    a = ap.parse_args()
    T = lambda *p: os.path.join(a.trabajo, *p)  # noqa: E731
    preparar(T) if a.preparar else revisar(T, set(a.aceptar))


if __name__ == "__main__":
    ejecutar(principal)
