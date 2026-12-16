"""Control · Re-escucha del vídeo cortado.

Compara lo que suena en el cortado (transcripción literal de cortado16k.wav) y busca:
  · frases repetidas (4 palabras seguidas que vuelven a aparecer cerca),
  · muletillas,
  · pausas de más de --pausa segundos,
  · diferencias entre la transcripción normal y la literal (palabra cortada o comida en un empalme).
    Si la diferencia no está junto a un empalme, o el empalme está limpio en el audio y las dos escuchas suenan
    casi igual, solo avisa (trabajo/avisos-reescucha.json): suele ser un error de Whisper, no del corte.

Uso:
  python pasos/revisar_cortes.py --trabajo trabajo
Necesita trabajo/palabras.json (normal) y trabajo/palabras-cortado-literal.json (literal), las dos del cortado.
Sale con código 3 si encuentra algo; si Claude lo ha comprobado y está bien, puede aceptarlo con
--aceptar "12.3,20.1" (segundos del cortado) y queda anotado en trabajo/aceptado.json.
"""
import argparse
import os
import sys
from difflib import SequenceMatcher

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import entorno  # noqa: E402,F401  (relanza con el Python de la skill)
from util import Parada, ejecutar, guardar_json, leer_json, normaliza  # noqa: E402

MULETILLAS = {"eh", "ehh", "ehm", "em", "emm", "mm", "mmm", "hmm", "uh", "um", "este", "ah"}
CERCA = 0.35        # una diferencia a menos de esto de un empalme se achaca a ese empalme (s)


def preparar_audio(T):
    """Devuelve una función t → «sin empalme» | «limpio» | «con voz en el corte» | «sin respiro» para el empalme
    más cercano al segundo t del cortado, medido con la energía del audio (como en cortar.py y espectros.py)."""
    import numpy as np
    from util import audio_mono, energia_db
    tramos = (leer_json(T("tramos.json")) or {}).get("tramos", [])
    cortes_t = [tr["ini"] for tr in tramos[1:]]
    if not cortes_t or not os.path.isfile(T("cortado16k.wav")):
        return lambda t: "sin empalme"
    db = energia_db(audio_mono(T("cortado16k.wav")), 16000, 0.01)
    base = energia_db(audio_mono(T("audio16k.wav")), 16000, 0.01) if os.path.isfile(T("audio16k.wav")) else db
    voz = float(np.percentile(base, 15)) + 8

    def veredicto(t):
        c = min(cortes_t, key=lambda x: abs(x - t))
        if abs(c - t) > CERCA:
            return "sin empalme"
        k = int(round(c / 0.01))
        if db[max(0, k - 1):k + 1].max() > voz:
            return "con voz en el corte"
        antes = db[max(0, k - 5):k][::-1]
        despues = db[k:k + 5]
        hueco = (next((j for j, v in enumerate(antes) if v > voz), len(antes))
                 + next((j for j, v in enumerate(despues) if v > voz), len(despues))) * 0.01
        return "limpio" if hueco >= 0.02 else "sin respiro"
    return veredicto


