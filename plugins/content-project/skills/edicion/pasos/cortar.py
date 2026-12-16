"""Paso 3c · Cortar según trabajo/cortes.json.

Cada bloque que se queda se ajusta a la voz real (energía del audio, no los tiempos de Whisper): empieza un poco
antes de que arranque la voz y acaba un poco después de que se apague. Las pausas largas se acortan.
Cada empalme lleva un fundido de audio de pocos milisegundos para que no haya chasquidos.

Margen: por defecto, unos fotogramas antes y después de la voz real (marca.json → cortes.antes_fotogramas = 1 y
cortes.despues_fotogramas = 1). Se puede dar en fotogramas (--antes-fotogramas/--despues-fotogramas) o en segundos
(--antes/--despues).

Ajustes de un corte concreto (lo que pide el alumno en texto: «en el corte 3 deja 2 fotogramas más antes»):
trabajo/ajustes.json → {"3": {"antes": 2, "despues": -1}}. «antes» = fotogramas que se añaden (+) o quitan (−) al
arranque de la frase que entra en ese corte; «despues» = lo mismo al final de la frase que sale.

Uso:
  python3 pasos/cortar.py --trabajo trabajo --marca <marca.json> [--pausa 0.30] [--antes-fotogramas 1] [--despues-fotogramas 1]
Deja: trabajo/cortado.mp4 (la vista previa), trabajo/cortado16k.wav, trabajo/tramos.json,
trabajo/hojas/empalmes.txt y trabajo/lista-cortes.md (cada corte numerado, con sus tiempos y qué se quitó).
Para (código 3) si un empalme cae encima de la voz.
Con --entero no corta nada: para un vídeo que ya viene cortado (de otro programa) que solo va a animarse.
Después: transcribir cortado16k.wav (modo normal) → trabajo/palabras.json, el reloj del resto de pasos.
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import entorno  # noqa: E402,F401  (relanza con el Python de la skill)
import numpy as np  # noqa: E402
from util import SKILL, Parada, audio_mono, ejecutar, energia_db, ff, guardar_json, leer_json, sonda  # noqa: E402

PASO = 0.01  # ventana de energía (s)


def calcular_tramos(x, cortes, literal, duracion, antes=0.04, despues=0.02, pausa=0.30, cola=0.8, sr=16000,
                    sibilante_max=0.25):
    """Tramos [ini, fin] de la toma que se quedan. Separado del corte para poder calibrarlo solo con audio."""
    a = argparse.Namespace(antes=antes, despues=despues, pausa=pausa, cola=cola, sibilante=sibilante_max)
    info = {"duracion": duracion}
    db = energia_db(x, sr, PASO)
    liso = np.convolve(db, np.ones(3) / 3, mode="same")
    fondo = float(np.percentile(db, 15))
    umbral = fondo + 8          # «hay sonido» (calibrado con cortes hechos a mano: el editor corta donde la voz
    #                             cae a unos 6-8 dB por encima del ruido de la sala)
    # sibilantes («s», «z», «ch»): casi no tienen energía total, pero sí muchos agudos (> 4 kHz). Una «s» final
    # o inicial cae por debajo del umbral y el corte la partiría: se detectan aparte, con la energía de agudos.
    n = int(sr * PASO)
    marcos = x[: len(x) // n * n].reshape(-1, n)
    espectro = np.abs(np.fft.rfft(marcos * np.hanning(n), axis=1))
    frec = np.fft.rfftfreq(n, 1 / sr)
    agudos = 20 * np.log10(np.sqrt((espectro[:, frec > 4000] ** 2).mean(axis=1)) + 1e-9)
    agudos = np.convolve(agudos, np.ones(3) / 3, mode="same")
    sibilante = agudos > float(np.percentile(agudos, 15)) + 12
    sibilante = np.concatenate([sibilante, np.zeros(max(0, len(db) - len(sibilante)), bool)])[: len(db)]

    def en(t):
        return min(max(int(t / PASO), 0), len(db) - 1)

    # 1) regiones con sonido (se unen huecos < 0,12 s: oclusivas como la «p» o la «t» dentro de una palabra)
    sonido = liso > umbral
    regiones, ini = [], None
    for i, v in enumerate(sonido):
        if v and ini is None:
            ini = i
        elif not v and ini is not None:
            regiones.append([ini * PASO, i * PASO])
            ini = None
    if ini is not None:
        regiones.append([ini * PASO, len(sonido) * PASO])
    unidas = []
    for r in regiones:
        if unidas and r[0] - unidas[-1][1] < 0.12:
            unidas[-1][1] = r[1]
        else:
            unidas.append(r)
    regiones = [r for r in unidas if r[1] - r[0] >= 0.05]

    # 2) cada región es de un bloque que se queda, de uno que se quita, o ruido (ninguna palabra cerca)
    bloques = cortes["bloques"]
    def bloque_de(w):
        c = (w["ini"] + w["fin"]) / 2
        for b in bloques:
            if b["ini"] - 0.01 <= c <= b["fin"] + 0.01:
                return b
        return None
    palabras = [(w, bloque_de(w)) for w in literal]
    palabras = [(w, b) for w, b in palabras if b is not None]
    # recortes dentro de un bloque: "quitar_inicio": n / "quitar_final": n palabras (para apretar una frase)
    recortadas = []
    for b in bloques:
        suyas = [k for k, (w, bb) in enumerate(palabras) if bb is b]
        fuera = set(suyas[:int(b.get("quitar_inicio", 0))]) | set(suyas[len(suyas) - int(b.get("quitar_final", 0)):])
        for k in fuera:
            recortadas.append(k)
    for k in recortadas:
        w, b = palabras[k]
        palabras[k] = (w, {"id": f"{b['id']}-recorte", "quedar": False, "ini": w["ini"], "fin": w["fin"]})
    bloques = bloques + [b for _, b in (palabras[k] for k in recortadas)]
    # una región sin silencio dentro puede juntar el final de un bloque que se queda con el principio de uno que se
    # quita («no porque no sepa, sino porque la IA…»): se parte por el punto de menos energía entre las dos palabras
    def parte(r0, r1):
        dentro = [(w, b) for w, b in palabras if w["fin"] > r0 and w["ini"] < r1]
        for (w0, b0), (w1, b1) in zip(dentro, dentro[1:]):
            if b0["quedar"] != b1["quedar"]:
                # Whisper puede ir 0,2-0,4 s desplazado: se busca en todo el par de palabras (más un margen) y,
                # entre los huecos de verdad (por debajo del umbral de voz), el más cercano a su frontera.
                frontera = (w0["fin"] + w1["ini"]) / 2
                i0 = en(max(r0, min(w0["ini"], w0["fin"] - 0.08) - 0.08))
                i1 = en(min(r1, max(w1["fin"], w1["ini"] + 0.08) + 0.08))
                if i1 > i0:
                    huecos = [i for i in range(i0, i1 + 1) if liso[i] < umbral]
                    if huecos:
                        c = min(huecos, key=lambda i: (abs(i * PASO - frontera), liso[i])) * PASO
                    else:
                        c = (i0 + int(np.argmin(liso[i0:i1 + 1]))) * PASO
                    if r0 + 0.05 < c < r1 - 0.05:
                        return parte(r0, c) + parte(c, r1)
        return [[r0, r1]]
    regiones = [p for r in regiones for p in parte(*r)]
    etiquetadas = []
    for r0, r1 in regiones:
        solape = {}
        for w, b in palabras:
            s0 = min(r1, w["fin"]) - max(r0, w["ini"])
            if s0 > 0:
                solape[b["id"]] = solape.get(b["id"], 0) + s0
        if not solape:     # Whisper a veces desplaza un poco las palabras: la más cercana a menos de 0,3 s
            cerca = [(min(abs(w["ini"] - r1), abs(w["fin"] - r0)), b["id"]) for w, b in palabras]
            cerca = [c for c in cerca if c[0] < 0.3]
            if cerca:
                solape[min(cerca)[1]] = 1e-3
        if not solape:
            continue                                    # ruido suelto: fuera
        bid = max(solape, key=solape.get)
        b = next(x for x in bloques if x["id"] == bid)
        etiquetadas.append({"ini": r0, "fin": r1, "bloque": bid, "quedar": b["quedar"]})
    if os.environ.get("CP_DEPURAR"):
        for r in etiquetadas:
            print(f"    región {r['ini']:7.2f}-{r['fin']:7.2f} bloque #{r['bloque']} {'queda' if r['quedar'] else 'fuera'}")

    # 3) ruidos al borde de una frase: un sonido corto (< 0,35 s) separado por una pausa de la voz de su frase
    #    suele ser una respiración, un chasquido o un «mm», no una palabra
    for k, r in enumerate(etiquetadas):
        if not r["quedar"] or r["fin"] - r["ini"] >= 0.35:
            continue
        sig = etiquetadas[k + 1] if k + 1 < len(etiquetadas) else None
        ant = etiquetadas[k - 1] if k > 0 else None
        # (se mira la región vecina aunque Whisper la haya puesto en otro bloque: sus tiempos bailan)
        aislado_antes = bool(sig and sig["quedar"] and 0.25 <= sig["ini"] - r["fin"] <= 1.2 and (
            not ant or r["ini"] - ant["fin"] >= 0.25))
        aislado_despues = bool(ant and ant["quedar"] and 0.25 <= r["ini"] - ant["fin"] <= 1.2 and (
            not sig or sig["ini"] - r["fin"] >= 0.25) and not aislado_antes)
        if aislado_antes or aislado_despues:
            r["quedar"] = False
            r["ruido"] = True

    # 4) tramos: regiones que se quedan, con margen, y pausas largas acortadas
    tramos = []
    for k, r in enumerate(etiquetadas):
        if not r["quedar"]:
            continue
        j = en(r["ini"])
        # nunca se retrocede dentro de una región que se quita (la palabra de antes, pegada sin pausa)
        tope = en(etiquetadas[k - 1]["fin"]) if k > 0 and not etiquetadas[k - 1]["quedar"] else 0
        while j > tope and (liso[j - 1] > fondo + 4 or sibilante[j - 1]) and r["ini"] - (j - 1) * PASO <= 0.25:
            j -= 1          # la voz que arranca suave («escríbeme», «si…») empieza antes de cruzar el umbral
        # una sílaba suelta justo antes, tras un hueco de ≤ 0,15 s («Es… críbeme»), es parte de la palabra:
        # si hay voz de verdad (por encima del umbral) ahí, el tramo empieza en ella
        previa = [i for i in range(j - 1, max(tope, j - 16) - 1, -1) if liso[i] > umbral]
        if previa:
            j = previa[0]
            while j > tope and (liso[j - 1] > fondo + 4 or sibilante[j - 1]) and r["ini"] - (j - 1) * PASO <= 0.45:
                j -= 1
        # y la «s» final se alarga hasta --sibilante s (0,25 = entera; 0 = en seco),
        # sin entrar en una región que se quita
        e = en(r["fin"])
        sig = etiquetadas[k + 1] if k + 1 < len(etiquetadas) else None
        tope_fin = en(sig["ini"]) if sig and not sig["quedar"] else len(db) - 1
        while e < tope_fin and sibilante[e] and e * PASO - r["fin"] < a.sibilante + 0.005:
            e += 1
        ini, fin = j * PASO - a.antes, max(r["fin"], e * PASO) + a.despues
        if tramos and ini - tramos[-1][1] <= a.pausa and etiquetadas[k - 1]["quedar"]:
            tramos[-1][1] = fin
        else:
            tramos.append([ini, fin])
    # sin solaparse con lo que se quita
    quitadas = [r for r in etiquetadas if not r["quedar"]]
    for t in tramos:
        for q in quitadas:
            if q["fin"] <= t[0] + a.antes + 0.001 and q["fin"] > t[0] - 0.02:
                # si lo que se quita acaba en silencio (un hueco corto, p. ej. antes de una respiración que lleva a
                # la frase buena), el tramo puede arrancar dentro de ese silencio en vez de 0,02 s después
                sil = liso[en(q["fin"] - 0.03): en(q["fin"]) + 1]
                t[0] = q["fin"] - 0.02 if len(sil) and sil.max() < umbral else q["fin"] + 0.02
            if q["ini"] >= t[1] - a.despues - 0.001 and q["ini"] < t[1] + 0.02:
                t[1] = q["ini"] - 0.02
    if tramos:
        tramos[-1][1] += a.cola                      # el final respira un poco (no corta en seco)
        tramos[0][0] = max(0.0, tramos[0][0])
        tramos[-1][1] = min(info["duracion"] - 0.05, tramos[-1][1])
    tramos = [[round(i, 3), round(f, 3)] for i, f in tramos if f - i >= 0.15]
    # Los tramos se montan en el ORDEN DE LOS BLOQUES de cortes.json (gancho «B»: una frase movida al principio).
    # Por defecto ese orden es el del vídeo y no cambia nada.
    orden = {id(b): k for k, b in enumerate(bloques)}
    def puesto(t):
        sol = [(min(t[1], b["fin"]) - max(t[0], b["ini"]), orden[id(b)]) for b in bloques if b.get("quedar")]
        sol = [x for x in sol if x[0] > 0]
        return max(sol)[1] if sol else 10 ** 6
    tramos = sorted(tramos, key=lambda t: (puesto(t), t[0]))
    if not tramos:
        raise Parada("No queda nada que cortar: todos los bloques están en «quedar»: false.")
    ruidos = [r for r in etiquetadas if r.get("ruido")]
    if ruidos:
        print("  ruidos quitados al borde de frase: " + ", ".join(f"{r['ini']:.2f}-{r['fin']:.2f}" for r in ruidos))
    return tramos, ruidos, db, umbral


def reloj(t):
    return f"{int(t // 60)}:{t % 60:05.2f}"


def escribir_lista(ruta, mapa, bloques, fps, a):
    """Lista legible de cortes: el alumno la lee junto a la vista previa y pide ajustes en texto."""
    filas = []
    for k in range(1, len(mapa)):
        sale, entra = mapa[k - 1], mapa[k]
        hueco = entra["toma_ini"] - sale["toma_fin"]
        quitado = [b["texto"] for b in bloques if not b.get("quedar", True)
                   and b["ini"] < entra["toma_ini"] and b["fin"] > sale["toma_fin"]]
        que = ("«" + " … ".join(quitado) + "»") if quitado else ("pausa o respiración" if hueco < 1.5 else "silencio largo")
        filas.append(f"| {k} | {reloj(entra['ini'])} | {reloj(sale['toma_fin'])} → {reloj(entra['toma_ini'])} | "
                     f"{hueco:.2f} s | {que} |")
    with open(ruta, "w", encoding="utf-8") as fh:
        fh.write(f"# Lista de cortes\n\nVista previa: `cortado.mp4` · {len(mapa) - 1} cortes · dura {reloj(mapa[-1]['fin'])}"
                 f" · margen {a.antes * fps:.0f} fotogramas antes y {a.despues * fps:.0f} después de la voz\n\n"
                 "| Corte | En la vista previa | En la toma original | Se quita | Qué se quitó |\n|---|---|---|---|---|\n")
        fh.write("\n".join(filas) + "\n\n")
        fh.write("Para pedir un cambio, escríbelo en texto, por ejemplo:\n"
                 "- «En el corte 3 se come la primera sílaba: deja 2 fotogramas más antes.»\n"
                 "- «En el corte 5 se queda aire al final de la frase: quita 2 fotogramas.»\n"
                 "- «Vuelve a poner la frase que quitaste en el corte 7.»\n"
                 "- «Todos los cortes van muy pegados: dale 1 fotograma más de margen a todos.»\n")


def principal():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--trabajo", default="trabajo")
    ap.add_argument("--pausa", type=float, default=0.30, help="pausa máxima que se deja entre frases (s)")
    ap.add_argument("--antes", type=float, default=0.04, help="margen antes de que arranque la voz (s)")
    ap.add_argument("--despues", type=float, default=0.02, help="margen después de que acabe la voz (s)")
    ap.add_argument("--antes-fotogramas", type=float, default=None, help="margen antes de la voz, en fotogramas")
    ap.add_argument("--despues-fotogramas", type=float, default=None, help="margen después de la voz, en fotogramas")
    ap.add_argument("--cola", type=float, default=0.8, help="silencio que se deja tras la última palabra (s)")
    ap.add_argument("--sibilante", type=float, default=0.25,
                    help="cuánto se deja sonar una «s» final tras la voz (s): 0,25 entera · 0 en seco")
    ap.add_argument("--fundido", type=float, default=0.008, help="fundido de audio en cada empalme (s)")
    ap.add_argument("--marca", default=None, help="tu marca.json: si tiene «cortes», manda sobre los valores por defecto")
    ap.add_argument("--entero", action="store_true",
                    help="no cortar: la toma ya es un corte pulido (viene cortado de otro programa); se usa entera")
    a = ap.parse_args()
    T = lambda *p: os.path.join(a.trabajo, *p)  # noqa: E731
    preferencias = dict((leer_json(os.path.join(SKILL, "marca", "base.json"), {}) or {}).get("cortes", {}))
    propias = (leer_json(a.marca, {}) or {}).get("cortes", {}) if a.marca else {}
    for clave in ("antes", "despues"):                 # si tu marca da segundos y no fotogramas, mandan tus segundos
        if clave in propias and f"{clave}_fotogramas" not in propias:
            preferencias.pop(f"{clave}_fotogramas", None)
    preferencias.update(propias)
    for clave in ("antes", "despues", "cola", "pausa", "sibilante"):
        if clave in preferencias and f"--{clave}" not in sys.argv:
            setattr(a, clave, float(preferencias[clave]))

    toma = T("toma.mp4")
    info = sonda(toma)
    fps_toma = info["fps"] or 30.0
    for clave in ("antes", "despues"):
        n = getattr(a, f"{clave}_fotogramas")
        if n is None and f"{clave}_fotogramas" in preferencias and f"--{clave}" not in sys.argv:
            n = float(preferencias[f"{clave}_fotogramas"])
        if n is not None:
            setattr(a, clave, round(n / fps_toma, 4))
    print(f"  margen: {a.antes * fps_toma:.1f} fotogramas antes · {a.despues * fps_toma:.1f} después", flush=True)
    sr = 16000
    if a.entero:
        tramos, cortes, db, umbral = [[0.0, round(info["duracion"], 3)]], None, None, 0.0
    else:
        cortes = leer_json(T("cortes.json"))
        if not cortes:
            raise Parada("Falta trabajo/cortes.json.", ["Lanza pasos/proponer_cortes.py y revísalo."])
        x = audio_mono(T("audio16k.wav"), sr)
        literal = (leer_json(T("palabras-literal.json")) or {}).get("palabras", [])
        tramos, ruidos, db, umbral = calcular_tramos(x, cortes, literal, info["duracion"], a.antes, a.despues, a.pausa,
                                                   a.cola, sr, sibilante_max=a.sibilante)

    # ajustes de cortes concretos pedidos por el alumno (en fotogramas), numerados como en lista-cortes.md
    ajustes = leer_json(T("ajustes.json"), {}) or {}
    for num, aj in ajustes.items():
        k = int(num)
        if a.entero or not 1 <= k < len(tramos):
            raise Parada(f"ajustes.json: no hay un corte {num} (hay {max(0, len(tramos) - 1)}).")
        tramos[k][0] = round(tramos[k][0] - float(aj.get("antes", 0)) / fps_toma, 3)
        tramos[k - 1][1] = round(tramos[k - 1][1] + float(aj.get("despues", 0)) / fps_toma, 3)
        print(f"  ajuste corte {k}: antes {aj.get('antes', 0):+} · después {aj.get('despues', 0):+} fotogramas")

    def en(t):
        return min(max(int(t / PASO), 0), len(db) - 1)

    # control: ningún borde encima de la voz
    malos = []
    if a.entero:
        tramos_control = []
    else:
        tramos_control = tramos
    for i, f in tramos_control:
        for borde, nombre in ((i, "inicio"), (f, "final")):
            if borde <= 0.02 or borde >= len(db) * PASO - 0.02:
                continue        # el principio y el final de la toma no son empalmes: ahí no se corta nada
            ventana = db[en(borde - 0.01): en(borde + 0.01) + 1]
            if len(ventana) and ventana.max() > umbral + 8:
                malos.append(f"{nombre} en {borde:.2f} s: hay voz ({ventana.max():.0f} dB, silencio < {umbral:.0f})")
    if malos:
        raise Parada("Algún empalme cae encima de la voz.", malos + [
            "Revisa esos bloques en cortes.json (¿una palabra pegada a otra que se quita?) o ajusta --antes/--despues."])

    # corte: cada tramo se codifica por separado (con fundidos mínimos de audio en sus bordes) y se unen
    os.makedirs(T("tmp", "tramos"), exist_ok=True)
    lista = T("tmp", "tramos", "lista.txt")
    print(f"▶ cortando {len(tramos)} tramos…", flush=True)
    # El audio NO se corta con ffmpeg tramo a tramo: con -ss/-t sobre AAC cada tramo salía hasta 20 ms más corto
    # que su vídeo y, al unirlos, el audio se iba adelantando (≈5 fotogramas tras
    # 20 tramos). Se decodifica la toma entera una vez y se corta muestra a muestra con los mismos bordes del vídeo.
    SR_AUDIO = 48000
    toma_audio = np.frombuffer(ff("-i", toma, "-map", "0:a:0", "-ac", 2, "-ar", SR_AUDIO, "-f", "f32le", "-",
                                  capturar=True), dtype=np.float32).reshape(-1, 2)
    fundido = max(1, int(a.fundido * SR_AUDIO))
    rampa = np.linspace(0.0, 1.0, fundido, dtype=np.float32)[:, None]
    partes_audio, cursor_a = [], 0.0
    with open(lista, "w", encoding="utf-8") as fh:
        for n, (i, f) in enumerate(tramos):
            # bordes en fotogramas exactos: así el audio y el vídeo de cada tramo duran lo mismo y no se desfasan
            fr = info["fps"]
            i = round(i * fr) / fr
            nf = max(1, round((f - i) * fr))
            d = nf / fr
            parte = T("tmp", "tramos", f"t{n:03d}.mov")
            ff("-ss", f"{i:.5f}", "-i", toma, "-frames:v", nf, "-t", f"{d:.5f}", "-map", "0:v:0", "-an",
               "-c:v", "libx264", "-preset", "medium", "-crf", 16, parte)
            fh.write(f"file '{os.path.abspath(parte)}'\n")
            # muestras: posición acumulada redondeada (sin deriva) y fundido mínimo en cada borde
            largo = round((cursor_a + d) * SR_AUDIO) - round(cursor_a * SR_AUDIO)
            cursor_a += d
            s0 = round(i * SR_AUDIO)
            trozo = toma_audio[s0:s0 + largo].copy()
            if len(trozo) < largo:
                trozo = np.vstack([trozo, np.zeros((largo - len(trozo), 2), np.float32)])
            k = min(fundido, len(trozo) // 2)
            if k:
                trozo[:k] *= rampa[-k:] if k < fundido else rampa
                trozo[-k:] *= (rampa[-k:] if k < fundido else rampa)[::-1]
            partes_audio.append(trozo)
    salida = T("cortado.mp4")
    import wave
    pcm = (np.clip(np.vstack(partes_audio), -1.0, 1.0) * 32767).astype("<i2")
    with wave.open(T("cortado.wav"), "wb") as wav:
        wav.setnchannels(2)
        wav.setsampwidth(2)
        wav.setframerate(SR_AUDIO)
        wav.writeframes(pcm.tobytes())
    ff("-f", "concat", "-safe", 0, "-i", lista, "-i", T("cortado.wav"), "-map", "0:v:0", "-map", "1:a:0",
       "-c:v", "copy", "-c:a", "aac", "-b:a", "320k", salida)
    ff("-i", T("cortado.wav"), "-ac", 1, "-ar", sr, T("cortado16k.wav"))

    cursor, mapa = 0.0, []
    for n, (i, f) in enumerate(tramos):
        i_r = round(i * info["fps"]) / info["fps"]
        d = max(1, round((f - i_r) * info["fps"])) / info["fps"]
        mapa.append({"toma_ini": i, "toma_fin": f, "ini": round(cursor, 3), "fin": round(cursor + d, 3)})
        cursor += d
    guardar_json(T("tramos.json"), {"tramos": mapa, "duracion": round(cursor, 3), "entero": a.entero})
    os.makedirs(T("hojas"), exist_ok=True)
    with open(T("hojas", "empalmes.txt"), "w", encoding="utf-8") as fh:
        for m in mapa[1:]:
            fh.write(f"{m['ini']:.2f} s del cortado (toma {m['toma_ini']:.2f})\n")
    escribir_lista(T("lista-cortes.md"), mapa, (cortes or {}).get("bloques", []), info["fps"] or 30.0, a)
    print(f"✓ {salida} · {cursor:.1f} s (de {info['duracion']:.1f}) · {len(tramos) - 1} empalmes")
    print(f"  Lista de cortes para el alumno: {T('lista-cortes.md')}")
    print("  Siguiente: transcribir cortado16k.wav en modo normal → trabajo/palabras.json y pasos/revisar_cortes.py")


if __name__ == "__main__":
    ejecutar(principal)
