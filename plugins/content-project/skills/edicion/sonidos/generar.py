"""Genera los efectos de sonido de la skill por síntesis (sin muestras de terceros: son 100 % propios).

Uso: python sonidos/generar.py   → crea whoosh.wav, pop.wav, click.wav, golpe.wav (hit), subida.wav (riser) y ding.wav en esta carpeta.
"""
import os
import wave

import numpy as np

SR = 48000
AQUI = os.path.dirname(os.path.abspath(__file__))
rng = np.random.default_rng(7)


def guardar(nombre, x):
    x = x / (np.max(np.abs(x)) + 1e-9) * 0.89
    with wave.open(os.path.join(AQUI, nombre), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((x * 32767).astype("<i2").tobytes())


def paso_bajo(x, corte):
    """Filtro de un polo con frecuencia de corte variable (array, Hz)."""
    a = np.exp(-2 * np.pi * np.asarray(corte) / SR)
    a = np.broadcast_to(a, x.shape)
    y = np.zeros_like(x)
    for i in range(1, len(x)):
        y[i] = (1 - a[i]) * x[i] + a[i] * y[i - 1]
    return y


def t(seg):
    return np.arange(int(SR * seg)) / SR


def whoosh(seg=0.45):
    n = t(seg)
    ruido = rng.standard_normal(len(n))
    centro = 400 + 5000 * np.sin(np.pi * n / seg) ** 2
    x = paso_bajo(ruido, centro) - paso_bajo(ruido, centro * 0.25)
    return x * np.sin(np.pi * n / seg) ** 1.5


def pop(seg=0.09):
    n = t(seg)
    f = 950 * np.exp(-n * 28) + 260
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-n * 42)


def click(seg=0.035):
    n = t(seg)
    return (np.sin(2 * np.pi * 3200 * n) * np.exp(-n * 260) + 0.5 * rng.standard_normal(len(n)) * np.exp(-n * 900))


def golpe(seg=0.6):
    n = t(seg)
    f = 120 * np.exp(-n * 9) + 42
    cuerpo = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-n * 6.5)
    ataque = paso_bajo(rng.standard_normal(len(n)), 3000) * np.exp(-n * 60)
    return cuerpo + 0.6 * ataque


def subida(seg=1.2):
    n = t(seg)
    ruido = paso_bajo(rng.standard_normal(len(n)), 300 + 7000 * (n / seg) ** 2)
    tono = np.sin(2 * np.pi * np.cumsum(220 + 660 * (n / seg) ** 2) / SR) * 0.25
    return (ruido + tono) * (n / seg) ** 2 * (1 - np.exp(-(seg - n) * 40))


def ding(seg=1.1):
    n = t(seg)
    tono = sum(a * np.sin(2 * np.pi * f * n) * np.exp(-n * d) for f, a, d in
               ((1318.5, 1.0, 4.5), (2637.0, 0.35, 7.0), (3955.5, 0.15, 10.0), (1975.5, 0.3, 6.0)))
    return tono * (1 - np.exp(-n * 900))


if __name__ == "__main__":
    for nombre, f in (("whoosh", whoosh), ("pop", pop), ("click", click), ("golpe", golpe), ("subida", subida),
                      ("ding", ding)):
        guardar(f"{nombre}.wav", f())
    print("✓ efectos generados en", AQUI)
