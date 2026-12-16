"""Paso 5 · Subtítulos: de trabajo/frases.txt a trabajo/subtitulos.json con los tiempos reales de cada trozo.

Cómo se escribe trabajo/frases.txt (UTF-8). Cada línea es una frase, por ejemplo:
  Contrataste un editor / para ahorrar / [tiempo]
  - « / » marca dónde cambia el subtítulo (golpes de 1-3 palabras, siguiendo el habla);
  - en cada línea, como mucho una palabra fuerte, suelta y entre corchetes: [tiempo] (los signos van fuera: [tiempo]?);
  - el texto sigue a trabajo/palabras.json palabra por palabra; se permite arreglar ortografía, tildes,
    mayúsculas, signos ¿? ¡! y pasar números a cifras («dos» → «2»).

Uso:
  python pasos/subtitulos.py --trabajo trabajo
Para (código 3) si frases.txt no casa con lo que se dice.
"""
import argparse
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import entorno  # noqa: E402,F401  (relanza con el Python de la skill)
import numpy as np  # noqa: E402
from util import Parada, audio_mono, ejecutar, energia_db, guardar_json, leer_json, normaliza  # noqa: E402

NUMEROS = {"cero": "0", "uno": "1", "una": "1", "dos": "2", "tres": "3", "cuatro": "4", "cinco": "5", "seis": "6",
           "siete": "7", "ocho": "8", "nueve": "9", "diez": "10", "cien": "100", "mil": "1000"}
MIN_TROZO = 0.30
# la palabra clave va sola en su trozo, entre corchetes; se le pueden pegar signos: «¿[tiempo]?», «[horas],»
CLAVE = r"[¿¡«\"]?\[[^\]]+\][?!.,:;…»\"]*"