def principal():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--trabajo", default="trabajo")
    ap.add_argument("--pausa", type=float, default=0.8)
    ap.add_argument("--aceptar", default="", help="segundos del cortado ya comprobados, separados por comas")
    a = ap.parse_args()
    T = lambda *p: os.path.join(a.trabajo, *p)  # noqa: E731
    normal = (leer_json(T("palabras.json")) or {}).get("palabras")
    literal = (leer_json(T("palabras-cortado-literal.json")) or {}).get("palabras")
    if not normal or not literal:
        raise Parada("Faltan las transcripciones del cortado.",
                     ["transcribir.py --audio trabajo/cortado16k.wav --salida trabajo/palabras.json",
                      "transcribir.py --audio trabajo/cortado16k.wav --salida trabajo/palabras-cortado-literal.json --literal"])
    aceptado = leer_json(T("aceptado.json"), {"segundos": []})
    for s in filter(None, (x.strip() for x in a.aceptar.split(","))):
        aceptado["segundos"].append(float(s))
    guardar_json(T("aceptado.json"), aceptado)
    ok = lambda t: any(abs(t - s) < 1.0 for s in aceptado["segundos"])  # noqa: E731

    problemas, avisos = [], []
    tok =[(normaliza(w["w"]), w) for w in literal if normaliza(w["w"])]
    for i, (t, w) in enumerate(tok):
        # «este» pegado a la palabra siguiente («este video») es parte de la frase, no muletilla
        este_frase = t == "este" and i + 1 < len(tok) and tok[i + 1][1]["ini"] - w["fin"] < 0.12
        if t in MULETILLAS and not este_frase and not ok(w["ini"]):
            problemas.append(f"{w['ini']:.2f} s · muletilla «{w['w']}»")
    for i in range(len(tok) - 3):
        trozo = [x[0] for x in tok[i:i + 4]]
        for j in range(i + 1, min(len(tok) - 3, i + 30)):
            if [x[0] for x in tok[j:j + 4]] == trozo and tok[j][1]["ini"] - tok[i][1]["ini"] < 20:
                t0 = tok[i][1]["ini"]
                if not ok(t0):
                    problemas.append(f"{t0:.2f} s · se repite «{' '.join(trozo)}» en {tok[j][1]['ini']:.2f} s")
                break
    for w0, w1 in zip(literal, literal[1:]):
        if w1["ini"] - w0["fin"] > a.pausa and not ok(w0["fin"]):
            problemas.append(f"{w0['fin']:.2f} s · pausa de {w1['ini'] - w0['fin']:.1f} s")
    # normal frente a literal: palabras que solo aparecen en una de las dos. Antes de parar se mira el audio:
    # si la diferencia no está junto a un empalme, o el empalme está limpio (silencio a los dos lados del corte)
    # y las dos escuchas suenan casi igual («contratar»/«contatar»), es un error de Whisper → solo aviso.
    empalme_limpio = preparar_audio(T)
    A = [normaliza(w["w"]) for w in normal if normaliza(w["w"])]
    B = [x[0] for x in tok]
    for op, i1, i2, j1, j2 in SequenceMatcher(None, A, B, autojunk=False).get_opcodes():
        if op == "equal":
            continue
        t0 = normal[min(i1, len(normal) - 1)]["ini"]
        if ok(t0):
            continue
        a_txt, b_txt = " ".join(A[i1:i2]) or "—", " ".join(B[j1:j2]) or "—"
        texto = f"{t0:.2f} s · las dos escuchas no coinciden: «{a_txt}» / «{b_txt}»"
        parecidas = SequenceMatcher(None, a_txt, b_txt).ratio() >= 0.75
        veredicto = empalme_limpio(t0)
        if parecidas and veredicto in ("sin empalme", "limpio"):
            avisos.append(f"{texto} → parece error de Whisper ({veredicto} cerca; el audio no muestra voz cortada)")
        else:
            problemas.append(f"{texto} (¿palabra cortada en un empalme? empalme {veredicto})")
    # lo que debería sonar (bloques que se quedan en cortes.json) frente a lo que suena
    cortes = leer_json(T("cortes.json"))
    if (leer_json(T("tramos.json")) or {}).get("entero"):
        cortes = None      # vídeo que ya venía cortado (--entero): no se compara con los bloques del corte grueso
    if cortes:
        esperado = [normaliza(x) for b in cortes["bloques"] if b["quedar"] for x in b["texto"].split() if normaliza(x)]
        for op, i1, i2, j1, j2 in SequenceMatcher(None, esperado, A, autojunk=False).get_opcodes():
            if op in ("delete", "replace"):
                t0 = normal[min(j1, len(normal) - 1)]["ini"]
                if ok(t0):
                    continue
                e_txt, s_txt = " ".join(esperado[i1:i2]), " ".join(A[j1:j2]) or "—"
                texto = f"{t0:.2f} s · falta «{e_txt}» (suena «{s_txt}»)"
                veredicto = empalme_limpio(t0)
                if (op == "replace" and SequenceMatcher(None, e_txt, s_txt).ratio() >= 0.75
                        and veredicto in ("sin empalme", "limpio")):
                    avisos.append(f"{texto} → parece error de Whisper ({veredicto} cerca)")
                else:
                    problemas.append(f"{texto} (empalme {veredicto})")
    for av in avisos:
        print(f"⚠ {av}")
    if avisos:
        guardar_json(T("avisos-reescucha.json"), {"avisos": avisos})
    if problemas:
        raise Parada("La re-escucha del cortado ha encontrado cosas que revisar.", problemas + [
            "Corrige cortes.json y vuelve a cortar, o, si lo has comprobado y está bien, repite con --aceptar \"<s1>,<s2>\" (segundos separados por comas)."])
    print(f"✓ cortes limpios · {len(normal)} palabras · sin repeticiones, muletillas ni pausas largas")


if __name__ == "__main__":
    ejecutar(principal)
