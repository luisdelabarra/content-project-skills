"""Preparar el material: revisa los vídeos crudos, propone la estructura y, con el sí, los COPIA a «Mis reels».

Uso:
  python pasos/material.py --origen "<carpeta o vídeos>" [--destino "~/Mis reels"]           → solo propone (no toca nada)
  python pasos/material.py --origen "<carpeta o vídeos>" [--destino …] --copiar               → copia y crea las carpetas
  python pasos/material.py --destino "~/Mis reels" --renombrar <reel> <AAAAMMDD_tema-corto>    → renombra un reel
  python pasos/material.py --config                                                           → última carpeta usada

--origen acepta una carpeta (se toman todos sus vídeos, sin subcarpetas) o uno o varios archivos: un lote.
--destino: la carpeta de trabajo. Si no se da, la última usada (~/.edicion-reels-cp/config.json) o ~/Mis reels.
--nombres a=b  fija el nombre de un reel (a = nombre del vídeo, b = AAAAMMDD_tema-corto). Se puede repetir.

Nunca mueve ni borra los vídeos de origen: los copia a 01_crudos/. Si un vídeo ya está copiado (mismo nombre y
tamaño), no lo vuelve a copiar. Crea 02_reels/<reel>/proyecto.json para cada vídeo, todos con el mismo «lote».
Nombre provisional de cada reel: AAAAMMDD (fecha de grabación) + el nombre del vídeo; se renombra con --renombrar
cuando se sepa el tema (después de transcribir).
Sale con 0 si todo va bien y con 3 si hay algo que revisar (vídeo horizontal, muy corto, sin audio o no se lee).
"""
import argparse
import datetime as dt
import json
import os
import re
import shutil
import subprocess
import sys
import unicodedata

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import entorno  # noqa: E402,F401  (relanza con el Python de la skill)
from util import Parada, ejecutar, guardar_json, herramienta, leer_json  # noqa: E402

VIDEOS = (".mov", ".mp4", ".m4v", ".mkv", ".avi", ".mts")
CONFIG = os.path.expanduser("~/.edicion-reels-cp/config.json")
CORTO_S = 10.0


def slug(texto, largo=30):
    t = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode().lower()
    t = re.sub(r"[^a-z0-9]+", "-", t).strip("-")
    return t[:largo].strip("-") or "reel"


def leer(ruta):
    """Duración, tamaño visible (con el giro de los móviles), audio y fecha de grabación."""
    r = subprocess.run([herramienta("ffprobe"), "-v", "error", "-show_entries",
                        "stream=codec_type,width,height:stream_tags=rotate:stream_side_data=rotation"
                        ":format=duration:format_tags", "-of", "json", ruta], capture_output=True, text=True)
    if r.returncode != 0:
        return None
    d = json.loads(r.stdout)
    v = next((s for s in d.get("streams", []) if s.get("codec_type") == "video"), None)
    if not v:
        return None
    w, h = int(v.get("width", 0)), int(v.get("height", 0))
    rot = v.get("tags", {}).get("rotate") or next((sd.get("rotation") for sd in v.get("side_data_list", [])
                                                   if "rotation" in sd), 0)
    if int(float(rot or 0)) % 180:
        w, h = h, w
    tags = {k.lower(): val for k, val in d.get("format", {}).get("tags", {}).items()}
    fecha = None
    for k in ("com.apple.quicktime.creationdate", "creation_time", "date"):
        m = re.match(r"(\d{4})-(\d{2})-(\d{2})", tags.get(k, ""))
        if m:
            fecha = "".join(m.groups())
            break
    if not fecha:
        fecha = dt.datetime.fromtimestamp(os.path.getmtime(ruta)).strftime("%Y%m%d")
    return {"ancho": w, "alto": h, "duracion": float(d.get("format", {}).get("duration", 0)),
            "audio": any(s.get("codec_type") == "audio" for s in d.get("streams", [])), "fecha": fecha}


