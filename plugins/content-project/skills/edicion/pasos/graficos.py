"""Paso 3 (Animar) · Gráficos y subtítulos con HyperFrames.

Lee trabajo/plan.json, trabajo/subtitulos.json, trabajo/palabras.json, trabajo/encuadre.json y tu marca, y genera
un proyecto de HyperFrames en trabajo/graficos/ (index.html editable en HyperFrames Studio). Después lo renderiza
en una capa transparente (WebM) del mismo largo que el vídeo cortado.

Uso:
  python3 pasos/graficos.py --trabajo trabajo --marca "<Mis reels>/00_mi-marca/marca.json" [--solo-html]

Formato de plan.json (ejemplos de cada tipo en references/banco.md):
{
  "graficos": [
    {"id": "gancho", "tipo": "titular", "en": "Contrataste", "texto": "¿Ahora [supervisas] a tu editor?", "dura": 2.0},
    {"id": "g1", "tipo": "cifra", "en": "horas", "valor": 10, "prefijo": "+", "sufijo": " h", "texto": "a la semana"}
  ],
  "golpes": "auto",
  "golpes_extra": [1.9]
}
- "en": la palabra que lo dispara (como suena en palabras.json; "n": 2 = la 2.ª vez). Entra 0,12 s antes.
- "dura" (segundos) o "hasta" (otra palabra; "n_hasta"): el gráfico se va justo ANTES de esa palabra, para que su
  subtítulo se vea; con "hasta_incluida": true se queda mientras se dice. Por defecto, la duración del tipo.
- Si un gráfico tapa el subtítulo de una frase que no es la suya, el script avisa («se dice sin texto») y
  controles.py no da el reel por listo.
- [corchetes] en un texto = color de acento.
- "sonido": efecto propio del gráfico (whoosh, pop, click, golpe, subida, ding, o "no"); "riser": true añade un
  riser (subida.wav) que sube hasta el gráfico.
- "golpes_extra": segundos donde añadir un golpe de zoom suave además de los automáticos (si el control de ritmo para).
- Movimiento (marca.json → movimiento): "estilo": "suave" (SUAVE = cubic-bezier(0.22, 1, 0.36, 1), sin rebote, con
  desenfoque y "deriva") o "rapido". "wiggle_px"/"wiggle_grados": vaivén de todas las animaciones; "velocidad": 0.6-1.
EL BANCO (references/banco.md, 21 animaciones):
- LETRAS, sobre la persona: "titular", "frase" (marcas: resaltador, circulo, subrayado, tachar, correccion;
  "entrada": "desenfoque" o "juntar"; "titulo": título de 1 línea encima de la cabeza; "impacto": {"en", "rojo",
  "temblor", "zoom", "elementos": "monedas"} = marco rojo que late, golpe de zoom y temblor en la palabra), "palabra",
  "cifra".
- CUADROS E ICONOS, bajo la cara: "lista", "pastillas", "tarjeta", "crece", "seleccion", "calendario" (disco que gira y
  se posa: "arriba", "texto", "cuenta" [{"valor", "en"}], "abajo" + "abajo_en").
- PANTALLA DIVIDIDA: "dividida" (abajo).
- PANTALLA COMPLETA (tapa a la persona; entra y sale tapando un corte):
  "escena" con "fondo": "papel" o "noche", "arriba", "texto", "abajo", "icono" o "items" (barras);
  "escena" + "esferas": true (esfera destacada: "texto" + "texto_en", "arriba", "abajo" + "abajo_en");
  "escena" + "rueda": true (rueda de esferas que gira y se enciende: "arriba", "base", "items" con "en");
  "escena" + "radar": true (ondas y pastillas: "arriba", "items" con "en");
  "escena" + "cerebro": "🧠" y "orbitan": [emojis] (disco con emoji, emojis que salen y textos que salen de máscaras);
  "lienzo" (papel: "etiqueta" + "texto" en caja discontinua que dibuja un cursor, "texto_en"; "objeto" (emoji) +
  "objeto_titulo", "objeto_en"; "banda" que barre en diagonal, "banda_en").
- CIERRE: "cta" (botón con cursor) o "mensaje" (barra de mensaje que se escribe sola + clic).
- Subtítulo normal = 1 línea; texto con diseño = 2 líneas como máximo. Escenas: contenido al 80 %, lejos de bordes.
REGLAS DE ESTILO (las comprueba el script):
- Todo texto sobre el vídeo lleva la sombra de la marca (marca → subtitulos.sombra) para separarse de zonas blancas.
- Mientras hay animación no hay subtítulos, y la animación puede resumir su frase. Pero no tapa una frase que no es
  la suya. Sin animación, el subtítulo lleva TODAS las palabras (frases.txt = lo que suena).
- El gráfico TAPA el corte: si acaba cerca de un corte, sigue entero en el primer fotograma del plano nuevo y sale
  después (0,24 s); la escena a pantalla completa ya está opaca antes del corte.
PANTALLA DIVIDIDA: "dividida" = la cámara baja a la persona a la mitad de abajo y la animación va en un panel arriba.
  "arriba" (título en cursiva) y "estilo": "fichas" ("items" unidos por «+»), "prompt" ("texto" se escribe solo desde
  "texto_en"; el botón se pulsa en "enviar_en") o "checks" ("items" = casillas que se marcan al decirlas).
  Varias "dividida" seguidas comparten panel.
EMOJIS (todas): "emojis": [{"e": "🤖", "x", "y", "tam", "en", "giro"}] = pegatinas de emoji que entran en su palabra.
Iconos: check, cruz, flecha, reloj, ojo, mensaje, engranaje, usuario, play, estrella, rayo, alerta.
"""
import argparse
import html
import json
import os
import re
import shutil
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import entorno  # noqa: E402,F401  (relanza con el Python de la skill)
from util import SKILL, Parada, ejecutar, guardar_json, leer_json, normaliza, sonda  # noqa: E402

DURA = {"lienzo": 2.4, "dividida": 3.0, "calendario": 3.0, "escena": 2.6, "seleccion": 2.2, "crece": 2.6, "pastillas": 0.0, "mensaje": 0.0, "frase": 2.4, "titular": 1.8, "tarjeta": 2.6, "lista": 0.0, "cifra": 2.2, "palabra": 1.8, "cta": 0.0}
OCULTAN_SUBS = {"lienzo", "dividida", "calendario", "escena", "seleccion", "crece", "pastillas", "mensaje", "frase", "titular", "lista", "cifra", "cta", "tarjeta", "palabra"}   # un solo texto a la vez bajo la cara
SONIDO = {"lienzo": "whoosh", "dividida": "whoosh", "calendario": "whoosh", "escena": "whoosh", "seleccion": "click", "crece": "whoosh", "pastillas": "pop", "mensaje": "ding", "frase": "whoosh", "titular": "golpe", "tarjeta": "whoosh", "lista": "whoosh", "cifra": "pop", "palabra": "pop", "cta": "ding"}

ICONOS = {
    "check": '<path d="M5 12.5l4.5 4.5L19 7.5"/>',
    "equipo": '<circle cx="9" cy="8" r="3.2"/><path d="M3 20c0-3.3 2.7-6 6-6s6 2.7 6 6"/><circle cx="17" cy="9" r="2.6"/><path d="M15.5 14.2c3 .2 5.5 2.6 5.5 5.8"/>',
    "cruz": '<path d="M6 6l12 12M18 6L6 18"/>',
    "flecha": '<path d="M4 12h15M13 6l6 6-6 6"/>',
    "reloj": '<circle cx="12" cy="12" r="8.5"/><path d="M12 7.5V12l3 2"/>',
    "ojo": '<path d="M2.5 12s3.5-6.5 9.5-6.5S21.5 12 21.5 12 18 18.5 12 18.5 2.5 12 2.5 12z"/><circle cx="12" cy="12" r="2.8"/>',
    "mensaje": '<path d="M4 5.5h16v10H9l-5 4z"/>',
    "engranaje": '<circle cx="12" cy="12" r="3"/><path d="M12 2.8v3M12 18.2v3M2.8 12h3M18.2 12h3M5.5 5.5l2.1 2.1M16.4 16.4l2.1 2.1M5.5 18.5l2.1-2.1M16.4 7.6l2.1-2.1"/>',
    "usuario": '<circle cx="12" cy="8.5" r="3.8"/><path d="M4.5 20c1.3-4 4.2-5.8 7.5-5.8s6.2 1.8 7.5 5.8"/>',
    "play": '<path d="M8 5.5v13l10-6.5z"/>',
    "estrella": '<path d="M12 3.5l2.6 5.4 5.9.8-4.3 4.1 1 5.8L12 16.9l-5.2 2.7 1-5.8-4.3-4.1 5.9-.8z"/>',
    "rayo": '<path d="M13.5 2.5L5 13.5h6l-1 8 8.5-11h-6z"/>',
    "alerta": '<path d="M12 3.5l9.5 16.5h-19z"/><path d="M12 10v4.5M12 17.2v.3"/>',
}


