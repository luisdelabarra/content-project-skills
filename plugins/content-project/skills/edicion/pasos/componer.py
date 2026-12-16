"""Paso 6b-7 · Cámara, montaje, sonido y máster → FINAL.

  · Cámara: zoom lento continuo + golpes suaves con curva en momentos clave, anclados en la cara.
    Perfil «dinamico»: además, cada empalme cambia de plano (abierto/cerrado), así el corte se nota menos.
  · Imagen: un toque de contraste y saturación (marca → imagen).
  · Capa de gráficos de HyperFrames encima.
  · Sonido: voz tratada, efectos propios en cada gráfico, música opcional bajo la voz y máster a −14 LUFS.

Uso:
  python pasos/componer.py --trabajo trabajo --marca <marca.json> --salida "../../03_finales/<reel>.mp4" [--musica ruta.mp3]
"""
import argparse
import json
import re
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import entorno  # noqa: E402,F401  (relanza con el Python de la skill)
import numpy as np  # noqa: E402
from util import SKILL, Parada, ejecutar, ff, herramienta, leer_json, guardar_json, sonda  # noqa: E402

GOLPE_SUBIDA, GOLPE_QUIETO, GOLPE_BAJADA = 0.45, 1.2, 0.6
SEPARACION = 3.5


def suave(x):
    """Curva lento-rápido-lento (0→1)."""
    x = np.clip(x, 0, 1)
    return x * x * x * (x * (x * 6 - 15) + 10)


def sonoridad(ruta):
    """Sonoridad integrada (I) y momentánea máxima (M) en LUFS, con el filtro ebur128 de ffmpeg."""
    r = subprocess.run([herramienta("ffmpeg"), "-nostats", "-i", ruta, "-af", "apad=pad_dur=0.4,ebur128",
                        "-f", "null", "-"], capture_output=True, text=True).stderr
    momentos = [float(m) for m in re.findall(r"M:\s*(-?[\d.]+)", r)]
    integ = re.findall(r"I:\s*(-?[\d.]+) LUFS", r)
    return {"I": float(integ[-1]) if integ else -23.0, "M": max(momentos) if momentos else -23.0}


