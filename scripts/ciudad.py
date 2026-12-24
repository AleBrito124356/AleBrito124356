#!/usr/bin/env python3
"""Dibuja el último año en 3D: cada torre es un día y su alto, las contribuciones.

Corre sola cada día (.github/workflows/ciudad.yml) y no necesita nada fuera de la
biblioteca estándar. Las cifras salen del calendario público de GitHub."""

import math
import os
from datetime import timedelta

from calendario import ultimo_ano
from trazos import ancho, texto

OUT = os.path.join(os.path.dirname(__file__), "..", "assets")
MESES = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]
# de bronce apagado a oro blanco: (tapa, frente, costado)
ORO = [("#1b1712", "#14110d", "#0f0d0a"), ("#6b4516", "#472d0e", "#2d1c09"), ("#a96e20", "#744a14", "#492e0d"),
       ("#dd9d3c", "#9c691f", "#634111"), ("#ffd98a", "#cf9336", "#87591b")]


def miles(n):
    return f"{n:,}"


def rachas(dias):
    """(racha más larga, racha vigente). Hoy en cero no corta la vigente: el día no ha terminado."""
    larga = corrida = 0
    for n in dias.values():
        corrida = corrida + 1 if n else 0
        larga = max(larga, corrida)
    valores = list(dias.values())
    if valores and valores[-1] == 0:
        valores.pop()
    vigente = 0
    for n in reversed(valores):
        if not n:
            break
        vigente += 1
    return larga, vigente


def nivel(n, cortes):
    return 0 if not n else 1 + sum(n > c for c in cortes)


