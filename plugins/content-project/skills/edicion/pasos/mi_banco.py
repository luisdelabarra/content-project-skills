#!/usr/bin/env python3
"""Mi banco: animaciones propias de la persona, hechas a partir del banco y cambiadas a su gusto.

Viven en <Mis reels>/00_mi-marca/banco/ (fuera de la skill: no se pierden al actualizar). graficos.py las busca
ahí primero, con el mismo "tipo": "banco" y su "anim" en plan.json.

Uso:
  Ver lo que hay en su banco propio:
     python pasos/mi_banco.py lista --marca "<Mis reels>/00_mi-marca/marca.json"
  Copiar una animación del banco para cambiarla (después Claude edita su componente/index.html):
     python pasos/mi_banco.py copiar --marca ... --de <nombre del banco> --nombre <nombre-nuevo> --cambio "más lenta y en verde"
  Apuntar otro cambio en una animación propia ya copiada:
     python pasos/mi_banco.py cambio --marca ... --nombre <nombre> --cambio "el emoji más grande"
"""
import argparse
import datetime
import os
import re
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import entorno  # noqa: E402,F401  (relanza con el Python de la skill)
from util import Parada, ejecutar, guardar_json, leer_json  # noqa: E402

SKILL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def rutas(marca):
    mi = os.path.join(os.path.dirname(os.path.abspath(marca)), "banco")
    return mi, os.path.join(mi, "catalogo.json")


def principal():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("accion", choices=["lista", "copiar", "cambio"])
    ap.add_argument("--marca", required=True)
    ap.add_argument("--de", help="nombre de la animación del banco de la skill")
    ap.add_argument("--nombre", help="nombre de la animación propia (letras, números y guiones)")
    ap.add_argument("--cambio", help="qué pidió la persona, en sus palabras")
    a = ap.parse_args()
    mi, cat_ruta = rutas(a.marca)
    catalogo = leer_json(cat_ruta, []) or []
    hoy = datetime.date.today().isoformat()

    if a.accion == "lista":
        if not catalogo:
            print("Aún no hay animaciones propias en", mi)
        for e in catalogo:
            print(f"- {e['nombre']} (de «{e.get('origen', '?')}»): " + " · ".join(c["que"] for c in e.get("cambios", [])))
        return

    if not a.nombre or not re.fullmatch(r"[a-z0-9][a-z0-9_-]*", a.nombre):
        raise Parada("Falta --nombre o no vale.", ["Usa minúsculas, números y guiones, p. ej. gancho_texto-enmascarado_mio."])

    if a.accion == "copiar":
        banco = os.path.join(SKILL, "banco")
        origen = os.path.join(banco, a.de or "")
        if not a.de or not os.path.isfile(os.path.join(origen, "componente", "index.html")):
            raise Parada(f"La animación «{a.de}» no está en el banco de la skill.", ["Mira los nombres en references/banco.md."])
        destino = os.path.join(mi, a.nombre)
        if os.path.exists(destino):
            raise Parada(f"Ya existe «{a.nombre}» en su banco propio.", ["Usa otro --nombre o «cambio» para apuntar un cambio en esa."])
        os.makedirs(mi, exist_ok=True)
        shutil.copytree(origen, destino, ignore=shutil.ignore_patterns("preview.mp4"))
        base = next((e for e in (leer_json(os.path.join(banco, "catalogo.json"), []) or []) if e.get("nombre") == a.de), {})
        entrada = dict(base, nombre=a.nombre, origen=a.de, estado="Propia", creada=hoy,
                       cambios=[{"fecha": hoy, "que": a.cambio}] if a.cambio else [])
        catalogo = [e for e in catalogo if e.get("nombre") != a.nombre] + [entrada]
        guardar_json(cat_ruta, catalogo)
        print(f"✓ copiada en {destino}")
        print(f"  Cambia ahora {os.path.join(destino, 'componente', 'index.html')} y en plan.json usa \"anim\": \"{a.nombre}\".")
        return

    entrada = next((e for e in catalogo if e.get("nombre") == a.nombre), None)
    if not entrada:
        raise Parada(f"«{a.nombre}» no está en su banco propio.", ["Primero «copiar»."])
    if not a.cambio:
        raise Parada("Falta --cambio.")
    entrada.setdefault("cambios", []).append({"fecha": hoy, "que": a.cambio})
    guardar_json(cat_ruta, catalogo)
    print(f"✓ cambio apuntado en «{a.nombre}»")


if __name__ == "__main__":
    ejecutar(principal)
