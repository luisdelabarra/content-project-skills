#!/usr/bin/env python3
"""
analizar_animacion.py — mide una animación de referencia fotograma por fotograma
y devuelve su curva de velocidad (easing) lista para HyperFrames / GSAP.

Paso 1 — imágenes para ubicar el elemento (rejilla con coordenadas):
    python3 analizar_animacion.py clip.mp4 --out resultados/ --solo-imagenes

Paso 2a — seguir un elemento (recomendado):
    python3 analizar_animacion.py clip.mp4 --roi 380,450,100,60 --out resultados/
    (x,y,ancho,alto del elemento en el ÚLTIMO fotograma; cambia con --roi-fotograma N)

Paso 2b — modo automático (solo si el elemento aparece sobre un fondo quieto):
    python3 analizar_animacion.py clip.mp4 --out resultados/ --fondo first

Comparar una réplica con la referencia:
    python3 analizar_animacion.py replica.mp4 --out r2/ --comparar resultados/analisis.json

Salida en --out:
    analisis.json   valores por fotograma + mejor curva GSAP y cubic-bezier por propiedad
    curvas.png      gráfico de progreso y velocidad de cada propiedad
    hoja.png        hoja de contacto (cuadrícula de fotogramas)
    estela.png      todos los fotogramas superpuestos (trayectoria en una imagen)
    rejilla.png     fotograma con coordenadas para elegir el --roi

Requisitos: python3, numpy, opencv-python, matplotlib (scipy opcional).
"""
import argparse
import json
import math
import os
import sys

import cv2
import numpy as np


# ---------------------------------------------------------------- easings GSAP
def ease_fns():
    f = {}
    f["none"] = lambda t: t
    for n in (1, 2, 3, 4):
        k = n + 1
        f[f"power{n}.in"] = (lambda k: lambda t: t ** k)(k)
        f[f"power{n}.out"] = (lambda k: lambda t: 1 - (1 - t) ** k)(k)
        f[f"power{n}.inOut"] = (lambda k: lambda t: np.where(
            t < 0.5, (2 * t) ** k / 2, 1 - (2 * (1 - t)) ** k / 2))(k)
    f["sine.in"] = lambda t: 1 - np.cos(t * math.pi / 2)
    f["sine.out"] = lambda t: np.sin(t * math.pi / 2)
    f["sine.inOut"] = lambda t: -(np.cos(math.pi * t) - 1) / 2
    f["expo.in"] = lambda t: np.where(t == 0, 0, 2 ** (10 * t - 10))
    f["expo.out"] = lambda t: np.where(t == 1, 1, 1 - 2 ** (-10 * t))
    f["expo.inOut"] = lambda t: np.where(
        t < 0.5, 2 ** (20 * t - 10) / 2, (2 - 2 ** (-20 * t + 10)) / 2)
    f["circ.out"] = lambda t: np.sqrt(np.clip(1 - (t - 1) ** 2, 0, 1))
    f["circ.in"] = lambda t: 1 - np.sqrt(np.clip(1 - t ** 2, 0, 1))
    for s in (1.0, 1.7, 2.5, 3.5):
        f[f"back.out({s})"] = (lambda s: lambda t: 1 + (s + 1) * (t - 1) ** 3 + s * (t - 1) ** 2)(s)
        f[f"back.in({s})"] = (lambda s: lambda t: (s + 1) * t ** 3 - s * t ** 2)(s)
    for a, p in ((1, 0.3), (1, 0.5), (1.2, 0.4)):
        def el(t, a=a, p=p):
            s = p / (2 * math.pi) * math.asin(1 / a)
            return np.where((t == 0) | (t == 1), t,
                            a * 2 ** (-10 * t) * np.sin((t - s) * (2 * math.pi) / p) + 1)
        f[f"elastic.out({a},{p})"] = el

    def bounce(t):
        t = np.asarray(t, dtype=float)
        n1, d1 = 7.5625, 2.75
        out = np.empty_like(t)
        for i, x in np.ndenumerate(t):
            if x < 1 / d1:
                out[i] = n1 * x * x
            elif x < 2 / d1:
                x -= 1.5 / d1; out[i] = n1 * x * x + 0.75
            elif x < 2.5 / d1:
                x -= 2.25 / d1; out[i] = n1 * x * x + 0.9375
            else:
                x -= 2.625 / d1; out[i] = n1 * x * x + 0.984375
        return out
    f["bounce.out"] = bounce
    return f