def ciudad(dias, W, H, semanas, largo, v, origen, alto, hueco, movil):
    """largo: lo que ocupan todas las semanas en pantalla; v: lo que avanza un día."""
    fechas = list(dias)
    lunes = fechas[0] - timedelta(days=(fechas[0].weekday() + 1) % 7)
    celdas = {f: ((f - lunes).days // 7, (f - lunes).days % 7) for f in fechas}
    ultima = max(s for s, _ in celdas.values())
    # sin el tramo vacío del principio: la escena arranca poco antes de la primera semana con trabajo
    primera = min((s for f, (s, _) in celdas.items() if dias[f]), default=0)
    corte = max(0, ultima - semanas + 1, min(primera - 2, ultima - 25))
    u = (largo[0] / (ultima - corte + 1), largo[1] / (ultima - corte + 1))
    vista = {f: (s - corte, d) for f, (s, d) in celdas.items() if s >= corte}
    vivos = sorted(dias[f] for f in vista if dias[f])
    tope = max(vivos, default=1)
    cortes = [vivos[int(len(vivos) * q)] for q in (0.35, 0.68, 0.9)] if vivos else [1, 2, 3]
    ox, oy = origen

    def punto(s, d, z=0.0):
        return ox + s * u[0] + d * v[0], oy + s * u[1] + d * v[1] - z

    def poli(ps, color, clase=""):
        c = f' class="{clase}"' if clase else ""
        return f'<path{c} fill="{color}" d="M' + "L".join(f"{x:.1f} {y:.1f}" for x, y in ps) + 'Z"/>'

    # la malla del suelo, como la duna de la portada
    malla, m = [], 3
    n = max(s for s, _ in vista.values()) + 1
    for i in range(-m, n + m + 1):
        (a, b), (c, e) = punto(i, -m), punto(i, 7 + m)
        malla.append(f"M{a:.1f} {b:.1f}L{c:.1f} {e:.1f}")
    for j in range(-m, 7 + m + 1):
        (a, b), (c, e) = punto(-m, j), punto(n + m, j)
        malla.append(f"M{a:.1f} {b:.1f}L{c:.1f} {e:.1f}")

    torres, k = [], hueco
    for s in range(n - 1, -1, -1):  # de atrás hacia adelante
        grupo = []
        for f, (t, d) in vista.items():
            if t != s:
                continue
            q = nivel(dias[f], cortes)
            z = 3 + (alto * (dias[f] / tope) ** 0.62 if q else 0)
            tapa, frente, costado = ORO[q]
            a, b, c, e = (s + k, d + k), (s + 1 - k, d + k), (s + 1 - k, d + 1 - k), (s + k, d + 1 - k)
            caras = (poli([punto(*e), punto(*c), punto(*c, z), punto(*e, z)], frente)
                     + poli([punto(*a), punto(*e), punto(*e, z), punto(*a, z)], costado)
                     + poli([punto(*a, z), punto(*b, z), punto(*c, z), punto(*e, z)], tapa, f"t t{q}" if q else ""))
            if q:
                bx, by = punto(*e)
                caras = f'<g class="b" style="transform-origin:{bx:.0f}px {by:.0f}px">{caras}</g>'
            grupo.append((d, caras))
        torres.append(f'<g style="--s:{s}">' + "".join(c for _, c in sorted(grupo)) + "</g>")

    # los meses, al pie de la primera semana de cada uno
    pie, puesto, cm = [], None, 25 if movil else 17
    for f, (s, d) in vista.items():
        if f.day <= 7 and d == 0 and f.month != puesto and s < n - 1:
            puesto = f.month
            x, y = punto(s + 0.5, 7 + (1.5 if movil else 1.7))
            pie.append(texto(MESES[f.month - 1], x, y + cm * 0.7, "mono", cm, "#a98a5c", "m"))

    total, (larga, vigente) = sum(dias.values()), rachas(dias)
    mejor = max(vista, key=lambda f: dias[f])
    s, d = vista[mejor]
    x, y = punto(s + 0.5, d + 0.5, 3 + alto * (dias[mejor] / tope) ** 0.62)
    cn = 27 if movil else 19
    rot = f"{dias[mejor]} el {mejor.day} de {MESES[mejor.month - 1]}"
    w = ancho(rot, "mono", cn)
    ty = max(y - 34, cn * 1.6)

    def estorba(f):  # ¿la torre de ese día taparía el rótulo puesto a la derecha?
        a, b = punto(vista[f][0] + 0.5, vista[f][1] + 0.5, 3 + alto * (dias[f] / tope) ** 0.62)
        return f != mejor and x + 30 < a < x + 90 + w and b < ty + cn * 1.4

    lado = -1 if x + 80 + w > W - 40 or any(estorba(f) for f in vista if dias[f]) else 1
    ex = x + lado * 58
    nota = (f'<g class="n"><path d="M{x:.1f} {y:.1f}L{x + lado * 34:.1f} {ty:.1f}H{ex:.1f}" fill="none" stroke="#ffd68e" '
            f'stroke-width="1.6"/><circle cx="{x:.1f}" cy="{y:.1f}" r="4.5" fill="#fff0cf"/>'
            + texto(rot, ex + lado * 10, ty + cn * 0.34, "mono", cn, "#ffe6bd", "i" if lado > 0 else "f") + "</g>")

    if movil:
        marco = (texto(miles(total), 48, 150, "didona", 150, "#ffd98a")
                 + texto("contribuciones en el último año", 52, 204, "mono", 30, "#e6d2b0")
                 + texto(f"racha más larga: {larga} días", 52, H - 48, "mono", 30, "#a98a5c"))
        if vigente > 1:
            marco += texto(f"racha actual: {vigente} días", 52, H - 92, "mono", 30, "#e6d2b0")
    else:
        marco = (texto(miles(total), 60, 150, "didona", 132, "#ffd98a")
                 + texto("contribuciones en el último año", 64, 194, "mono", 24, "#e6d2b0"))
        frases = [f"racha más larga: {larga} días"] + ([f"racha actual: {vigente} días"] if vigente > 1 else [])
        for i, fr in enumerate(frases):
            marco += texto(fr, W - 60, H - 48 - i * 36, "mono", 22, "#e6d2b0" if i else "#a98a5c", "f")
    vuelta = 8
    css = ("@media (prefers-reduced-motion:no-preference){"
           ".b{animation:b .9s cubic-bezier(.2,1.2,.35,1) both;animation-delay:calc(var(--s)*28ms + .15s)}"
           f".t{{animation-duration:{vuelta}s;animation-iteration-count:infinite;animation-delay:calc(var(--s)*52ms + 2.6s)}}"
           + "".join(f".t{q}{{animation-name:t{q}}}" for q in range(1, 5)) +
           ".n{animation:n .6s ease-out 2.1s both}}"
           "@keyframes b{from{transform:scaleY(.02)}}@keyframes n{from{opacity:0}}"
           + "".join(f"@keyframes t{q}{{0%,10%,to{{fill:{ORO[q][0]}}}3.5%{{fill:#fff2d2}}}}" for q in range(1, 5)))
    alt = f"{miles(total)} contribuciones en GitHub en el último año. Racha más larga: {larga} días."
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" '
            f'aria-label="{alt}"><style>{css}</style><defs><radialGradient id="g" cx=".55" cy=".62" r=".7">'
            f'<stop stop-color="#1d140b"/><stop offset=".55" stop-color="#0d0a08"/><stop offset="1" stop-color="#060608"/>'
            f'</radialGradient><radialGradient id="m" cx=".5" cy=".55" r=".58"><stop stop-color="#fff"/>'
            f'<stop offset="1" stop-color="#000"/></radialGradient><mask id="k"><rect width="{W}" height="{H}" fill="url(#m)"/>'
            f'</mask></defs><rect width="{W}" height="{H}" fill="url(#g)"/>'
            f'<path mask="url(#k)" d="{"".join(malla)}" fill="none" stroke="#c98a34" stroke-opacity=".34" stroke-width="1"/>'
            + "".join(torres) + "".join(pie) + nota + marco + "</svg>\n")


if __name__ == "__main__":
    dias = ultimo_ano()
    os.makedirs(OUT, exist_ok=True)
    for archivo, args in {
        "ciudad.svg": (1440, 640, 53, (1130, -250), (20.0, 12.2), (96, 462), 235, 0.09, False),
        "ciudad-movil.svg": (900, 1000, 24, (684, -206), (19.0, 14.5), (52, 700), 260, 0.10, True),
    }.items():
        with open(os.path.join(OUT, archivo), "w", encoding="utf-8", newline="\n") as f:
            f.write(ciudad(dias, *args))
    print(sum(dias.values()), "contribuciones en", len(dias), "días")
