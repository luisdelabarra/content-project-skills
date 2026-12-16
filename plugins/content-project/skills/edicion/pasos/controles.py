"""Paso 8 · Controles finales. No se entrega nada sin pasar esto (y sin mirar la hoja de fotogramas).

Comprueba: formato (1080×1920, fps, todos los fotogramas), sin negros, volumen −14 LUFS ±1 y pico ≤ −1 dBTP,
ningún gráfico sobre la cara (cada 0,1 s, con el zoom de ese momento), ritmo visual (nunca más de
--ritmo segundos sin un cambio: corte, golpe de zoom, gráfico o paso de una lista) y que todo lo que se dice tiene texto en pantalla
(subtítulo o un gráfico de esa misma frase).

Uso:
  python pasos/controles.py --trabajo trabajo --final "../../03_finales/<reel>.mp4" [--ritmo 3] [--aceptar-sin-texto]
  --aceptar-sin-texto: solo si has comprobado que una frase sin texto está bien así (apúntalo en decisiones).
Deja trabajo/verificacion.md y trabajo/hojas/final.jpg (mírala SIEMPRE antes de entregar).
"""
import argparse
import json
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import entorno  # noqa: E402,F401  (relanza con el Python de la skill)
import numpy as np  # noqa: E402
from util import Parada, ejecutar, ff, herramienta, leer_json, sonda  # noqa: E402