EASES = ease_fns()


def cubic_bezier(x1, y1, x2, y2, t):
    """y(t_x) para una curva cubic-bezier CSS evaluada en x = t."""
    t = np.asarray(t, dtype=float)
    u = t.copy()
    for _ in range(12):  # Newton para hallar u tal que bx(u)=t
        bx = 3 * (1 - u) ** 2 * u * x1 + 3 * (1 - u) * u ** 2 * x2 + u ** 3 - t
        dbx = 3 * (1 - u) ** 2 * x1 + 6 * (1 - u) * u * (x2 - x1) + 3 * u ** 2 * (1 - x2)
        dbx = np.where(np.abs(dbx) < 1e-6, 1e-6, dbx)
        u = np.clip(u - bx / dbx, 0, 1)
    return 3 * (1 - u) ** 2 * u * y1 + 3 * (1 - u) * u ** 2 * y2 + u ** 3


def fit_bezier(t, y):
    best = (1e9, None)
    grid = np.linspace(0, 1, 11)
    ygrid = np.linspace(-0.5, 1.8, 24)
    for x1 in grid:
        for x2 in grid:
            for y1 in ygrid[::2]:
                for y2 in ygrid[::2]:
                    e = np.mean((cubic_bezier(x1, y1, x2, y2, t) - y) ** 2)
                    if e < best[0]:
                        best = (e, [x1, y1, x2, y2])
    p = np.array(best[1], dtype=float)
    step = np.array([0.05, 0.1, 0.05, 0.1])
    for _ in range(60):  # refinamiento local
        improved = False
        for i in range(4):
            for d in (-1, 1):
                q = p.copy(); q[i] += d * step[i]
                q[0] = np.clip(q[0], 0, 1); q[2] = np.clip(q[2], 0, 1)
                e = np.mean((cubic_bezier(*q, t) - y) ** 2)
                if e < best[0]:
                    best = (e, q.tolist()); p = q; improved = True
        if not improved:
            step /= 2
            if step.max() < 1e-3:
                break
    try:  # pulido final con scipy si está instalado
        from scipy.optimize import minimize
        starts = [best[1], [0.215, 0.61, 0.355, 1.0], [0.25, 0.1, 0.25, 1.0], [0.34, 1.56, 0.64, 1.0]]
        for st in starts:
            res = minimize(lambda q: np.mean((cubic_bezier(np.clip(q[0], 0, 1), q[1], np.clip(q[2], 0, 1), q[3], t) - y) ** 2),
                           st, method="Nelder-Mead", options={"xatol": 1e-4, "fatol": 1e-8, "maxiter": 2000})
            if res.fun < best[0]:
                q = res.x
                best = (float(res.fun), [float(np.clip(q[0], 0, 1)), float(q[1]), float(np.clip(q[2], 0, 1)), float(q[3])])
    except ImportError:
        pass
    return [round(v, 3) for v in best[1]], float(best[0])


# ---------------------------------------------------------------- medición
def read_frames(path):
    cap = cv2.VideoCapture(path)
    if not cap.isOpened():
        sys.exit(f"No se pudo abrir {path}")
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    frames = []
    while True:
        ok, fr = cap.read()
        if not ok:
            break
        frames.append(fr)
    cap.release()
    if len(frames) < 3:
        sys.exit("El clip tiene muy pocos fotogramas.")
    return frames, fps