def curva_punch(dur, fps, montaje, tramos, camara):
    """Cámara por defecto (references/3-animar.md, regla 5), con la curva de Fusion (Tamaño 1,25 → 1 en 24 fotogramas a
    30 fps; spline medido = cubic-bezier(0,12, 1,01, 0,55, 0,97)):
    - ZOOM OUT solo al empezar el reel y al volver de una animación a pantalla completa (arranca debajo de ella).
    - En cada CORTE entre dos tomas de la persona, el encuadre cambia POR CORTE, sin movimiento: si el plano venía
      abierto entra cerrado («cerca», 20-25 % como mucho) y si venía cerrado vuelve a su posición normal.
    - ZOOM IN (movimiento) en una palabra clave o justo antes de que entre una animación, nunca encima de ella; el
      siguiente corte devuelve el plano a su sitio (nunca un zoom out a la vista).
    El zoom se ancla en los ojos (los ojos no cambian de altura). La duración se adapta a la toma."""
    p = camara["punch"]
    n = int(round(dur * fps))
    tiempos = np.arange(n) / fps
    tope = float(montaje.get("zoom_tope", p.get("desde", 1.25)))
    desde = min(float(p.get("desde", 1.25)), tope)
    cerca = min(float(p.get("cerca", 1.15)), tope)
    corte_z = min(float(p.get("corte", 1.2)), tope, 1.25)
    a_, b_, c_, d_ = p.get("curva", [0.12, 1.01, 0.55, 0.97])
    base_d = float(p.get("fotogramas", 24)) / 30.0
    # los bloques de stocks (edición básica) tapan a la persona igual que una escena a pantalla completa
    graf = montaje.get("graficos", []) + [{"tipo": "stock", "completa": True, "ini": b0, "fin": b1}
                                          for b0, b1 in montaje.get("stock_bloques", [])]
    completa = lambda g: g.get("tipo") in ("escena", "lienzo") or g.get("completa")  # noqa: E731
    tapada = [(g["ini"], g["fin"]) for g in graf if completa(g) or g.get("tipo") == "dividida"]
    oculto = lambda t: any(i0 - 0.05 <= t < i1 for i0, i1 in tapada)  # noqa: E731
    ocupado = lambda t: any(g["ini"] - 0.2 <= t <= g["fin"] + 0.1 for g in graf)  # noqa: E731
    cortes_ = [tr["ini"] for tr in tramos[1:]]
    # al volver de una pantalla completa, el zoom out arranca DEBAJO de ella (en el corte que tapa, o 0,26 s antes)
    vuelta = [next((c for c in sorted(cortes_, reverse=True) if g["fin"] - 0.7 <= c <= g["fin"] - 0.1), g["fin"] - 0.26)
              for g in graf if completa(g)]
    cand = [(0.0, "vuelta")] + [(round(t, 3), "vuelta") for t in vuelta if 0 < t < dur - 0.4]
    cand += [(c, "corte") for c in cortes_ if not oculto(c) and not any(abs(c - v) < 0.05 for v in vuelta)]
    cand += [(t["ini"] - 0.1, "clave") for t in montaje["subtitulos"] if t.get("clave")]
    cand += [(g["ini"] - 0.75, "antes") for g in graf]                                   # antes de una animación
    cand += [(float(t), "relleno") for t in np.arange(0.25, dur, 0.25)]                  # para no pasar de 3 s
    cand = sorted((round(t, 3), k) for t, k in cand if 0 <= t < dur - 0.4
                  and (k in ("vuelta", "corte") or (not oculto(t) and not ocupado(t))))
    eventos, nivel, ultimo = [], 1.0, -99.0     # (t, desde, hasta, duración; 0 = por corte)
    for t, k in cand:
        hueco = t - ultimo
        sig_corte = next((c for c in cortes_ if c > t + 0.01), dur)
        if k == "vuelta":
            eventos.append((t, desde, 1.0, base_d)); nivel = 1.0; ultimo = t
        elif k == "corte" and hueco >= 0.3:
            zb = 1.0 if nivel > 1.0 + 1e-6 else corte_z
            eventos.append((t, zb, zb, 0.0)); nivel = zb; ultimo = t
        elif k in ("clave", "antes", "relleno") and sig_corte - t >= (0.6 if k == "relleno" else 0.9) and (
                k == "antes" and hueco >= 1.2 or k == "clave" and hueco >= 2.4 or k == "relleno" and hueco >= 2.5):
            zb = cerca if nivel <= 1.0 + 1e-6 else min(nivel + 0.06, tope)
            if zb > nivel + 0.02:
                eventos.append((t, nivel, zb, base_d)); nivel = zb; ultimo = t
    z = np.ones(n)
    golpes = []
    for i, (t0, za, zb, d0) in enumerate(eventos):
        m = tiempos >= t0
        if d0 <= 0:
            z[m] = zb
            continue
        tn = eventos[i + 1][0] if i + 1 < len(eventos) else dur + 1
        d = d0 * (1.25 if tn - t0 > 4 else 1.0)
        d = min(d, max(0.5, (tn - t0) * 0.6))
        z[m] = za + (zb - za) * bezier((tiempos[m] - t0) / d, a_, b_, c_, d_)
        golpes.append({"t": round(t0 + 0.25, 3), "escala": round(zb - za, 3), "dura": round(d, 2)})
    z = z * (1.0 + 0.02 * tiempos / max(dur, 1e-3))           # deriva lentísima, para que nunca esté quieta
    for im in montaje.get("impactos", []):
        t0 = im["t"]
        sube = suave((tiempos - t0) / 0.18)
        baja = 1 - 0.6 * suave((tiempos - (t0 + 0.4)) / 1.0)
        z = z + float(im.get("zoom", 0.12)) * np.clip(np.minimum(sube, baja), 0, 1) * (tiempos >= t0)
    return z, golpes