def principal():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--trabajo", default="trabajo")
    ap.add_argument("--final", required=True)
    ap.add_argument("--ritmo", type=float, default=3.0)
    ap.add_argument("--aceptar-sin-texto", action="store_true")
    a = ap.parse_args()
    T = lambda *p: os.path.join(a.trabajo, *p)  # noqa: E731
    montaje = leer_json(T("montaje.json"))
    camara = leer_json(T("camara.json"))
    tramos = (leer_json(T("tramos.json")) or {}).get("tramos", [])
    s = sonda(a.final)
    fallos, bien = [], []

    # formato
    esperados = round(montaje["duracion"] * montaje["fps"])
    fotos = int(subprocess.run([herramienta("ffprobe"), "-v", "error", "-select_streams", "v:0", "-count_packets",
                                "-show_entries", "stream=nb_read_packets", "-of", "csv=p=0", a.final],
                               capture_output=True, text=True).stdout.strip() or 0)
    if (s["ancho"], s["alto"]) != (1080, 1920):
        fallos.append(f"tamaño {s['ancho']}×{s['alto']} (debe ser 1080×1920)")
    if abs(fotos - esperados) > 2:
        fallos.append(f"{fotos} fotogramas, se esperaban {esperados}")
    else:
        bien.append(f"1080×1920 · {s['fps']:.3f} fps · {fotos} fotogramas · {s['duracion']:.1f} s")
    # negros
    neg = subprocess.run([herramienta("ffmpeg"), "-hide_banner", "-i", a.final, "-vf", "blackdetect=d=0.15:pix_th=0.06",
                          "-an", "-f", "null", "-"], capture_output=True, text=True).stderr
    negros = re.findall(r"black_start:([\d.]+)", neg)
    if negros:
        fallos.append(f"pantalla negra en {', '.join(negros)} s")
    # parpadeos (regla por defecto): 1-2 fotogramas que cambian de golpe y vuelven (un destello, un fotograma en
    # blanco o en negativo, un elemento que desaparece un instante). Un corte cambia y NO vuelve: no cuenta.
    crudo_p = ff("-i", a.final, "-vf", "scale=64:114,format=gray", "-f", "rawvideo", "-pix_fmt", "gray", "-", capturar=True)
    fr = np.frombuffer(crudo_p, np.uint8).reshape(-1, 114, 64).astype(np.float32)
    dif = lambda i, j: float(np.abs(fr[i] - fr[j]).mean())  # noqa: E731
    parpadeos = []
    for i in range(1, len(fr) - 2):
        for k in (1, 2):                         # el fotograma raro dura 1 o 2 fotogramas
            if i + k < len(fr) and dif(i - 1, i) > 14 and dif(i + k - 1, i + k) > 14 and dif(i - 1, i + k) < 5:
                parpadeos.append(round(i / montaje["fps"], 2))
                break
    if parpadeos:
        fallos.append(f"parpadeo (1-2 fotogramas que cambian y vuelven) en {', '.join(map(str, sorted(set(parpadeos))[:6]))} s"
                      " → revisa esa animación fotograma a fotograma")
    else:
        bien.append("sin parpadeos")
    # volumen
    eb = subprocess.run([herramienta("ffmpeg"), "-hide_banner", "-i", a.final, "-af", "ebur128=peak=true", "-f", "null", "-"],
                        capture_output=True, text=True).stderr
    I = float(re.findall(r"I:\s+(-?[\d.]+) LUFS", eb)[-1])
    TP = float(re.findall(r"Peak:\s+(-?[\d.]+) dBFS", eb)[-1])
    if abs(I + 14) > 1 or TP > -1.0:
        fallos.append(f"volumen {I:.1f} LUFS, pico {TP:.1f} dBTP (debe ser −14 ±1 y ≤ −1)")
    else:
        bien.append(f"volumen {I:.1f} LUFS · pico {TP:.1f} dBTP")
    # cara libre: alfa de la capa de gráficos dentro de la caja de la cara, con el zoom de cada momento
    capa = T("capas", "graficos.webm")
    if os.path.isfile(capa) and montaje.get("cara"):
        x, y, w, h = montaje["cara"]
        ax, ay = camara["ancla"]
        zs, paso = camara["zoom"], camara["paso"]
        crudo = ff("-c:v", "libvpx-vp9", "-i", capa, "-vf", "fps=10,scale=270:480,format=yuva420p,alphaextract", "-f", "rawvideo",
                   "-pix_fmt", "gray", "-", capturar=True)
        alfas = np.frombuffer(crudo, np.uint8).reshape(-1, 480, 270)
        tapada = []
        # las escenas a pantalla completa tapan a la persona a propósito: no cuentan
        escenas = [(g["ini"], g["fin"]) for g in montaje["graficos"] if g["tipo"] in ("escena", "lienzo") or g.get("completa")]
        escenas += [tuple(b) for b in montaje.get("stock_bloques", [])]   # los stocks tapan a la persona a propósito
        for i, al in enumerate(alfas):
            t = i / 10
            if any(e0 - 0.05 <= t <= e1 + 0.05 for e0, e1 in escenas):
                continue
            z = zs[min(int(t / paso), len(zs) - 1)] / float(montaje.get("zoom_tope", 1.08))   # caja calculada con el zoom tope
            cx, cy = x + w / 2, y + h / 2
            # pantalla dividida: la persona está bajada esos píxeles (componer.py → camara.json «bajada»)
            baj = camara.get("bajada") or []
            if baj:
                cy += baj[min(int(round(t / paso)), len(baj) - 1)]   # round: 4.1/0.1 = 40.999…
            x0, x1 = (cx - w / 2 * z) / 4, (cx + w / 2 * z) / 4
            y0, y1 = (cy - h / 2 * z) / 4, (cy + h / 2 * z) / 4
            zona = al[int(max(0, y0)):int(y1), int(max(0, x0)):int(x1)]
            if zona.size and (zona > 60).mean() > 0.03:
                tapada.append(round(t, 1))
        # animaciones del banco (capas aparte, con su "escala" y su "y"): tampoco pueden tocar la cara (regla de siempre)
        Wv, Hv = 1080, 1920
        for b in montaje.get("banco", []):
            ruta_b = T(b["archivo"])
            if not os.path.isfile(ruta_b) or b.get("completa"):
                continue
            cr = ff("-c:v", "libvpx-vp9", "-i", ruta_b, "-vf", "fps=10,scale=270:480,format=yuva420p,alphaextract", "-f", "rawvideo",
                    "-pix_fmt", "gray", "-", capturar=True)
            al_b = np.frombuffer(cr, np.uint8).reshape(-1, 480, 270)
            es, dy = float(b.get("escala", 1) or 1), float(b.get("y", 0) or 0)
            ox, oy = (Wv - Wv * es) / 2, (Hv - Hv * es) / 2 + dy
            for i, al in enumerate(al_b):
                t = b["ini"] + i / 10
                if t > b["fin"]:
                    break
                z = zs[min(int(t / paso), len(zs) - 1)]
                baj = (camara.get("bajada") or [0])
                dyb = baj[min(int(round(t / paso)), len(baj) - 1)] if baj else 0
                # caja de la cara en el vídeo final: el zoom se hace alrededor del ancla (los ojos)
                X0, X1 = ax + (x - ax) * z, ax + (x + w - ax) * z
                Y0, Y1 = ay + (y - ay) * z + dyb, ay + (y + h - ay) * z + dyb
                # a coordenadas de la capa (antes de escalarla y moverla), en la rejilla de 270×480
                lx0, lx1 = (X0 - ox) / es / 4, (X1 - ox) / es / 4
                ly0, ly1 = (Y0 - oy) / es / 4, (Y1 - oy) / es / 4
                zona = al[int(max(0, ly0)):int(max(0, ly1)), int(max(0, lx0)):int(max(0, lx1))]
                if zona.size and (zona > 40).mean() > 0.02:
                    tapada.append(round(t, 1))
        tapada = sorted(set(tapada))
        if tapada:
            fallos.append(f"un gráfico tapa la cara en {tapada[0]}–{tapada[-1]} s ({len(tapada)} momentos)")
        else:
            bien.append("ningún gráfico sobre la cara")
    # cortes a la vista pegados a una animación (regla por defecto): una animación no se va 1-12 fotogramas
    # ANTES de un corte ni entra 1-12 fotogramas DESPUÉS: lo tapa (sigue en el primer fotograma del plano nuevo).
    pegados = []
    for g in montaje["graficos"]:
        for tr in tramos[1:]:
            c = tr["ini"]
            if any(h is not g and h["ini"] < c - 0.02 and h["fin"] > c + 0.02 for h in montaje["graficos"]):
                continue                                   # otro gráfico tapa ese corte (p. ej. el panel de la dividida)
            if 0.02 < c - g["fin"] < 0.4 or 0.02 < g["ini"] - c < 0.4:
                pegados.append(f"«{g.get('anim') or g.get('id')}» en {c:.2f} s")
    if pegados:
        fallos.append("animación pegada a un corte sin taparlo: " + ", ".join(pegados[:6])
                      + " → que entre en el corte o lo tape (la skill lo pega sola si su palabra está a ≤ 0,5 s)")
    else:
        bien.append("las animaciones tapan los cortes (ninguna se va justo antes ni entra justo después)")
    # saltos de zoom a la vista: el salto a 1,25 del zoom out solo puede ir en un corte o debajo de una pantalla completa
    zs_, paso_ = camara.get("zoom", []), camara.get("paso", 0.1)
    tapa = [(g["ini"], g["fin"] - 0.05) for g in montaje["graficos"] if g["tipo"] in ("escena", "lienzo") or g.get("completa")]
    tapa += [(b0, b1 - 0.05) for b0, b1 in montaje.get("stock_bloques", [])]
    # los zoom in del punch (escala > 0 en camara.json → golpes) son rápidos a propósito: no son saltos
    entradas = [g["t"] - 0.25 for g in camara.get("golpes", []) if g.get("escala", 0) > 0]
    saltos = []
    for i in range(1, len(zs_)):
        t = i * paso_
        if zs_[i] - zs_[i - 1] > 0.06 and not any(abs(tr["ini"] - t) <= paso_ + 0.04 for tr in tramos[1:]) \
                and not any(e0 <= t <= e1 for e0, e1 in tapa) \
                and not any(-0.05 <= t - e <= paso_ * 2 + 0.05 for e in entradas):
            saltos.append(round(t, 1))
    if saltos:
        fallos.append(f"salto de zoom a la vista en {', '.join(map(str, saltos[:6]))} s → que vaya en un corte o debajo de una pantalla completa")
    else:
        bien.append("ningún salto de zoom a la vista")
    mz = montaje.get("mezcla") or {}
    if mz.get("falta"):
        fallos.append("mezcla de formatos: " + "; ".join(mz["falta"]) + " → regla de la skill: 3-4 pantallas completas, "
                      "animaciones bajo la persona y pantalla dividida")
    elif mz.get("regla"):
        bien.append(f"mezcla de formatos: {mz['completas']} completas · {mz['dividida']} divididas · {mz['abajo']} abajo")
    # ritmo visual
    cambios = sorted({0.0, *[t["ini"] for t in tramos[1:]], *[g["t"] - 0.25 for g in camara.get("golpes", [])],
                      *[g["ini"] for g in montaje["graficos"]], *[g["fin"] for g in montaje["graficos"]],
                      *[t for g in montaje["graficos"] for t in g.get("pasos", [])], montaje["duracion"],
                      *[h["ini"] for h in montaje.get("stocks", [])], *[h["fin"] for h in montaje.get("stocks", [])]})
    huecos = [(t0, t1) for t0, t1 in zip(cambios, cambios[1:]) if t1 - t0 > a.ritmo]
    if huecos:
        fallos.append("ritmo: " + ", ".join(f"{t0:.1f}–{t1:.1f} s sin cambios ({t1 - t0:.1f} s)" for t0, t1 in huecos)
                      + " → añade un gráfico, un golpe de zoom o acorta ahí")
    else:
        bien.append(f"ritmo: un cambio visual al menos cada {a.ritmo:g} s")
    # todo lo que se dice se lee
    sin_texto = montaje.get("sin_texto", [])
    if sin_texto and not a.aceptar_sin_texto:
        fallos.append("se dice sin texto en pantalla: " + ", ".join(f"«{x['texto']}» ({x['t']} s)" for x in sin_texto)
                      + " → acorta el gráfico que lo tapa o, si está bien, repite con --aceptar-sin-texto")
    else:
        bien.append("todo lo que se dice tiene texto en pantalla" + (" (aceptado a mano)" if sin_texto else ""))
    # hoja de fotogramas: unas 32 imágenes sea cual sea la duración (de 1 a 4 por segundo), sin casillas vacías
    os.makedirs(T("hojas"), exist_ok=True)
    dur_f = max(s["duracion"], 0.1)
    cada = min(4.0, max(1.0, 32 / dur_f))
    columnas = 8
    n = max(columnas, int(round(dur_f * cada / columnas)) * columnas)     # rejilla siempre llena
    filas = n // columnas
    cada = (n + 0.5) / dur_f                                               # un pelín más, para no quedarse corto
    try:
        ff("-i", a.final, "-vf", f"fps={cada:.4f},scale=216:384,drawtext=text='%{{pts\\:hms}}':x=4:y=4:fontsize=16:"
           f"fontcolor=red,tile={columnas}x{filas}", "-frames:v", 1, T("hojas", "final.jpg"))
    except Parada:      # algunos ffmpeg de Windows no traen fuente para drawtext: la hoja sale sin la hora
        ff("-i", a.final, "-vf", f"fps={cada:.4f},scale=216:384,tile={columnas}x{filas}", "-frames:v", 1,
           T("hojas", "final.jpg"))
    with open(T("verificacion.md"), "w", encoding="utf-8") as fh:
        fh.write(f"# Verificación · {os.path.basename(a.final)}\n\n")
        fh.write("".join(f"- ✓ {b}\n" for b in bien) + "".join(f"- ✗ {f}\n" for f in fallos))
    for b in bien:
        print(f"✓ {b}")
    if fallos:
        raise Parada("NO ESTÁ LISTO.", fallos)
    print(f"✓ LISTO para revisar a ojo: {os.path.abspath(T('hojas', 'final.jpg'))}")


if __name__ == "__main__":
    ejecutar(principal)