def measure_diff(frames, ref_mode, thresh):
    """Modo automático: lo que difiere del fondo de referencia es el elemento."""
    ref = frames[0] if ref_mode == "first" else frames[-1]
    if ref_mode == "median":
        ref = np.median(np.stack(frames[:: max(1, len(frames) // 15)]), axis=0).astype(np.uint8)
    refg = cv2.GaussianBlur(cv2.cvtColor(ref, cv2.COLOR_BGR2GRAY), (5, 5), 0)
    rows = []
    for fr in frames:
        g = cv2.GaussianBlur(cv2.cvtColor(fr, cv2.COLOR_BGR2GRAY), (5, 5), 0)
        d = cv2.absdiff(g, refg)
        mask = (d > thresh).astype(np.uint8)
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
        area = int(mask.sum())
        if area < 30:
            rows.append(None)
            continue
        ys, xs = np.nonzero(mask)
        x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max()
        rows.append({
            "x": float(xs.mean()), "y": float(ys.mean()),
            "ancho": float(x1 - x0), "alto": float(y1 - y0),
            "area": float(area), "intensidad": float(d[mask > 0].mean()),
            "rotacion": float(cv2.minAreaRect(np.column_stack([xs, ys]).astype(np.float32))[2]),
        })
    return rows


def measure_roi(frames, roi, roi_frame):
    """Sigue un elemento con template matching multi-escala desde un ROI
    marcado en el fotograma roi_frame (por defecto el último, donde el elemento ya está quieto)."""
    x, y, w, h = roi
    tmpl = cv2.cvtColor(frames[roi_frame][y:y + h, x:x + w], cv2.COLOR_BGR2GRAY)
    tstd = float(tmpl.std()) or 1.0
    rows = []
    scales = np.round(np.concatenate([np.linspace(0.2, 0.9, 15), np.linspace(0.92, 1.08, 9),
                                      np.linspace(1.1, 2.5, 15)]), 3)
    prev_s = 1.0
    for fr in frames:
        g = cv2.cvtColor(fr, cv2.COLOR_BGR2GRAY)
        cands = []
        for s in scales:
            tw, th = int(round(w * s)), int(round(h * s))
            if tw < 8 or th < 8 or tw >= g.shape[1] or th >= g.shape[0]:
                continue
            t = cv2.resize(tmpl, (tw, th), interpolation=cv2.INTER_AREA if s < 1 else cv2.INTER_LINEAR)
            r = cv2.matchTemplate(g, t, cv2.TM_CCOEFF_NORMED)
            _, mv, _, ml = cv2.minMaxLoc(r)
            cands.append((mv, s, ml, tw, th, r))
        if not cands:
            rows.append(None)
            continue
        top = max(c[0] for c in cands)
        # entre las escalas casi igual de buenas, quedarse con la más cercana a la anterior (evita saltos)
        near = [c for c in cands if c[0] >= top - 0.01]
        mv, s, ml, tw, th, r = min(near, key=lambda c: abs(c[1] - prev_s))
        best = (mv, None)
        if mv >= 0.3:
            # posición subpíxel con ajuste parabólico
            mx, my = ml
            dx = dy = 0.0
            if 0 < mx < r.shape[1] - 1:
                l, c0, rr = r[my, mx - 1], r[my, mx], r[my, mx + 1]
                den = l - 2 * c0 + rr
                dx = 0.5 * (l - rr) / den if den != 0 else 0.0
            if 0 < my < r.shape[0] - 1:
                u, c0, d = r[my - 1, mx], r[my, mx], r[my + 1, mx]
                den = u - 2 * c0 + d
                dy = 0.5 * (u - d) / den if den != 0 else 0.0
            best = (mv, ((mx + dx, my + dy), s, tw, th))
            prev_s = s
        (mx, my), s, tw, th = best[1]
        ix, iy = int(round(mx)), int(round(my))
        patch = g[iy:iy + th, ix:ix + tw]
        rows.append({
            "x": mx + tw / 2, "y": my + th / 2, "ancho": float(tw), "alto": float(th),
            "escala": float(s), "confianza": float(best[0]),
            "opacidad_aprox": float(min(patch.std() / tstd, 1.5)),
        })
    return rows


def segment(values, min_span):
    """Tramo donde ocurre el movimiento: desde que se aleja del valor inicial
    hasta que llega y se queda en el valor final (tolerancia 1.5% del recorrido)."""
    v = np.asarray(values, dtype=float)
    span = v.max() - v.min()
    if span < min_span:
        return None
    tol = span * 0.015
    away = np.nonzero(np.abs(v - v[0]) > tol)[0]
    notdone = np.nonzero(np.abs(v - v[-1]) > tol)[0]
    if len(away) == 0:
        return None
    a = max(int(away[0]) - 1, 0)
    b = int(notdone[-1]) + 1 if len(notdone) else len(v) - 1
    if b <= a:  # pulso: vuelve al valor inicial
        b = int(away[-1]) + 1
    return a, min(b, len(v) - 1)


MIN_SPAN = {"x": 0.02, "y": 0.02, "ancho": 0.02, "alto": 0.02,  # fracción de la pantalla
            "escala": 0.04, "opacidad_aprox": 0.15, "rotacion": 3.0,
            "area": 0.0, "intensidad": 8.0}


def analyze_property(name, vals, fps, dims):
    w, h = dims
    ms = MIN_SPAN.get(name, 0.0)
    if name in ("x", "ancho"):
        ms *= w
    elif name in ("y", "alto"):
        ms *= h
    elif name == "area":
        ms = 0.002 * w * h
    seg = segment(vals, ms)
    if seg is None:
        return None
    a, b = seg
    if b - a < 3:
        return None
    full = np.asarray(vals, dtype=float)
    v = full[a:b + 1]
    start = float(np.median(full[max(0, a - 2):a + 1]))
    end = float(np.median(full[-3:]))
    t_all = None
    if abs(end - start) < (full.max() - full.min()) * 0.15:
        # sube y vuelve (pulso): normalizar contra el extremo
        peak = v[np.argmax(np.abs(v - start))]
        prog = (v - start) / (peak - start)
        kind = "pulso (va y vuelve)"
        t = np.linspace(0, 1, len(prog))
        scores = []
        for n, fn in EASES.items():
            try:
                scores.append((float(np.mean((np.asarray(fn(t), dtype=float) - prog) ** 2)), n, b))
            except Exception:
                pass
        scores.sort()
    else:
        kind = "transición"
        # ajuste conjunto de curva + duración: las colas de los ease.out son asintóticas,
        # así que el fin del movimiento se estima probando duraciones, no con un umbral.
        tail = full[a:]
        frames_idx = np.arange(len(tail))
        scores = []
        for n, fn in EASES.items():
            best = None
            for dur in range(3, len(tail)):
                tt = np.clip(frames_idx / dur, 0, 1)
                try:
                    model = start + (end - start) * np.asarray(fn(tt), dtype=float)
                except Exception:
                    break
                e = float(np.mean(((model - tail) / (end - start)) ** 2))
                if best is None or e < best[0]:
                    best = (e, n, a + dur)
            if best:
                scores.append(best)
        scores.sort()
        b = scores[0][2]
        v = full[a:b + 1]
        prog = (v - start) / (end - start)
        t = np.linspace(0, 1, len(prog))
    bz, bz_err = fit_bezier(t, prog)
    vel = np.gradient(v) * fps
    over = float(max(prog.max() - 1, 0)) if kind == "transición" else 0.0
    a = int(a)
    return {
        "propiedad": name,
        "tipo": kind,
        "fotograma_inicio": a, "fotograma_fin": b,
        "inicio_s": round(a / fps, 3), "duracion_s": round((b - a) / fps, 3),
        "valor_inicial": round(float(start), 2), "valor_final": round(float(end), 2),
        "rebase_overshoot_%": round(over * 100, 1),
        "mejor_ease_gsap": scores[0][1], "error_gsap": round(scores[0][0], 5),
        "alternativas": [s[1] for s in scores[1:4]],
        "cubic_bezier": bz, "error_bezier": round(bz_err, 5),
        "progreso": [round(float(p), 4) for p in prog],
        "velocidad_por_s": [round(float(x), 2) for x in vel],
    }


# ---------------------------------------------------------------- imágenes
def contact_sheet(frames, path, cols=8, width=1600):
    n = len(frames)
    step = max(1, n // 48)
    sel = frames[::step]
    rows = math.ceil(len(sel) / cols)
    h0, w0 = sel[0].shape[:2]
    cw = width // cols
    ch = int(h0 * cw / w0)
    sheet = np.zeros((rows * ch, cols * cw, 3), np.uint8)
    for i, fr in enumerate(sel):
        r, c = divmod(i, cols)
        th = cv2.resize(fr, (cw, ch))
        cv2.putText(th, f"{i * step}", (4, 18), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 255), 1)
        sheet[r * ch:(r + 1) * ch, c * cw:(c + 1) * cw] = th
    cv2.imwrite(path, sheet)


def grid(frame, path, step=50):
    """Fotograma con rejilla de coordenadas en píxeles, para elegir el ROI a ojo."""
    g = frame.copy()
    h, w = g.shape[:2]
    for x in range(0, w, step):
        cv2.line(g, (x, 0), (x, h), (0, 255, 255) if x % 200 == 0 else (0, 120, 120), 1)
        if x % 100 == 0:
            cv2.putText(g, str(x), (x + 2, 14), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0, 255, 255), 1)
    for y in range(0, h, step):
        cv2.line(g, (0, y), (w, y), (0, 255, 255) if y % 200 == 0 else (0, 120, 120), 1)
        if y % 100 == 0:
            cv2.putText(g, str(y), (2, y - 2), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0, 255, 255), 1)
    cv2.imwrite(path, g)


def onion(frames, path):
    stack = np.stack(frames).astype(np.float32)
    base = np.median(stack, axis=0)
    acc = base.copy()
    for i, fr in enumerate(frames):
        d = np.abs(fr.astype(np.float32) - base).sum(axis=2, keepdims=True) > 40
        acc = np.where(d, fr.astype(np.float32) * 0.6 + acc * 0.4, acc)
    cv2.imwrite(path, acc.clip(0, 255).astype(np.uint8))


def plot(results, path, fps, ref=None):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    props = [r for r in results if r]
    if not props:
        return
    fig, axes = plt.subplots(len(props), 2, figsize=(11, 3 * len(props)), squeeze=False)
    for i, r in enumerate(props):
        t = np.linspace(0, 1, len(r["progreso"]))
        ax = axes[i][0]
        ax.plot(t, r["progreso"], "o-", ms=3, label="medido")
        ax.plot(t, EASES[r["mejor_ease_gsap"]](t), "--", label=r["mejor_ease_gsap"])
        if ref and r["propiedad"] in ref:
            rp = ref[r["propiedad"]]["progreso"]
            ax.plot(np.linspace(0, 1, len(rp)), rp, ":", label="referencia")
        ax.set_title(f'{r["propiedad"]} — progreso ({r["duracion_s"]} s)')
        ax.legend(fontsize=8)
        ax2 = axes[i][1]
        ax2.plot(np.arange(len(r["velocidad_por_s"])) / fps, r["velocidad_por_s"])
        ax2.set_title(f'{r["propiedad"]} — velocidad')
    fig.tight_layout()
    fig.savefig(path, dpi=110)


# ---------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("clip")
    ap.add_argument("--out", default="analisis_animacion")
    ap.add_argument("--roi", help="x,y,ancho,alto del elemento (en el fotograma --roi-fotograma)")
    ap.add_argument("--roi-fotograma", type=int, default=-1,
                    help="fotograma donde se marcó el ROI (default -1 = el último)")
    ap.add_argument("--solo-imagenes", action="store_true",
                    help="solo genera hoja.png, estela.png y rejilla.png para elegir el ROI")
    ap.add_argument("--fondo", default="first", choices=["first", "last", "median"],
                    help="fondo en modo automático: first si el elemento APARECE (no está al inicio), "
                         "last si DESAPARECE. Si el elemento está visible todo el clip, usa --roi.")
    ap.add_argument("--umbral", type=int, default=25)
    ap.add_argument("--comparar", help="analisis.json de la referencia, para comparar una réplica")
    a = ap.parse_args()

    os.makedirs(a.out, exist_ok=True)
    frames, fps = read_frames(a.clip)
    h, w = frames[0].shape[:2]
    grid(frames[a.roi_fotograma], os.path.join(a.out, "rejilla.png"))
    if a.solo_imagenes:
        contact_sheet(frames, os.path.join(a.out, "hoja.png"))
        onion(frames, os.path.join(a.out, "estela.png"))
        print(f"{len(frames)} fotogramas a {fps:.2f} fps, {w}x{h}. Mira rejilla.png para elegir --roi x,y,ancho,alto.")
        return

    if a.roi:
        rf = a.roi_fotograma if a.roi_fotograma >= 0 else len(frames) + a.roi_fotograma
        rows = measure_roi(frames, [int(v) for v in a.roi.split(",")], rf)
        props = ["x", "y", "escala", "opacidad_aprox"]
        modo = "seguimiento (roi)"
    else:
        rows = measure_diff(frames, a.fondo, a.umbral)
        props = ["x", "y", "ancho", "alto", "area", "intensidad", "rotacion"]
        modo = f"automático (fondo={a.fondo})"

    # rellenar huecos por interpolación
    series = {}
    for p in props:
        vals = [r[p] if r else np.nan for r in rows]
        arr = np.array(vals, dtype=float)
        if np.all(np.isnan(arr)):
            continue
        idx = np.arange(len(arr))
        good = ~np.isnan(arr)
        arr = np.interp(idx, idx[good], arr[good])
        series[p] = arr

    results = [analyze_property(p, s, fps, (w, h)) for p, s in series.items()]
    results = [r for r in results if r]

    ref = None
    comparacion = {}
    if a.comparar:
        with open(a.comparar) as f:
            refdata = json.load(f)
        ref = {r["propiedad"]: r for r in refdata["propiedades"]}
        for r in results:
            if r["propiedad"] in ref:
                rp = np.array(ref[r["propiedad"]]["progreso"])
                mp = np.interp(np.linspace(0, 1, len(rp)), np.linspace(0, 1, len(r["progreso"])), r["progreso"])
                comparacion[r["propiedad"]] = {
                    "diferencia_media_%": round(float(np.mean(np.abs(mp - rp))) * 100, 2),
                    "duracion_ref_s": ref[r["propiedad"]]["duracion_s"],
                    "duracion_replica_s": r["duracion_s"],
                    "ease_ref": ref[r["propiedad"]]["mejor_ease_gsap"],
                    "ease_replica": r["mejor_ease_gsap"],
                }

    out = {
        "clip": os.path.basename(a.clip), "fps": fps, "fotogramas": len(frames),
        "resolucion": [w, h], "modo": modo,
        "propiedades": results,
    }
    if comparacion:
        out["comparacion_con_referencia"] = comparacion
    with open(os.path.join(a.out, "analisis.json"), "w") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)

    contact_sheet(frames, os.path.join(a.out, "hoja.png"))
    onion(frames, os.path.join(a.out, "estela.png"))
    plot(results, os.path.join(a.out, "curvas.png"), fps, ref)

    # resumen legible
    print(f"Clip: {out['clip']} — {len(frames)} fotogramas a {fps:.2f} fps — modo {modo}")
    for r in results:
        print(f"- {r['propiedad']}: {r['tipo']}, empieza en {r['inicio_s']} s, dura {r['duracion_s']} s, "
              f"{r['valor_inicial']} → {r['valor_final']}, ease ≈ {r['mejor_ease_gsap']} "
              f"(alternativas: {', '.join(r['alternativas'])}), cubic-bezier({', '.join(map(str, r['cubic_bezier']))})"
              + (f", rebase {r['rebase_overshoot_%']}%" if r['rebase_overshoot_%'] else ""))
    for k, c in comparacion.items():
        print(f"  · {k}: diferencia {c['diferencia_media_%']}% | duración ref {c['duracion_ref_s']} s vs réplica {c['duracion_replica_s']} s")
    print(f"Archivos en: {a.out}/ (analisis.json, curvas.png, hoja.png, estela.png)")


if __name__ == "__main__":
    main()