def curva_zoom(dur, fps, montaje, tramos, camara):
    if camara.get("punch"):
        return curva_punch(dur, fps, montaje, tramos, camara)
    n = int(round(dur * fps))
    tiempos = np.arange(n) / fps
    maximo = float(camara.get("max", 1.08))
    base = 1.0 + 0.04 * tiempos / max(dur, 1e-3)
    # gancho: el primer segundo entra un poco más cerca y se asienta
    if not camara.get("zoom_out_inicio"):
        base += 0.04 * (1 - suave(tiempos / 0.9))
    # planos alternos en los empalmes (perfil dinámico): el salto queda escondido en el corte
    escalon = np.zeros(n)
    if camara.get("perfil", "dinamico") == "dinamico":
        cerrado = False
        for tr in tramos[1:]:
            cerrado = not cerrado
            escalon[tiempos >= tr["ini"]] = 0.05 if cerrado else 0.0
    # golpes en palabras clave y gráficos fuertes
    golpes = montaje.get("golpes", "auto")
    if golpes == "auto":
        candidatos = [t["ini"] for t in montaje["subtitulos"] if t["clave"]]
        candidatos += [g["ini"] for g in montaje["graficos"] if g["tipo"] in ("titular", "cifra", "cta")]
        golpes, ultimo = [], -99
        for t in sorted(candidatos):
            if t - ultimo >= SEPARACION and t > 1.0:
                golpes.append({"t": t, "escala": 0.08 if len(golpes) % 2 == 0 else 0.06})
                ultimo = t
    # golpes a mano además de los automáticos (plan.json → "golpes_extra": [{"t": 1.9}] o [1.9]), p. ej. para que el
    # gancho no pase de 3 s sin un cambio visual
    for e in montaje.get("golpes_extra", []):
        t = float(e["t"] if isinstance(e, dict) else e)
        golpes.append({"t": t, "escala": float(e.get("escala", 0.06)) if isinstance(e, dict) else 0.06})
    golpes.sort(key=lambda g: g["t"])
    extra = np.zeros(n)
    for g in golpes:
        t0 = g["t"] - 0.25
        sube = suave((tiempos - t0) / GOLPE_SUBIDA)
        baja = 1 - suave((tiempos - (t0 + GOLPE_SUBIDA + GOLPE_QUIETO)) / GOLPE_BAJADA)
        extra = np.maximum(extra, g["escala"] * np.minimum(sube, baja))
    z = np.minimum(base + escalon + extra, maximo)
    # zoom out al arrancar (marca → camara.zoom_out_inicio): empieza muy cerca, sale MUY rápido y frena muy lento
    # (curva exponencial: ~75 % del recorrido en el primer 15 % del tiempo)
    zo = camara.get("zoom_out_inicio")
    if zo:
        desde, d_ = float(zo.get("desde", 1.35)), float(zo.get("duracion", 1.6))
        x = np.clip(tiempos / d_, 0, 1)
        p_ = (1 - np.power(2.0, -10 * x)) / (1 - 2 ** -10)
        z = z + (desde - 1.0) * (1 - p_)
        # el mismo zoom out cada vez que la persona vuelve a cámara después de una escena a pantalla completa
        for g in montaje.get("graficos", []) + [{"tipo": "escena", "ini": b0, "fin": b1} for b0, b1 in montaje.get("stock_bloques", [])]:
            # si justo después baja una pantalla dividida, manda la bajada (dos movimientos a la vez se ven torpes)
            sigue_div = any(h.get("tipo") == "dividida" and 0 <= h["ini"] - g["fin"] < 0.35 for h in montaje.get("graficos", []))
            if g.get("tipo") in ("escena", "lienzo") and not sigue_div:
                t0 = g["fin"] - 0.24
                x = np.clip((tiempos - t0) / d_, 0, 1)
                p_ = (1 - np.power(2.0, -10 * x)) / (1 - 2 ** -10)
                z = z + (desde - 1.0) * (1 - p_) * (tiempos >= t0)
    # impactos (gancho fuerte): golpe de zoom por encima del máximo, rápido al entrar y que se asienta en 1 s
    for im in montaje.get("impactos", []):
        t0 = im["t"]
        sube = suave((tiempos - t0) / 0.18)
        baja = 1 - 0.6 * suave((tiempos - (t0 + 0.4)) / 1.0)
        z = z + float(im.get("zoom", 0.12)) * np.clip(np.minimum(sube, baja), 0, 1) * (tiempos >= t0)
    return z, golpes


