"""Paso 2 · Preparar las tomas: vertical 1080×1920, encuadre en la cara, volumen igualado y unidas en orden.

Uso:
  python pasos/preparar.py --tomas "../../01_crudos/toma1.mov" ["../../01_crudos/toma2.mov" …] --trabajo trabajo
Opciones:
  --fps N        fps de salida (por defecto: «fps» de --marca o, si no tiene, los de la primera toma, máx. 60)
  --marca RUTA   tu marca.json
  --aire 0.18    dónde queda la parte de arriba de la cabeza, en fracción de la altura (0 = sin reencuadre)
  --girar 90     forzar un giro si la toma viene tumbada sin decirlo
  --color auto   corrección suave de exposición: estira negros y blancos y lleva la cara a un brillo normal
                 (no = dejar el color como viene; úsalo si la toma ya está etalonada o prefieres tu look)

Deja en trabajo/: toma.mp4, audio16k.wav, encuadre.json (cara y origen de cada tramo) y hojas/encuadre.jpg.
"""
import argparse
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import entorno  # noqa: E402,F401  (relanza con el Python de la skill)
import numpy as np  # noqa: E402
from util import Parada, ejecutar, ff, guardar_json, herramienta, sonda  # noqa: E402

ANCHO, ALTO = 1080, 1920
LUT_HDR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "luts", "hlg-a-rec709.cube")


def paso_hdr(ruta, lut):
    """Vídeo HDR (iPhone graba en HLG por defecto) → color normal (Rec.709) antes de todo lo demás.
    HLG: con un LUT 3D (el de la marca, `color.lut_hdr`, o el de la skill). PQ: conversión estándar con tonemap."""
    t = subprocess.run([herramienta("ffprobe"), "-v", "error", "-select_streams", "v:0", "-show_entries",
                        "stream=color_transfer", "-of", "csv=p=0", ruta], capture_output=True, text=True).stdout.strip().strip(",")
    if t == "arib-std-b67":
        if not os.path.isfile(lut):
            raise Parada(f"No encuentro el LUT para vídeo HDR: {lut}", ["Revisa «color.lut_hdr» en la marca."])
        f = os.path.abspath(lut).replace("\\", "/")
        if "'" in f:
            raise Parada("La ruta del LUT tiene un apóstrofo («'»).", ["Mueve el LUT a una carpeta sin apóstrofos."])
        return (f"scale=in_color_matrix=bt2020:in_range=tv:out_range=pc,format=gbrp16le,"
                f"lut3d=file='{f}':interp=tetrahedral,scale=out_color_matrix=bt709:in_range=pc:out_range=tv,"
                f"format=yuv420p,"), f"HDR (HLG) → color normal con el LUT {os.path.basename(lut)}"
    if t == "smpte2084":
        return ("zscale=t=linear:npl=203,format=gbrpf32le,zscale=p=bt709,tonemap=mobius:desat=0,"
                "zscale=t=bt709:m=bt709:r=tv,format=yuv420p,"), "HDR (PQ) → color normal"
    return "format=yuv420p,", ""


def giro(ruta):
    """Grados de giro que guarda la cámara en los metadatos (los móviles y algunas cámaras)."""
    r = subprocess.run([herramienta("ffprobe"), "-v", "error", "-select_streams", "v:0", "-show_streams", ruta],
                       capture_output=True, text=True).stdout
    m = re.search(r"rotation=(-?\d+)", r) or re.search(r"TAG:rotate=(-?\d+)", r)
    return int(m.group(1)) % 360 if m else 0


def tamano_visible(ruta):
    s = sonda(ruta)
    w, h = s["ancho"], s["alto"]
    if giro(ruta) in (90, 270):
        w, h = h, w
    return w, h, s


def ganancia_fija(ruta, objetivo):
    """dB que hay que sumar para que la toma suene a `objetivo` LUFS (máximo +15 dB)."""
    r = subprocess.run([herramienta("ffmpeg"), "-hide_banner", "-i", ruta, "-map", "0:a:0", "-af", "ebur128",
                        "-f", "null", "-"], capture_output=True, text=True).stderr
    m = re.findall(r"I:\s+(-?[\d.]+) LUFS", r)
    return max(-15.0, min(15.0, objetivo - float(m[-1]))) if m else 0.0


def caras(ruta, w, h, extra_filtro, n=14):
    """Caja mediana de la cara (x, y, ancho, alto) en píxeles de la imagen ya girada."""
    import cv2
    det = cv2.CascadeClassifier(os.path.join(cv2.data.haarcascades, "haarcascade_frontalface_default.xml"))
    dur = sonda(ruta)["duracion"]
    escala = 640 / max(w, h)
    pw, ph = int(w * escala) // 2 * 2, int(h * escala) // 2 * 2
    cajas = []
    for t in np.linspace(dur * 0.05, dur * 0.95, n):
        crudo = ff("-ss", f"{t:.2f}", "-i", ruta, "-frames:v", 1, "-vf", f"{extra_filtro}scale={pw}:{ph}",
                   "-f", "rawvideo", "-pix_fmt", "gray", "-", capturar=True)
        if len(crudo) < pw * ph:
            continue
        img = np.frombuffer(crudo[: pw * ph], np.uint8).reshape(ph, pw)
        enc = det.detectMultiScale(img, 1.1, 5, minSize=(int(pw * 0.08), int(pw * 0.08)))
        if len(enc):
            x, y, cw, chh = max(enc, key=lambda c: c[2] * c[3])
            cajas.append([x / escala, y / escala, cw / escala, chh / escala])
    if not cajas:
        return None
    return [float(v) for v in np.median(np.array(cajas), axis=0)]


