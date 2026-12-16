"""Paso 3b · Proponer qué se queda y qué se quita, frase a frase.

Lee la transcripción LITERAL de la toma y la divide en «bloques» (lo que se dice entre pausas o signos).
Marca para quitar:
  · intentos anteriores: un bloque que es el principio de otro que se dice después (falso inicio o
    frase repetida) o que se parece mucho a él (frase reformulada): gana siempre la versión más tardía;
  · muletillas sueltas («eh», «mmm», «este»…);
  · lo que se dice antes de empezar y después de acabar, si se indica con --desde / --hasta.

Uso:
  python pasos/proponer_cortes.py --trabajo trabajo --marca <marca.json> [--desde 3.0] [--hasta 123.0]
Las muletillas que usas como estilo (marca.json → muletillas_que_quedan) no se marcan.
Deja trabajo/cortes.json: una lista de bloques con "quedar": true/false y la razón.
Claude lo revisa, cambia "quedar" donde haga falta y después lanza pasos/cortar.py.
"""
import argparse
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import entorno  # noqa: E402,F401  (relanza con el Python de la skill)
from util import Parada, ejecutar, guardar_json, leer_json, normaliza  # noqa: E402

MULETILLAS = {"eh", "ehh", "ehm", "em", "emm", "mm", "mmm", "hmm", "uh", "um", "este", "esteee", "ah", "aa"}
CORTE_PAUSA = 0.30      # una pausa de este tamaño separa bloques
VENTANA = 60.0          # hasta cuántos segundos después se busca el intento bueno


def bloques_de(palabras):
    """Agrupa palabras en bloques: se corta en pausas, en «…» y en signos de final o coma."""
    bloques, actual = [], []
    for k, w in enumerate(palabras):
        actual.append(w)
        siguiente = palabras[k + 1] if k + 1 < len(palabras) else None
        txt = w["w"]
        corte = (siguiente is None or siguiente["ini"] - w["fin"] >= CORTE_PAUSA
                 or txt.endswith(("...", "…", ".", "?", "!", ","))
                 or normaliza(txt) in MULETILLAS
                 or (siguiente is not None and normaliza(siguiente["w"]) in MULETILLAS))
        if corte:
            bloques.append(actual)
            actual = []
    # dentro de un bloque largo la persona a veces vuelve a empezar sin pausa («Le paso la transcripción a Claude
    # y me devuelve Le paso la transcripción a Claude…»): se parte donde se repiten 3 palabras seguidas
    partidos = []
    for b in bloques:
        pendiente = b
        while True:
            tok = [normaliza(w["w"]) for w in pendiente]
            corte = None
            for k in range(2, len(tok) - 2):
                if any(tok[k:k + 3] == tok[j:j + 3] for j in range(0, k - 1)):
                    corte = k
                    break
            if corte is None:
                partidos.append(pendiente)
                break
            partidos.append(pendiente[:corte])
            pendiente = pendiente[corte:]
    # cola repetida: «… me devuelve síntomas repetidas» + «síntomas repetidas y muletillas»: el final de un bloque
    # es el principio del siguiente (la persona retoma a media frase) → ese final se separa para poder quitarlo
    final = []
    for k, b in enumerate(partidos):
        sig = partidos[k + 1] if k + 1 < len(partidos) else None
        if sig and sig[0]["ini"] - b[-1]["fin"] < 3:
            tb, ts = [normaliza(w["w"]) for w in b], [normaliza(w["w"]) for w in sig]
            n = max((m for m in range(2, min(len(tb), len(ts)) + 1) if tb[-m:] == ts[:m]), default=0)
            if n and n < len(tb):
                final += [b[:-n], b[-n:]]
                continue
        final.append(b)
    return final


def parecido(a, b):
    """0-1: cuánto se parece la frase a (tokens) al principio de b."""
    from difflib import SequenceMatcher
    return max(SequenceMatcher(None, a, b[:len(a) + d], autojunk=False).ratio() for d in range(0, 4))


def prefijo_comun(a, b):
    n = 0
    for x, y in zip(a, b):
        if x != y:
            break
        n += 1
    return n