def temblor(n, fps, montaje):
    """Desplazamiento (dx, dy, giro) de cámara por fotograma: 0,45 s de temblor que se apaga en cada impacto."""
    dx, dy, rot = np.zeros(n), np.zeros(n), np.zeros(n)
    rnd = np.random.default_rng(7)
    for im in montaje.get("impactos", []):
        if not im.get("temblor", True):
            continue
        i0 = int(round(im["t"] * fps))
        largo = int(round(0.45 * fps))
        for k in range(largo):
            if 0 <= i0 + k < n:
                amp = 1 - k / largo
                dx[i0 + k] += rnd.uniform(-1, 1) * 24 * amp
                dy[i0 + k] += rnd.uniform(-1, 1) * 18 * amp
                rot[i0 + k] += rnd.uniform(-1, 1) * 0.9 * amp
    return dx, dy, rot


def bezier(x, a, b, c, d):
    """cubic-bezier(a, b, c, d) de CSS/GSAP aplicada a x (0→1), vectorizada. Misma curva que SUAVE en graficos.py."""
    x = np.clip(np.asarray(x, float), 0, 1)
    lo, hi = np.zeros_like(x), np.ones_like(x)
    X = lambda s_: ((1 - 3 * c + 3 * a) * s_ + (3 * c - 6 * a)) * s_ * s_ + 3 * a * s_  # noqa: E731
    Y = lambda s_: ((1 - 3 * d + 3 * b) * s_ + (3 * d - 6 * b)) * s_ * s_ + 3 * b * s_  # noqa: E731
    for _ in range(30):
        m = (lo + hi) / 2
        menor = X(m) < x
        lo, hi = np.where(menor, m, lo), np.where(menor, hi, m)
    return Y((lo + hi) / 2)


def bajada_dividida(n, fps, montaje):
    """Pantalla dividida (regla de estilo): desplazamiento vertical (px) de la persona por fotograma.
    Baja con el panel de graficos.py (0,55 s con SUAVE) y sube con él (0,4 s, power3.in); entre varias seguidas
    se queda abajo."""
    dv = montaje.get("dividida") or {}
    dy = float(dv.get("dy", 0))
    t = np.arange(n) / fps
    p = np.zeros(n)
    for g in montaje.get("graficos", []):
        if g.get("tipo") != "dividida" or not dy:
            continue
        a_, b_ = g["ini"], g["fin"]
        entra = np.ones(n) if g.get("viene") else bezier((t - a_) / 0.55, 0.22, 1, 0.36, 1)
        sale = np.ones(n) if g.get("sigue") else 1 - np.clip((t - (b_ - 0.4)) / 0.4, 0, 1) ** 3
        dentro = (t >= a_) & (t < b_)
        p = np.maximum(p, np.where(dentro, np.minimum(entra, sale), 0))
    return p * dy


