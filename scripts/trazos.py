"""Texto como trazos: los SVG del perfil llevan las letras de alejandrobrito.dev
dibujadas, así se ven igual en cualquier equipo y sin fuentes instaladas.

letras.json sale de Noto Serif Display e Instrument Sans, las dos con licencia OFL."""

import json
import os

_LETRAS = json.load(open(os.path.join(os.path.dirname(__file__), "letras.json"), encoding="utf-8"))


def ancho(txt, letra, cuerpo, aire=0.0):
    return sum(_LETRAS[letra][c][0] for c in txt) * cuerpo / 1000 + aire * max(0, len(txt) - 1)


def texto(txt, x, y, letra, cuerpo, color, ancla="i", aire=0.0, extra=""):
    """ancla: i (inicio), m (medio) o f (fin)."""
    w = ancho(txt, letra, cuerpo, aire)
    x -= {"i": 0, "m": w / 2, "f": w}[ancla]
    k, partes = cuerpo / 1000, []
    for c in txt:
        avance, d = _LETRAS[letra][c]
        if d:
            partes.append(f'<path transform="translate({x:.2f} {y:.2f}) scale({k:.4f})" d="{d}"/>')
        x += avance * k + aire
    return f'<g fill="{color}"{extra}>' + "".join(partes) + "</g>"


def chaflan(x, y, w, h, c):
    """Rectángulo de esquinas cortadas, como la etiqueta del frasco."""
    return (f"M{x + c:g} {y:g}H{x + w - c:g}L{x + w:g} {y + c:g}V{y + h - c:g}L{x + w - c:g} {y + h:g}"
            f"H{x + c:g}L{x:g} {y + h - c:g}V{y + c:g}Z")