def color_auto(ruta, encuadre, caja, n=8):
    """Filtro de ffmpeg para una corrección suave de exposición, medida en el plano ya encuadrado.

    1) Niveles: lleva el 0,5 % más oscuro hacia el negro y el 0,5 % más claro hacia el blanco, solo al 70 %
       (una toma plana gana contraste sin quemarse).
    2) Gamma: si la cara (o el centro, si no hay cara) queda por debajo de ~0,47 de brillo, se aclara (máx. +35 %);
       nunca se oscurece.
    3) Una pizca de saturación (+6 %).
    Devuelve ("", "") si la toma ya está bien expuesta."""
    dur = sonda(ruta)["duracion"]
    pw, ph = 270, 480
    lum, cara_lum = [], []
    for t in np.linspace(dur * 0.1, dur * 0.9, n):
        crudo = ff("-ss", f"{t:.2f}", "-i", ruta, "-frames:v", 1, "-vf", f"{encuadre},scale={pw}:{ph},format=gray",
                   "-f", "rawvideo", "-pix_fmt", "gray", "-", capturar=True)
        if len(crudo) < pw * ph:
            continue
        img = np.frombuffer(crudo[: pw * ph], np.uint8).reshape(ph, pw).astype(np.float32) / 255
        lum.append(img.ravel())
        if caja:
            e = pw / ANCHO
            x, y, w, h = [int(v * e) for v in caja]
            zona = img[max(0, y + h // 4): y + h * 3 // 4, max(0, x + w // 4): x + w * 3 // 4]
        else:
            zona = img[ph // 4: ph // 2, pw // 3: pw * 2 // 3]
        if zona.size:
            cara_lum.append(float(np.median(zona)))
    if not lum:
        return "", ""
    todo = np.concatenate(lum)
    bajo, alto = np.percentile(todo, 0.5), np.percentile(todo, 99.5)
    lo, hi = bajo * 0.7, 1 - (1 - alto) * 0.7
    cara_n = (float(np.median(cara_lum)) - lo) / max(0.2, hi - lo)
    cara_n = min(max(cara_n, 0.05), 0.95)
    objetivo = 0.47
    gamma = float(np.clip(np.log(cara_n) / np.log(objetivo), 1.0, 1.35))   # eq: salida = entrada^(1/gamma); solo aclara
    if lo < 0.02 and hi > 0.98 and abs(gamma - 1) < 0.05:
        return "", "color ya correcto"
    filtro = (f",colorlevels=rimin={lo:.3f}:gimin={lo:.3f}:bimin={lo:.3f}:rimax={hi:.3f}:gimax={hi:.3f}:bimax={hi:.3f}"
              f",eq=gamma={gamma:.3f}:saturation=1.06")
    return filtro, f"color: niveles {lo:.2f}-{hi:.2f}, gamma {gamma:.2f}"


def principal():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--tomas", nargs="+", required=True)
    ap.add_argument("--trabajo", default="trabajo")
    ap.add_argument("--fps", type=float, default=0)
    ap.add_argument("--aire", type=float, default=0.18)
    ap.add_argument("--girar", type=int, default=0)
    ap.add_argument("--color", choices=("auto", "no"), default="auto")
    ap.add_argument("--marca", default=None, help="tu marca.json: si tiene «fps», se usan esos fps de salida")
    a = ap.parse_args()
    if a.marca and not a.fps:
        from util import leer_json
        a.fps = float((leer_json(a.marca, {}) or {}).get("fps") or 0)
    lut = LUT_HDR
    if a.marca:
        from util import leer_json
        lut = ((leer_json(a.marca, {}) or {}).get("color") or {}).get("lut_hdr") or LUT_HDR
        if not os.path.isfile(lut):
            lut = LUT_HDR
    os.makedirs(os.path.join(a.trabajo, "tmp"), exist_ok=True)
    os.makedirs(os.path.join(a.trabajo, "hojas"), exist_ok=True)

    for t in a.tomas:
        if not os.path.isfile(t):
            raise Parada(f"No existe la toma {t}.")
    fps = a.fps or min(60.0, round(sonda(a.tomas[0])["fps"], 3))
    if fps <= 0:
        raise Parada("No puedo leer los fps de la primera toma.", ["Indícalos con --fps 30."])

    partes, mapa, cursor = [], [], 0.0
    for k, t in enumerate(a.tomas):
        w, h, s = tamano_visible(t)
        pre = {90: "transpose=1,", 180: "hflip,vflip,", 270: "transpose=2,"}.get(a.girar % 360, "")
        if a.girar % 180 == 90:
            w, h = h, w
        cara = caras(t, w, h, pre)
        # 1) recorte a 9:16 centrado en la cara (si la toma es horizontal o más ancha)
        cw, ch = w, h
        if w / h > ANCHO / ALTO:
            cw = int(h * ANCHO / ALTO) // 2 * 2
        else:
            ch = int(w * ALTO / ANCHO) // 2 * 2
        cx = (cara[0] + cara[2] / 2) if cara else w / 2
        x0 = int(min(max(cx - cw / 2, 0), w - cw))
        y0 = int((h - ch) / 2)
        # 2) reencuadre suave: subir o acercar para que la cabeza quede a `aire` de la parte de arriba (máx. 12 %)
        zoom = 1.0
        if cara and a.aire > 0:
            cabeza = cara[1] - cara[3] * 0.35          # el detector corta la frente: subimos un poco
            arriba = (cabeza - y0) / ch                # dónde queda ahora, en fracción
            if arriba > a.aire:
                zoom = min(1.12, 1 / max(0.5, 1 - (arriba - a.aire)))
                nw, nh = int(cw / zoom) // 2 * 2, int(ch / zoom) // 2 * 2
                x0 = int(min(max(cx - nw / 2, 0), w - nw))
                y0 = int(min(max(cabeza - a.aire * nh, 0), h - nh))
                cw, ch = nw, nh
        caja = None
        if cara:  # cara en coordenadas de la salida
            f = ANCHO / cw
            caja = [round((cara[0] - x0) * f), round((cara[1] - y0) * f), round(cara[2] * f), round(cara[3] * f)]
        # HDR primero (en 10 bits): con el LUT el color queda como el original; después todo va en 8 bits.
        hdr, nota_hdr = paso_hdr(t, lut)
        encuadre = f"{pre}{hdr}crop={cw}:{ch}:{x0}:{y0},scale={ANCHO}:{ALTO}:flags=lanczos"
        # el ajuste automático de color no se aplica encima del LUT (ya deja el color correcto)
        color, nota = color_auto(t, encuadre, caja) if a.color == "auto" and not nota_hdr else ("", nota_hdr)
        filtro = (f"{encuadre}{color},fps={fps},setsar=1,format=yuv420p,"
                  "setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709:range=tv")
        salida = os.path.join(a.trabajo, "tmp", f"parte{k:02d}.mp4")
        print(f"▶ toma {k + 1}/{len(a.tomas)} · {os.path.basename(t)} · {w}×{h} → recorte {cw}×{ch} en ({x0},{y0})"
              f"{' · zoom ' + format(zoom, '.2f') if zoom > 1 else ''}{' · ' + nota if nota else ''}", flush=True)
        # volumen: una sola ganancia fija por toma (nunca un normalizador dinámico: sube el ruido en las pausas
        # y engaña a la detección de silencios de los cortes)
        ganancia = ganancia_fija(t, -18.0)
        ff("-i", t, "-map", "0:v:0", "-map", "0:a:0", "-vf", filtro,
           "-af", f"volume={ganancia:.2f}dB,aresample=48000", "-ac", 2,
           "-c:v", "libx264", "-preset", "medium", "-crf", 16, "-color_primaries", "bt709", "-color_trc", "bt709",
           "-colorspace", "bt709", "-c:a", "pcm_s16le", salida)
        dur = sonda(salida)["duracion"]
        mapa.append({"toma": os.path.abspath(t), "ini": round(cursor, 3), "fin": round(cursor + dur, 3), "cara": caja,
                     "color": color.lstrip(",") or None})
        cursor += dur
        partes.append(salida)

    lista = os.path.join(a.trabajo, "tmp", "partes.txt")
    with open(lista, "w", encoding="utf-8") as f:
        for p in partes:
            f.write(f"file '{os.path.abspath(p)}'\n")
    toma = os.path.join(a.trabajo, "toma.mp4")
    ff("-f", "concat", "-safe", 0, "-i", lista, "-c:v", "copy", "-c:a", "aac", "-b:a", "320k", toma)
    ff("-i", toma, "-ac", 1, "-ar", 16000, os.path.join(a.trabajo, "audio16k.wav"))
    guardar_json(os.path.join(a.trabajo, "encuadre.json"), {"ancho": ANCHO, "alto": ALTO, "fps": fps, "tramos": mapa})
    ff("-i", toma, "-vf", f"fps=8/{max(cursor, 1):.2f},scale=270:480,tile=8x1", "-frames:v", 1,
       os.path.join(a.trabajo, "hojas", "encuadre.jpg"))
    print(f"✓ {toma} · {cursor:.1f} s a {fps:g} fps · mira trabajo/hojas/encuadre.jpg")
    if any(m["cara"] is None for m in mapa):
        print("⚠ En alguna toma no encontré la cara: revisa el encuadre en la hoja.")


if __name__ == "__main__":
    ejecutar(principal)