def lista_videos(origen):
    out = []
    for o in origen:
        o = os.path.expanduser(o)
        if os.path.isdir(o):
            out += sorted(os.path.join(o, f) for f in os.listdir(o)
                          if f.lower().endswith(VIDEOS) and not f.startswith("."))
        elif os.path.isfile(o):
            out.append(o)
        else:
            raise Parada(f"No encuentro «{o}».")
    if not out:
        raise Parada("No hay vídeos en el origen (busco .mov, .mp4, .m4v, .mkv, .avi y .mts).")
    return out


def mb(n):
    return f"{n / 1e6:,.0f} MB".replace(",", ".")


def proponer(a):
    destino = os.path.expanduser(a.destino or (leer_json(CONFIG) or {}).get("carpeta") or "~/Mis reels")
    videos = lista_videos(a.origen)
    fijos = dict(n.split("=", 1) for n in (a.nombres or []))
    existentes = set(os.listdir(os.path.join(destino, "02_reels"))) if os.path.isdir(os.path.join(destino, "02_reels")) else set()
    usados, reels, avisos = set(), [], []
    for ruta in videos:
        nombre = os.path.basename(ruta)
        info = leer(ruta)
        if not info:
            avisos.append(f"{nombre}: no se puede leer como vídeo (¿está dañado o incompleto?). Se deja fuera.")
            continue
        reel = fijos.get(nombre) or fijos.get(os.path.splitext(nombre)[0]) or \
            f"{info['fecha']}_{slug(os.path.splitext(nombre)[0])}"
        base, n = reel, 2
        while reel in usados or reel in existentes:
            reel, n = f"{base}-{n}", n + 1
        usados.add(reel)
        horiz = info["ancho"] > info["alto"]
        if horiz:
            avisos.append(f"{nombre}: es HORIZONTAL ({info['ancho']}×{info['alto']}). Se puede reencuadrar a vertical "
                          "siguiendo la cara, pero se pierde parte de la imagen.")
        if info["duracion"] < CORTO_S:
            avisos.append(f"{nombre}: es muy corto ({info['duracion']:.1f} s). ¿Es el vídeo correcto?")
        if not info["audio"]:
            avisos.append(f"{nombre}: no tiene sonido. La skill corta por la voz: sin audio no puede cortar.")
        reels.append({"video": ruta, "nombre": nombre, "reel": reel, "tamano": os.path.getsize(ruta), **info,
                      "formato": "horizontal" if horiz else "vertical"})
    return destino, reels, avisos


def arbol(destino, reels):
    lin = [f"{destino}/"]
    lin.append("├── 00_mi-marca/        " + ("(ya existe)" if os.path.isdir(os.path.join(destino, "00_mi-marca"))
                                             else "(se crea en «Mi marca»)"))
    lin.append("├── 01_crudos/          (copias; los originales no se tocan)")
    for i, r in enumerate(reels):
        lin.append(f"│   {'└' if i == len(reels) - 1 else '├'}── {r['nombre']}")
    lin.append("├── 02_reels/")
    for i, r in enumerate(reels):
        lin.append(f"│   {'└' if i == len(reels) - 1 else '├'}── {r['reel']}/")
    lin.append("└── 03_finales/         (aquí salen los máster)")
    return "\n".join(lin)