def mezcla(a, b, t):
    """Mezcla dos colores #RRGGBB (t = cuánto de b)."""
    x = [int(a[i:i + 2], 16) for i in (1, 3, 5)]; y = [int(b[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(p + (q - p) * t):02X}" for p, q in zip(x, y))


def icono(nombre, color="currentColor", tam=44):
    trazo = ICONOS.get(nombre or "", ICONOS["estrella"])
    return (f'<svg width="{tam}" height="{tam}" viewBox="0 0 24 24" fill="none" stroke="{color}" stroke-width="2.2" '
            f'stroke-linecap="round" stroke-linejoin="round">{trazo}</svg>')


def acentos(texto, cls="ac"):
    """«Texto con [palabra]» → HTML con la palabra en el color de acento."""
    partes = re.split(r"(\[[^\]]+\])", texto or "")
    out = []
    for p in partes:
        if p.startswith("[") and p.endswith("]"):
            out.append(f'<span class="{cls}">{html.escape(p[1:-1])}</span>')
        else:
            out.append(html.escape(p))
    return "".join(out)


# ---------------------------------------------------------------- banco de animaciones (gráficos de tipo "banco")
BANCO_DEFECTO = ''


def carpeta_banco(marca):
    """Carpeta del banco: variable BANCO_ANIMACIONES, «banco» en la marca, <skill>/banco o la de siempre."""
    b = marca.get("banco")
    for c in (os.environ.get("BANCO_ANIMACIONES"), b.get("carpeta") if isinstance(b, dict) else b,
              os.path.join(SKILL, "banco"), BANCO_DEFECTO):
        if c and os.path.isfile(os.path.join(c, "catalogo.json")):
            return c
    return None


def pintar_banco(BG, carpeta, T, fps_txt, marca):
    """Pinta cada animación del banco como capa transparente (trabajo/capas/banco_<id>.webm) con pasos/banco_capa.cjs."""
    if not BG:
        return
    col = marca.get("colores") or {}
    vars_ = {k: v for k, v in (("--acento", col.get("acento")), ("--alerta", col.get("alerta")), ("--crema", col.get("crema")),
                               ("--negro", col.get("cristal")), ("--detalle", col.get("detalle")), ("--texto", col.get("texto"))) if v}
    os.makedirs(T("tmp"), exist_ok=True)
    os.makedirs(T("capas"), exist_ok=True)
    for i, b in enumerate(BG, 1):
        print(f"▶ animación del banco {i}/{len(BG)}: «{b['anim']}» ({b['ini']:.2f}–{b['fin']:.2f} s)", flush=True)
        aj = T("tmp", f"banco_{b['id']}.json")
        guardar_json(aj, {"textos": b.get("textos") or {}, "pasos": b.get("pasos") or None, "velocidad": b.get("velocidad", 1), "vars": vars_ if b.get("colores_marca", True) else {}})
        salida = os.path.abspath(T("capas", f"banco_{b['id']}.webm"))
        r = subprocess.run([shutil.which("node") or "node", os.path.join(SKILL, "pasos", "banco_capa.cjs"), b.get("dir") or carpeta, b["anim"], salida, fps_txt, os.path.abspath(aj)])
        if r.returncode != 0 or not os.path.isfile(salida):
            raise Parada(f"No se pudo pintar la animación del banco «{b['anim']}».",
                         ["Lee el error de arriba. Si falta puppeteer-core: npm install --prefix pasos puppeteer-core (una vez)."])
    print(f"✓ {len(BG)} animaciones del banco en {T('capas')}")


def principal():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--trabajo", default="trabajo")
    ap.add_argument("--marca", default=os.path.join(SKILL, "marca", "base.json"))
    ap.add_argument("--solo-html", action="store_true", help="generar el proyecto sin renderizar")
    a = ap.parse_args()
    T = lambda *p: os.path.join(a.trabajo, *p)  # noqa: E731

    marca = leer_json(os.path.join(SKILL, "marca", "base.json"))
    propia = leer_json(a.marca, {}) if os.path.abspath(a.marca) != os.path.abspath(os.path.join(SKILL, "marca", "base.json")) else {}
    for k, v in (propia or {}).items():
        if isinstance(v, dict) and isinstance(marca.get(k), dict):
            marca[k].update(v)
        else:
            marca[k] = v
    plan = leer_json(T("plan.json"), {"graficos": []})
    subs = leer_json(T("subtitulos.json"))
    palabras = (leer_json(T("palabras.json")) or {}).get("palabras", [])
    encuadre = leer_json(T("encuadre.json"))
    if not subs or not palabras or not encuadre:
        raise Parada("Faltan subtitulos.json, palabras.json o encuadre.json en trabajo/.")
    info = sonda(T("cortado.mp4"))
    dur, fps = info["duracion"], info["fps"]
    W, H = encuadre["ancho"], encuadre["alto"]

    # ---------------------------------------------------------------- dónde está la cara (con el zoom máximo)
    caras = [t["cara"] for t in encuadre["tramos"] if t.get("cara")]
    x, y, w, h = caras[0] if caras else (W * 0.33, H * 0.25, W * 0.33, W * 0.33)
    cy = y + h / 2
    # Zoom tope: con los zooms «punch» la cámara llega a camara.punch.desde (1,25). Los subtítulos
    # van SIEMPRE debajo del cuello, también con ese zoom: si no caben, se baja el tope del zoom (nunca se suben los
    # subtítulos al cuello). Cuello de la camiseta ≈ centro de la cara + 0,67 × alto de la caja de la cara (medido
    # en un reel de prueba: cuello del polo a 950 px con la cara en y 459-879). Los subtítulos van JUSTO debajo
    # (marca → subtitulos.bajo_cuello_px, 40 por defecto), no en el pecho.
    punch = marca["camara"].get("punch")
    limite_subs = H - marca["zona_segura"]["abajo"] - 260
    if punch:
        zmax = max(1.0, min(float(punch.get("desde", 1.25)), (limite_subs - 40 - cy) / (0.67 * h)))
    else:
        zmax = float(marca["camara"].get("max", 1.08))
    cuello = cy + 0.67 * h * zmax
    cara_arriba = cy - (cy - y) * zmax - h * 0.45 * zmax          # con pelo
    barbilla = cy + (y + h - cy) * zmax + h * 0.12 * zmax
    zs = marca["zona_segura"]
    mov = marca.get("movimiento") or {}
    suave = mov.get("estilo", "suave") != "rapido"
    deriva = float(mov.get("deriva", 0.03 if suave else 0))
    # Velocidad de los movimientos continuos (flotar, wiggle, giros, vaivén de emojis). marca movimiento.velocidad
    # (1 = normal; 0.6 = 40 % más lentos).
    VEL = float(mov.get("velocidad", 1.0))

    def E(d, ease, d_suave=None):
        """Entrada: en modo suave, la curva medida (SUAVE) y más larga; si no, la de siempre."""
        return f'duration: {d_suave or round(d * 1.6, 2)}, ease: SUAVE' if suave else f'duration: {d}, ease: "{ease}"'
    B0 = ', filter: "blur(10px)"' if suave else ""
    B1 = ', filter: "blur(0px)"' if suave else ""
    BS = ', filter: "blur(6px)"' if suave else ""     # salida
    abajo_seguro = H - zs["abajo"]
    subs_y = int(min(max(barbilla + h * 0.35, barbilla + 50), abajo_seguro - 260))
    if marca.get("subtitulos", {}).get("posicion") == "tercio_inferior":   # posición por defecto
        subs_y = int(min(max(H * 2 / 3, barbilla + 50), abajo_seguro - 260))
    # regla: justo debajo del cuello de la camiseta, también con el zoom más cerrado; ni en el
    # cuello ni bajados al pecho
    subs_y = int(min(cuello + float(marca.get("subtitulos", {}).get("bajo_cuello_px", 40)), abajo_seguro - 260)) if punch else \
        int(min(max(subs_y, cuello + 30), abajo_seguro - 260))
    gancho_y = int(min(subs_y + 250, abajo_seguro - 200))
    tarjeta_y = int(barbilla + 40)
    # pantalla dividida: panel arriba (la MITAD exacta de la altura, 50/50) y la persona bajada lo justo para que el pelo (con el zoom
    # máximo) quede 30 px por debajo del panel, sin bajar la cara del 70 % de la altura
    PANEL = H // 2
    # título de gancho encima de la cabeza: por encima del pelo (con zoom), sin subir de la zona segura de arriba (150 px)
    G_TIT_Y = int(max(150, min(230, cara_arriba - 100)))
    DIV_DY = int(min(max(0, PANEL + 40 - cara_arriba), H * 0.70 - cy))
    caja_cara = [int(x - (x + w / 2 - x) * (zmax - 1)), int(cara_arriba), int(w * zmax), int(barbilla - cara_arriba)]

    # ---------------------------------------------------------------- tiempos de cada gráfico
    def momento(palabra, n=1, desde=0.0):
        objetivo = normaliza(palabra)
        vistos = 0
        for p in palabras:
            if normaliza(p["w"]) == objetivo and p["ini"] >= desde - 0.01:
                vistos += 1
                if vistos == n:
                    return p
        return None

    avisos_seg = []

    def disparo(g):
        """Palabra que dispara el gráfico. Con "seg" (el segundo aprobado en la etapa 2) y sin "n", se toma la vez que
        se dice más cerca de ese segundo: así «Y» o «A», que se repiten mucho, no se enganchan a la primera vez."""
        if not g.get("en"):
            return None
        if g.get("seg") is not None and "n" not in g:
            objetivo = normaliza(g["en"])
            todas = [w for w in palabras if normaliza(w["w"]) == objetivo]
            p = min(todas, key=lambda w: abs(w["ini"] - float(g["seg"]))) if todas else None
        else:
            p = momento(g["en"], g.get("n", 1))
        if p and g.get("seg") is not None and abs(p["ini"] - float(g["seg"])) > 1.5:
            avisos_seg.append(f"«{g.get('id')}»: «{g['en']}» se dice en {p['ini']:.1f} s, lejos del {float(g['seg']):.1f} s "
                              "aprobado → revisa \"en\", \"n\" o \"seg\"")
        return p

    def linea_de(p):
        """Número de frase (línea de frases.txt) en la que se dice la palabra p de palabras.json."""
        if not p:
            return None
        for f in subs["frases"]:
            for t in f["trozos"]:
                for w in t["palabras"]:
                    if abs(w["ini"] - p["ini"]) < 0.02 and normaliza(w["w"]) == normaliza(p["w"]):
                        return f["linea"]
        return None

    errores, G = [], []
    # ---------------------------------------------------------------- animaciones del banco: se pintan aparte y van encima
    BANCO_DIR = carpeta_banco(marca)
    catalogo_banco = {e["nombre"]: e for e in (leer_json(os.path.join(BANCO_DIR, "catalogo.json"), []) or [])} if BANCO_DIR else {}
    # «Mi banco»: animaciones propias de la persona (copias cambiadas a su gusto) en 00_mi-marca/banco/; mandan sobre el banco
    MI_BANCO = os.path.join(os.path.dirname(os.path.abspath(a.marca)), "banco")
    dir_anim = {n: BANCO_DIR for n in catalogo_banco}
    for e in (leer_json(os.path.join(MI_BANCO, "catalogo.json"), []) or []):
        if e.get("nombre"):
            catalogo_banco[e["nombre"]] = e
            dir_anim[e["nombre"]] = MI_BANCO
    BG, resto = [], []
    for g in plan.get("graficos", []):
        if g.get("tipo") != "banco":
            resto.append(g)
            continue
        nombre = g.get("anim", "")
        if not BANCO_DIR and nombre not in dir_anim:
            errores.append(f"«{g.get('id')}»: no encuentro el banco de animaciones (conecta el disco o pon su carpeta en la marca: \"banco\")")
            continue
        if not os.path.isfile(os.path.join(dir_anim.get(nombre) or BANCO_DIR, nombre, "componente", "index.html")):
            errores.append(f"«{g.get('id')}»: la animación «{nombre}» no está en el banco ({BANCO_DIR}) ni en su banco propio ({MI_BANCO})")
            continue
        p = disparo(g)
        if g.get("en") and not p:
            errores.append(f"«{g.get('id')}»: la palabra «{g['en']}» no se dice (o no tantas veces)")
            continue
        ini = max(0.0, (p["ini"] if p else float(g.get("ini", 0))) - float(g.get("antes", 0.12)))
        vel = float(g.get("velocidad", 1) or 1)
        nat = float((catalogo_banco.get(nombre) or {}).get("duracion_s") or 3.0)
        largo = nat / vel
        ph = momento(g["hasta"], g.get("n_hasta", 1), ini + 0.3) if g.get("hasta") else None
        if g.get("hasta") and not ph:
            errores.append(f"«{g.get('id')}»: la palabra «{g['hasta']}» (hasta) no se dice después de «{g.get('en')}»")
        if ph:                                   # se va justo antes de esa palabra: se ajusta su velocidad
            largo = max(0.8, ph["ini"] - 0.05 - ini)
            vel = nat / largo
        # "pasos_en": palabras en las que cae cada elemento (p. ej. cada tarjeta apilada): la animación las sigue
        pasos_ = []
        for w_ in g.get("pasos_en", []):
            q_ = momento(w_, 1, ini)
            if not q_:
                errores.append(f"«{g.get('id')}»: el paso «{w_}» no se dice después de «{g.get('en')}»")
            else:
                pasos_.append(round(q_["ini"] - 0.05 - ini, 3))
        if pasos_:                               # con pasos manda la voz: velocidad normal y dura hasta el último
            vel = 1.0
            largo = max(pasos_[-1] + 1.05, (ph["ini"] - 0.05 - ini) if ph else 0)
            nat = max(nat, pasos_[-1] + 1.05)    # la animación dura más: su última tarjeta cae más tarde
        fin = round(min(dur, ini + (float(g["dura"]) if g.get("dura") else largo)), 3)
        g["_pasos"] = pasos_
        BG.append({"pasos": pasos_, "escala": float(g.get("escala", 1) or 1), "y": int(g.get("y", 0) or 0), "id": "b_" + (re.sub(r"[^a-zA-Z0-9_-]", "", g.get("id") or "") or str(len(BG))), "anim": nombre, "dir": dir_anim.get(nombre) or BANCO_DIR, "ini": round(ini, 3),
                   "fin": fin, "textos": g.get("textos") or {}, "velocidad": vel, "subs": bool(g.get("subs")),
                   "sonido": g.get("sonido", "whoosh"), "colores_marca": g.get("colores_marca", True), "nat": nat,
                   "lineas": {linea_de(p)} if p else set(),
                   "completa": (catalogo_banco.get(nombre) or {}).get("tipo") == "pantalla completa"})
    plan["graficos"] = resto
    for g in plan.get("graficos", []):
        tipo = g.get("tipo")
        if tipo not in DURA:
            errores.append(f"«{g.get('id')}»: tipo «{tipo}» desconocido ({', '.join(DURA)})")
            continue
        p = disparo(g)
        if g.get("en") and not p:
            errores.append(f"«{g.get('id')}»: la palabra «{g['en']}» no se dice (o no tantas veces)")
            continue
        ini = max(0.0, (p["ini"] if p else float(g.get("ini", 0))) - 0.12)
        if tipo == "titular" and ini < 0.3:
            ini = 0.0                                   # el gancho está desde el primer fotograma
        items = []
        for it in g.get("items", []):
            q = momento(it["en"], it.get("n", 1), ini) if it.get("en") else None
            if it.get("en") and not q:
                errores.append(f"«{g.get('id')}»: el paso «{it['texto']}» espera «{it['en']}», que no se dice después")
            # se conservan los demás campos del paso («emoji», «icono»…): antes se perdían y la dividida salía sin emojis
            items.append({**{k: v for k, v in it.items() if k not in ("en", "n")},
                          "texto": it["texto"], "t": (q["ini"] - 0.08) if q else ini + 0.3 + 0.35 * len(items)})
        extra_t = {}
        if g.get("impacto"):
            imp_ = g["impacto"]
            q = momento(imp_.get("en", ""), imp_.get("n", 1), ini) if imp_.get("en") else None
            if imp_.get("en") and not q:
                errores.append(f"«{g.get('id')}»: el impacto espera «{imp_['en']}», que no se dice después")
            extra_t["t_impacto"] = round((q["ini"] - 0.04) if q else ini + 1.0, 3)
        if g.get("cuenta") or tipo in ("escena", "calendario", "dividida", "lienzo"):
            cuenta = []
            for st in g.get("cuenta", []):
                q = momento(st["en"], st.get("n", 1), ini)
                if not q:
                    errores.append(f"«{g.get('id')}»: la cuenta «{st['valor']}» espera «{st['en']}», que no se dice después")
                    continue
                cuenta.append({"valor": st["valor"], "t": round(q["ini"] - 0.06, 3)})
            extra_t["cuenta"] = cuenta
            for k in [k_ for k_ in g if k_.endswith("_en") and k_ != "en"]:
                if g.get(k):
                    q = momento(g[k], g.get(k.replace("_en", "_n"), 1), ini)
                    if not q:
                        errores.append(f"«{g.get('id')}»: «{k}» «{g[k]}» no se dice después")
                    else:
                        extra_t["t_" + k[:-3]] = round(q["ini"] - 0.08, 3)
        for em in g.get("emojis", []):      # pegatinas de emoji: entran en su palabra
            q = momento(em["en"], em.get("n", 1), ini) if em.get("en") else None
            em["t"] = round(q["ini"] - 0.08, 3) if q else None
        if g.get("hasta"):
            q = momento(g["hasta"], g.get("n_hasta", 1), ini)
            if not q:
                errores.append(f"«{g.get('id')}»: «hasta» «{g['hasta']}» no se dice después")
                continue
            # por defecto el gráfico se va JUSTO ANTES de esa palabra, para que su subtítulo se vea;
            # con "hasta_incluida": true se queda mientras se dice (y 0,3 s más)
            fin = q["fin"] + 0.3 if g.get("hasta_incluida") else max(ini + 0.6, q["ini"] - 0.05)
        elif g.get("dura"):
            fin = ini + float(g["dura"])
        elif tipo in ("lista", "pastillas") or (tipo == "escena" and items):
            fin = (items[-1]["t"] if items else ini) + 1.6
        elif tipo in ("cta", "mensaje"):
            fin = dur
        else:
            fin = ini + DURA[tipo]
        # frases (líneas de frases.txt) a las que sustituye este gráfico mientras tapa los subtítulos
        lineas = {linea_de(p)} if p else set()
        lineas |= {linea_de(momento(it["en"], it.get("n", 1), ini)) for it in g.get("items", []) if it.get("en")}
        # lo que el gráfico escribe en su palabra ("texto_en", "abajo_en"…) también es «suyo»: esa frase no queda sin texto
        lineas |= {linea_de(momento(g[k_], g.get(k_.replace("_en", "_n"), 1), ini)) for k_ in g
                   if k_.endswith("_en") and k_ not in ("en", "enviar_en") and g.get(k_)}
        G.append({**g, **extra_t, "ini": round(ini, 3), "fin": round(min(fin, dur), 3), "items": items, "lineas": lineas - {None}})
    # los que ocupan el mismo sitio no se pisan
    G.sort(key=lambda g: g["ini"])
    for g0, g1 in zip(G, G[1:]):
        mismo = g0["tipo"] in OCULTAN_SUBS and g1["tipo"] in OCULTAN_SUBS
        if mismo and g1["ini"] < g0["fin"]:
            g0["fin"] = round(max(g0["ini"] + 0.6, g1["ini"] - 0.05), 3)
    # pegar a los cortes: si un gráfico entra o se va a pocos fotogramas de un corte del vídeo, se mueve justo al
    # corte (al fotograma). Así no se ve «se acaba la animación… y 1-2 fotogramas después, el corte».
    cortes = [tr["ini"] for tr in (leer_json(T("tramos.json")) or {}).get("tramos", [])[1:]]
    al_fotograma = lambda t: round(round(t * fps) / fps, 3)
    # Además, el gráfico TAPA el corte (regla de estilo): sigue entero en el primer fotograma del plano
    # nuevo y su salida (0,24 s) empieza ahí; una escena a pantalla completa ya está opaca antes del corte.
    SALIDA, f1 = 0.24, 1.0 / fps
    COMPLETAS = ("escena", "lienzo")     # tapan a la persona: entran opacas ANTES del corte y salen DESPUÉS
    # Regla de estilo: una pantalla completa empieza y termina tapando un corte. Si su palabra cae cerca
    # (≤ 0,5 s) de un corte, se ancla a él aunque el gráfico de antes también lo quisiera.
    for g in G:
        g["corte_ini"] = g["corte_fin"] = None
        cerca_fin = [c for c in cortes if abs(c - g["fin"]) <= float(g.get("pegar_corte", 0.5 if g["tipo"] in COMPLETAS else 0.35)) and c - g["ini"] >= 0.8]
        if cerca_fin and g["tipo"] not in ("cta", "mensaje"):
            c_ = min(cerca_fin, key=lambda c: abs(c - g["fin"]))
            g["corte_fin"] = al_fotograma(c_)
            g["fin"] = min(dur, al_fotograma(c_ + SALIDA + f1))
        cerca_ini = [c for c in cortes if abs(c - g["ini"]) <= (0.5 if g["tipo"] in COMPLETAS else 0.4) and g["fin"] - c >= 0.8]
        if cerca_ini:
            c_ = min(cerca_ini, key=lambda c: abs(c - g["ini"]))
            g["corte_ini"] = al_fotograma(c_)
            # la escena se pone opaca en 0,1 s: entra 4 fotogramas antes para que el corte pase debajo
            # (la del cerebro se abre en círculo: entra antes para que el círculo ya cubra todo en el corte)
            g["ini"] = al_fotograma(max(0.0, c_ - ((0.42 if g.get("cerebro") else 0.1) + f1) if g["tipo"] in COMPLETAS else c_))
    # Animaciones del banco: la MISMA regla: entran en un corte cercano (una de
    # pantalla completa, opaca 4 fotogramas ANTES del corte) y tapan el corte siguiente: siguen enteras en el primer
    # fotograma del plano nuevo y salen después. Para llegar a ese corte se ajusta su velocidad (70-140 %).
    for b in BG:
        comp = b["completa"]
        cerca = [c for c in cortes if abs(c - b["ini"]) <= (0.5 if comp else 0.4) and b["fin"] - c >= 0.8]
        if cerca:
            c_ = min(cerca, key=lambda c: abs(c - b["ini"]))
            b["ini"] = al_fotograma(max(0.0, c_ - (0.1 + f1) if comp else c_))
        cerca = [c for c in cortes if abs(c - b["fin"]) <= (1.2 if comp else 0.5) and c - b["ini"] >= 0.8]
        if cerca:
            c_ = min(cerca, key=lambda c: abs(c - b["fin"]))
            fin = min(dur, al_fotograma(c_ + SALIDA + f1))
            vel = b["nat"] / max(0.3, fin - b["ini"])
            if 0.7 <= vel <= 1.4:
                b["fin"], b["velocidad"], b["corte_fin"] = fin, round(vel, 4), c_
        b["fin"] = round(min(b["fin"], b["ini"] + b["nat"] / b["velocidad"]), 3)
    for g0, g1 in zip(G, G[1:]):
        if g0["tipo"] in OCULTAN_SUBS and g1["tipo"] in OCULTAN_SUBS and g1["ini"] < g0["fin"]:
            if g1["tipo"] in COMPLETAS and g1["corte_ini"] is not None:
                g0["fin"] = max(g0["ini"] + 0.3, g1["corte_ini"] + f1)   # la pantalla completa tapa el corte; el anterior se va debajo
                continue
            if g0["tipo"] in COMPLETAS and g0["corte_fin"] is not None:
                if g1["tipo"] == "dividida":
                    g1["ini"] = g0["corte_fin"]   # el panel baja debajo de la escena, que sale justo en el corte
                continue                      # la escena va por encima (z-index 40): pueden solaparse sobre el corte
            if g0["corte_fin"] is not None and g1["corte_ini"] == g0["corte_fin"]:
                g1["ini"] = g0["fin"]         # el anterior tapa el corte y sale; el siguiente entra justo después
            else:
                g0["fin"] = g1["ini"]
    # pantallas divididas seguidas: el panel no se va entre una y otra (la cámara se queda abajo)
    for g0, g1 in zip(G, G[1:]):
        if g0["tipo"] == "dividida" and g1["tipo"] == "dividida" and g1["ini"] - g0["fin"] < 0.6:
            g0["fin"] = g1["ini"]
            g0["sigue"], g1["viene"] = True, True
    # Reglas de la skill que se comprueban solas (references/3-animar.md, reglas 6, 10 y 11)
    EMO = re.compile("[\U0001F300-\U0001FAFF\u2600-\u27BF\u2B50]")
    for g in G:   # 10 · emojis en cada animación (los del banco ya los traen)
        if g["tipo"] != "cta" and not g.get("sin_emoji") and not EMO.search(json.dumps(
                {k: v for k, v in g.items() if k not in ("ini", "fin", "lineas")}, ensure_ascii=False, default=str)):
            errores.append(f"«{g['id']}»: no lleva ningún emoji (regla 10). Añade \"emojis\": [{{\"e\": \"🎬\", \"en\": ...}}], "
                           f"un emoji en sus textos o en cada «items» (\"emoji\"); o \"sin_emoji\": true si la persona lo pidió.")
    def estilo_de(g):
        if g["tipo"] == "escena":
            return "escena " + next((k for k in ("rueda", "esferas", "radar", "cerebro") if g.get(k)), "con icono")
        return g["tipo"] + (" " + str(g["estilo"]) if g.get("estilo") else "")
    vistos = {}
    for g in G:   # 11 · nunca el mismo estilo dos veces en un reel
        if g["tipo"] in ("cta", "mensaje") or g.get("dividida_sigue"):
            continue
        e = estilo_de(g)
        if e in vistos and not (g["tipo"] == "dividida" and g.get("viene")):
            errores.append(f"«{g['id']}» repite el estilo de «{vistos[e]}» ({e}): usa otra animación (regla 11).")
        vistos.setdefault(e, g["id"])
    for b in BG:
        if b["anim"] in vistos:
            errores.append(f"«{b['id']}» repite la animación del banco «{b['anim']}» (regla 11).")
        vistos.setdefault(b["anim"], b["id"])
    for b in BG:  # 6 · una animación del banco nunca se solapa con otra (error crítico)
        for o in [*G, *[x for x in BG if x is not b]]:
            if o["ini"] < b["fin"] - 0.05 and b["ini"] < o["fin"] - 0.05 and (o in G or o["ini"] >= b["ini"]):
                errores.append(f"«{b['id']}» ({b['ini']:.2f}–{b['fin']:.2f} s) se superpone con «{o['id']}» "
                               f"({o['ini']:.2f}–{o['fin']:.2f} s): una tiene que salir antes de que entre la otra (regla 6).")
    errores += avisos_seg          # lo que se aprobó en la etapa 2 tiene que coincidir con lo que se monta
    if errores:
        raise Parada("plan.json tiene cosas que no cuadran.", errores)
    for g in G:
        if g["tipo"] != "cta" and g["fin"] - g["ini"] < 1.2:
            print(f"⚠ «{g['id']}» solo dura {g['fin'] - g['ini']:.2f} s: no da tiempo a leerlo. Haz que entre antes "
                  f"(\"en\" en una palabra anterior de la misma frase) o que dure más.")
    if (G or BG) and min([g["ini"] for g in G] + [b["ini"] for b in BG]) > 0.5:
        print("⚠ Ningún gráfico en el primer medio segundo: el gancho debería verse desde el fotograma 0.")

    def palabras_de(g):
        """Palabras escritas en un gráfico (para saber si sustituye al subtítulo que tapa)."""
        textos = [g.get(k, "") for k in ("texto", "etiqueta", "arriba", "abajo", "sub")]
        textos += [it.get("texto", "") for it in g.get("items", [])]
        return {normaliza(x) for x in re.findall(r"[\w']+", " ".join(map(str, textos)))} - {""}

    # ---------------------------------------------------------------- subtítulos (se ocultan bajo ciertos gráficos)
    # si el gráfico tapa un corte, el subtítulo de la frase nueva vuelve en el corte, mientras el gráfico sale
    # (a mitad de su salida, para que no se pisen); si justo después entra otro gráfico, no asoma entre los dos.
    def fin_oculta(g):
        if g.get("corte_fin") is None or g["tipo"] == "dividida":   # dividida: la cámara aún sube; el subtítulo espera
            return g["fin"]
        if any(abs(h["ini"] - g["fin"]) < 0.02 for h in G if h is not g and h["tipo"] in OCULTAN_SUBS):
            return g["fin"]
        return round(g["corte_fin"] + 0.12, 3)
    ocultar = [(g["ini"], fin_oculta(g)) for g in G if g["tipo"] in OCULTAN_SUBS or g.get("oculta_subs")]
    ocultar += [(b["ini"], b["fin"]) for b in BG if not b["subs"]]     # animación del banco: un solo texto a la vez
    trozos, sin_texto = [], []
    for f in subs["frases"]:
        anterior = None
        for t in f["trozos"]:
            ini, fin = t["ini"], t["fin"]
            for o0, o1 in ocultar:
                if ini < o1 and fin > o0:            # recortar o quitar lo que choca
                    if ini >= o0:
                        ini = max(ini, o1)
                    else:
                        fin = min(fin, o0)
            if fin - ini >= 0.12:
                trozos.append({"texto": t["texto"], "clave": t["clave"], "ini": round(ini, 3), "fin": round(fin, 3),
                               "arriba": anterior["texto"] if (t["clave"] and anterior and not anterior["clave"]) else ""})
            else:
                # el trozo no se ve: solo vale si un gráfico de esa misma frase lo sustituye mientras se dice
                # Regla de estilo: mientras hay animación no hay subtítulos y la animación puede resumir la frase
                # (abreviar, acortar); vale si es de ESA frase o si lleva esas palabras (también la que entra justo
                # después). Lo que no se puede es tapar una frase distinta: sin animación, el subtítulo lleva todo.
                medio = (t["ini"] + t["fin"]) / 2
                dichas = {normaliza(x) for x in re.findall(r"[\w']+", t["texto"])} - {""}
                if not any(g["ini"] - 0.35 <= medio <= g["fin"] and (f["linea"] in g["lineas"] or dichas <= palabras_de(g))
                           for g in G) and not any(b["ini"] - 0.35 <= medio <= b["fin"] and f["linea"] in b["lineas"]
                                                   for b in BG):
                    sin_texto.append({"texto": t["texto"], "t": round(t["ini"], 2), "linea": f["linea"]})
            anterior = t
    for s_ in sin_texto:
        print(f"⚠ «{s_['texto']}» ({s_['t']} s, frase {s_['linea']}) se dice sin texto en pantalla: un gráfico de otra "
              f"frase tapa su subtítulo. Acórtalo (\"dura\" o \"hasta\") o apúntalo como decisión.")

    # ---------------------------------------------------------------- HTML
    c = marca["colores"]
    s = marca["subtitulos"]
    t_ = marca["tarjetas"]
    # Regla de estilo: solo 2 tipografías — la principal en bold y una cursiva (por defecto Apple Garamond) también en bold.
    serif_n = marca["fuente"].get("cursiva", "Apple Garamond Bold Italic")
    fuente = f"'{marca['fuente']['principal']}', 'SF Pro', -apple-system, '{marca['fuente']['alternativa']}', Inter, sans-serif"
    def rgba(hexa, al):
        hexa = hexa.lstrip("#")
        return f"rgba({int(hexa[0:2], 16)},{int(hexa[2:4], 16)},{int(hexa[4:6], 16)},{al})"

    css = f"""
@font-face {{ font-family: 'CP Sistema'; src: local('{marca['fuente']['principal']}'), local('SF Pro Display'), local('SFProDisplay-Semibold'), local('SF Pro'); }}
* {{ margin: 0; padding: 0; box-sizing: border-box; }}
html, body {{ width: {W}px; height: {H}px; overflow: hidden; background: transparent; }}
#root {{ position: relative; width: {W}px; height: {H}px; font-family: 'CP Sistema', {fuente}; color: {c['texto']}; }}
.ac {{ color: {c['acento']}; }}
.sub {{ position: absolute; left: 0; width: {W}px; top: {subs_y}px; text-align: center; }}
.sub .lin {{ display: block; font-size: {s['tam']}px; font-weight: {s['peso']}; letter-spacing: -0.01em; line-height: 1.12;
  text-shadow: {s['sombra']}; padding: 0 90px; }}
.sub .clave {{ display: block; font-size: {s['tam_clave']}px; font-weight: {s['peso_clave']}; line-height: 1.02; color: {c['acento']};
  {'text-transform: uppercase;' if s.get('mayusculas_clave') else ''} letter-spacing: -0.02em;
  text-shadow: {s['sombra']}, 0 0 26px {rgba(c['acento'], 0.35)}; padding: 0 60px; }}
.cristal {{ background: {rgba(c['cristal'], t_['opacidad_cristal'])}; border: 1.5px solid {rgba(c['acento'], t_['borde_acento'])};
  border-radius: {t_['radio']}px; box-shadow: 0 18px 50px rgba(0,0,0,.35), inset 0 1px 0 rgba(255,255,255,.18);
  backdrop-filter: blur(18px); overflow: hidden; position: relative; }}
.brillo {{ position: absolute; top: -20%; left: -60%; width: 40%; height: 140%; transform: rotate(18deg);
  background: linear-gradient(90deg, transparent, rgba(255,255,255,.22), transparent); }}
.tarjeta {{ position: absolute; top: {subs_y - 10}px; width: 560px; padding: 26px 30px; display: flex; gap: 20px; align-items: center; }}
.tarjeta .ico {{ flex: 0 0 76px; height: 76px; border-radius: 22px; display: flex; align-items: center; justify-content: center;
  background: {rgba(c['acento'], 0.16)}; color: {c['acento']}; }}
.tarjeta .tit {{ font-size: 58px; font-weight: 750; line-height: 1.05; }}
.tarjeta .sb {{ font-size: 36px; font-weight: 500; opacity: .78; margin-top: 6px; line-height: 1.15; }}
.etiqueta {{ font-size: 26px; font-weight: 650; text-transform: uppercase; letter-spacing: .16em; color: {c['acento']}; }}
.titular {{ position: absolute; left: 0; width: {W}px; top: {gancho_y - 60}px; text-align: center; padding: 0 70px; }}
.titular .tx {{ font-size: 92px; font-weight: 850; line-height: 1.02; letter-spacing: -0.03em; text-shadow: {s['sombra']}; }}
.titular .pal {{ display: inline-block; margin: 0 .12em; }}
.lista {{ position: absolute; left: 130px; width: 820px; top: {tarjeta_y + 40}px; padding: 34px 40px; }}
.lista .it {{ display: flex; align-items: center; gap: 22px; font-size: 46px; font-weight: 650; margin-top: 22px; }}
.lista .caja {{ width: 54px; height: 54px; border-radius: 16px; border: 2.5px solid {rgba(c['texto'], 0.45)};
  display: flex; align-items: center; justify-content: center; color: {c['cristal']}; position: relative; }}
.lista .caja .lleno {{ position: absolute; inset: -2.5px; border-radius: 16px; background: {c['acento']}; }}
.lista .caja svg {{ position: relative; }}
.cifra {{ position: absolute; left: 0; width: {W}px; top: {subs_y - 40}px; text-align: center; }}
.cifra .num {{ font-size: 190px; font-weight: 850; letter-spacing: -0.04em; color: {c['acento']}; line-height: 1;
  text-shadow: {s['sombra']}, 0 0 40px {rgba(c['acento'], 0.35)}; }}
.cifra .tx {{ font-size: 50px; font-weight: 650; text-shadow: {s['sombra']}; margin-top: 4px; }}
.palabra {{ position: absolute; left: 0; width: {W}px; top: {subs_y}px; display: flex; justify-content: center; }}
.palabra .pil {{ display: flex; align-items: center; gap: 16px; padding: 22px 40px 22px 26px; font-size: 64px; font-weight: 750; border-radius: 999px; }}
.palabra .pil .ico {{ color: {c['acento']}; display: flex; }}
.frase {{ position: absolute; left: 0; width: {W}px; top: {subs_y - 20}px; text-align: center; padding: 0 50px; }}
.frase .tx {{ font-size: 74px; font-weight: 800; line-height: 1.12; letter-spacing: -0.025em; text-shadow: {s['sombra']}; }}
.frase .pal {{ display: inline-block; margin: 0 .1em; position: relative; }}
.frase .mk {{ color: {c['acento']}; margin: 0 .26em; }}
.frase .mk .mtx {{ position: relative; z-index: 1; }}
.frase .barra {{ position: absolute; left: -.12em; right: -.12em; top: .1em; bottom: .04em; background: {c['acento']};
  border-radius: .12em; transform-origin: 0 50%; transform: scaleX(0); box-shadow: 0 0 40px {rgba(c['acento'], 0.45)}; }}
.frase .trazo {{ position: absolute; left: -14%; top: -22%; width: 128%; height: 146%; overflow: visible; pointer-events: none; }}
.frase .trazo path {{ fill: none; stroke: {c['acento']}; stroke-width: 4.2; stroke-linecap: round; stroke-linejoin: round; opacity: 0;
  filter: drop-shadow(0 2px 6px rgba(0,0,0,.35)); }}
.frase .trazo.tachar path, .frase .trazo.correccion path {{ stroke: {c.get('alerta', c['acento'])}; stroke-width: 9; }}
.frase .trazo.subrayado path {{ stroke-width: 8; }}
@font-face {{ font-family: 'CP Serif'; font-style: italic; font-weight: 700; src: local('{serif_n}'), local('{serif_n.replace(" ", "")}'), local('AppleGaramond-BoldItalic'), local('New York Bold Italic'); }}
.serif {{ font-family: 'CP Serif', 'Apple Garamond', Georgia, serif; font-style: italic; font-weight: 700; }}
.frase .corr {{ font-size: 72px; color: {c['acento']}; margin-top: 8px; text-shadow: {s['sombra']}; }}
.esc {{ position: absolute; left: 0; top: 0; width: {W}px; height: {H}px; overflow: hidden; }}
.papel {{ background-color: {c.get('crema', '#F3F0E9')}; background-image: linear-gradient(rgba(13,11,8,.06) 1.5px, transparent 1.5px),
  linear-gradient(90deg, rgba(13,11,8,.06) 1.5px, transparent 1.5px); background-size: 60px 60px; color: {c['cristal']}; }}
.noche {{ background: radial-gradient(circle at 50% 46%, {mezcla(c['cristal'], c['principal'], 0.22)}, {c['cristal']} 55%, #02050a); color: #fff; }}
.vin {{ position: absolute; inset: 0; background: radial-gradient(ellipse at 50% 50%, transparent 60%, rgba(0,0,0,.10)); }}
.noche .vin {{ background: radial-gradient(ellipse at 50% 50%, transparent 45%, rgba(0,0,0,.5)); }}
.e-cam {{ position: absolute; inset: 0; transform-origin: {W // 2}px {H // 2}px; display: flex; align-items: center; justify-content: center; }}
.e-luz {{ position: absolute; left: {W // 2 - 320}px; top: {H // 2 - 420}px; width: 640px; height: 640px; border-radius: 50%;
  background: radial-gradient(circle, {rgba(c['acento'], 0.3)}, transparent 70%); }}
.e-col {{ position: relative; width: {W}px; box-sizing: border-box; text-align: center; padding: 0 70px;
  display: flex; flex-direction: column; align-items: center; }}   /* regla 14: cada línea centrada de verdad */
.e-col > * {{ max-width: none; }}
.e-arr {{ font-size: 92px; margin-bottom: 14px; }}
.e-big {{ font-size: 170px; font-weight: 850; letter-spacing: -0.04em; line-height: .95; text-transform: uppercase; }}
.noche .e-big {{ color: {c['acento']}; text-shadow: 0 0 70px {rgba(c['acento'], 0.55)}; }}
.noche .e-big .ac {{ color: #fff; }}
.e-aba {{ font-size: 70px; margin-top: 26px; opacity: .9; }}
.e-ico {{ position: relative; width: 300px; height: 300px; margin: 70px auto 0; display: flex; align-items: center; justify-content: center; }}
.e-aro {{ position: absolute; inset: 0; width: 300px; height: 300px; }}
.e-graf {{ position: relative; width: 760px; height: 560px; margin: 60px auto 0; display: flex; align-items: flex-end; justify-content: center; gap: 70px; }}
.e-base {{ position: absolute; left: 0; bottom: -4px; width: 760px; height: 5px; background: currentColor; transform-origin: 0 50%; }}
.e-bar {{ width: 160px; border-radius: 18px 18px 6px 6px; background: linear-gradient(180deg, {mezcla(c['cristal'], c['principal'], 0.35)}, {c['cristal']}); transform-origin: 50% 100%; }}
.noche .e-bar {{ background: linear-gradient(180deg, {c.get('detalle', '#e8e4dc')}, {mezcla(c.get('detalle', '#e8e4dc'), c['principal'], 0.55)}); }}
.e-bar.ult {{ background: {c['acento']}; box-shadow: 0 0 60px {rgba(c['acento'], 0.5)}; }}
.e-etqs {{ margin-top: 40px; }}
.m-mas {{ display: inline-block; color: #fff; }}
.e-etq {{ display: inline-block; font-size: 54px; padding: 10px 30px; border: 2.5px dashed currentColor; margin: 8px 0; }}
.sel {{ position: absolute; left: 0; width: {W}px; display: flex; justify-content: center; }}
.caja-sel {{ position: relative; padding: 20px 34px; font-size: 56px; font-weight: 850; letter-spacing: -0.02em; white-space: nowrap; text-shadow: {s['sombra']}; }}
.caja-sel .bd {{ position: absolute; inset: 0; border: 3px dashed #fff; filter: drop-shadow(0 2px 6px rgba(0,0,0,.4)); }}
.caja-sel .h {{ position: absolute; width: 18px; height: 18px; background: {c['acento']}; }}
.caret {{ display: inline-block; width: 6px; height: 58px; background: #fff; margin-left: 6px; vertical-align: -6px; }}
.crece {{ position: absolute; left: 130px; width: 820px; height: 250px; background: {c['cristal']}; border-radius: 34px; overflow: hidden;
  display: flex; flex-direction: column; justify-content: center; align-items: center; text-align: center; padding: 0 30px; box-shadow: 0 30px 70px rgba(0,0,0,.35); }}
.cr-et {{ font-size: 36px; font-weight: 700; letter-spacing: .16em; text-transform: uppercase; color: {c['acento']}; margin-bottom: 6px; }}
.cr-tx {{ font-size: 72px; font-weight: 800; letter-spacing: -0.025em; line-height: 1.05; }}
.p-et {{ font-size: 30px; }}
.cal-arco {{ position: absolute; left: {W // 2 - 320}px; top: {subs_y + 50}px; width: 640px; height: 640px; border-radius: 50%; border: 3px dashed rgba(255,255,255,.65); }}
.cal-disco {{ position: absolute; left: {W // 2 - 260}px; top: {subs_y + 110}px; width: 520px; height: 520px; border-radius: 50%;
  background: radial-gradient(circle at 38% 30%, #ffffff, #ecebe8 55%, #c9c7c2 100%); box-shadow: 0 40px 70px rgba(0,0,0,.45), inset 0 -10px 20px rgba(0,0,0,.08);
  color: {c['cristal']}; display: flex; flex-direction: column; align-items: center; padding-top: 62px; }}
.cal-num {{ font-size: 118px; font-weight: 900; letter-spacing: -0.04em; line-height: 1; }}
.cal-num .m-mas {{ color: {c['acento']}; -webkit-text-stroke: 3px {c['cristal']}; }}
.cal-lab {{ font-size: 34px; font-weight: 800; text-transform: uppercase; letter-spacing: .04em; color: #6b6760; margin-top: 6px; }}
.cal-grid {{ display: grid; grid-template-columns: repeat(7, 34px); gap: 12px; margin-top: 22px; }}
.cal-d {{ width: 34px; height: 34px; border-radius: 50%; background: #d9d6d0; position: relative; }}
.cal-d i {{ position: absolute; inset: 0; border-radius: 50%; background: {c['acento']}; opacity: 0; }}
.cal-d i::after {{ content: ""; position: absolute; left: 13px; top: 10px; border-left: 11px solid {c['cristal']}; border-top: 7px solid transparent; border-bottom: 7px solid transparent; }}
.cal-tx {{ position: absolute; left: 0; width: {W}px; top: {subs_y - 70}px; text-align: center; font-size: 76px; text-shadow: {s['sombra']}; white-space: nowrap; }}
.cal-tx .b {{ color: {c['acento']}; }}
.esf {{ position: absolute; border-radius: 50%; background: radial-gradient(circle at 36% 30%, #ffffff, {mezcla(c.get('detalle', '#d8d8d8'), '#FFFFFF', 0.3)} 45%, {mezcla(c['principal'], c['cristal'], 0.45)} 100%); box-shadow: 0 30px 50px rgba(0,0,0,.6); }}
.esf.yo {{ background: radial-gradient(circle at 36% 30%, {c.get('detalle', '#ffffff')}, {c['acento']} 45%, {c['principal']} 100%); box-shadow: 0 0 120px {rgba(c['acento'], 0.55)}, 0 30px 50px rgba(0,0,0,.6);
  display: flex; align-items: center; justify-content: center; text-align: center; color: {c['cristal']}; }}
.esf.yo span {{ font-size: 64px; font-weight: 850; line-height: 1.05; letter-spacing: -0.02em; padding: 0 40px; }}
.esf-arr {{ position: absolute; left: 0; width: {W}px; top: 1230px; text-align: center; font-size: 72px; color: #fff; }}
.esf-big {{ position: absolute; left: 0; width: {W}px; top: 1320px; text-align: center; font-size: 138px; font-weight: 900; letter-spacing: -0.04em; text-transform: uppercase;
  color: {c['acento']}; text-shadow: 0 0 60px {rgba(c['acento'], 0.4)}; }}
.rad-onda {{ position: absolute; left: {W // 2}px; top: 760px; }}
.rad-onda i {{ position: absolute; left: -110px; top: -110px; width: 220px; height: 220px; border-radius: 50%; border: 3px solid {rgba(c['acento'], 0.55)}; }}
.rad-ico {{ position: absolute; left: {W // 2 - 80}px; top: 680px; width: 160px; height: 160px; border-radius: 50%; background: {c['acento']};
  display: flex; align-items: center; justify-content: center; box-shadow: 0 0 90px {rgba(c['acento'], 0.6)}; }}
.rad-pill {{ position: absolute; padding: 26px 50px; font-size: 64px; font-weight: 800; color: #fff; background: rgba(20,18,14,.85); border: 3px solid {c['acento']};
  border-radius: 20px; box-shadow: 7px 7px 0 {c['acento']}, 0 20px 40px rgba(0,0,0,.5); white-space: nowrap; }}
.rad-tit {{ position: absolute; left: 0; width: {W}px; top: 250px; text-align: center; font-size: 108px; color: #fff; }}
.ru-tit {{ position: absolute; left: 0; width: {W}px; top: 210px; text-align: center; font-size: 116px; line-height: 1.04; color: #fff; padding: 0 60px; }}
.ru-aro {{ position: absolute; left: {W // 2 - 380}px; top: 800px; width: 760px; height: 760px; border-radius: 50%; border: 3px dashed rgba(255,255,255,.55); }}
.ru-aro2 {{ position: absolute; left: {W // 2 - 250}px; top: 930px; width: 500px; height: 500px; border-radius: 50%; border: 2px dashed {rgba(c['acento'], 0.45)}; }}
.ru-giro {{ position: absolute; left: {W // 2}px; top: 1180px; width: 0; height: 0; }}
.ru-b {{ position: absolute; width: 300px; height: 300px; margin: -150px 0 0 -150px; border-radius: 50%; display: flex; align-items: center; justify-content: center;
  text-align: center; background: radial-gradient(circle at 36% 30%, #ffffff, {mezcla(c.get('detalle', '#d8d8d8'), '#FFFFFF', 0.3)} 45%, {mezcla(c['principal'], c['cristal'], 0.45)} 100%); box-shadow: 0 30px 50px rgba(0,0,0,.6); color: {c['cristal']}; }}
.ru-b span {{ font-size: 32px; font-weight: 850; line-height: 1.04; letter-spacing: -0.02em; padding: 0 16px; text-transform: uppercase; }}
.ru-b .oro {{ position: absolute; inset: 0; border-radius: 50%; opacity: 0; background: radial-gradient(circle at 36% 30%, {c.get('detalle', '#ffffff')}, {c['acento']} 45%, {c['principal']} 100%);
  box-shadow: 0 0 110px {rgba(c['acento'], 0.6)}; }}
.ru-b span {{ position: relative; }}
.zona {{ position: absolute; inset: 0; transform: translateY(-40px) scale(0.8); transform-origin: 50% 50%; }}
.cal-zona {{ position: absolute; inset: 0; transform: scale(0.8); transform-origin: 50% {subs_y - 40}px; }}
.g-tit {{ position: absolute; left: 0; width: {W}px; top: {G_TIT_Y}px; text-align: center; font-size: 66px; font-weight: 850; letter-spacing: -0.02em;
  color: #fff; text-shadow: {s['sombra']}; white-space: nowrap; }}
.g-tit .ac {{ color: {c['acento']}; }}
.vin-roja {{ position: absolute; inset: 0; opacity: 0; background: radial-gradient(ellipse 72% 62% at 50% 40%, transparent 56%, {rgba(c.get('alerta', '#FF5A4E'), 0.32)} 78%, {rgba(c.get('alerta', '#FF5A4E'), 0.85)} 100%); }}
.monedas {{ position: absolute; inset: 0; }}
.moneda {{ position: absolute; width: 126px; height: 126px; border-radius: 50%; background: radial-gradient(circle at 35% 30%, #FFE79A, #F5C53A 45%, #B8860B 100%);
  box-shadow: inset 0 -6px 0 rgba(0,0,0,.18), 0 14px 30px rgba(0,0,0,.45); display: flex; align-items: center; justify-content: center;
  font-size: 70px; font-weight: 900; color: #7A5600; }}
.etiqueta, .p-et, .chip, .lista .it, .tarjeta .tit, .tarjeta .sb, .palabra .pil, .cr-et, .cr-tx, .caja-sel, .m-sub, .frase .tx {{ text-shadow: {s['sombra']}; }}
.pastillas {{ position: absolute; left: 0; width: {W}px; text-align: center; }}
.chip {{ display: inline-flex; align-items: center; gap: 18px; padding: 20px 36px; border-radius: 999px; background: {rgba(c['cristal'], 0.78)};
  border: 2px solid {rgba(c['acento'], 0.5)}; font-size: 54px; font-weight: 750; }}
.chip i {{ width: 22px; height: 22px; border-radius: 50%; background: {c['acento']}; box-shadow: 0 0 16px {c['acento']}; }}
.mensaje {{ position: absolute; left: {(W - 760) // 2}px; width: 760px; }}
.m-bar {{ display: flex; align-items: center; gap: 18px; height: 118px; border-radius: 999px; background: #fff; padding: 0 16px 0 36px; color: {c['cristal']};
  font-size: 52px; font-weight: 800; letter-spacing: -0.02em; white-space: nowrap; box-shadow: 0 0 90px {rgba(c['acento'], 0.35)}, 0 20px 50px rgba(0,0,0,.5); overflow: hidden; }}
.m-env {{ width: 86px; height: 86px; border-radius: 50%; background: {c['acento']}; flex: 0 0 86px; display: flex; align-items: center; justify-content: center; margin-left: auto; }}
.m-sub {{ text-align: center; font-size: 56px; margin-top: 20px; text-shadow: {s['sombra']}; }}
.cta {{ position: absolute; left: 0; width: {W}px; top: {subs_y}px; display: flex; flex-direction: column; align-items: center; }}
.cta .boton {{ display: flex; align-items: center; gap: 18px; padding: 30px 54px; border-radius: 999px; background: {c['acento']};
  color: {c['cristal']}; font-size: 64px; font-weight: 850; letter-spacing: -0.02em; box-shadow: 0 20px 60px {rgba(c['acento'], 0.35)}; }}
.cta .sb {{ font-size: 44px; font-weight: 650; margin-top: 22px; text-shadow: {s['sombra']}; }}
.cta .cursor {{ position: absolute; width: 64px; height: 64px; }}
.emo {{ position: absolute; font-family: 'Segoe UI Emoji', 'Noto Color Emoji', sans-serif; line-height: 1; filter: drop-shadow(0 14px 22px rgba(0,0,0,.35)); }}
.emo-in {{ font-family: 'Segoe UI Emoji', 'Noto Color Emoji', sans-serif; font-weight: 400; }}
.lz {{ position: absolute; left: 0; top: 0; width: {W}px; height: {H}px; overflow: hidden; background: radial-gradient(ellipse 80% 60% at 50% 42%, #2a2418, {c['cristal']} 75%); }}
.lz-red {{ position: absolute; inset: 0; background-image: linear-gradient(rgba(255,255,255,.05) 1px, transparent 1px), linear-gradient(90deg, rgba(255,255,255,.05) 1px, transparent 1px);
  background-size: 54px 54px; }}
.lz-flor {{ position: absolute; }}
.lz-zona {{ position: absolute; inset: 0; }}
.lz-caja {{ position: absolute; left: 50%; top: 470px; transform: translateX(-50%); padding: 22px 46px; text-align: center; color: {c['cristal']}; white-space: nowrap; color: #fff; }}
.lz-caja .bd {{ position: absolute; inset: 0; border: 3px dashed rgba(255,255,255,.85); transform-origin: 0 50%; }}
.lz-caja .h {{ position: absolute; width: 16px; height: 16px; background: {c['acento']}; border-radius: 3px; }}
.lz-et {{ font-size: 40px; font-weight: 600; letter-spacing: .06em; text-transform: uppercase; min-height: 48px; }}
.lz-tx {{ color: {c['acento']}; text-shadow: 0 0 50px {rgba(c['acento'], 0.45)}; font-size: 104px; font-weight: 900; letter-spacing: -0.03em; text-transform: uppercase; line-height: 1; min-height: 104px; }}
.lz-tx .ac {{ color: {c['acento']}; }}
.lz-obj {{ position: absolute; left: {W // 2 - 230}px; top: 760px; width: 460px; height: 460px; display: flex; align-items: center; justify-content: center; }}
.lz-obj .red2 {{ position: absolute; inset: 40px; background-image: radial-gradient(rgba(255,255,255,.22) 2px, transparent 2.5px); background-size: 30px 30px; }}
.lz-obj svg {{ position: absolute; inset: 0; width: 460px; height: 460px; overflow: visible; }}
.lz-obj .emo {{ position: relative; font-size: 230px; }}
.lz-ot {{ position: absolute; left: 0; width: {W}px; top: 700px; text-align: center; font-size: 44px; font-weight: 800; letter-spacing: .02em; color: #fff; }}
.lz-banda {{ position: absolute; left: -200px; top: 1360px; width: {W + 400}px; height: 210px; background: {c['acento']}; box-shadow: 0 0 90px {rgba(c['acento'], 0.4)}; transform-origin: 0 50%;
  border-radius: 0 140px 140px 0; display: flex; align-items: center; justify-content: center; }}
.lz-bt {{ font-size: 66px; font-weight: 900; letter-spacing: -0.01em; text-transform: uppercase; color: {c['cristal']}; white-space: nowrap; }}
.lz-bt .ac {{ color: #fff; }}
.lz-cur {{ position: absolute; left: 0; top: 0; width: 60px; height: 60px; }}
.cb-disco {{ position: relative; z-index: 3; width: 420px; height: 420px; margin: 70px auto 100px; }}
.cb-pild .e-big .ac {{ color: {c['cristal']} !important; }}
.cb-fondo {{ position: absolute; inset: 0; border-radius: 50%; background: radial-gradient(circle, {rgba(c['acento'], 0.35)}, {rgba(c['acento'], 0.05)} 70%);
  border: 3px solid {c['acento']}; box-shadow: 0 0 90px {rgba(c['acento'], 0.45)}; }}
.cb-disco .emo {{ left: 50%; top: 50%; font-size: 240px; margin: -120px 0 0 -120px; width: 240px; height: 240px; text-align: center; }}
.cb-orbita {{ position: absolute; inset: -120px; }}
.cb-orb {{ position: absolute; font-size: 96px; width: 110px; height: 110px; margin: -55px 0 0 -55px; text-align: center; }}
.cb-pild {{ position: relative; z-index: 1; display: block; width: max-content; padding: 6px 48px 14px; white-space: nowrap; }}
.cb-pild .fz {{ position: absolute; inset: 0; border-radius: 999px; background: {c['acento']}; box-shadow: 0 0 80px {rgba(c['acento'], 0.5)}; }}
.cb-pild .e-big {{ position: relative; color: {c['cristal']} !important; text-shadow: none !important; font-size: 104px; white-space: nowrap; }}
.mk-o {{ overflow: hidden; display: block; padding: 0 0 .08em; }}
.dv-panel {{ position: absolute; left: 0; top: 0; width: {W}px; height: {PANEL}px; overflow: hidden;
  background: radial-gradient(ellipse 90% 80% at 50% 40%, {mezcla(c['cristal'], c['principal'], .28)}, {c['cristal']} 70%); }}
.dv-luz {{ position: absolute; left: {W // 2 - 360}px; top: -260px; width: 720px; height: 720px; border-radius: 50%;
  background: radial-gradient(circle, {rgba(c['acento'], 0.18)}, transparent 70%); }}
.dv-borde {{ position: absolute; left: 0; bottom: 0; width: {W}px; height: 6px; background: {c['acento']}; box-shadow: 0 0 12px {rgba(c['acento'], 0.6)}; }}
.dv-zona {{ position: absolute; left: 0; top: 0; width: {W}px; height: {PANEL}px; padding: 120px 90px 60px; display: flex;
  flex-direction: column; align-items: center; justify-content: center; color: #fff; text-align: center; }}
.dv-tit {{ font-size: 56px; line-height: 1.05; margin-bottom: 30px; color: #fff; }}
.dv-ficha {{ position: relative; padding: 16px 34px; font-size: 60px; font-weight: 850; letter-spacing: -0.025em; white-space: nowrap; }}
.dv-ficha .bd {{ position: absolute; inset: 0; border: 3px dashed rgba(255,255,255,.75); border-radius: 18px; }}
.dv-ficha.ac2 {{ color: {c['cristal']}; }}
.dv-ficha.ac2 .ac {{ color: {c['cristal']} !important; }}
.dv-ficha.ac2 .bd {{ border: none; background: {c['acento']}; box-shadow: 0 0 60px {rgba(c['acento'], 0.45)}; }}
.dv-ficha span {{ position: relative; }}
.dv-ficha .emo-in {{ margin-left: .12em; font-size: .9em; }}
.dv-mas {{ font-size: 64px; font-weight: 300; color: {c['acento']}; line-height: 1; margin: 10px 0; }}
.dv-prompt {{ display: flex; align-items: center; gap: 20px; width: 700px; height: 120px; border-radius: 999px; background: #fff; padding: 0 18px 0 38px;
  color: {c['cristal']}; font-size: 56px; font-weight: 750; letter-spacing: -0.02em; box-shadow: 0 0 80px {rgba(c['acento'], 0.3)}, 0 20px 50px rgba(0,0,0,.5); }}
.dv-prompt .tx {{ flex: 1; text-align: left; white-space: nowrap; overflow: hidden; }}
.dv-prompt .car {{ display: inline-block; width: 5px; height: 56px; background: {c['cristal']}; vertical-align: -8px; margin-left: 4px; }}
.dv-env {{ width: 86px; height: 86px; flex: 0 0 86px; border-radius: 50%; background: {c['acento']}; display: flex; align-items: center; justify-content: center; }}
.dv-et {{ font-size: 24px; font-weight: 700; letter-spacing: .18em; text-transform: uppercase; color: {c['acento']}; margin-bottom: 22px; }}
.dv-checks {{ width: 660px; text-align: left; }}
.dv-row {{ display: flex; align-items: center; gap: 24px; font-size: 46px; font-weight: 800; letter-spacing: -0.02em; margin: 11px 0; white-space: nowrap; }}
.dv-row .tx {{ opacity: .35; }}
.dv-row .emo-in {{ font-size: 40px; margin-left: 4px; }}
.dv-box {{ position: relative; width: 56px; height: 56px; flex: 0 0 56px; border-radius: 18px; border: 3px solid rgba(255,255,255,.55);
  display: flex; align-items: center; justify-content: center; }}
.dv-box .ll {{ position: absolute; inset: -3px; border-radius: 18px; background: {c['acento']}; transform: scale(0); box-shadow: 0 0 30px {rgba(c['acento'], 0.6)}; }}
.dv-box svg {{ position: relative; }}
"""
    cuerpo, js, eventos, pista = [], [], [], 1
    impactos = []

    def clip(id_, ini, fin, contenido, extra=""):
        nonlocal pista
        # Regla de estilo: nada pegado a los bordes. En las escenas a pantalla completa el contenido va al 80 % y algo
        # más arriba (lejos de los botones de Instagram); el fondo sigue llenando la pantalla.
        m_ = re.match(r'(<div class="esc[^"]*" id="[^"]+"[^>]*>)(.*)(<div class="vin"></div></div>)$', contenido, re.S)
        if m_ and "mos" not in contenido[:400]:
            contenido = m_.group(1) + '<div class="zona">' + m_.group(2) + '</div>' + m_.group(3)
        cuerpo.append(f'<div id="{id_}" class="clip" data-start="{ini:.3f}" data-duration="{max(0.05, fin - ini):.3f}" '
                      f'data-track-index="{pista}"{extra}>{contenido}</div>')
        pista += 1

    # subtítulos
    for i, t in enumerate(trozos):
        sid = f"s{i}"
        if t["clave"]:
            arriba = f'<span class="lin" id="{sid}a">{html.escape(t["arriba"])}</span>' if t["arriba"] else ""
            dentro = f'<div class="sub">{arriba}<span class="clave" id="{sid}k">{html.escape(t["texto"])}</span></div>'
            clip(sid, t["ini"], t["fin"], dentro)
            js.append(f'tl.fromTo("#{sid}k", {{opacity: 0, scale: 0.84, filter: "blur(8px)"}}, '
                      f'{{opacity: 1, scale: 1, filter: "blur(0px)", {E(0.34, "power3.out", 0.5)}}}, {t["ini"]:.3f});')
        else:
            dentro = f'<div class="sub"><span class="lin" id="{sid}l">{html.escape(t["texto"])}</span></div>'
            clip(sid, t["ini"], t["fin"], dentro)
            js.append(f'tl.fromTo("#{sid}l", {{opacity: 0, y: 18, filter: "blur(6px)"}}, '
                      f'{{opacity: 1, y: 0, filter: "blur(0px)", {E(0.26, "power3.out", 0.42)}}}, {t["ini"]:.3f});')
        siguiente = trozos[i + 1]["ini"] if i + 1 < len(trozos) else 1e9
        if siguiente - t["fin"] > 0.05:   # hay pausa: se va con un fundido corto
            js.append(f'tl.to("#{sid} .sub", {{opacity: 0, duration: 0.14, ease: "power3.in"}}, {t["fin"] - 0.14:.3f});')

    # gráficos
    for g in G:
        gid, ini, fin, tipo = re.sub(r"[^a-zA-Z0-9_-]", "", g["id"]) or f"g{len(eventos)}", g["ini"], g["fin"], g["tipo"]
        items = g.get("items", [])   # los pasos de ESTE gráfico (no los del último leído del plan)
        salida = max(ini + 0.3, fin - 0.24)
        if tipo == "lienzo":
            # Pantalla completa en papel, con los colores de la marca:
            # cuadrícula, flores oscuras que giran en las esquinas, un cursor que dibuja una caja discontinua y escribe,
            # un objeto (emoji de iOS) con un círculo discontinuo que se dibuja, y una banda oscura que barre con la idea.
            flor = ('<svg viewBox="-100 -100 200 200" width="{t}" height="{t}"><g fill="' + c["acento"] + '" opacity=".92">'
                    + "".join(f'<ellipse cx="0" cy="-52" rx="27" ry="50" transform="rotate({a_})"/>' for a_ in range(0, 360, 72))
                    + '<circle r="34"/></g></svg>')
            flores = [(-170, -140, 560, 0), (W - 330, H - 470, 620, 1), (W - 210, 260, 330, 2), (-120, H - 330, 380, 3)]
            fl_html = "".join(f'<div class="lz-flor" id="{gid}fl{k}" style="left:{x_}px;top:{y_}px">{flor.format(t=t_)}</div>' for x_, y_, t_, k in flores)
            et_tx, gr_tx = g.get("etiqueta", "").upper(), re.sub(r"[\[\]]", "", g.get("texto", "")).upper()
            asas = "".join(f'<div class="h" style="{pos}"></div>' for pos in ["left:-9px;top:-9px", "right:-9px;top:-9px", "left:-9px;bottom:-9px", "right:-9px;bottom:-9px"])
            cur = (f'<svg class="lz-cur" id="{gid}m" viewBox="0 0 24 24"><path d="M5 3l14 9-6.5 1.5L9 20z" fill="#fff" stroke="{c["cristal"]}" '
                   f'stroke-width="1.3" stroke-linejoin="round"/></svg>')
            obj = ""
            if g.get("objeto"):
                obj = (f'<div class="lz-ot" id="{gid}ot">{acentos(g.get("objeto_titulo", ""))}</div>'
                       f'<div class="lz-obj" id="{gid}o"><div class="red2"></div><svg viewBox="0 0 460 460"><circle id="{gid}oc" cx="230" cy="230" r="215" fill="none" '
                       f'stroke="#fff" stroke-width="3" stroke-dasharray="10 12" stroke-linecap="round"/></svg>'
                       f'<span class="emo" id="{gid}oe">{html.escape(g["objeto"])}</span></div>')
            banda = (f'<div class="lz-banda" id="{gid}bn"><div class="lz-bt" id="{gid}bt">{acentos(g["banda"])}</div></div>' if g.get("banda") else "")
            dentro = (f'<div class="lz" id="{gid}f"><div class="lz-red"></div>{fl_html}<div class="lz-zona"><div class="lz-caja" id="{gid}k"><div class="bd" id="{gid}kb"></div>{asas}'
                      f'<div class="lz-et" id="{gid}ke"></div><div class="lz-tx"><span id="{gid}kt"></span></div></div>{obj}{banda}</div>{cur}</div>')
            clip(gid, ini, fin, dentro, ' style="z-index: 40"')
            # opaco en 0,1 s (tapa el corte); el movimiento de entrada va en el contenido
            js += [f'tl.fromTo("#{gid}f", {{opacity: 0}}, {{opacity: 1, duration: 0.1, ease: "none"}}, {ini:.3f});',
                   f'tl.fromTo("#{gid} .lz-zona", {{scale: 1.08, filter: "blur(12px)"}}, {{scale: 1, filter: "blur(0px)", duration: 0.45, ease: SUAVE}}, {ini:.3f});']
            for x_, y_, t_, k in flores:
                js += [f'tl.fromTo("#{gid}fl{k}", {{scale: 0, rotation: {-60 + 30 * k}}}, {{scale: 1, rotation: {-10 + 8 * k}, duration: 0.7, ease: SUAVE}}, {ini + 0.05 * k:.3f});',
                       f'tl.to("#{gid}fl{k}", {{rotation: {-10 + 8 * k + (25 if k % 2 else -25) * VEL:.1f}, duration: {max(0.5, fin - ini):.3f}, ease: "none"}}, {ini + 0.7 + 0.05 * k:.3f});']
            tk = ini + 0.15
            js += [f'tl.fromTo("#{gid}m", {{x: {W - 120}, y: {H - 500}, opacity: 1}}, {{x: {W // 2 - 260}, y: 450, duration: 0.35, ease: SUAVE}}, {ini:.3f});',
                   f'tl.fromTo("#{gid}k", {{opacity: 0}}, {{opacity: 1, duration: 0.05}}, {tk:.3f});',
                   f'tl.fromTo("#{gid}kb", {{scaleX: 0, scaleY: 0.3}}, {{scaleX: 1, scaleY: 1, duration: 0.45, ease: SUAVE}}, {tk:.3f});',
                   f'tl.to("#{gid}m", {{x: {W // 2 + 250}, y: 640, duration: 0.45, ease: SUAVE}}, {tk:.3f});',
                   f'tl.to("#{gid}m", {{x: {W + 80}, y: 900, duration: 0.5, ease: "power3.in"}}, {tk + 0.75:.3f});']
            for sel_, txt_, t_, d_ in ((f"{gid}ke", et_tx, tk + 0.1, 0.3), (f"{gid}kt", gr_tx, max(tk + 0.3, g.get("t_texto", 0)), 0.35)):
                js.append(f'(function(){{ const el = document.querySelector("#{sel_}"), s = {json.dumps(txt_, ensure_ascii=False)}, o = {{n: 0}}; '
                          f'tl.to(o, {{n: Array.from(s).length, duration: {d_}, ease: "none", onUpdate: () => {{ el.textContent = Array.from(s).slice(0, Math.round(o.n)).join(""); }}}}, {t_:.3f}); }})();')
            eventos.append({"t": round(tk, 3), "tipo": "click"})
            if obj:
                to = max(ini + 0.4, g.get("t_objeto", ini + 0.6))
                js += [f'tl.fromTo("#{gid}o", {{opacity: 0, scale: 0.4, rotation: -40, y: 120}}, {{opacity: 1, scale: 1, rotation: -12, y: 0, duration: 0.6, ease: SUAVE}}, {to:.3f});',
                       f'tl.to("#{gid}o", {{rotation: 4, duration: {max(0.5, fin - to - 0.6):.3f}, ease: "sine.inOut"}}, {to + 0.6:.3f});',
                       f'tl.fromTo("#{gid}oc", {{strokeDashoffset: 0, rotation: 0, transformOrigin: "50% 50%", opacity: 0}}, {{opacity: 1, rotation: {200 * VEL:.0f}, duration: {max(0.6, fin - to):.3f}, ease: "none"}}, {to + 0.2:.3f});',
                       f'tl.fromTo("#{gid}ot", {{opacity: 0, y: 20, filter: "blur(10px)"}}, {{opacity: 1, y: 0, filter: "blur(0px)", duration: 0.45, ease: SUAVE}}, {to + 0.1:.3f});']
                eventos.append({"t": round(to, 3), "tipo": "pop"})
            if banda:
                tb = max(ini + 0.8, g.get("t_banda", ini + 1.2))
                js += [f'gsap.set("#{gid}bn", {{rotation: -9}});',
                       f'tl.fromTo("#{gid}bn", {{scaleX: 0}}, {{scaleX: 1, duration: 0.55, ease: SUAVE}}, {tb:.3f});',
                       f'tl.fromTo("#{gid}bt", {{opacity: 0, x: -160, filter: "blur(12px)"}}, {{opacity: 1, x: 0, filter: "blur(0px)", duration: 0.5, ease: SUAVE}}, {tb + 0.18:.3f});']
                eventos.append({"t": round(tb, 3), "tipo": "whoosh"})
            js.append(f'tl.to("#{gid}f", {{opacity: 0, scale: 1.06, filter: "blur(10px)", duration: 0.24, ease: "power3.in"}}, {salida:.3f});')
        elif tipo == "escena" and g.get("cerebro"):
            # Pantalla completa con un emoji en el centro dentro de un disco, cosas que salen de él (máscaras desde una
            # forma) y el texto que sale de una pastilla de color.
            orbs = g.get("orbitan", [])
            orb_html = "".join(f'<span class="cb-orb emo-in" id="{gid}q{k}" style="left:{330 + 250 * __import__("math").cos(6.283 * k / max(1, len(orbs)) - 0.785):.0f}px;'
                               f'top:{330 + 250 * __import__("math").sin(6.283 * k / max(1, len(orbs)) - 0.785):.0f}px">{html.escape(o_)}</span>' for k, o_ in enumerate(orbs))
            partes = []
            if g.get("arriba"):
                partes.append(f'<div class="mk-o"><div class="e-arr serif" id="{gid}a">{acentos(g["arriba"])}</div></div>')
            partes.append(f'<div class="cb-disco"><div class="cb-orbita" id="{gid}ob">{orb_html}</div><div class="cb-fondo" id="{gid}d"></div>'
                          f'<span class="emo" id="{gid}e">{html.escape(g["cerebro"])}</span></div>')
            partes.append(f'<div class="cb-pild" id="{gid}p"><div class="fz" id="{gid}pz"></div><div class="mk-o"><div class="e-big" id="{gid}b">{acentos(g.get("texto", ""))}</div></div></div>')
            if g.get("abajo"):
                partes.append(f'<div class="mk-o"><div class="e-aba serif" id="{gid}s">{acentos(g["abajo"])}</div></div>')
            dentro = (f'<div class="esc noche" id="{gid}f"><div class="e-cam" id="{gid}c"><div class="e-luz" id="{gid}z"></div>'
                      f'<div class="e-col">{"".join(partes)}</div></div><div class="vin"></div></div>')
            clip(gid, ini, fin, dentro, ' style="z-index: 40"')
            t0 = ini + 0.1
            js += [f'tl.fromTo("#{gid}f", {{clipPath: "circle(0% at 50% 45%)"}}, {{clipPath: "circle(80% at 50% 45%)", duration: 0.45, ease: SUAVE}}, {ini:.3f});',
                   f'tl.fromTo("#{gid}c", {{scale: 1.12}}, {{scale: 1, duration: 0.8, ease: SUAVE}}, {ini:.3f});',
                   f'tl.fromTo("#{gid}z", {{scale: 0.4, opacity: 0}}, {{scale: 1.3, opacity: 1, duration: 1.2, ease: SUAVE}}, {t0:.3f});',
                   f'tl.fromTo("#{gid}a", {{yPercent: 110}}, {{yPercent: 0, duration: 0.6, ease: SUAVE}}, {t0:.3f});',
                   f'tl.fromTo("#{gid}d", {{clipPath: "circle(0% at 50% 50%)", rotation: -30}}, {{clipPath: "circle(50% at 50% 50%)", rotation: 0, duration: 0.6, ease: SUAVE}}, {t0 + 0.15:.3f});',
                   f'tl.fromTo("#{gid}e", {{scale: 0, rotation: -25}}, {{scale: 1, rotation: 0, duration: 0.65, ease: SUAVE}}, {t0 + 0.3:.3f});',
                   f'tl.to("#{gid}e", {{scale: 1.06, duration: {0.6 / VEL:.2f}, yoyo: true, repeat: {max(1, int((fin - ini) / (0.6 / VEL)))}, ease: "sine.inOut"}}, {t0 + 0.95:.3f});',
                   f'tl.fromTo("#{gid}ob", {{rotation: 0}}, {{rotation: {40 * VEL:.1f}, duration: {max(0.5, fin - ini):.3f}, ease: "none"}}, {ini:.3f});']
            for k in range(len(orbs)):
                tq = t0 + 0.6 + 0.12 * k
                ang = 6.283 * k / max(1, len(orbs)) - 0.785
                js.append(f'tl.fromTo("#{gid}q{k}", {{x: {-250 * __import__("math").cos(ang):.0f}, y: {-250 * __import__("math").sin(ang):.0f}, scale: 0, opacity: 0}}, '
                          f'{{x: 0, y: 0, scale: 1, opacity: 1, duration: 0.55, ease: SUAVE}}, {tq:.3f});')
            tt = max(t0 + 0.5, g.get("t_texto", t0 + 0.6))
            js += [f'tl.fromTo("#{gid}pz", {{scaleX: 0, scaleY: 0.2}}, {{scaleX: 1, scaleY: 1, duration: 0.5, ease: SUAVE}}, {tt:.3f});',
                   f'tl.fromTo("#{gid}b", {{yPercent: 110}}, {{yPercent: 0, duration: 0.55, ease: SUAVE}}, {tt + 0.15:.3f});']
            eventos.append({"t": round(tt, 3), "tipo": "pop"})
            if g.get("abajo"):
                ta = max(tt + 0.4, g.get("t_abajo", tt + 0.8))
                js.append(f'tl.fromTo("#{gid}s", {{yPercent: 110}}, {{yPercent: 0, duration: 0.55, ease: SUAVE}}, {ta:.3f});')
            js.append(f'tl.to("#{gid}f", {{opacity: 0, scale: 1.06, filter: "blur(10px)", duration: 0.24, ease: "power3.in"}}, {salida:.3f});')
        elif tipo == "dividida":
            # Pantalla dividida: panel arriba con la animación; la cámara (componer.py) baja a la persona a la mitad de
            # abajo con la misma curva y a la vez. Varias seguidas comparten panel (viene/sigue).
            est = g.get("estilo", "fichas")
            tit = f'<div class="dv-tit" id="{gid}a">{acentos(g["arriba"])}</div>' if g.get("arriba") else ""
            if est == "prompt":
                cuerpo_ = (f'<div class="dv-et" id="{gid}e">{html.escape(g.get("etiqueta", "Prompt"))}</div>'
                           f'<div class="dv-prompt" id="{gid}b"><div class="tx"><span id="{gid}t"></span><span class="car" id="{gid}k"></span></div>'
                           f'<div class="dv-env" id="{gid}v">{icono("flecha", c["cristal"], 54)}</div></div>')
            elif est == "checks":
                filas = "".join(f'<div class="dv-row" id="{gid}r{k}"><div class="dv-box"><div class="ll" id="{gid}l{k}"></div>'
                                f'<span id="{gid}c{k}" style="opacity:0">{icono("check", c["cristal"], 46)}</span></div>'
                                f'<span class="tx" id="{gid}x{k}">{acentos(it["texto"])}</span>'
                                f'{"<span class=" + chr(34) + "emo-in" + chr(34) + ">" + html.escape(it["emoji"]) + "</span>" if it.get("emoji") else ""}</div>'
                                for k, it in enumerate(items))
                cuerpo_ = f'<div class="dv-checks">{filas}</div>'
            else:
                partes_ = []
                for k, it in enumerate(items):
                    if k:
                        partes_.append(f'<div class="dv-mas" id="{gid}m{k}">+</div>')
                    partes_.append(f'<div class="dv-ficha{" ac2" if k == len(items) - 1 else ""}" id="{gid}f{k}"><div class="bd"></div><span>{acentos(it["texto"])}{"<span class=" + chr(34) + "emo-in" + chr(34) + ">" + html.escape(it["emoji"]) + "</span>" if it.get("emoji") else ""}</span></div>')
                cuerpo_ = "".join(partes_)
            dentro = (f'<div class="dv-panel" id="{gid}p"><div class="dv-luz" id="{gid}u"></div><div class="dv-zona" id="{gid}z">{tit}{cuerpo_}</div>'
                      f'<div class="dv-borde"></div></div>')
            clip(gid, ini, fin, dentro, ' style="z-index: 35"')
            if g.get("viene"):
                t0 = ini
                js.append(f'tl.set("#{gid}p", {{y: 0}}, {ini:.3f});')
            else:
                t0 = ini + 0.3
                js.append(f'tl.fromTo("#{gid}p", {{y: -{PANEL}}}, {{y: 0, duration: 0.55, ease: SUAVE}}, {ini:.3f});')
            js.append(f'tl.fromTo("#{gid}u", {{scale: 0.5, opacity: 0}}, {{scale: 1.15, opacity: 1, duration: 1.4, ease: SUAVE}}, {ini:.3f});')
            if tit:
                js.append(f'tl.fromTo("#{gid}a", {{opacity: 0, y: 30, filter: "blur(14px)"}}, {{opacity: 1, y: 0, filter: "blur(0px)", duration: 0.6, ease: SUAVE}}, {t0:.3f});')
            if est == "prompt":
                tt = max(t0 + 0.2, g.get("t_texto", t0 + 0.3))
                tv = max(tt + 0.6, g.get("t_enviar", tt + 1.2))
                txt = re.sub(r"[\[\]]", "", g.get("texto", ""))
                js += [f'tl.fromTo("#{gid}e", {{opacity: 0, y: 16, filter: "blur(8px)"}}, {{opacity: 1, y: 0, filter: "blur(0px)", duration: 0.5, ease: SUAVE}}, {t0 + 0.1:.3f});',
                       f'tl.fromTo("#{gid}b", {{opacity: 0, scaleX: 0.3, filter: "blur(10px)"}}, {{opacity: 1, scaleX: 1, filter: "blur(0px)", duration: 0.6, ease: SUAVE}}, {t0 + 0.15:.3f});',
                       f'(function(){{ const el = document.querySelector("#{gid}t"), s = {json.dumps(txt, ensure_ascii=False)}, o = {{n: 0}}; '
                       f'tl.to(o, {{n: Array.from(s).length, duration: {min(1.4, max(0.5, tv - tt - 0.15)):.3f}, ease: "none", onUpdate: () => {{ el.textContent = Array.from(s).slice(0, Math.round(o.n)).join(""); }}}}, {tt:.3f}); }})();',
                       f'tl.to("#{gid}k", {{opacity: 0, duration: 0.01, repeat: {int((fin - ini) / 0.5)}, yoyo: true, repeatDelay: 0.25}}, {ini:.3f});',
                       f'tl.fromTo("#{gid}v", {{scale: 1}}, {{scale: 0.8, duration: 0.12, yoyo: true, repeat: 1, ease: "power2.out"}}, {tv:.3f});',
                       # al enviar, la caja se enciende con el acento (no se va: el panel no se queda vacío)
                       f'tl.to("#{gid}b", {{boxShadow: "0 0 0 6px {c["acento"]}, 0 0 110px {rgba(c["acento"], 0.6)}", scale: 1.04, duration: 0.35, ease: SUAVE}}, {tv:.3f});',
                       f'tl.to("#{gid}k", {{autoAlpha: 0, duration: 0.01}}, {tv:.3f});']
                eventos.append({"t": round(tt, 3), "tipo": "click"})
                eventos.append({"t": round(tv, 3), "tipo": "pop"})
                g.setdefault("pasos_extra", []).append(round(tv, 3))
            elif est == "checks":
                js.append(f'tl.fromTo("#{gid} .dv-row", {{opacity: 0, x: -60, filter: "blur(10px)"}}, {{opacity: 1, x: 0, filter: "blur(0px)", duration: 0.55, ease: SUAVE, stagger: 0.08}}, {t0:.3f});')
                for k, it in enumerate(items):
                    t = max(t0 + 0.3, it["t"])
                    js += [f'tl.to("#{gid}l{k}", {{scale: 1, duration: 0.35, ease: SUAVE}}, {t:.3f});',
                           f'tl.fromTo("#{gid}c{k}", {{opacity: 0, scale: 0.3, rotation: -20}}, {{opacity: 1, scale: 1, rotation: 0, duration: 0.4, ease: SUAVE}}, {t + 0.08:.3f});',
                           f'tl.to("#{gid}x{k}", {{opacity: 1, duration: 0.3, ease: "none"}}, {t:.3f});']
                    eventos.append({"t": round(t, 3), "tipo": "click"})
            else:
                for k, it in enumerate(items):
                    t = max(t0 + 0.1 * k, it["t"])
                    lado = -1 if k % 2 == 0 else 1
                    if k:
                        js.append(f'tl.fromTo("#{gid}m{k}", {{opacity: 0, scale: 0.3, rotation: -90}}, {{opacity: 1, scale: 1, rotation: 0, duration: 0.5, ease: SUAVE}}, {t - 0.1:.3f});')
                    js.append(f'tl.fromTo("#{gid}f{k}", {{opacity: 0, x: {lado * 220}, filter: "blur(14px)"}}, {{opacity: 1, x: 0, filter: "blur(0px)", duration: 0.6, ease: SUAVE}}, {t:.3f});')
                    eventos.append({"t": round(t, 3), "tipo": "pop" if k else "whoosh"})
            if g.get("sigue"):
                js.append(f'tl.to("#{gid}z", {{opacity: 0, y: -20, filter: "blur(10px)", duration: 0.22, ease: "power3.in"}}, {fin - 0.22:.3f});')
            else:
                js.append(f'tl.to("#{gid}p", {{y: -{PANEL}, duration: 0.4, ease: "power3.in"}}, {fin - 0.46:.3f});')   # va 0,06 s por delante de la cámara: nunca roza la cabeza
        elif tipo == "calendario":
            # Calendario que gira: un disco blanco entra girando desde
            # abajo a la derecha y se posa bajo la cara; dentro, un número que cuenta y días que se llenan de «play».
            # "arriba" (1 línea) va sobre el disco; en "abajo_en" cambia por "abajo". Encima del vídeo, no tapa la cara.
            cuenta = g.get("cuenta", [])
            ND = 28
            dias = "".join(f'<div class="cal-d"><i id="{gid}d{k}"></i></div>' for k in range(ND))
            lab = html.escape(re.sub(r"[\[\]]", "", g.get("texto", "")))
            dentro = (f'<div class="cal-arco" id="{gid}o"></div><div class="cal-disco" id="{gid}k">'
                      f'<div class="cal-num" id="{gid}n"><span id="{gid}nv">0</span><span class="m-mas" id="{gid}p">+</span></div>'
                      f'<div class="cal-lab">{lab}</div><div class="cal-grid">{dias}</div></div>'
                      + (f'<div class="cal-tx serif" id="{gid}a">{acentos(g["arriba"], "b")}</div>' if g.get("arriba") else "")
                      + (f'<div class="cal-tx serif" id="{gid}s">{acentos(g["abajo"], "b")}</div>' if g.get("abajo") else ""))
            clip(gid, ini, fin, f'<div id="{gid}w"><div class="cal-zona">{dentro}</div></div>')
            js += [f'tl.fromTo("#{gid}k", {{x: 560, y: 520, rotation: -140}}, {{x: 0, y: 0, rotation: 0, duration: 0.9, ease: SUAVE}}, {ini:.3f});',
                   f'tl.to("#{gid}k", {{rotation: 8, duration: {max(0.2, fin - ini - 0.9):.3f}, ease: "none"}}, {ini + 0.9:.3f});',
                   f'tl.fromTo("#{gid}o", {{rotation: -90, opacity: 0}}, {{rotation: 0, opacity: 1, duration: 1.2, ease: SUAVE}}, {ini + 0.05:.3f});',
                   f'tl.set("#{gid}p", {{opacity: 0, scale: 0.4}}, {ini:.3f});',
                   f'tl.set("#{gid}n", {{opacity: 0}}, {ini:.3f});'] + ([f'tl.to("#{gid}n", {{opacity: 1, duration: 0.2}}, {cuenta[0]["t"]:.3f});'] if cuenta else [])
            if g.get("arriba"):
                js.append(f'tl.fromTo("#{gid}a", {{opacity: 0, y: 30, filter: "blur(14px)"}}, {{opacity: 1, y: 0, filter: "blur(0px)", duration: 0.6, ease: SUAVE}}, {ini + 0.1:.3f});')
            maximo = max([int(re.sub(r"\D", "", str(st["valor"])) or 0) for st in cuenta] or [1])
            previo, llenos = 0, 0
            for st in cuenta:
                t, v = st["t"], st["valor"]
                num = int(re.sub(r"\D", "", str(v)) or 0)
                mas = str(v).strip().endswith("+")
                if num != previo:
                    js.append(f'(function(){{ const el = document.querySelector("#{gid}nv"); const o = {{n: {previo}}}; tl.to(o, {{n: {num}, duration: 0.6, ease: SUAVE, '
                              f'onUpdate: () => {{ el.textContent = Math.round(o.n); }}}}, {t:.3f}); }})();')
                    js.append(f'tl.fromTo("#{gid}n", {{scale: 1.12}}, {{scale: 1, duration: 0.45, ease: SUAVE}}, {t:.3f});')
                hasta = ND if mas else max(llenos, round(ND * 0.85 * num / maximo))
                if hasta > llenos:
                    sel = ", ".join(f"#{gid}d{q}" for q in range(llenos, hasta))
                    js.append(f'tl.fromTo("{sel}", {{opacity: 0, scale: 0.4}}, {{opacity: 1, scale: 1, duration: 0.35, ease: SUAVE, stagger: {min(0.03, 0.5 / (hasta - llenos)):.3f}}}, {t:.3f});')
                    llenos = hasta
                if mas:
                    js.append(f'tl.to("#{gid}p", {{opacity: 1, scale: 1, duration: 0.45, ease: SUAVE}}, {t:.3f});')
                eventos.append({"t": round(t, 3), "tipo": "pop"})
                g.setdefault("pasos_extra", []).append(round(t, 3))
                previo = num
            if g.get("abajo"):
                ta = g.get("t_abajo", ini + 1.0)
                if g.get("arriba"):
                    js.append(f'tl.to("#{gid}a", {{opacity: 0, y: -24, filter: "blur(10px)", duration: 0.2, ease: "power3.in"}}, {ta - 0.12:.3f});')
                js.append(f'tl.fromTo("#{gid}s", {{opacity: 0, y: 30, scale: 1.1, filter: "blur(14px)"}}, {{opacity: 1, y: 0, scale: 1, filter: "blur(0px)", duration: 0.5, ease: SUAVE}}, {ta:.3f});')
                js.append(f'tl.fromTo("#{gid}k", {{scale: 1.1}}, {{scale: 1, duration: 0.5, ease: SUAVE, immediateRender: false}}, {ta:.3f});')
                js.append(f'tl.to("#{gid}o", {{rotation: 180, duration: 0.9, ease: SUAVE}}, {ta:.3f});')
                eventos.append({"t": round(ta, 3), "tipo": "golpe"})
                g.setdefault("pasos_extra", []).append(round(ta, 3))
            js.append(f'tl.to("#{gid}w", {{opacity: 0, y: 60, filter: "blur(10px)", duration: 0.24, ease: "power3.in"}}, {salida:.3f});')
        elif tipo == "escena" and g.get("esferas"):
            # Esfera destacada: la cámara avanza entre esferas blancas
            # sobre negro; en "texto_en" la del centro se enciende en el acento con "texto" y crece; debajo "arriba"
            # (pequeño, serif) y "abajo" (grande, en mayúsculas) en "abajo_en".
            pos = [(-60, 380, 300, 1), (840, 360, 320, 1), (110, 150, 200, .7), (760, 130, 210, .7), (430, 70, 220, .6),
                   (-110, 790, 340, 1), (850, 800, 350, 1), (150, 1700, 260, .45), (690, 1720, 260, .45)]
            bolas = "".join(f'<div class="esf" id="{gid}e{k}" style="left:{x}px; top:{y}px; width:{d}px; height:{d}px; opacity:{o}"></div>'
                            for k, (x, y, d, o) in enumerate(pos))
            fondo_noche = mezcla(c['cristal'], c['principal'], 0.22)   # fondo de escena oscura con el color de la marca
            dentro = (f'<div class="esc" id="{gid}f" style="background: radial-gradient(circle at 50% 42%, {fondo_noche}, {c["cristal"]} 60%, #02050a)">'
                      f'<div id="{gid}c" style="position:absolute; inset:0; transform-origin: 540px 800px">{bolas}'
                      f'<div class="esf" id="{gid}g" style="left:300px; top:540px; width:480px; height:480px"></div>'
                      f'<div class="esf yo" id="{gid}y" style="left:300px; top:540px; width:480px; height:480px; opacity:0"><span>{acentos(g.get("texto", ""))}</span></div></div>'
                      + (f'<div class="esf-arr serif" id="{gid}a">{acentos(g["arriba"])}</div>' if g.get("arriba") else "")
                      + (f'<div class="esf-big" id="{gid}b">{acentos(g["abajo"])}</div>' if g.get("abajo") else "")
                      + '<div class="vin"></div></div>')
            clip(gid, ini, fin, dentro, ' style="z-index: 40"')
            ty = g.get("t_texto", ini + 0.45)
            ta = g.get("t_abajo", ty + 0.8)
            js += [f'tl.fromTo("#{gid}f", {{opacity: 0}}, {{opacity: 1, duration: 0.1, ease: "none"}}, {ini:.3f});',
                   f'tl.fromTo("#{gid}c", {{scale: 1.25, filter: "blur(10px)"}}, {{scale: 1, filter: "blur(0px)", duration: 0.8, ease: SUAVE}}, {ini:.3f});',
                   f'tl.to("#{gid}y", {{opacity: 1, duration: 0.25, ease: "none"}}, {ty:.3f});',
                   f'tl.fromTo("#{gid}y", {{scale: 1}}, {{scale: 1.15, duration: 0.6, ease: SUAVE}}, {ty:.3f});',
                   f'tl.to("#{gid}g", {{opacity: 0, duration: 0.25}}, {ty:.3f});']
            # Regla 17: cada bola entra por separado (repartidas hasta que se dice el texto) y todas flotan sin parar;
            # la cámara sigue avanzando despacio: la escena nunca se queda quieta.
            js.append(f'tl.fromTo("#{gid}g", {{scale: 0, filter: "blur(12px)"}}, {{scale: 1, filter: "blur(0px)", duration: 0.5, ease: SUAVE}}, {ini + 0.05:.3f});')
            orden_ = [4, 0, 1, 5, 6, 2, 3, 7, 8]
            tramo_ = max(0.9, min(ty - ini - 0.25, 2.2))
            for k_, e_ in enumerate(orden_[:len(pos)]):
                te_ = ini + 0.2 + tramo_ * k_ / max(1, len(pos) - 1)
                js.append(f'tl.fromTo("#{gid}e{e_}", {{scale: 0, filter: "blur(14px)"}}, {{scale: 1, filter: "blur(0px)", duration: 0.45, ease: SUAVE}}, {te_:.3f});')
                js.append(f'tl.fromTo("#{gid}e{e_}", {{y: 0}}, {{y: {14 + 6 * (k_ % 3)}, duration: {1.3 + 0.2 * (k_ % 4):.2f}, ease: "sine.inOut", repeat: {int((fin - te_) / 1.3) + 1}, yoyo: true}}, {te_ + 0.45:.3f});')
                if k_ % 2 == 0:
                    eventos.append({"t": round(te_, 3), "tipo": "pop"})
                g.setdefault("pasos_extra", []).append(round(te_, 3))
            js.append(f'tl.to("#{gid}c", {{scale: 1.07, duration: {max(0.5, fin - ini - 0.8):.2f}, ease: "none"}}, {ini + 0.8:.3f});')
            eventos.append({"t": round(ty, 3), "tipo": "pop"})
            g.setdefault("pasos_extra", []).append(round(ty, 3))
            if g.get("arriba"):
                js.append(f'tl.fromTo("#{gid}a", {{opacity: 0, y: 30, filter: "blur(14px)"}}, {{opacity: 1, y: 0, filter: "blur(0px)", duration: 0.6, ease: SUAVE}}, {g.get("t_arriba", max(ty + 0.2, ta - 0.45)):.3f});')
            if g.get("abajo"):
                js.append(f'tl.fromTo("#{gid}b", {{opacity: 0, scale: 1.3, filter: "blur(16px)"}}, {{opacity: 1, scale: 1, filter: "blur(0px)", duration: 0.6, ease: SUAVE}}, {ta:.3f});')
                eventos.append({"t": round(ta, 3), "tipo": "golpe"})
                g.setdefault("pasos_extra", []).append(round(ta, 3))
            js.append(f'tl.to("#{gid}f", {{opacity: 0, scale: 1.06, filter: "blur(10px)", duration: 0.24, ease: "power3.in"}}, {salida:.3f});')
        elif tipo == "escena" and g.get("radar"):
            # Radar con pastillas: ondas que salen de un icono y, al decir cada
            # "item", una pastilla con borde de acento aparece escalonada. Título "arriba" grande para llenar arriba.
            ondas = "".join("<i></i>" for _ in range(4))
            pills = "".join(f'<div class="rad-pill" id="{gid}r{k}" style="left:{[150, 330, 110, 300][k % 4]}px; top:{1120 + 175 * k}px">{acentos(it["texto"])}</div>'
                            for k, it in enumerate(items))
            dentro = (f'<div class="esc noche" id="{gid}f"><div id="{gid}c" style="position:absolute; inset:0">'
                      + (f'<div class="rad-tit serif" id="{gid}a">{acentos(g["arriba"])}</div>' if g.get("arriba") else "")
                      + f'<div class="rad-onda" id="{gid}o">{ondas}</div><div class="rad-ico">{icono(g.get("icono", "equipo"), c["cristal"], 90)}</div>{pills}</div>'
                      + '<div class="vin"></div></div>')
            clip(gid, ini, fin, dentro, ' style="z-index: 40"')
            js += [f'tl.fromTo("#{gid}f", {{opacity: 0}}, {{opacity: 1, duration: 0.1, ease: "none"}}, {ini:.3f});',
                   f'tl.fromTo("#{gid}c", {{scale: 1.1, filter: "blur(14px)"}}, {{scale: 1, filter: "blur(0px)", duration: 0.55, ease: SUAVE}}, {ini:.3f});']
            if g.get("arriba"):
                js.append(f'tl.fromTo("#{gid}a", {{opacity: 0, y: 30, filter: "blur(14px)"}}, {{opacity: 1, y: 0, filter: "blur(0px)", duration: 0.6, ease: SUAVE}}, {ini + 0.08:.3f});')
            vueltas = max(1, int((fin - ini) / 1.6))
            js.append(f'document.querySelectorAll("#{gid}o i").forEach((el, k) => tl.fromTo(el, {{scale: 0.5, opacity: 0.9}}, {{scale: 5.5, opacity: 0, duration: 1.6, ease: "power1.out", repeat: {vueltas}}}, {ini:.3f} + k * 0.4));')
            for k, it in enumerate(items):
                t = max(ini + 0.25, it["t"])
                js.append(f'tl.fromTo("#{gid}r{k}", {{opacity: 0, scale: 0.6, x: {80 if k % 2 else -80}, filter: "blur(10px)"}}, {{opacity: 1, scale: 1, x: 0, filter: "blur(0px)", duration: 0.5, ease: SUAVE}}, {t:.3f});')
                eventos.append({"t": round(t, 3), "tipo": "pop"})
            js.append(f'tl.to("#{gid}f", {{opacity: 0, scale: 1.06, filter: "blur(10px)", duration: 0.24, ease: "power3.in"}}, {salida:.3f});')
        elif tipo == "escena" and g.get("rueda"):
            # Rueda de esferas (disco que gira + esfera que se enciende). Fondo oscuro, título grande en cursiva arriba y una
            # rueda con una esfera por cosa ("base" + "items"); al decir cada una la rueda gira, la trae arriba y se
            # enciende en el acento. Las ya dichas quedan encendidas.
            todos = ([{"texto": g["base"], "t": ini + 0.35}] if g.get("base") else []) + items
            n_ = len(todos)
            paso_a = 360 / n_
            RAD = 380
            import math as _m
            bolas = []
            for k, it in enumerate(todos):
                a_ = _m.radians(-90 + paso_a * k)
                x, y = RAD * _m.cos(a_), RAD * _m.sin(a_)
                bolas.append(f'<div class="ru-b" id="{gid}b{k}" style="left:{x:.0f}px; top:{y:.0f}px"><div class="oro" id="{gid}o{k}"></div>'
                             f'<span>{acentos(it["texto"])}</span></div>')
            fondo_noche = mezcla(c['cristal'], c['principal'], 0.22)   # fondo de escena oscura con el color de la marca
            dentro = (f'<div class="esc" id="{gid}f" style="background: radial-gradient(circle at 50% 55%, {fondo_noche}, {c["cristal"]} 60%, #02050a)">'
                      f'<div id="{gid}c" style="position:absolute; inset:0; transform-origin: 540px 1100px">'
                      + (f'<div class="ru-tit serif" id="{gid}a">{acentos(g["arriba"])}</div>' if g.get("arriba") else "")
                      + f'<div class="ru-aro" id="{gid}r"></div><div class="ru-aro2" id="{gid}r2"></div>'
                      + f'<div class="ru-giro" id="{gid}g">{"".join(bolas)}</div></div><div class="vin"></div></div>')
            clip(gid, ini, fin, dentro, ' style="z-index: 40"')
            todas_b = ", ".join(f"#{gid}b{k}" for k in range(n_))
            js += [f'tl.fromTo("#{gid}f", {{opacity: 0}}, {{opacity: 1, duration: 0.1, ease: "none"}}, {ini:.3f});',
                   f'tl.fromTo("#{gid}c", {{scale: 1.15, filter: "blur(12px)"}}, {{scale: 1, filter: "blur(0px)", duration: 0.7, ease: SUAVE}}, {ini:.3f});',
                   f'tl.fromTo("#{gid}g", {{rotation: -140, x: 420, y: 380, scale: 0.6}}, {{rotation: 0, x: 0, y: 0, scale: 1, duration: 0.9, ease: SUAVE}}, {ini:.3f});',
                   f'tl.fromTo("{todas_b}", {{rotation: 140}}, {{rotation: 0, duration: 0.9, ease: SUAVE}}, {ini:.3f});',
                   f'tl.fromTo("#{gid}r", {{rotation: -90, opacity: 0}}, {{rotation: 0, opacity: 1, duration: 1.2, ease: SUAVE}}, {ini + 0.05:.3f});',
                   f'tl.to("#{gid}r", {{rotation: 40, duration: {max(0.2, fin - ini - 1.25):.3f}, ease: "none"}}, {ini + 1.25:.3f});',
                   f'tl.fromTo("#{gid}r2", {{rotation: 0, opacity: 0}}, {{rotation: -60, opacity: 1, duration: {max(0.5, fin - ini):.3f}, ease: "none"}}, {ini:.3f});']
            if g.get("arriba"):
                js.append(f'tl.fromTo("#{gid}a", {{opacity: 0, y: 30, filter: "blur(14px)"}}, {{opacity: 1, y: 0, filter: "blur(0px)", duration: 0.6, ease: SUAVE}}, {ini + 0.1:.3f});')
            for k, it in enumerate(todos):
                t = max(ini + 0.35 + (0.0 if k == 0 else 0.3), it["t"])
                if k:
                    js.append(f'tl.to("#{gid}g", {{rotation: {-paso_a * k:.1f}, duration: 0.6, ease: SUAVE}}, {t:.3f});')
                    js.append(f'tl.to("{todas_b}", {{rotation: {paso_a * k:.1f}, duration: 0.6, ease: SUAVE}}, {t:.3f});')
                    js.append(f'tl.to("#{gid}b{k - 1}", {{scale: 0.9, duration: 0.5, ease: SUAVE}}, {t:.3f});')
                js.append(f'tl.to("#{gid}o{k}", {{opacity: 1, duration: 0.25, ease: "none"}}, {t + 0.15:.3f});')
                js.append(f'tl.fromTo("#{gid}b{k}", {{scale: 1}}, {{scale: 1.3, duration: 0.5, ease: SUAVE, immediateRender: false}}, {t + 0.1:.3f});')
                eventos.append({"t": round(t + 0.15, 3), "tipo": "pop" if k else "whoosh"})
                g.setdefault("pasos_extra", []).append(round(t, 3))
            js.append(f'tl.to("#{gid}f", {{opacity: 0, scale: 1.06, filter: "blur(10px)", duration: 0.24, ease: "power3.in"}}, {salida:.3f});')
        elif tipo == "escena":
            noche = g.get("fondo", "papel") == "noche"
            tinta = "#fff" if noche else c["cristal"]
            partes = []
            if g.get("arriba"):
                partes.append(f'<div class="e-arr serif" id="{gid}a">{acentos(g["arriba"])}</div>')
            partes.append(f'<div class="e-big" id="{gid}b">{acentos(g.get("texto", ""))}</div>')
            if g.get("abajo"):
                partes.append(f'<div class="e-aba serif" id="{gid}s">{acentos(g["abajo"])}</div>')
            extra = ""
            if items:
                alto_max = 520
                barras_h = "".join(
                    f'<div class="e-bar{" ult" if k == len(items) - 1 else ""}" id="{gid}r{k}" style="height:{int(alto_max * (0.45 + 0.55 * (k + 1) / len(items)))}px"></div>'
                    for k in range(len(items)))
                etqs = "".join(f'<div><span class="e-etq serif" id="{gid}e{k}">{acentos(it["texto"])}</span></div>' for k, it in enumerate(items))
                extra = f'<div class="e-graf" id="{gid}g"><div class="e-base" id="{gid}l"></div>{barras_h}</div><div class="e-etqs">{etqs}</div>'
            elif g.get("icono"):
                extra = (f'<div class="e-ico" id="{gid}i"><svg class="e-aro" id="{gid}o" viewBox="0 0 300 300"><circle cx="150" cy="150" r="140" fill="none" '
                         f'stroke="{tinta}" stroke-width="2.5" stroke-dasharray="6 14" stroke-linecap="round"/></svg>{icono(g["icono"], c["acento"], 170)}</div>')
            luz = f'<div class="e-luz" id="{gid}z"></div>' if noche else ""
            dentro = (f'<div class="esc {"noche" if noche else "papel"}" id="{gid}f"><div class="e-cam" id="{gid}c">{luz}'
                      f'<div class="e-col">{"".join(partes)}{extra}</div></div><div class="vin"></div></div>')
            clip(gid, ini, fin, dentro, ' style="z-index: 40"')
            js += [f'tl.fromTo("#{gid}f", {{opacity: 0}}, {{opacity: 1, duration: 0.1, ease: "none"}}, {ini:.3f});',
                   f'tl.fromTo("#{gid}c", {{scale: 1.1, filter: "blur(14px)"}}, {{scale: 1, filter: "blur(0px)", duration: 0.55, ease: SUAVE}}, {ini:.3f});']
            t0 = ini + 0.1
            for sel, dt, desde in (("a", 0.0, "y: 30"), ("b", 0.18, "y: 40, scale: 1.15"), ("s", 0.5, "y: 24")):
                if sel != "b" and not g.get({"a": "arriba", "s": "abajo"}[sel]):
                    continue
                # "texto_en" / "abajo_en": el texto entra cuando se dice (si no, escalonado tras la entrada)
                t_ = max(t0 + dt, g.get({"b": "t_texto", "s": "t_abajo"}.get(sel, ""), 0))
                if sel == "b":   # texto grande con brillo: sin desenfoque (el render en paralelo lo deja a medias y parpadea)
                    js.append(f'tl.fromTo("#{gid}b", {{opacity: 0, y: 70, scale: 1.12}}, {{opacity: 1, y: 0, scale: 1, duration: 0.6, ease: SUAVE}}, {t_:.3f});')
                else:
                    js.append(f'tl.fromTo("#{gid}{sel}", {{opacity: 0, {desde}, filter: "blur(14px)"}}, {{opacity: 1, y: 0, scale: 1, filter: "blur(0px)", '
                              f'duration: 0.6, ease: SUAVE}}, {t_:.3f});')
            if noche:
                js.append(f'tl.fromTo("#{gid}z", {{scale: 0.4, opacity: 0}}, {{scale: 1.3, opacity: 1, duration: 1.2, ease: SUAVE}}, {t0 + 0.18:.3f});')
            if items:
                js.append(f'tl.fromTo("#{gid}l", {{scaleX: 0}}, {{scaleX: 1, duration: 0.6, ease: SUAVE}}, {t0:.3f});')
                for k, it in enumerate(items):
                    js.append(f'tl.fromTo("#{gid}r{k}", {{scaleY: 0}}, {{scaleY: 1, duration: 0.7, ease: SUAVE}}, {max(t0, it["t"]):.3f});')
                    js.append(f'tl.fromTo("#{gid}e{k}", {{opacity: 0, y: 24, filter: "blur(10px)"}}, {{opacity: 1, y: 0, filter: "blur(0px)", duration: 0.5, ease: SUAVE}}, {max(t0, it["t"]):.3f});')
                    eventos.append({"t": round(it["t"], 3), "tipo": "click"})
            elif g.get("icono"):
                js.append(f'tl.fromTo("#{gid}i", {{opacity: 0, scale: 0.6, y: 80, filter: "blur(12px)"}}, {{opacity: 1, scale: 1, y: 0, filter: "blur(0px)", duration: 0.7, ease: SUAVE}}, {t0 + 0.35:.3f});')
                js.append(f'tl.fromTo("#{gid}o", {{rotation: 0}}, {{rotation: {90 * VEL:.0f}, duration: {max(0.5, fin - ini):.3f}, ease: "none"}}, {ini:.3f});')
            js.append(f'tl.to("#{gid}f", {{opacity: 0, scale: 1.06, filter: "blur(10px)", duration: 0.24, ease: "power3.in"}}, {salida:.3f});')
        elif tipo == "seleccion":
            tx = re.sub(r"[\[\]]", "", g.get("texto", "")).upper()
            ancho = int(len(tx) * 37 + 76)
            asas = "".join(f'<div class="h" style="{pos}" id="{gid}h{k}"></div>' for k, pos in enumerate(
                ["left:-10px;top:-10px", "right:-10px;top:-10px", "left:-10px;bottom:-10px", "right:-10px;bottom:-10px"]))
            et = (f'<div class="sel" style="top:{subs_y - 64}px"><div class="cr-et p-et" id="{gid}a">{html.escape(g["etiqueta"])}</div></div>'
                  if g.get("etiqueta") else "")
            if et:
                js.append(f'tl.fromTo("#{gid}a", {{opacity: 0, y: 20, filter: "blur(8px)"}}, {{opacity: 1, y: 0, filter: "blur(0px)", duration: 0.5, ease: SUAVE}}, {ini:.3f});')
                js.append(f'tl.to("#{gid}a", {{opacity: 0{BS}, duration: 0.24, ease: "power3.in"}}, {salida:.3f});')
            dentro = (et + f'<div class="sel" style="top:{subs_y}px"><div class="caja-sel" id="{gid}k"><div class="bd"></div>{asas}'
                      f'<span id="{gid}x"></span><span class="caret" id="{gid}car"></span></div></div>'
                      f'<svg class="cursor-g" id="{gid}m" viewBox="0 0 24 24"><path d="M5 3l14 9-6.5 1.5L9 20z" fill="#fff" stroke="#111" stroke-width="1.3" stroke-linejoin="round"/></svg>')
            clip(gid, ini, fin, dentro)
            js += [f'tl.fromTo("#{gid}k", {{opacity: 0, scale: 0.85}}, {{opacity: 1, scale: 1, {E(0.3, "power3.out", 0.45)}}}, {ini:.3f});',
                   f'tl.fromTo("#{gid}h0, #{gid}h1, #{gid}h2, #{gid}h3", {{scale: 0}}, {{scale: 1, duration: 0.35, ease: SUAVE, stagger: 0.05}}, {ini + 0.1:.3f});',
                   f'tl.fromTo("#{gid}m", {{x: {W - 60}, y: {H - 300}}}, {{x: {min(W - 90, W // 2 + ancho // 2 + 4)}, y: {subs_y + 92}, duration: 0.6, ease: SUAVE}}, {ini:.3f});',
                   f'(function(){{ const el = document.querySelector("#{gid}x"); const o = {{n: 0}}; tl.to(o, {{n: {len(tx)}, duration: {min(0.8, 0.035 * len(tx)):.2f}, ease: "none", '
                   f'onUpdate: () => {{ el.textContent = Array.from({json.dumps(tx)}).slice(0, Math.round(o.n)).join("");   /* por caracteres: no parte los emojis */ }}}}, {ini + 0.25:.3f}); }})();',
                   f'tl.fromTo("#{gid}car", {{opacity: 1}}, {{opacity: 0, duration: 0.01, repeat: {max(1, int((fin - ini) / 0.42))}, yoyo: true, repeatDelay: 0.2, ease: "none"}}, {ini + 0.3:.3f});',
                   f'tl.to("#{gid}k, #{gid}m", {{opacity: 0{BS}, duration: 0.24, ease: "power3.in"}}, {salida:.3f});']
        elif tipo == "crece":
            dentro = (f'<div class="crece" style="top:{subs_y - 30}px" id="{gid}t">'
                      + (f'<div class="cr-et" id="{gid}a">{html.escape(g["etiqueta"])}</div>' if g.get("etiqueta") else "")
                      + f'<div style="overflow:hidden"><div class="cr-tx" id="{gid}b">{acentos(g.get("texto", ""))}</div></div></div>')
            clip(gid, ini, fin, dentro)
            js += [f'tl.fromTo("#{gid}t", {{scaleY: 0.025, scaleX: 0.2}}, {{scaleX: 1, duration: 0.3, ease: SUAVE}}, {ini:.3f});',
                   f'tl.to("#{gid}t", {{scaleY: 1, duration: 0.63, ease: SUAVE}}, {ini + 0.22:.3f});',
                   f'tl.fromTo("#{gid}b", {{yPercent: 110}}, {{yPercent: 0, duration: 0.55, ease: SUAVE}}, {ini + 0.62:.3f});',
                   f'tl.to("#{gid}t", {{opacity: 0, y: 20{BS}, duration: 0.24, ease: "power3.in"}}, {salida:.3f});']
            if g.get("etiqueta"):
                js.append(f'tl.fromTo("#{gid}a", {{opacity: 0, y: 16, filter: "blur(8px)"}}, {{opacity: 1, y: 0, filter: "blur(0px)", duration: 0.5, ease: SUAVE}}, {ini + 0.5:.3f});')
        elif tipo == "pastillas":
            n = len(items)
            filas = "".join(f'<div style="margin:16px 0"><span class="chip" id="{gid}c{k}"><i></i>{acentos(it["texto"])}</span></div>' for k, it in enumerate(items))
            et = (f'<div class="cr-et p-et" id="{gid}a">{html.escape(g["etiqueta"])}</div>' if g.get("etiqueta") else "")
            arriba_ = 60 if et else 0
            dentro = f'<div class="pastillas" style="top:{subs_y - 40 - arriba_ - max(0, n - 3) * 50}px" id="{gid}x">{et}{filas}</div>'
            clip(gid, ini, fin, dentro)
            if et:
                js.append(f'tl.fromTo("#{gid}a", {{opacity: 0, y: 20, filter: "blur(8px)"}}, {{opacity: 1, y: 0, filter: "blur(0px)", duration: 0.5, ease: SUAVE}}, {ini:.3f});')
            for k, it in enumerate(items):
                js.append(f'tl.fromTo("#{gid}c{k}", {{opacity: 0, y: 50, scale: 0.9, filter: "blur(10px)"}}, {{opacity: 1, y: 0, scale: 1, filter: "blur(0px)", duration: 0.55, ease: SUAVE}}, {it["t"]:.3f});')
                if k:
                    eventos.append({"t": round(it["t"], 3), "tipo": "pop"})
            js.append(f'tl.to("#{gid}x", {{opacity: 0, y: 24{BS}, duration: 0.24, ease: "power3.in"}}, {salida:.3f});')
        elif tipo == "mensaje":
            tx = re.sub(r"[\[\]]", "", g.get("texto", ""))
            dentro = (f'<div class="mensaje" style="top:{subs_y - 20}px"><div class="m-bar" id="{gid}p" style="font-size:{min(66, int(620 / (0.56 * max(1, len(tx)))))}px">{icono("mensaje", c["cristal"], 62)}'
                      f'<span id="{gid}x"></span><span class="caret" id="{gid}car" style="background:{c["cristal"]}"></span>'
                      f'<div class="m-env">{icono("flecha", c["cristal"], 52)}</div></div>'
                      + (f'<div class="m-sub serif" id="{gid}s">{acentos(g["sub"])}</div>' if g.get("sub") else "")
                      + f'</div><svg class="cursor-g" id="{gid}m" viewBox="0 0 24 24"><path d="M5 3l14 9-6.5 1.5L9 20z" fill="#fff" stroke="#111" stroke-width="1.3" stroke-linejoin="round"/></svg>')
            clip(gid, ini, fin, dentro)
            js += [f'tl.fromTo("#{gid}p", {{scaleX: 0.18, opacity: 0}}, {{scaleX: 1, opacity: 1, duration: 0.6, ease: SUAVE}}, {ini:.3f});',
                   f'(function(){{ const el = document.querySelector("#{gid}x"); const o = {{n: 0}}; tl.to(o, {{n: {len(tx)}, duration: {min(0.6, 0.045 * len(tx)):.2f}, ease: "none", '
                   f'onUpdate: () => {{ el.textContent = Array.from({json.dumps(tx)}).slice(0, Math.round(o.n)).join("");   /* por caracteres: no parte los emojis */ }}}}, {ini + 0.3:.3f}); }})();',
                   f'tl.fromTo("#{gid}car", {{opacity: 1}}, {{opacity: 0, duration: 0.01, repeat: 7, yoyo: true, repeatDelay: 0.2, ease: "none"}}, {ini + 0.3:.3f});',
                   f'tl.fromTo("#{gid}m", {{x: {W + 20}, y: {H - 300}}}, {{x: {W - 190}, y: {subs_y + 55}, duration: 0.55, ease: SUAVE}}, {ini + 0.4:.3f});',
                   f'tl.to("#{gid}p", {{scale: 0.95, duration: 0.09, yoyo: true, repeat: 1, ease: "power1.inOut"}}, {ini + 1.0:.3f});']
            if g.get("sub"):
                js.append(f'tl.fromTo("#{gid}s", {{opacity: 0, y: 20, filter: "blur(10px)"}}, {{opacity: 1, y: 0, filter: "blur(0px)", duration: 0.55, ease: SUAVE}}, {ini + 1.1:.3f});')
            eventos.append({"t": round(ini + 1.0, 3), "tipo": "click"})
            if fin < dur - 0.05:
                js.append(f'tl.to("#{gid} .mensaje, #{gid}m", {{opacity: 0{BS}, duration: 0.24, ease: "power3.in"}}, {salida:.3f});')
        elif tipo == "frase":
            palabras_t = re.findall(r"[¿¡]?\[[^\]]+\][?!.,:;…]*|\S+", g.get("texto", ""))
            marca_k = g.get("marca", "resaltador")
            spans = []
            for k, p_ in enumerate(palabras_t):
                if "[" in p_:
                    dentro_k = html.escape(re.sub(r"[\[\]]", "", p_))
                    trazo = {"circulo": '<path d="M112 7 C 200 0, 298 13, 296 40 C 294 67, 212 78, 142 76 C 62 74, 3 63, 5 38 C 7 14, 82 3, 196 7"/>',
                             "subrayado": '<path d="M4 76 C 80 70, 200 72, 296 68"/>',
                             "tachar": '<path d="M2 44 C 90 40, 210 42, 298 36"/>',
                             "correccion": '<path d="M2 44 C 90 40, 210 42, 298 36"/>'}.get(marca_k)
                    if trazo:
                        svg = (f'<svg class="trazo {marca_k}" id="{gid}t" viewBox="0 0 300 80" preserveAspectRatio="none">'
                               f'{trazo}</svg>')
                        spans.append(f'<span class="pal mk" id="{gid}w{k}"><span class="mtx">{dentro_k}</span>{svg}</span>')
                    else:
                        spans.append(f'<span class="pal mk" id="{gid}w{k}"><span class="barra" id="{gid}t"></span>'
                                     f'<span class="mtx rs">{dentro_k}</span></span>')
                else:
                    spans.append(f'<span class="pal" id="{gid}w{k}">{html.escape(p_)}</span>')
            # Regla de estilo: un subtítulo con diseño ocupa como MÁXIMO 2 líneas. Se parte en dos líneas equilibradas
            # y la letra se ajusta para que cada línea quepa en el ancho.
            limpias = [re.sub(r"[\[\]]", "", p_) for p_ in palabras_t]
            total = sum(len(x) + 1 for x in limpias)
            corte_k, acum, mejor = len(limpias), 0, 1e9
            if total > 24:
                for k, x in enumerate(limpias[:-1]):
                    acum += len(x) + 1
                    if abs(total / 2 - acum) < mejor:
                        mejor, corte_k = abs(total / 2 - acum), k + 1
                spans.insert(corte_k, "<br>")
            larga = max(sum(len(x) + 1 for x in limpias[:corte_k]), sum(len(x) + 1 for x in limpias[corte_k:]) or 1)
            tam_fr = int(max(54, min(80, 900 / (larga * 0.56))))
            corr = (f'<div class="corr serif" id="{gid}co">{acentos(g.get("sub", ""))}</div>' if marca_k == "correccion" and g.get("sub") else "")
            bajar = f' style="top:{subs_y + 20}px"' if g.get("impacto") else ""
            if g.get("titulo"):    # título de gancho: 1 línea por encima de la cabeza, todo el gancho
                clip(f"{gid}ti", ini, fin, f'<div class="g-tit" id="{gid}ti0">{acentos(g["titulo"])}</div>')
                js.append(f'tl.fromTo("#{gid}ti0", {{opacity: 0, y: -30, scale: 1.1, filter: "blur(12px)"}}, {{opacity: 1, y: 0, scale: 1, filter: "blur(0px)", duration: 0.5, ease: SUAVE}}, {ini + 0.05:.3f});')
                js.append(f'tl.to("#{gid}ti0", {{opacity: 0, y: -20, duration: 0.24, ease: "power3.in"}}, {salida:.3f});')
            clip(gid, ini, fin, f'<div class="frase" id="{gid}x"{bajar}><div class="tx" style="font-size:{tam_fr}px; white-space: nowrap">{"".join(spans)}</div>{corr}</div>')
            paso = 0.07 if suave else 0.05
            juntar = g.get("entrada") == "juntar"
            for k in range(len(palabras_t)):
                if juntar:      # palabras repartidas (a los lados y abajo, nunca sobre la cara) que vuelan a su sitio
                    dx, dy, rot = [(-440, 140, -14), (440, 40, 12), (-380, 340, 10), (400, 380, -12), (-260, 460, 8), (260, 520, -9)][k % 6]
                    js.append(f'tl.fromTo("#{gid}w{k}", {{opacity: 0, x: {dx}, y: {dy}, rotation: {rot}, scale: 0.8, filter: "blur(10px)"}}, '
                              f'{{opacity: 1, x: 0, y: 0, rotation: 0, scale: 1, filter: "blur(0px)", duration: 0.8, ease: SUAVE}}, {ini + 0.08 * k:.3f});')
                else:
                    js.append(f'tl.fromTo("#{gid}w{k}", {{opacity: 0, x: -14, filter: "blur(12px)"}}, '
                              f'{{opacity: 1, x: 0, filter: "blur(0px)", {E(0.3, "power3.out", 0.5)}}}, {ini + paso * k:.3f});')
            t_marca = ini + (0.08 * len(palabras_t) + 0.5 if juntar else paso * len(palabras_t) + 0.12)
            imp = g.get("impacto")
            if imp and g.get("t_impacto") is not None:
                t_marca = g["t_impacto"]          # la marca cae justo en la palabra del impacto («más caro»)
                rojo = c.get("alerta", "#FF5A4E")
                if imp.get("rojo", True):
                    if marca_k in ("circulo", "subrayado", "tachar", "correccion"):
                        js.append(f'tl.set("#{gid}t path", {{stroke: "{rojo}", filter: "drop-shadow(0 0 14px {rgba(rojo, 0.7)})"}}, {ini:.3f});')
                    else:
                        js.append(f'tl.set("#{gid}t", {{backgroundColor: "{rojo}", boxShadow: "0 0 50px {rgba(rojo, 0.6)}"}}, {ini:.3f});')
                    js.append(f'tl.fromTo("#{gid} .mk", {{scale: 1.45}}, {{scale: 1, duration: 0.45, ease: SUAVE, immediateRender: false}}, {t_marca:.3f});')
                    clip(f"{gid}vr", t_marca, fin, f'<div class="vin-roja" id="{gid}vr0"></div>')
                    js.append(f'tl.fromTo("#{gid}vr0", {{opacity: 0}}, {{opacity: 1, duration: 0.12, ease: "none"}}, {t_marca:.3f});')
                    vueltas = max(1, int((fin - t_marca - 0.15 - 0.45) / 0.35))
                    vueltas += vueltas % 2 == 0          # número impar: termina otra vez en opacidad 1
                    js.append(f'tl.to("#{gid}vr0", {{opacity: 0.5, duration: 0.35, ease: "power1.inOut", yoyo: true, repeat: {vueltas}}}, {t_marca + 0.15:.3f});')
                    js.append(f'tl.to("#{gid}vr0", {{opacity: 0, duration: 0.4, ease: "power2.inOut"}}, {max(t_marca + 0.3, fin - 0.42):.3f});')
                if imp.get("elementos") == "monedas":
                    import random as _r
                    rnd = _r.Random(gid)
                    piezas = []
                    for k in range(10):
                        x = int(30 + k * 102 + (rnd.random() - .5) * 40)
                        y = int(subs_y + 330 + rnd.random() * 220)
                        piezas.append(f'<div class="moneda" id="{gid}m{k}" style="left:{x}px; top:{y}px">$</div>')
                        t = t_marca + k * 0.04
                        js.append(f'tl.fromTo("#{gid}m{k}", {{y: {H - y + 150}, rotation: {int((rnd.random() - .5) * 90)}}}, {{y: 0, rotation: {int((rnd.random() - .5) * 40)}, duration: 0.7, ease: SUAVE}}, {t:.3f});')
                        js.append(f'tl.to("#{gid}m{k}", {{scaleX: -1, duration: 0.25, ease: "sine.inOut", yoyo: true, repeat: {max(1, int((fin - t) / 0.25)) | 1}}}, {t:.3f});')
                        js.append(f'tl.to("#{gid}m{k}", {{y: -{int(40 + rnd.random() * 50)}, duration: {max(0.3, fin - t - 0.75):.2f}, ease: "sine.inOut"}}, {t + 0.72:.3f});')
                    clip(f"{gid}mo", t_marca, fin, f'<div class="monedas" id="{gid}mo0">{"".join(piezas)}</div>')
                    js.append(f'tl.to("#{gid}mo0", {{opacity: 0, y: 60{BS}, duration: 0.24, ease: "power3.in"}}, {salida:.3f});')
                impactos.append({"t": t_marca, "zoom": float(imp.get("zoom", 0.12)), "temblor": bool(imp.get("temblor", True))})
                eventos.append({"t": round(t_marca, 3), "tipo": "golpe"})
            if marca_k != "ninguna":
                g.setdefault("pasos_extra", []).append(round(t_marca, 3))   # la marca cuenta como cambio visual
            if corr:
                js.append(f'tl.fromTo("#{gid}co", {{opacity: 0, y: 20, filter: "blur(10px)"}}, {{opacity: 1, y: 0, filter: "blur(0px)", duration: 0.55, ease: SUAVE}}, {t_marca + 0.45:.3f});')
            if marca_k == "ninguna":
                pass
            elif marca_k in ("circulo", "subrayado", "tachar", "correccion"):
                # Regla de estilo: el círculo se dibuja como un lápiz, de un solo trazo continuo desde arriba
                # hasta cerrar la vuelta. Se usa la longitud REAL del trazo (con pathLength="1" Chrome lo pintaba a trozos).
                js.append(f'tl.fromTo("#{gid}t path", {{opacity: 1, strokeDasharray: (i, el) => {{ const L = el.getTotalLength() + 2; return L + " " + L; }}, '
                          f'strokeDashoffset: (i, el) => el.getTotalLength() + 2}}, {{opacity: 1, strokeDashoffset: 0, '
                          f'{E(0.4, "power2.inOut", 0.7 if marca_k == "circulo" else 0.45)}}}, {t_marca:.3f});')
            else:
                js.append(f'tl.fromTo("#{gid}t", {{scaleX: 0}}, {{scaleX: 1, {E(0.28, "power3.out", 0.45)}}}, {t_marca:.3f});')
                color_rs = "#FFFFFF" if (imp and imp.get("rojo", True)) else c["cristal"]
                js.append(f'tl.to("#{gid} .rs", {{color: "{color_rs}", textShadow: "none", duration: 0.2, ease: "none"}}, {t_marca + 0.1:.3f});')
            js.append(f'tl.to("#{gid}x", {{opacity: 0, y: -20{BS}, duration: 0.24, ease: "power3.in"}}, {salida:.3f});')
        elif tipo == "tarjeta":
            izq = g.get("lado", "izq").startswith("i")
            pos = f"left: {zs['izquierda'] + 20}px;" if izq else f"left: {W - zs['derecha'] - 560}px;"
            dentro = (f'<div class="tarjeta cristal" id="{gid}c" style="{pos}"><div class="brillo" id="{gid}b"></div>'
                      f'<div class="ico">{icono(g.get("icono"))}</div><div><div class="tit">{acentos(g.get("texto"))}</div>'
                      + (f'<div class="sb">{acentos(g.get("sub"))}</div>' if g.get("sub") else "") + "</div></div>")
            clip(gid, ini, fin, dentro)
            dx = -80 if izq else 80
            js += [f'tl.fromTo("#{gid}c", {{opacity: 0, x: {dx}, scale: 0.92{B0}}}, {{opacity: 1, x: 0, scale: 1{B1}, {E(0.7, "back.out(1.4)", 0.7)}}}, {ini:.3f});',
                   f'tl.fromTo("#{gid}b", {{x: 0}}, {{x: 900, duration: 0.9, ease: "power2.inOut"}}, {ini + 0.15:.3f});',
                   f'tl.to("#{gid}c", {{opacity: 0, x: {dx // 2}{BS}, duration: 0.24, ease: "power3.in"}}, {salida:.3f});']
        elif tipo == "titular":
            # los signos pegados a un [acento] van con él («[ahorrar tiempo]?»), sin hueco antes del signo
            palabras_t = re.findall(r"[¿¡]?\[[^\]]+\][?!.,:;…]*|\S+", g.get("texto", ""))
            spans = "".join(f'<span class="pal" id="{gid}w{k}">{acentos(p)}</span>' for k, p in enumerate(palabras_t))
            dentro = (f'<div class="titular">' + (f'<div class="etiqueta" id="{gid}e">{html.escape(g["etiqueta"])}</div>' if g.get("etiqueta") else "")
                      + f'<div class="tx">{spans}</div></div>')
            clip(gid, ini, fin, dentro)
            for k in range(len(palabras_t)):
                js.append(f'tl.fromTo("#{gid}w{k}", {{opacity: 0, y: 40, scale: 1.25, filter: "blur(10px)"}}, '
                          f'{{opacity: 1, y: 0, scale: 1, filter: "blur(0px)", {E(0.32, "power3.out", 0.55)}}}, {ini + (0.07 if suave else 0.06) * k:.3f});')
            if g.get("etiqueta"):
                js.append(f'tl.fromTo("#{gid}e", {{opacity: 0, y: 14}}, {{opacity: 1, y: 0, {E(0.3, "power3.out", 0.5)}}}, {ini:.3f});')
            js.append(f'tl.to("#{gid} .titular", {{opacity: 0, y: -24{BS}, duration: 0.24, ease: "power3.in"}}, {salida:.3f});')
        elif tipo == "lista":
            filas = "".join(f'<div class="it" id="{gid}i{k}"><div class="caja"><div class="lleno" id="{gid}f{k}"></div>'
                            f'<span id="{gid}v{k}">{icono("check", c["cristal"], 34)}</span></div><div>{acentos(it["texto"])}</div></div>'
                            for k, it in enumerate(g["items"]))
            dentro = (f'<div class="lista cristal" id="{gid}c"><div class="etiqueta">{acentos(g.get("texto", ""))}</div>{filas}</div>')
            clip(gid, ini, fin, dentro)
            js.append(f'tl.fromTo("#{gid}c", {{opacity: 0, y: 60, scale: 0.94{B0}}}, {{opacity: 1, y: 0, scale: 1{B1}, {E(0.6, "back.out(1.3)", 0.7)}}}, {ini:.3f});')
            for k, it in enumerate(g["items"]):
                js += [f'tl.fromTo("#{gid}i{k}", {{opacity: 0, x: -30}}, {{opacity: 1, x: 0, {E(0.3, "power3.out", 0.5)}}}, {ini + 0.18 + (0.1 if suave else 0.08) * k:.3f});',
                       f'tl.fromTo("#{gid}f{k}", {{scale: 0, opacity: 0}}, {{scale: 1, opacity: 1, {E(0.28, "back.out(2)", 0.4)}}}, {it["t"]:.3f});',
                       f'tl.fromTo("#{gid}v{k}", {{opacity: 0, scale: 0.4}}, {{opacity: 1, scale: 1, {E(0.24, "back.out(2.4)", 0.4)}}}, {it["t"] + 0.06:.3f});']
                eventos.append({"t": round(it["t"], 3), "tipo": "click"})
            js.append(f'tl.to("#{gid}c", {{opacity: 0, y: 30{BS}, duration: 0.24, ease: "power3.in"}}, {salida:.3f});')
        elif tipo == "cifra":
            valor = float(g.get("valor", 0))
            dec = int(g.get("decimales", 0))
            dentro = (f'<div class="cifra"><div class="num"><span>{html.escape(g.get("prefijo", ""))}</span><span id="{gid}n">0</span>'
                      f'<span>{html.escape(g.get("sufijo", ""))}</span></div><div class="tx">{acentos(g.get("texto", ""))}</div></div>')
            clip(gid, ini, fin, dentro)
            js += [f'tl.fromTo("#{gid} .cifra", {{opacity: 0, scale: 0.8{B0}}}, {{opacity: 1, scale: 1{B1}, {E(0.45, "back.out(1.6)", 0.65)}}}, {ini:.3f});',
                   f'(function(){{ const o = {{v: 0}}; const el = document.querySelector("#{gid}n"); '
                   f'tl.to(o, {{v: {valor}, {E(0.9, "power2.out", 1.2)}, onUpdate: () => {{ el.textContent = o.v.toFixed({dec}); }}}}, {ini + 0.1:.3f}); }})();',
                   f'tl.to("#{gid} .cifra", {{opacity: 0, scale: 0.96{BS}, duration: 0.24, ease: "power3.in"}}, {salida:.3f});']
        elif tipo == "palabra":
            dentro = (f'<div class="palabra"><div class="pil cristal" id="{gid}c"><span class="ico">{icono(g.get("icono"), tam=48)}</span>'
                      f'<span>{acentos(g.get("texto"))}</span></div></div>')
            clip(gid, ini, fin, dentro)
            js += [f'tl.fromTo("#{gid}c", {{opacity: 0, y: 30, scale: 0.8{B0}}}, {{opacity: 1, y: 0, scale: 1{B1}, {E(0.5, "back.out(1.8)", 0.6)}}}, {ini:.3f});',
                   f'tl.to("#{gid}c", {{opacity: 0, y: -16{BS}, duration: 0.24, ease: "power3.in"}}, {salida:.3f});']
        elif tipo == "cta":
            cursor = ('<svg class="cursor" id="%sm" viewBox="0 0 24 24"><path d="M5 3l14 9-6.5 1.5L9 20z" fill="#fff" stroke="#111" '
                      'stroke-width="1.2" stroke-linejoin="round"/></svg>' % gid)
            dentro = (f'<div class="cta"><div class="boton" id="{gid}c">{icono(g.get("icono", "mensaje"), c["cristal"], 56)}'
                      f'<span>{acentos(g.get("texto"))}</span></div>' + (f'<div class="sb" id="{gid}s">{acentos(g.get("sub"))}</div>' if g.get("sub") else "")
                      + f'{cursor}</div>')
            clip(gid, ini, fin, dentro)
            js += [f'tl.fromTo("#{gid}c", {{opacity: 0, y: 50, scale: 0.85{B0}}}, {{opacity: 1, y: 0, scale: 1{B1}, {E(0.6, "back.out(1.6)", 0.65)}}}, {ini:.3f});',
                   f'tl.fromTo("#{gid}m", {{opacity: 0, x: 560, y: 260}}, {{opacity: 1, x: 640, y: 120, {E(0.6, "power3.out", 0.7)}}}, {ini + 0.35:.3f});',
                   f'tl.to("#{gid}c", {{scale: 0.94, duration: 0.09, yoyo: true, repeat: 1, ease: "power1.inOut"}}, {ini + 0.98:.3f});']
            if g.get("sub"):
                js.append(f'tl.fromTo("#{gid}s", {{opacity: 0, y: 16}}, {{opacity: 1, y: 0, {E(0.3, "power3.out", 0.5)}}}, {ini + 0.3:.3f});')
            eventos.append({"t": round(ini + 0.98, 3), "tipo": "click"})
        # Emojis de iOS: cada animación lleva al menos uno, que entra con un «pop» en su palabra
        for k, em in enumerate(g.get("emojis", [])):
            te = max(ini + 0.1, em.get("t") or ini + 0.3)
            if te >= fin - 0.3:
                continue
            tam = em.get("tam", 130)
            clip(f"{gid}em{k}", te, fin, f'<span class="emo" id="{gid}em{k}x" style="left:{em["x"] - tam // 2}px;top:{em["y"] - tam // 2}px;font-size:{tam}px">'
                                         f'{html.escape(em["e"])}</span>', ' style="z-index: 46"')
            js += [f'tl.fromTo("#{gid}em{k}x", {{scale: 0, rotation: {-35 if k % 2 == 0 else 35}, filter: "blur(10px)"}}, {{scale: 1, rotation: {em.get("giro", -8 if k % 2 == 0 else 8)}, filter: "blur(0px)", duration: 0.6, ease: SUAVE}}, {te:.3f});',
                   f'tl.to("#{gid}em{k}x", {{y: -14, rotation: {em.get("giro", -8 if k % 2 == 0 else 8) + (6 if k % 2 == 0 else -6)}, duration: {1.1 / VEL:.2f}, yoyo: true, repeat: {max(1, int((fin - te) / (1.1 / VEL)))}, ease: "sine.inOut"}}, {te + 0.6:.3f});',
                   f'tl.to("#{gid}em{k}x", {{scale: 0.4, opacity: 0, duration: 0.24, ease: "power3.in"}}, {max(te + 0.3, fin - 0.24):.3f});']
            eventos.append({"t": round(te, 3), "tipo": "pop"})
        if deriva > 0 and fin - ini > 0.8 and tipo not in ("dividida", "lienzo", "escena"):   # las escenas a pantalla completa no: el texto grande tiembla
            js.append(f'gsap.set("#{gid}", {{transformOrigin: "{W // 2}px {subs_y}px"}}); '
                      f'tl.fromTo("#{gid}", {{scale: 1}}, {{scale: {1 + deriva:.3f}, duration: {fin - ini:.3f}, ease: "none"}}, {ini:.3f});')
        if g.get("sonido", SONIDO[tipo]) != "no" and not g.get("viene"):
            eventos.append({"t": round(ini, 3), "tipo": g.get("sonido", SONIDO[tipo]), "grafico": gid})
        if g.get("riser"):      # «riser» que sube hasta el dato o la revelación
            eventos.append({"t": round(max(0.0, ini - 1.1), 3), "tipo": "subida", "grafico": gid})

    FLOTAN = (".esf, .ru-b, .rad-pill, .rad-ico, .cal-disco, .chip, .caja-sel, .tarjeta, .lista .caja, "
              ".palabra .pil, .cta .boton, .m-env, .e-ico, .crece, .e-bar, .dv-ficha, .dv-prompt, .dv-checks, .lz-obj, .cb-orb")
    WIGGLE_PX = float(mov.get("wiggle_px", 5))
    WIGGLE_GRADOS = float(mov.get("wiggle_grados", 0.3))
    # tiempos negativos desplazan toda la línea de tiempo (capa en blanco)
    js_final = "\n".join(re.sub(r", -\d+(\.\d+)?\);$", ", 0.000);", x) for x in js)
    pagina = f"""<!doctype html>
<html lang="es" data-resolution="portrait">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width={W}, height={H}" />
<!-- Generado por edicion-reels-alumnos (pasos/graficos.py). Se puede retocar en HyperFrames Studio. -->
<script src="https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js"></script>
<style>{css}</style>
</head>
<body>
<div id="root" data-composition-id="main" data-start="0" data-duration="{dur:.3f}" data-width="{W}" data-height="{H}">
{chr(10).join(cuerpo)}
</div>
<script>
// SUAVE = cubic-bezier(0.22, 1, 0.36, 1): entrada con arranque rápido bien marcado y frenada. Las salidas usan power3.in (aceleran al final).
function bz(a, b, c, d) {{ const X = s => ((1 - 3*c + 3*a)*s + (3*c - 6*a))*s*s + 3*a*s, Y = s => ((1 - 3*d + 3*b)*s + (3*d - 6*b))*s*s + 3*b*s;
  return t => {{ if (t <= 0) return 0; if (t >= 1) return 1; let lo = 0, hi = 1, m = t; for (let i = 0; i < 30; i++) {{ m = (lo + hi) / 2; if (X(m) < t) lo = m; else hi = m; }} return Y(m); }}; }}
const SUAVE = bz(0.22, 1, 0.36, 1);
// Regla 14: centrado de verdad. Un texto de una línea que no cabe se encoge hasta caber (si no, se sale por un lado).
(function ajusta() {{ const MAX = {W} - 150;
  document.querySelectorAll(".cb-pild, .e-big, .lz-caja, .dv-ficha, .chip, .m-bar, .e-arr, .e-aba").forEach(el => {{
    const tx = el.matches(".cb-pild") ? el.querySelector(".e-big") : el; if (!tx) return;
    // se mide el TEXTO (no la caja: un bloque mide siempre todo el ancho y se encogería sin motivo)
    // en píxeles del vídeo SIN la escala de la cámara o de la zona (si no, un texto escalado al 0,9 «cabía» y se salía)
    const ancho = () => {{ const r = document.createRange(); r.selectNodeContents(el); const caja = el.getBoundingClientRect();
      const esc = el.offsetWidth ? caja.width / el.offsetWidth : 1; return r.getBoundingClientRect().width / (esc || 1); }};
    let fs = parseFloat(getComputedStyle(tx).fontSize), n = 0;
    while (ancho() > MAX && fs > 34 && n++ < 80) {{ fs -= 3; tx.style.fontSize = fs + "px"; }}
  }});
  // otra vez cuando la letra ya cargó: antes se medía con la letra de reserva (más estrecha) y no encogía nada
  if (document.fonts && !ajusta.hecho) {{ ajusta.hecho = 1; document.fonts.ready.then(ajusta); }} }})();
const tl = gsap.timeline({{ paused: true }});
{js_final}
// Regla de estilo: nada inmóvil. Cada elemento de una animación (no títulos ni subtítulos) flota un poco todo el tiempo.
// Muy lento y suave (4-5 s por vaivén). Solo la propiedad CSS «translate» (no «rotate»: GSAP la toma como «rotation» y pisa los giros).
document.querySelectorAll("{FLOTAN}").forEach((el, i) => {{
  const c = el.closest(".clip"); if (!c) return;
  const ini = +c.dataset.start, dur = +c.dataset.duration;
  const per = (4.0 + (i * 0.37) % 1.2) / {VEL}, a = 7 + (i * 3) % 4, ax = ((i % 3) - 1) * 4;
  tl.fromTo(el, {{translate: `${{-ax}}px ${{-a}}px`}},
    {{translate: `${{ax}}px ${{a}}px`, duration: per, ease: "sine.inOut", yoyo: true, repeat: Math.ceil(dur / per) + 1, immediateRender: false}}, Math.max(0, ini - (i % 4) * 0.9));   // nunca antes de 0: GSAP retrasaría TODA la línea de tiempo
}});
// Regla de estilo: un «wiggle» suave en TODAS las animaciones (como el wiggle
// de After Effects): pocos píxeles, lento pero visible. En pantalla completa se mueve el contenido, no el fondo.
(function() {{
  const WG = [...document.querySelectorAll("#root > .clip")].filter(c => !/^s\\d+$/.test(c.id))
    .map((c, i) => [c.querySelector(".zona, .dv-zona, .lz-zona") || c, i * 1.73]);
  const A = {WIGGLE_PX}, R = {WIGGLE_GRADOS};
  tl.to({{}}, {{duration: {dur:.3f}, ease: "none", onUpdate: () => {{
    const t = tl.time() * {VEL};
    WG.forEach(([el, f]) => {{
      const x = A * (0.6 * Math.sin(t * 4.1 + f) + 0.4 * Math.sin(t * 7.3 + 2 * f));
      const y = A * (0.6 * Math.sin(t * 3.4 + 3 * f) + 0.4 * Math.sin(t * 8.9 + f));
      el.style.translate = `${{x.toFixed(2)}}px ${{y.toFixed(2)}}px`; el.style.rotate = `${{(R * Math.sin(t * 2.7 + f)).toFixed(3)}}deg`;
    }});
  }}}}, 0);
}})();
window.__timelines["main"] = tl;
tl.seek(0);
</script>
</body>
</html>
"""
    dirg = T("graficos")
    os.makedirs(dirg, exist_ok=True)
    with open(os.path.join(dirg, "index.html"), "w", encoding="utf-8") as fh:
        fh.write(pagina)
    if not os.path.isfile(os.path.join(dirg, "hyperframes.json")):
        guardar_json(os.path.join(dirg, "hyperframes.json"), {"name": "reel", "entry": "index.html"})
    guardar_json(T("montaje.json"), {"duracion": dur, "fps": fps, "cara": caja_cara, "subs_y": subs_y, "zoom_tope": round(zmax, 3), "cuello": int(cuello),
                                     "graficos": [{"id": g["id"], "tipo": g["tipo"], "ini": g["ini"], "fin": g["fin"],
                                                   "pasos": sorted(set([round(it["t"], 3) for it in g.get("items", [])] + g.get("pasos_extra", [])
                                                                   # también cuentan como cambio: cada emoji que entra y cada texto de una escena que entra en su palabra
                                                                   + [em["t"] for em in g.get("emojis", []) if em.get("t") is not None and g["ini"] < em["t"] < g["fin"]]
                                                                   + [v for k, v in g.items() if k.startswith("t_") and isinstance(v, (int, float)) and g["ini"] < v < g["fin"]])),
                                                   "viene": bool(g.get("viene")), "sigue": bool(g.get("sigue"))} for g in G],
                                     "dividida": {"panel": PANEL, "dy": DIV_DY},
                                     "subtitulos": trozos, "sin_texto": sin_texto, "eventos": sorted(eventos, key=lambda e: e["t"]),
                                     "golpes": plan.get("golpes", "auto"), "golpes_extra": plan.get("golpes_extra", []), "impactos": impactos})
    # Mezcla de formatos (regla por defecto): 3-4 pantallas completas + animaciones bajo la persona +
    # pantalla dividida. marca → "mezcla"; controles.py la comprueba.
    regla = marca.get("mezcla") or {}
    basica = plan.get("modo") == "basica"     # edición básica: cortes, color, subtítulos y stocks (sin animaciones)
    if basica:
        regla = {}
    n_comp = sum(1 for g in G if g["tipo"] in ("escena", "lienzo")) + sum(1 for b in BG if b["completa"])
    n_div = sum(1 for g in G if g["tipo"] == "dividida")
    n_abajo = len(G) + len(BG) - n_comp - n_div
    mezcla_fmt = {"completas": n_comp, "dividida": n_div, "abajo": n_abajo, "regla": regla}
    if regla:
        cmin, cmax = regla.get("completas", [3, 4])
        if dur < 25:
            cmin = max(1, cmin - 1)
        falta = []
        if not cmin <= n_comp <= cmax:
            falta.append(f"{n_comp} pantallas completas (van {cmin}-{cmax})")
        if n_div < regla.get("dividida", 1):
            falta.append(f"{n_div} pantallas divididas (mínimo {regla.get('dividida', 1)})")
        if n_abajo < regla.get("abajo", 1):
            falta.append(f"{n_abajo} animaciones bajo la persona (mínimo {regla.get('abajo', 1)})")
        mezcla_fmt["falta"] = falta
        if falta:
            print("⚠ mezcla de formatos: " + "; ".join(falta), flush=True)
    mj0 = leer_json(T("montaje.json"))
    mj0["mezcla"] = mezcla_fmt
    mj0["modo"] = "basica" if basica else "animaciones"
    if basica:
        mj0["eventos"] = []                   # sin efectos de sonido (solo voz y, si hay, música suave)
        st = leer_json(T("stocks.json")) or {}
        mj0["stocks"] = [{"ini": h["ini"], "fin": h["fin"], "desde": float(h.get("desde", 0) or 0),
                          "archivo": os.path.join(st["carpeta"], h["archivo"])} for b_ in st.get("bloques", []) for h in b_["huecos"]]
        mj0["stock_bloques"] = [[b_["huecos"][0]["ini"], b_["huecos"][-1]["fin"]] for b_ in st.get("bloques", [])]
    guardar_json(T("montaje.json"), mj0)
    if BG:   # las animaciones del banco también cuentan para la revisión (cara, ritmo) y llevan su efecto de sonido
        mj = leer_json(T("montaje.json"))
        mj["banco"] = [{"id": b["id"], "anim": b["anim"], "ini": b["ini"], "fin": b["fin"], "archivo": f"capas/banco_{b['id']}.webm",
                        "escala": b.get("escala", 1.0), "y": b.get("y", 0)} for b in BG]
        mj["graficos"] = sorted(mj["graficos"] + [{"id": b["id"], "tipo": "banco", "anim": b["anim"], "ini": b["ini"], "fin": b["fin"],
                                                  "pasos": [], "viene": False, "sigue": False, "completa": b["completa"]} for b in BG], key=lambda x: x["ini"])
        mj["eventos"] = sorted(mj["eventos"] + [{"t": round(b["ini"] + 0.05, 3), "tipo": b["sonido"]} for b in BG
                                                if b["sonido"] and b["sonido"] != "no"], key=lambda e: e["t"])
        guardar_json(T("montaje.json"), mj)
    print(f"✓ proyecto de HyperFrames en {dirg} · {len(G)} gráficos · {len(BG)} del banco · {len(trozos)} subtítulos")
    if a.solo_html:
        return
    num, den = (24000, 1001) if abs(fps - 23.976) < 0.01 else (30000, 1001) if abs(fps - 29.97) < 0.01 else (round(fps), 1)
    # .emo/.emo-in no nombran «Apple Color Emoji» a propósito: HyperFrames la incrustaría entera (183 MB) y el
    # render se queda sin memoria; Chrome la usa igual como respaldo para los emojis.
    hf = shutil.which("hyperframes")   # «which» no existe en Windows; shutil.which además da npx.cmd con su ruta
    cmd = ([hf] if hf else [shutil.which("npx") or "npx", "-y", "hyperframes@latest"]) + ["render", "--format", "webm", "--fps", f"{num}/{den}" if den > 1 else str(num),
                                                                   "--quality", "delivery", "--no-browser-gpu", "-o", os.path.abspath(T("capas", "graficos.webm"))]
    # --no-browser-gpu: con la GPU, el texto grande con brillo salía borroso en fotogramas sueltos (parpadeo)
    os.makedirs(T("capas"), exist_ok=True)
    print("▶ renderizando la capa de gráficos con HyperFrames (unos minutos)…", flush=True)
    r = subprocess.run(cmd, cwd=dirg)
    if r.returncode != 0 or not os.path.isfile(T("capas", "graficos.webm")):
        raise Parada("HyperFrames no ha podido renderizar la capa.", ["Lanza «npx hyperframes check» dentro de trabajo/graficos y lee el error."])
    print(f"✓ capa en {T('capas', 'graficos.webm')}")
    pintar_banco(BG, BANCO_DIR, T, f"{num}/{den}" if den > 1 else str(num), marca)


if __name__ == "__main__":
    ejecutar(principal)