def principal():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--trabajo", default="trabajo")
    a = ap.parse_args()
    T = lambda *p: os.path.join(a.trabajo, *p)  # noqa: E731

    palabras = (leer_json(T("palabras.json")) or {}).get("palabras")
    if not palabras:
        raise Parada("Falta trabajo/palabras.json (transcripción normal del cortado).")
    if not os.path.isfile(T("frases.txt")):
        raise Parada("Falta trabajo/frases.txt.", ["Escríbelo a partir de palabras.json (formato en la cabecera)."])
    lineas = [l.strip() for l in open(T("frases.txt"), encoding="utf-8") if l.strip() and not l.startswith("#")]

    # inicios de voz reales: Whisper puede ir 0,1-0,4 s desplazado; el trozo empieza cuando arranca la voz
    sr = 16000
    db = energia_db(audio_mono(T("cortado16k.wav"), sr), sr, 0.01)
    liso = np.convolve(db, np.ones(3) / 3, mode="same")
    thr = float(np.percentile(db, 15)) + 12
    arranques = [i * 0.01 for i in range(1, len(liso)) if liso[i] > thr >= liso[i - 1]]

    def afinar(t, previo_fin):
        # se busca el arranque de voz sobre todo HACIA ATRÁS (Whisper suele marcar tarde) y como mucho 0,08 s
        # después: más lejos suele ser el arranque de la palabra siguiente, y el subtítulo llegaría tarde
        cerca = [x for x in arranques if t - 0.25 <= x <= t + 0.08 and x >= previo_fin - 0.02]
        return min(cerca, key=lambda x: abs(x - t)) if cerca else t

    k = 0
    frases, errores = [], []
    for nl, linea in enumerate(lineas, 1):
        trozos_txt = [t.strip() for t in linea.split("/") if t.strip()]
        claves = sum(1 for t in trozos_txt if re.fullmatch(CLAVE, t))
        if claves > 1:
            errores.append(f"línea {nl}: más de una palabra clave")
        if any("[" in t and not re.fullmatch(CLAVE, t) for t in trozos_txt):
            errores.append(f"línea {nl}: la clave tiene que ir SOLA en su trozo: «{linea}»")
        trozos = []
        for t in trozos_txt:
            clave = bool(re.fullmatch(CLAVE, t))
            texto = re.sub(r"[\[\]]", "", t).strip()
            pals = []
            for p in texto.split():
                if k >= len(palabras):
                    errores.append(f"línea {nl}: sobra «{p}» (ya no quedan palabras en palabras.json)")
                    break
                esperado, escrito = normaliza(palabras[k]["w"]), normaliza(p)
                # una palabra escrita junta que Whisper partió en dos («2-3» → «2» «-3», «e-mail» → «e» «-mail»)
                if esperado != escrito and k + 1 < len(palabras) and "-" in p \
                        and esperado + normaliza(palabras[k + 1]["w"]) == escrito:
                    pals.append({"w": p, "ini": palabras[k]["ini"], "fin": palabras[k + 1]["fin"]})
                    k += 2
                    continue
                if esperado != escrito and NUMEROS.get(esperado) != escrito:
                    errores.append(f"línea {nl}: escribiste «{p}» pero se dice «{palabras[k]['w']}» ({palabras[k]['ini']:.2f} s)")
                    # se resincroniza para seguir revisando el resto: si lo escrito aparece unas palabras más
                    # adelante, faltaban palabras; si no, se toma como una palabra cambiada
                    adelante = [j for j in range(k + 1, min(k + 5, len(palabras)))
                                if normaliza(palabras[j]["w"]) == escrito or NUMEROS.get(normaliza(palabras[j]["w"])) == escrito]
                    k = (adelante[0] if adelante else k) + 1
                    continue
                pals.append({"w": p, "ini": palabras[k]["ini"], "fin": palabras[k]["fin"]})
                k += 1
            if pals:
                trozos.append({"texto": texto, "clave": clave, "palabras": pals})
        frases.append({"linea": nl, "trozos": trozos})
    if not errores and k < len(palabras):
        errores.append(f"faltan palabras al final de frases.txt: «{' '.join(w['w'] for w in palabras[k:k + 6])}…»")
    if errores:
        raise Parada(f"frases.txt no casa con lo que se dice ({len(errores)} {'cosa' if len(errores) == 1 else 'cosas'}; arréglalo todo de una vez).",
                     errores[:15])

    # tiempos: cada trozo empieza cuando arranca su primera palabra y dura hasta el siguiente trozo de la frase
    previo_fin = 0.0
    for f in frases:
        for t in f["trozos"]:
            t["ini"] = round(afinar(t["palabras"][0]["ini"], previo_fin), 3)
            previo_fin = t["palabras"][-1]["fin"]
    for f in frases:
        tr = f["trozos"]
        # trozos de menos de MIN_TROZO se unen al siguiente (nunca se empuja un subtítulo fuera de su palabra)
        unido = []
        for t in tr:
            if unido and not unido[-1]["clave"] and not t["clave"] and t["ini"] - unido[-1]["ini"] < MIN_TROZO:
                unido[-1]["texto"] += " " + t["texto"]
                unido[-1]["palabras"] += t["palabras"]
            else:
                unido.append(t)
        f["trozos"] = unido
    todos = [t for f in frases for t in f["trozos"]]
    for i, t in enumerate(todos):
        fin_voz = t["palabras"][-1]["fin"]
        siguiente = todos[i + 1]["ini"] if i + 1 < len(todos) else fin_voz + 0.6
        t["fin"] = round(min(siguiente, max(fin_voz + 0.35, t["ini"] + 0.4)), 3) if siguiente - fin_voz > 0.6 \
            else round(siguiente, 3)
    for f in frases:
        f["ini"], f["fin"] = f["trozos"][0]["ini"], f["trozos"][-1]["fin"]
    guardar_json(T("subtitulos.json"), {"frases": frases})
    print(f"✓ trabajo/subtitulos.json · {len(frases)} frases · {len(todos)} trozos · "
          f"{sum(1 for t in todos if t['clave'])} palabras clave")


if __name__ == "__main__":
    ejecutar(principal)