def copiar(destino, reels, origenes):
    for c in ("01_crudos", "02_reels", "03_finales"):
        os.makedirs(os.path.join(destino, c), exist_ok=True)
    falta = sum(r["tamano"] for r in reels)
    libre = shutil.disk_usage(destino).free
    if libre < falta * 1.2 + 2e9:
        raise Parada(f"No hay sitio: hacen falta {mb(falta)} para copiar los crudos y quedan {mb(libre)} libres.")
    lote = dt.datetime.now().strftime("%Y%m%d-%H%M")
    for r in reels:
        dest = os.path.join(destino, "01_crudos", r["nombre"])
        base, ext = os.path.splitext(r["nombre"])
        n = 2
        while os.path.exists(dest) and os.path.getsize(dest) != r["tamano"]:
            dest = os.path.join(destino, "01_crudos", f"{base}_{n}{ext}")
            n += 1
        if os.path.exists(dest):
            print(f"  = {os.path.basename(dest)} ya estaba copiado")
        else:
            print(f"  → copiando {r['nombre']} ({mb(r['tamano'])})…", flush=True)
            shutil.copy2(r["video"], dest + ".parcial")
            os.replace(dest + ".parcial", dest)
        carpeta = os.path.join(destino, "02_reels", r["reel"])
        os.makedirs(carpeta, exist_ok=True)
        pj = os.path.join(carpeta, "proyecto.json")
        if not os.path.exists(pj):
            guardar_json(pj, {"reel": r["reel"], "crudo": os.path.basename(dest), "lote": lote,
                              "formato": r["formato"], "duracion_crudo": round(r["duracion"], 1),
                              "etapa": "material", "decisiones": []})
    cfg = leer_json(CONFIG) or {}
    cfg.update({"carpeta": destino, "ultimo_origen": origenes, "ultimo_lote": lote})
    os.makedirs(os.path.dirname(CONFIG), exist_ok=True)
    guardar_json(CONFIG, cfg)
    return lote


def renombrar(destino, viejo, nuevo):
    if not re.fullmatch(r"\d{8}_[a-z0-9-]+", nuevo):
        raise Parada(f"«{nuevo}» no sigue el formato AAAAMMDD_tema-corto (minúsculas, números y guiones).")
    a, b = os.path.join(destino, "02_reels", viejo), os.path.join(destino, "02_reels", nuevo)
    if not os.path.isdir(a):
        raise Parada(f"No existe el reel «{viejo}».")
    if os.path.exists(b):
        raise Parada(f"Ya hay un reel llamado «{nuevo}».")
    if any(f.startswith(viejo) for f in os.listdir(os.path.join(destino, "03_finales")) if os.path.isdir(os.path.join(destino, "03_finales"))):
        raise Parada(f"«{viejo}» ya tiene un final en 03_finales: no se renombra para no perder la pista.")
    os.rename(a, b)
    pj = os.path.join(b, "proyecto.json")
    p = leer_json(pj) or {}
    p["reel"] = nuevo
    p.setdefault("decisiones", []).append(f"Renombrado de «{viejo}» a «{nuevo}» al saber el tema.")
    guardar_json(pj, p)
    print(f"✓ {viejo} → {nuevo}")


def principal():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--origen", nargs="+")
    ap.add_argument("--destino")
    ap.add_argument("--copiar", action="store_true")
    ap.add_argument("--nombres", nargs="+", help="video=AAAAMMDD_tema-corto")
    ap.add_argument("--renombrar", nargs=2, metavar=("REEL", "NUEVO"))
    ap.add_argument("--config", action="store_true")
    a = ap.parse_args()
    if a.config:
        print(json.dumps(leer_json(CONFIG) or {}, ensure_ascii=False, indent=1))
        return
    if a.renombrar:
        destino = os.path.expanduser(a.destino or (leer_json(CONFIG) or {}).get("carpeta") or "~/Mis reels")
        renombrar(destino, *a.renombrar)
        return
    if not a.origen:
        raise Parada("Falta --origen (la carpeta o los vídeos crudos).")
    destino, reels, avisos = proponer(a)
    if not reels:
        raise Parada("Ningún vídeo se puede usar:\n" + "\n".join(avisos))
    total = sum(r["tamano"] for r in reels)
    print(f"{len(reels)} vídeo{'s' if len(reels) > 1 else ''} · {mb(total)}")
    for r in reels:
        print(f"  {r['nombre']:<28} {r['duracion']:6.1f} s · {r['formato']:<10} · grabado {r['fecha']} → {r['reel']}")
    print()
    print(arbol(destino, reels))
    for av in avisos:
        print("⚠ " + av)
    if a.copiar:
        print()
        lote = copiar(destino, reels, a.origen)
        print(f"✓ Copiados y listos (lote {lote}). Los originales siguen en su sitio.")
    else:
        print("\n(Solo propuesta: no se ha copiado nada. Con el sí, repite con --copiar.)")
    if avisos:
        sys.exit(3)


if __name__ == "__main__":
    ejecutar(principal)