def principal():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--trabajo", default="trabajo")
    ap.add_argument("--literal", default=None, help="por defecto trabajo/palabras-literal.json")
    ap.add_argument("--desde", type=float, default=None, help="quitar todo lo que empieza antes de este segundo")
    ap.add_argument("--hasta", type=float, default=None, help="quitar todo lo que acaba después de este segundo")
    ap.add_argument("--marca", default=None, help="tu marca.json: «muletillas_que_quedan» no se quitan")
    a = ap.parse_args()
    quedan = {normaliza(m) for m in ((leer_json(a.marca, {}) or {}).get("muletillas_que_quedan", []) if a.marca else [])}
    MULETILLAS.difference_update(quedan)

    datos = leer_json(a.literal or os.path.join(a.trabajo, "palabras-literal.json"))
    if not datos:
        raise Parada("Falta la transcripción literal.", ["Lanza pasos/transcribir.py con --literal."])
    palabras = datos["palabras"]
    bloques = bloques_de(palabras)
    fichas = []
    for i, b in enumerate(bloques):
        fichas.append({"id": i + 1, "ini": b[0]["ini"], "fin": b[-1]["fin"], "texto": " ".join(w["w"] for w in b),
                       "quedar": True, "razon": "", "_tok": [normaliza(w["w"]) for w in b if normaliza(w["w"])],
                       "_pal": b})
    # secuencia de todos los tokens con el bloque al que pertenecen, para comparar contra «lo que viene después»
    seq = [(t, f["id"]) for f in fichas for t in f["_tok"]]
    inicio_bloque = {}
    pos = 0
    for f in fichas:
        inicio_bloque[f["id"]] = pos
        pos += len(f["_tok"])

    for f in fichas:
        tok = f["_tok"]
        if not tok:
            f["quedar"], f["razon"] = False, "sin palabras"
            continue
        if f["razon"]:
            continue
        if all(t in MULETILLAS for t in tok):
            # «este» pegado a lo que sigue («este video») no es muletilla: es parte de la frase
            sig = next((g for g in fichas if g["id"] > f["id"] and g["_tok"]), None)
            pegado = sig is not None and sig["ini"] - f["fin"] < 0.12
            if not (tok == ["este"] and pegado):
                f["quedar"], f["razon"] = False, "muletilla"
                continue
        if a.desde is not None and f["ini"] < a.desde:
            f["quedar"], f["razon"] = False, "antes de empezar"
            continue
        if a.hasta is not None and f["fin"] > a.hasta:
            f["quedar"], f["razon"] = False, "después de acabar"
            continue
        if f["razon"]:   # ya quitado como parte de un intento anterior
            continue
        # ¿hay un intento posterior que empiece igual? Se mira primero todo el tramo desde este bloque hasta el
        # posible intento bueno (p. ej. «y ahora tienes otro trabajo, / supervisarlo.» dicho dos veces) y después
        # solo este bloque.
        for g in fichas:
            if g["id"] <= f["id"] or g["ini"] - f["fin"] > VENTANA or not g["_tok"]:
                continue
            despues = [t for t, _ in seq[inicio_bloque[g["id"]]:]]
            tramo = [t for t, b in seq[inicio_bloque[f["id"]]:inicio_bloque[g["id"]]]]
            n = prefijo_comun(tramo, despues)
            if len(tramo) > len(tok) and (n == len(tramo) or (n >= 4 and n >= 0.6 * len(tramo))):
                for h in fichas:
                    if f["id"] <= h["id"] < g["id"] and not h["razon"]:
                        h["quedar"], h["razon"] = False, f"intento anterior de #{g['id']}"
                break
            n = prefijo_comun(tok, despues)
            if n == len(tok) and (len(tok) >= 2 or f["texto"].rstrip().endswith(("...", "…", ","))):
                f["quedar"], f["razon"] = False, f"intento anterior de #{g['id']} (se repite después)"
                break
            if n >= 4 and n >= 0.6 * len(tok):
                f["quedar"], f["razon"] = False, f"intento anterior de #{g['id']} (reformulado después)"
                break
            if (len(tok) >= 2 and g["ini"] - f["fin"] <= 15 and despues and tok[0] == despues[0]
                    and parecido(tok, despues) >= 0.6):
                f["quedar"], f["razon"] = False, f"intento anterior de #{g['id']} (muy parecido)"
                break
            if len(tok) >= 2 and f["texto"].rstrip().endswith(("...", "…")) and n == len(tok) - 1 and \
                    len(despues) > n and despues[n].startswith(tok[-1]):
                f["quedar"], f["razon"] = False, f"intento anterior de #{g['id']} (palabra a medias)"
                break
        if not f["quedar"] and f["razon"].startswith("intento anterior de #"):
            # lo que se dice entre un intento fallido y su repetición (comentarios, otras pruebas) también sobra
            gid = int(re.match(r"intento anterior de #(\d+)", f["razon"]).group(1))
            g = next(x for x in fichas if x["id"] == gid)
            if g["ini"] - f["fin"] <= 20:
                for h in fichas:
                    if f["id"] < h["id"] < gid and not h["razon"]:
                        h["quedar"], h["razon"] = False, f"entre un intento y su repetición (#{gid})"
        if f["quedar"] and f["texto"].rstrip().endswith(("...", "…")) and len(tok) <= 3:
            cerca = [t for g in fichas if g["id"] > f["id"] and g["ini"] - f["fin"] < 10 for t in g["_tok"]]
            if all(t in cerca for t in tok):
                f["quedar"], f["razon"] = False, "frase a medias (se dice entera después)"

    # comentarios sueltos al principio o al final de la toma: bloques muy cortos aislados por una pausa larga
    vivos = [f for f in fichas if f["quedar"]]
    if a.desde is None and len(vivos) > 2 and len(vivos[0]["_tok"]) <= 2 and vivos[1]["ini"] - vivos[0]["fin"] > 1.5:
        vivos[0]["quedar"], vivos[0]["razon"] = False, "antes de empezar (compruébalo)"
    if a.hasta is None:
        # lo que se dice después de la última pausa larga (> 0,8 s), si son pocas palabras: «listo», «vamos»…
        # Se repite hacia atrás mientras haya más colas cortas separadas por pausas MUY largas (> 3 s): una toma que
        # se interrumpe («temblor fuerte» … «deja de grabar») deja varios comentarios sueltos al final.
        hueco_minimo = 0.8
        while len(vivos) > 2:
            quitado = False
            for k in range(len(vivos) - 1, 0, -1):
                if vivos[k]["ini"] - vivos[k - 1]["fin"] > hueco_minimo:
                    cola = vivos[k:]
                    if sum(len(c["_tok"]) for c in cola) <= 5:
                        for c in cola:
                            c["quedar"], c["razon"] = False, "después de acabar (compruébalo)"
                        vivos = vivos[:k]
                        quitado = True
                    break
            if not quitado:
                break
            hueco_minimo = 3.0

    salida = [{k: v for k, v in f.items() if not k.startswith("_")} for f in fichas]
    guardar_json(os.path.join(a.trabajo, "cortes.json"), {"fuente": "toma.mp4", "bloques": salida})
    for f in salida:
        marca = "  " if f["quedar"] else "✕ "
        print(f"{marca}#{f['id']:>3} {f['ini']:7.2f}-{f['fin']:7.2f}  {f['texto']}" + (f"   ← {f['razon']}" if f["razon"] else ""))
    # Whisper (literal) a veces estira una palabra varios segundos y esconde debajo una frase repetida
    # (p. ej., una «o» de 4 s tapaba «o más reels» dicho dos veces). Avisa para revisarlas.
    largas = [w for w in palabras if w["fin"] - w["ini"] > 1.0
              and any(f["quedar"] and f["ini"] - 0.05 <= w["ini"] <= f["fin"] for f in salida)]
    if largas:
        print("\n⚠ Palabras de más de 1 s en bloques que se quedan (puede haber una repetición escondida):")
        for w in largas:
            print(f"   {w['ini']:7.2f}-{w['fin']:7.2f}  «{w.get('w', '').strip()}»"
                  "  → transcribe esa ventana sola y corrige los tiempos en palabras-literal.json")
    quedan = sum(f["fin"] - f["ini"] for f in salida if f["quedar"])
    print(f"\n✓ trabajo/cortes.json · {sum(1 for f in salida if f['quedar'])}/{len(salida)} bloques se quedan · "
          f"≈ {quedan:.1f} s de voz")


if __name__ == "__main__":
    ejecutar(principal)
