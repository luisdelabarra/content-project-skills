"""Control · «Ver» cómo suena cada empalme.

Claude no puede oír: este paso dibuja el espectrograma (frecuencias en vertical, tiempo en horizontal) de los
0,8 s que rodean cada empalme del vídeo cortado, con el corte marcado, y mide lo que suele sonar mal:
  · voz cortada: hay voz justo en el punto de corte;
  · agudos en el corte: un golpe de agudos (> 4 kHz) justo en el corte, más fuerte que lo que lo rodea
    (un chasquido, o una «s» final recortada);
  · sin respiro: la voz de antes y la de después quedan pegadas (< 0,02 s);
  · pausa larga: más de 0,5 s de silencio alrededor del corte.

Uso:
  python3 pasos/espectros.py --trabajo trabajo
Deja trabajo/hojas/empalmes.jpg (en rojo, los sospechosos) y trabajo/empalmes.json. Sale con código 3 si hay
sospechosos: MIRA la hoja, y si de verdad suena mal, corrige ese bloque en cortes.json (o --antes/--despues) y repite.
Si al mirarlo está bien: --aceptar "3.21,12.04" (segundos del cortado).
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import entorno  # noqa: E402,F401  (relanza con el Python de la skill)
import numpy as np  # noqa: E402
from util import Parada, audio_mono, ejecutar, guardar_json, leer_json  # noqa: E402

SR = 16000
VENTANA = 0.4          # segundos a cada lado del corte


def espectrograma(x, n=512, paso=64):
    if len(x) < n:
        x = np.pad(x, (0, n - len(x)))
    marcos = np.lib.stride_tricks.sliding_window_view(x, n)[::paso] * np.hanning(n)
    return 20 * np.log10(np.abs(np.fft.rfft(marcos, axis=1)) + 1e-6)   # (tiempo, frecuencia)


def ascii_hoja(txt):
    """La fuente de OpenCV solo dibuja ASCII: «s» → "s", sin ¿¡ ni tildes."""
    import unicodedata
    txt = txt.replace("«", '"').replace("»", '"').replace("¿", "").replace("¡", "")
    return unicodedata.normalize("NFKD", txt).encode("ascii", "ignore").decode()


def principal():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--trabajo", default="trabajo")
    ap.add_argument("--aceptar", default="")
    a = ap.parse_args()
    T = lambda *p: os.path.join(a.trabajo, *p)  # noqa: E731
    import cv2

    tramos = (leer_json(T("tramos.json")) or {}).get("tramos")
    if not tramos:
        raise Parada("Falta trabajo/tramos.json: lanza antes pasos/cortar.py.")
    fuente = T("cortado.wav") if os.path.isfile(T("cortado.wav")) else T("cortado16k.wav")
    x = audio_mono(fuente, SR)
    rms = lambda s: 20 * np.log10(np.sqrt(np.mean(s ** 2)) + 1e-9) if len(s) else -120  # noqa: E731
    paso = int(0.01 * SR)
    niveles = np.array([rms(x[i:i + paso]) for i in range(0, len(x) - paso, paso)])
    # el ruido de sala se mide en la toma entera (el cortado casi no tiene silencios)
    if os.path.isfile(T("audio16k.wav")):
        toma = audio_mono(T("audio16k.wav"), SR)
        nt = np.array([rms(toma[i:i + paso]) for i in range(0, len(toma) - paso, paso)])
        fondo = float(np.percentile(nt, 15))
    else:
        fondo = float(np.percentile(niveles, 5))
    voz = fondo + 8
    aceptados = [float(s) for s in a.aceptar.split(",") if s.strip()]
    previos = leer_json(T("empalmes.json"), {}).get("aceptados", [])
    aceptados += previos

    fichas, imagenes = [], []
    for k, tr in enumerate(tramos[1:], 1):
        t = tr["ini"]
        i = int(t * SR)
        trozo = x[max(0, i - int(VENTANA * SR)): i + int(VENTANA * SR)]
        avisos = []
        en_corte = rms(x[max(0, i - int(0.005 * SR)): i + int(0.005 * SR)])
        if en_corte > voz:
            avisos.append(f"voz en el corte ({en_corte:.0f} dB)")
        # agudos en el corte frente a su alrededor
        S = espectrograma(trozo)
        f_corte = len(S) * min(1.0, VENTANA * SR / max(1, len(trozo)))
        agudos = S[:, int(S.shape[1] * 0.5):].mean(axis=1)        # > 4 kHz
        c0 = int(f_corte)
        # un chasquido es un golpe CORTO: más fuerte que lo de antes y que lo de después a la vez
        # (una «s» o una «ch» también tiene agudos, pero dura y sigue después del corte)
        cerca = agudos[max(0, c0 - 2): c0 + 3]
        lado_a, lado_b = agudos[max(0, c0 - 14): max(0, c0 - 4)], agudos[c0 + 5: c0 + 15]
        if len(cerca) and len(lado_a) and len(lado_b):
            sobre = cerca.max() - max(np.median(lado_a), np.median(lado_b))
            if sobre > 10:
                avisos.append(f"agudos en el corte (+{sobre:.0f} dB): ¿«s» recortada o chasquido?")
        # respiro alrededor del corte
        antes = niveles[max(0, int(t / 0.01) - 50): int(t / 0.01)]
        despues = niveles[int(t / 0.01): int(t / 0.01) + 50]
        sil_antes = next((j for j, v in enumerate(antes[::-1]) if v > voz), len(antes)) * 0.01
        sil_despues = next((j for j, v in enumerate(despues) if v > voz), len(despues)) * 0.01
        hueco = sil_antes + sil_despues
        if hueco < 0.02:
            avisos.append(f"sin respiro ({hueco:.2f} s)")
        if hueco > 0.5:
            avisos.append(f"pausa larga ({hueco:.2f} s)")
        if any(abs(t - s) < 0.3 for s in aceptados):
            avisos = []
        fichas.append({"n": k, "segundo": round(t, 2), "toma": tr.get("toma_ini"), "respiro": round(hueco, 2), "avisos": avisos})

        # imagen: espectrograma con el corte marcado
        img = S.T[::-1]
        img = np.clip((img - (img.max() - 70)) / 70, 0, 1)
        img = cv2.applyColorMap((img * 255).astype(np.uint8), cv2.COLORMAP_MAGMA)
        img = cv2.resize(img, (320, 180), interpolation=cv2.INTER_AREA)
        xc = int(320 * f_corte / len(S))
        cv2.line(img, (xc, 0), (xc, 179), (255, 255, 255), 1)
        color = (40, 40, 230) if avisos else (90, 200, 90)
        cv2.rectangle(img, (0, 0), (319, 179), color, 4 if avisos else 2)
        cv2.putText(img, f"#{k}  {t:.2f}s", (8, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 1, cv2.LINE_AA)
        if avisos:
            cv2.putText(img, ascii_hoja(avisos[0])[:34], (8, 170), cv2.FONT_HERSHEY_SIMPLEX, 0.42, (255, 255, 255), 1, cv2.LINE_AA)
        imagenes.append(img)

    columnas = 4
    filas = [imagenes[i:i + columnas] for i in range(0, len(imagenes), columnas)]
    if filas:
        filas[-1] += [np.zeros_like(imagenes[0])] * (columnas - len(filas[-1]))
        os.makedirs(T("hojas"), exist_ok=True)
        cv2.imwrite(T("hojas", "empalmes.jpg"), np.vstack([np.hstack(f) for f in filas]))
    guardar_json(T("empalmes.json"), {"empalmes": fichas, "aceptados": aceptados})
    malos = [f for f in fichas if f["avisos"]]
    print(f"✓ {len(fichas)} empalmes dibujados → {os.path.abspath(T('hojas', 'empalmes.jpg'))} (míralo)")
    if malos:
        raise Parada(f"{len(malos)} empalmes sospechosos (en rojo en la hoja).",
                     [f"#{f['n']} en {f['segundo']:.2f} s del cortado (toma {f['toma']:.2f} s): {'; '.join(f['avisos'])}"
                      for f in malos] + ["Míralos en la hoja. Si suenan mal, corrige cortes.json y repite cortar.py; "
                                         "si están bien, --aceptar con sus segundos."])


if __name__ == "__main__":
    ejecutar(principal)
