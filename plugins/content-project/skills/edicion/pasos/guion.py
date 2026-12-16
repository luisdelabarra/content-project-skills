#!/usr/bin/env python3
"""El guion antes de cortar: qué dice el vídeo y qué tiene que quedar.

1) Enseñar el guion detectado (lo que queda con la propuesta de cortes, frase por frase):
   python pasos/guion.py --trabajo trabajo --mostrar
   → trabajo/guion-detectado.txt (una frase por línea) y el mismo texto en pantalla.
2) Con el guion que aprueba la persona (corregido o el suyo propio), buscar cada frase en el vídeo:
   python pasos/guion.py --trabajo trabajo --comparar trabajo/guion-aprobado.txt [--aplicar]
   ✓ = está en el vídeo (segundo y toma elegida, la ÚLTIMA completa), ~ = está con otras palabras (se dicen las
   diferencias), ✕ = no se dice en el vídeo (hay que decírselo a la persona: no se puede inventar).
   --aplicar deja en cortes.json solo los bloques que cubren las frases encontradas (la última toma de cada una).
"""
import argparse
import difflib
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import entorno  # noqa: E402,F401  (relanza con el Python de la skill)
from util import Parada, guardar_json, leer_json, normaliza  # noqa: E402


def tokens(texto):
    return [t for t in (normaliza(x) for x in re.split(r"[\s\-–—/]+", texto)) if t]


def mostrar(trabajo):
    c = leer_json(os.path.join(trabajo, "cortes.json"), None)
    if not c:
        raise Parada("No hay trabajo/cortes.json.", ["Lanza antes proponer_cortes.py."])
    frases = [b["texto"].strip() for b in c["bloques"] if b.get("quedar") and b.get("texto", "").strip()]
    ruta = os.path.join(trabajo, "guion-detectado.txt")
    with open(ruta, "w", encoding="utf-8") as f:
        f.write("\n".join(frases) + "\n")
    print(f"Guion detectado ({len(frases)} frases) → {ruta}\n")
    for k, fr in enumerate(frases, 1):
        print(f"{k:>2}. {fr}")


def buscar(frase, pals):
    """Mejor tramo de palabras del vídeo para una frase. Prefiere la ÚLTIMA aparición entre las casi iguales."""
    q = tokens(frase)
    if not q:
        return None
    w = [normaliza(p["w"]) for p in pals]
    n = len(q)
    mejores = []
    for L in sorted({max(1, int(n * f)) for f in (0.75, 0.9, 1.0, 1.1, 1.3)}):
        for i in range(0, max(1, len(w) - L + 1)):
            r = difflib.SequenceMatcher(None, q, w[i:i + L], autojunk=False).ratio()
            if r >= 0.5:
                mejores.append((r, i, L))
    if not mejores:
        return None
    top = max(m[0] for m in mejores)
    casi = [m for m in mejores if m[0] >= top - 0.02]           # tomas igual de buenas: la última (la que dice justo el guion gana)
    r, i, L = max(casi, key=lambda m: (m[1], m[0]))
    dif = [op for op in difflib.SequenceMatcher(None, q, w[i:i + L], autojunk=False).get_opcodes() if op[0] != "equal"]
    return {"ratio": round(r, 3), "ini": pals[i]["ini"], "fin": pals[i + L - 1]["fin"], "i": i, "L": L,
            "dice": " ".join(p["w"] for p in pals[i:i + L]), "dif": dif, "q": q, "w": w[i:i + L]}


def comparar(trabajo, ruta_guion, aplicar):
    lit = leer_json(os.path.join(trabajo, "palabras-literal.json"), None)
    if not lit:
        raise Parada("No hay trabajo/palabras-literal.json.", ["Transcribe antes con transcribir.py --literal."])
    pals = lit["palabras"]
    with open(ruta_guion, encoding="utf-8") as f:
        frases = [l.strip() for l in f if l.strip() and not l.lstrip().startswith("#")]
    tramos, faltan = [], []
    for k, fr in enumerate(frases, 1):
        m = buscar(fr, pals)
        if not m or m["ratio"] < 0.6:
            faltan.append(fr)
            print(f"✕ {k:>2}. «{fr}» — no se dice en el vídeo")
            continue
        tramos.append((m["ini"], m["fin"]))
        if m["ratio"] >= 0.93:
            print(f"✓ {k:>2}. {m['ini']:6.2f}–{m['fin']:6.2f} s · «{fr}»")
        else:
            cambios = []
            for op, a1, a2, b1, b2 in m["dif"]:
                g, v = " ".join(m["q"][a1:a2]), " ".join(m["w"][b1:b2])
                cambios.append(f"guion «{g}» / vídeo «{v}»" if g and v else (f"falta «{g}»" if g else f"sobra «{v}»"))
            print(f"~ {k:>2}. {m['ini']:6.2f}–{m['fin']:6.2f} s · «{fr}»\n        en el vídeo: «{m['dice']}» ({'; '.join(cambios)})")
    guardar_json(os.path.join(trabajo, "guion-encontrado.json"),
                 {"frases": frases, "tramos": tramos, "no_estan": faltan})
    print(f"\n{len(frases) - len(faltan)}/{len(frases)} frases encontradas" +
          (f" · {len(faltan)} no están en el vídeo (díselo a la persona)" if faltan else ""))
    if aplicar:
        c = leer_json(os.path.join(trabajo, "cortes.json"), None)
        cambios = 0
        for b in c["bloques"]:
            dentro = any(min(b["fin"], t1) - max(b["ini"], t0) > 0.5 * (b["fin"] - b["ini"]) for t0, t1 in tramos)
            if bool(b.get("quedar")) != dentro:
                b["quedar"], b["razon"] = dentro, ("" if dentro else "no está en el guion aprobado")
                cambios += 1
        guardar_json(os.path.join(trabajo, "cortes.json"), c)
        print(f"cortes.json: {cambios} bloques cambiados según el guion aprobado (revisa los empalmes al cortar)")


def principal():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--trabajo", default="trabajo")
    ap.add_argument("--mostrar", action="store_true")
    ap.add_argument("--comparar", default=None)
    ap.add_argument("--aplicar", action="store_true")
    a = ap.parse_args()
    if a.mostrar:
        mostrar(a.trabajo)
    if a.comparar:
        comparar(a.trabajo, a.comparar, a.aplicar)
    if not (a.mostrar or a.comparar):
        ap.error("usa --mostrar o --comparar")


if __name__ == "__main__":
    try:
        principal()
    except Parada as e:
        print(f"✋ PARADA: {e}")
        for x in e.que_hacer:
            print(f"   → {x}")
        sys.exit(2)
