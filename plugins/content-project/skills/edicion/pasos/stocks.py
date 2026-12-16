#!/usr/bin/env python3
"""Stocks (edición básica): vídeos de apoyo de la carpeta de stocks de la persona, a pantalla completa,
en bloques sobre su voz.

Reglas (references/2b-basica.md):
- Bloques de MÍNIMO 3 stocks seguidos, cada uno de 3 s como máximo (cambia de stock cada ≤ 3 s).
- Entre bloque y bloque, la persona a cámara entre 3 y 5 s como máximo (con su zoom en cada corte).
- Empieza con la persona (el gancho) y termina con la persona.
- Cada stock tiene sentido con lo que se dice en ese momento (p. ej. «estoy trabajando» → alguien en el ordenador).
- Nunca se repite un stock en el mismo reel. El sonido del stock se quita; se oye la voz.

Uso:
  1) Índice de la carpeta (una vez; luego solo añade los nuevos):
     python pasos/stocks.py indexar --carpeta "<carpeta de stocks>"
     → <carpeta>/.indice-stocks/indice.json + hojas con miniaturas numeradas (hoja_1.jpg…).
       Claude mira las hojas y escribe en indice.json la "desc" de cada stock (qué se ve, en pocas palabras).
  2) Bloques sobre el reel cortado:
     python pasos/stocks.py bloques --trabajo trabajo --carpeta "<carpeta de stocks>"
     → trabajo/stocks.json con los huecos y lo que se dice en cada uno. Claude pone el "archivo" de cada hueco.
  3) Validar antes de montar:
     python pasos/stocks.py validar --trabajo trabajo
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import entorno  # noqa: E402,F401  (relanza con el Python de la skill)
from util import Parada, ejecutar, ff, guardar_json, leer_json, sonda  # noqa: E402

EXT = (".mp4", ".mov", ".m4v", ".mxf", ".webm")
MAX_HUECO, MIN_HUECO, MIN_POR_BLOQUE = 3.0, 1.6, 3
PERSONA_MIN, PERSONA_MAX, INICIO_PERSONA, FINAL_PERSONA = 3.0, 5.0, 2.5, 1.8


def _indice_dir(carpeta):
    return os.path.join(carpeta, ".indice-stocks")


def indexar(a):
    carpeta = os.path.abspath(os.path.expanduser(a.carpeta))
    if not os.path.isdir(carpeta):
        raise Parada(f"No encuentro la carpeta de stocks: {carpeta}")
    idir = _indice_dir(carpeta)
    os.makedirs(os.path.join(idir, "miniaturas"), exist_ok=True)
    ruta_ind = os.path.join(idir, "indice.json")
    ind = leer_json(ruta_ind, {"stocks": []}) or {"stocks": []}
    ya = {s["archivo"]: s for s in ind["stocks"]}
    nuevos = []
    for raiz, dirs, archivos in os.walk(carpeta):
        dirs[:] = [d for d in dirs if not d.startswith(".")]
        for f in sorted(archivos):
            if f.startswith(".") or not f.lower().endswith(EXT):
                continue
            rel = os.path.relpath(os.path.join(raiz, f), carpeta)
            if rel in ya:
                continue
            try:
                s = sonda(os.path.join(carpeta, rel))
            except Parada:
                print(f"⚠ no puedo leer {rel}: lo salto", flush=True)
                continue
            if s["duracion"] < 1.0:
                continue
            n = max([x["id"] for x in ind["stocks"]] + [0]) + 1
            mini = os.path.join("miniaturas", f"{n:04d}.jpg")
            ff("-ss", f"{s['duracion'] * 0.4:.2f}", "-i", os.path.join(carpeta, rel), "-frames:v", 1,
               "-vf", "scale=320:-2", os.path.join(idir, mini))
            e = {"id": n, "archivo": rel, "dur": round(s["duracion"], 2), "ancho": s["ancho"], "alto": s["alto"],
                 "mini": mini, "desc": ""}
            ind["stocks"].append(e)
            ya[rel] = e
            nuevos.append(e)
            print(f"  · {n:>3} {rel} ({e['dur']:.1f} s)", flush=True)
    ind["stocks"] = [s for s in ind["stocks"] if os.path.isfile(os.path.join(carpeta, s["archivo"]))]
    guardar_json(ruta_ind, ind)
    # hojas de 12 miniaturas con su número, solo de los que aún no tienen descripción (para que Claude los mire)
    sin = [s for s in ind["stocks"] if not s.get("desc")]
    hojas = []
    for h in range(0, len(sin), 12):
        grupo = sin[h:h + 12]
        entradas, cadena = [], []
        for k, s in enumerate(grupo):
            entradas += ["-i", os.path.join(idir, s["mini"])]
            cadena.append(f"[{k}:v]scale=320:400:force_original_aspect_ratio=decrease,pad=320:400:(ow-iw)/2:(oh-ih)/2,"
                          f"drawtext=text='{s['id']}':x=8:y=8:fontsize=40:fontcolor=yellow:box=1:boxcolor=black[m{k}]")
        while len(cadena) < 12:
            k = len(cadena)
            entradas += ["-f", "lavfi", "-i", "color=black:s=320x400:d=1"]
            cadena.append(f"[{k}:v]null[m{k}]")
        hoja = os.path.join(idir, f"hoja_{h // 12 + 1}.jpg")
        ff(*entradas, "-filter_complex", ";".join(cadena) + ";" + "".join(f"[m{k}]" for k in range(12))
           + "xstack=inputs=12:layout=" + "|".join(f"{(k % 4) * 320}_{(k // 4) * 400}" for k in range(12)) + "[o]",
           "-map", "[o]", "-frames:v", 1, hoja)
        hojas.append(hoja)
    print(f"✓ {len(ind['stocks'])} stocks en el índice ({len(nuevos)} nuevos) · {ruta_ind}")
    if hojas:
        print(f"→ {len(sin)} sin descripción. Mira las hojas y escribe la \"desc\" de cada id en indice.json:")
        for h in hojas:
            print("   " + h)


def bloques(a):
    T = lambda *p: os.path.join(a.trabajo, *p)  # noqa: E731
    carpeta = os.path.abspath(os.path.expanduser(a.carpeta))
    ind = leer_json(os.path.join(_indice_dir(carpeta), "indice.json"))
    if not ind or not ind.get("stocks"):
        raise Parada("La carpeta de stocks no tiene índice.", [f'Lanza: python pasos/stocks.py indexar --carpeta "{carpeta}"'])
    falta = [s["id"] for s in ind["stocks"] if not s.get("desc")]
    if falta:
        raise Parada(f"{len(falta)} stocks sin descripción en el índice (ids {falta[:10]}…).", ["Mira las hojas y escribe su \"desc\"."])
    pal = (leer_json(T("palabras.json")) or {}).get("palabras", [])
    if not pal:
        raise Parada("Falta trabajo/palabras.json (el reel cortado transcrito).")
    dur = sonda(T("cortado.mp4"))["duracion"]
    cortes = [t["ini"] for t in (leer_json(T("tramos.json")) or {}).get("tramos", [])[1:]]
    inicios = sorted({round(p["ini"], 3) for p in pal})

    def ajusta(t, lo, hi):
        """el inicio de palabra (o el corte) más cercano a t dentro de [lo, hi]; si no hay, t"""
        cand = [x for x in inicios + cortes if lo <= x <= hi]
        return min(cand, key=lambda x: abs(x - t)) if cand else t

    def dice(t0, t1):
        return " ".join(p["w"] for p in pal if p["ini"] < t1 - 0.05 and p["fin"] > t0 + 0.05).strip()

    def bloque(t0, objetivo):
        huecos, h0 = [], t0
        for _ in range(MIN_POR_BLOQUE):
            h1 = ajusta(h0 + objetivo, h0 + MIN_HUECO, min(h0 + MAX_HUECO, h0 + objetivo + 0.4))
            huecos.append([round(h0, 3), round(h1, 3)])
            h0 = h1
        return huecos, h0

    bl, t = [], ajusta(INICIO_PERSONA + 1.0, INICIO_PERSONA, INICIO_PERSONA + 2.0)   # empieza la persona (gancho)
    prev = 0.0
    while True:
        # si el bloque no cabe antes del final: stocks más cortos y, si hace falta, la persona menos rato antes
        for t0, obj in ((t, 2.7), (t, 2.1), (max(prev + PERSONA_MIN, min(t, dur - FINAL_PERSONA - 3 * 2.1)), 2.1)):
            huecos, h0 = bloque(t0, obj)
            if h0 <= dur - FINAL_PERSONA:
                break
        if h0 > dur - FINAL_PERSONA:
            break
        prev = h0
        bl.append({"ini": huecos[0][0], "fin": huecos[-1][1],
                   "huecos": [{"ini": x, "fin": y, "dice": dice(x, y), "archivo": None, "desde": 0.0} for x, y in huecos]})
        t = ajusta(h0 + 4.3, h0 + PERSONA_MIN, h0 + PERSONA_MAX)
    guardar_json(T("stocks.json"), {"carpeta": carpeta, "bloques": bl})
    print(f"✓ trabajo/stocks.json · {len(bl)} bloques · {sum(len(b['huecos']) for b in bl)} huecos")
    for i, b in enumerate(bl, 1):
        print(f"\nBloque {i} · {b['ini']:.1f}–{b['fin']:.1f} s")
        for h in b["huecos"]:
            print(f"   {h['ini']:5.1f}–{h['fin']:5.1f} s · «{h['dice']}»")
    print(f"\n→ Elige para cada hueco el stock que encaje con lo que se dice (índice: {len(ind['stocks'])} stocks) y "
          "escribe su \"archivo\" (y \"desde\" si quieres otra parte del stock). Después: stocks.py validar.")


def validar(a):
    T = lambda *p: os.path.join(a.trabajo, *p)  # noqa: E731
    st = leer_json(T("stocks.json"))
    if not st:
        raise Parada("Falta trabajo/stocks.json.", ["Lanza: python pasos/stocks.py bloques …"])
    carpeta, err, usados, prev_fin = st["carpeta"], [], {}, 0.0
    dur = sonda(T("cortado.mp4"))["duracion"]
    for i, b in enumerate(st["bloques"], 1):
        hs = b["huecos"]
        if len(hs) < MIN_POR_BLOQUE:
            err.append(f"bloque {i}: {len(hs)} stocks (mínimo {MIN_POR_BLOQUE} seguidos)")
        persona = hs[0]["ini"] - prev_fin
        if persona > PERSONA_MAX + 0.3 and i > 1:
            err.append(f"bloque {i}: la persona está {persona:.1f} s seguidos a cámara antes (máximo {PERSONA_MAX:g} s)")
        if i == 1 and hs[0]["ini"] < 1.5:
            err.append("el reel tiene que empezar con la persona (el gancho), no con un stock")
        for x, y in zip(hs, hs[1:]):
            if abs(y["ini"] - x["fin"]) > 0.02:
                err.append(f"bloque {i}: hay un hueco o un solape entre {x['fin']:.2f} y {y['ini']:.2f} s")
        for h in hs:
            d = h["fin"] - h["ini"]
            if d > MAX_HUECO + 0.05:
                err.append(f"{h['ini']:.1f} s: el stock dura {d:.1f} s (máximo {MAX_HUECO:g} s)")
            if not h.get("archivo"):
                err.append(f"{h['ini']:.1f} s: falta elegir el stock («{h.get('dice', '')}»)")
                continue
            ruta = os.path.join(carpeta, h["archivo"])
            if not os.path.isfile(ruta):
                err.append(f"{h['ini']:.1f} s: no existe {h['archivo']}")
                continue
            if h["archivo"] in usados:
                err.append(f"{h['ini']:.1f} s: «{h['archivo']}» ya se usa en {usados[h['archivo']]:.1f} s (no se repiten)")
            usados.setdefault(h["archivo"], h["ini"])
            if float(h.get("desde", 0)) + d > sonda(ruta)["duracion"] + 0.05:
                err.append(f"{h['ini']:.1f} s: «{h['archivo']}» es más corto que el hueco (baja \"desde\" o elige otro)")
        prev_fin = hs[-1]["fin"]
    if dur - prev_fin > PERSONA_MAX + 0.3:
        print(f"⚠ al final la persona está {dur - prev_fin:.1f} s seguidos: si hay stocks que encajen, añade un bloque", flush=True)
    if dur - prev_fin < 1.2:
        err.append("el reel tiene que terminar con la persona, no con un stock")
    if err:
        raise Parada("stocks.json tiene cosas que no cuadran.", err)
    print(f"✓ stocks.json · {len(st['bloques'])} bloques · {len(usados)} stocks distintos · listo para montar")


def principal():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="orden", required=True)
    p = sub.add_parser("indexar")
    p.add_argument("--carpeta", required=True)
    p = sub.add_parser("bloques")
    p.add_argument("--trabajo", default="trabajo")
    p.add_argument("--carpeta", required=True)
    p = sub.add_parser("validar")
    p.add_argument("--trabajo", default="trabajo")
    a = ap.parse_args()
    {"indexar": indexar, "bloques": bloques, "validar": validar}[a.orden](a)


if __name__ == "__main__":
    ejecutar(principal)