def principal():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--trabajo", default="trabajo")
    ap.add_argument("--marca", default=os.path.join(SKILL, "marca", "base.json"))
    ap.add_argument("--salida", required=True)
    ap.add_argument("--musica", default=None)
    ap.add_argument("--sin-graficos", action="store_true")
    a = ap.parse_args()
    T = lambda *p: os.path.join(a.trabajo, *p)  # noqa: E731
    import cv2

    marca = leer_json(os.path.join(SKILL, "marca", "base.json"))
    for k, v in (leer_json(a.marca, {}) or {}).items():
        marca[k] = {**marca[k], **v} if isinstance(v, dict) and isinstance(marca.get(k), dict) else v
    montaje = leer_json(T("montaje.json"))
    tramos = (leer_json(T("tramos.json")) or {}).get("tramos", [])
    encuadre = leer_json(T("encuadre.json"))
    if not montaje or not encuadre:
        raise Parada("Falta montaje.json: lanza antes pasos/graficos.py.")
    info = sonda(T("cortado.mp4"))
    W, H, fps, dur = info["ancho"], info["alto"], info["fps"], info["duracion"]
    capa = T("capas", "graficos.webm")
    if not a.sin_graficos and not os.path.isfile(capa):
        raise Parada("Falta la capa de gráficos (trabajo/capas/graficos.webm).", ["Lanza pasos/graficos.py."])

    # ---------------------------------------------------------------- cámara
    z, golpes = curva_zoom(dur, fps, montaje, tramos, marca["camara"])
    tdx, tdy, trot = temblor(len(z), fps, montaje)
    bajada = bajada_dividida(len(z), fps, montaje)
    tdy = tdy + bajada
    cara = next((t["cara"] for t in encuadre["tramos"] if t.get("cara")), None)
    # ancla en los OJOS (~42 % de la caja de la cara): al cambiar el zoom, los ojos se quedan a la misma altura
    ax, ay = (cara[0] + cara[2] / 2, cara[1] + cara[3] * 0.42) if cara else (W / 2, H * 0.33)
    guardar_json(T("camara.json"), {"fps": fps, "zoom": [round(float(v), 4) for v in z[:: max(1, int(fps / 10))]],
                                    "paso": max(1, int(fps / 10)) / fps, "ancla": [ax, ay], "golpes": golpes,
                                    "bajada": [round(float(v), 1) for v in bajada[:: max(1, int(fps / 10))]]})

    # ---------------------------------------------------------------- sonido
    print("▶ sonido: voz, efectos y máster…", flush=True)
    voz = T("tmp", "voz.wav")
    os.makedirs(T("tmp"), exist_ok=True)
    os.makedirs(os.path.dirname(os.path.abspath(a.salida)), exist_ok=True)   # 03_finales/
    fuente_voz = T("cortado.wav") if os.path.isfile(T("cortado.wav")) else T("cortado.mp4")
    ff("-i", fuente_voz, "-vn", "-af",
       "highpass=f=75,equalizer=f=250:t=q:w=1:g=-2,equalizer=f=4500:t=q:w=1.2:g=2.5,"
       "acompressor=threshold=-20dB:ratio=3:attack=8:release=150:makeup=2,apad", "-t", f"{dur:.3f}",
       "-ar", 48000, "-ac", 2, voz)
    entradas, cadenas, k = ["-i", voz], [], 1
    sonidos = os.path.join(SKILL, "sonidos")
    if not os.path.isfile(os.path.join(sonidos, "whoosh.wav")):
        subprocess.run([sys.executable, os.path.join(sonidos, "generar.py")], check=True)
    if not os.path.isfile(os.path.join(sonidos, "ding.wav")):
        subprocess.run([sys.executable, os.path.join(sonidos, "generar.py")], check=True)
    # nivel de los efectos: fijo (−21 dB) o, si la marca dice «sonido.efectos_bajo_voz», tantos dB por debajo de la voz
    bajo_voz = (marca.get("sonido") or {}).get("efectos_bajo_voz")
    voz_lufs = sonoridad(voz)["I"] if bajo_voz is not None else None
    separacion = float((marca.get("sonido") or {}).get("separacion_efectos", 0))
    ultimo = -99.0
    for ev in sorted(montaje.get("eventos", []), key=lambda e: e["t"]):
        archivo = os.path.join(sonidos, f"{ev['tipo']}.wav")
        if not os.path.isfile(archivo):
            continue
        if ev["tipo"] != "subida":             # el riser es la entrada del efecto siguiente: no cuenta
            if ev["t"] - ultimo < separacion:  # como mucho un efecto cada «separacion_efectos» segundos
                continue
            ultimo = ev["t"]
        ganancia = -21.0
        if voz_lufs is not None:
            ganancia = (voz_lufs - float(bajo_voz)) - sonoridad(archivo)["M"]
        entradas += ["-i", archivo]
        retardo = int(max(0, ev["t"]) * 1000)
        cadenas.append(f"[{k}:a]volume={ganancia:.1f}dB,adelay={retardo}|{retardo},aformat=channel_layouts=stereo[e{k}]")
        k += 1
    mezcla = "[0:a]" + "".join(f"[e{i}]" for i in range(1, k))
    filtro = ";".join(cadenas + [f"{mezcla}amix=inputs={k}:normalize=0:duration=first[m]"]) if k > 1 else "[0:a]anull[m]"
    if a.musica:
        entradas += ["-stream_loop", "-1", "-i", a.musica]
        filtro += (f";[{k}:a]volume=-24dB,aformat=channel_layouts=stereo[mu];[mu][m]sidechaincompress=threshold=0.05:ratio=6:"
                   f"attack=20:release=400[mud];[m][mud]amix=inputs=2:normalize=0:duration=first[m2]")
        salida_mezcla = "[m2]"
    else:
        salida_mezcla = "[m]"
    pre = T("tmp", "mezcla.wav")
    ff(*entradas, "-filter_complex", filtro, "-map", salida_mezcla, "-t", f"{dur:.3f}", "-ar", 48000, pre)
    # máster en dos pasadas: medir y corregir
    medida = subprocess.run([herramienta("ffmpeg"), "-hide_banner", "-i", pre, "-af",
                             "loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"],
                            capture_output=True, text=True).stderr
    m = json.loads(medida[medida.rindex("{"): medida.rindex("}") + 1])
    final_audio = T("tmp", "master.wav")
    ff("-i", pre, "-af", f"loudnorm=I=-14:TP=-1.5:LRA=11:measured_I={m['input_i']}:measured_TP={m['input_tp']}:"
       f"measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true,"
       f"aresample=48000", final_audio)

    # ---------------------------------------------------------------- imagen: zoom fotograma a fotograma + capa encima
    print(f"▶ imagen: cámara ({len(golpes)} golpes) y gráficos…", flush=True)
    im = marca.get("imagen", {})
    look = f"eq=contrast={im.get('contraste', 1.0)}:saturation={im.get('saturacion', 1.0)}"
    lector = subprocess.Popen([herramienta("ffmpeg"), "-v", "error", "-i", T("cortado.mp4"), "-f", "rawvideo",
                               "-pix_fmt", "bgr24", "-"], stdout=subprocess.PIPE)
    cmd = [herramienta("ffmpeg"), "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}",
           "-r", f"{fps:.5f}", "-i", "-"]
    if not a.sin_graficos:
        cmd += ["-c:v", "libvpx-vp9", "-i", capa]
    # animaciones del banco (plan.json, tipo "banco"): cada una es una capa transparente que entra en su segundo
    bancos = [] if a.sin_graficos else montaje.get("banco", [])
    for b in bancos:
        if not os.path.isfile(T(b["archivo"])):
            raise Parada(f"Falta la capa de la animación del banco «{b['anim']}» ({b['archivo']}).", ["Lanza pasos/graficos.py."])
        cmd += ["-c:v", "libvpx-vp9", "-itsoffset", f"{b['ini']:.3f}", "-t", f"{b['fin'] - b['ini']:.3f}", "-i", T(b["archivo"])]
    # stocks (edición básica): cada hueco es un trozo del stock, a pantalla completa (recortado a 9:16), sin su sonido
    stocks = montaje.get("stocks", [])
    for h in stocks:
        if not os.path.isfile(h["archivo"]):
            raise Parada(f"Falta el stock {h['archivo']}.", ["Revisa trabajo/stocks.json y lanza pasos/stocks.py validar."])
        cmd += ["-ss", f"{h['desde']:.3f}", "-t", f"{h['fin'] - h['ini'] + 0.1:.3f}", "-i", h["archivo"]]
    n0 = (1 if a.sin_graficos else 2 + len(bancos))   # primera entrada de stock
    cmd += ["-i", final_audio]
    filtro_s = ""
    for i, h in enumerate(stocks):
        filtro_s += (f"[{n0 + i}:v]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},setsar=1,fps={fps:.5f},"
                     f"setpts=PTS-STARTPTS+{h['ini']:.3f}/TB[s{i}];[sb{i}][s{i}]overlay=0:0:eof_action=pass:"
                     f"enable='between(t,{h['ini']:.3f},{h['fin']:.3f})'[sb{i + 1}];")
    audio_i = n0 + len(stocks)
    if a.sin_graficos:
        cmd += ["-filter_complex", f"[0:v]{look}[sb0];{filtro_s}[sb{len(stocks)}]format=yuv420p[v]", "-map", "[v]", "-map", f"{audio_i}:a"]
    else:
        # orden de capas: persona → stocks → gráficos y subtítulos → animaciones del banco
        filtro_v = f"[0:v]{look}[sb0];{filtro_s}[1:v]format=yuva420p[g];[sb{len(stocks)}][g]overlay=0:0:eof_action=pass"
        for i in range(len(bancos)):
            # "escala" (p. ej. 0.8) y "y" (px; negativo = más arriba) del plan: tamaño y altura de la animación del banco
            es_, dy_ = float(bancos[i].get("escala", 1) or 1), int(bancos[i].get("y", 0) or 0)
            esc_ = f",scale=iw*{es_:.3f}:-2" if abs(es_ - 1) > 1e-3 else ""
            filtro_v += (f"[v{i}];[{2 + i}:v]format=yuva420p{esc_},setpts=PTS-STARTPTS+{bancos[i]['ini']:.3f}/TB[k{i}];"
                         f"[v{i}][k{i}]overlay=(W-w)/2:(H-h)/2+({dy_}):eof_action=pass:enable='between(t,{bancos[i]['ini']:.3f},{bancos[i]['fin']:.3f})'")
        cmd += ["-filter_complex", filtro_v + ",format=yuv420p[v]", "-map", "[v]", "-map", f"{audio_i}:a"]
    cmd += ["-c:v", "libx264", "-preset", "medium", "-crf", "17", "-profile:v", "high", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "320k", "-movflags", "+faststart", "-shortest", a.salida]
    escritor = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    tam = W * H * 3
    i = 0
    while True:
        crudo = lector.stdout.read(tam)
        if len(crudo) < tam:
            break
        img = np.frombuffer(crudo, np.uint8).reshape(H, W, 3)
        zi = float(z[min(i, len(z) - 1)])
        j = min(i, len(tdx) - 1)
        if zi > 1.0005 or tdx[j] or tdy[j] or trot[j]:
            M = cv2.getRotationMatrix2D((ax, ay), float(trot[j]), zi).astype(np.float32)
            M[0, 2] += float(tdx[j])
            M[1, 2] += float(tdy[j])
            img = cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
        escritor.stdin.write(img.tobytes())
        i += 1
    escritor.stdin.close()
    lector.wait()
    if escritor.wait() != 0:
        raise Parada("ffmpeg ha fallado al montar el vídeo final.")
    print(f"✓ {a.salida} · {i} fotogramas · siguiente: pasos/controles.py")


if __name__ == "__main__":
    ejecutar(principal)
