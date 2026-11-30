"""
Dibujo compartido de grafos sobre un Canvas de tkinter (vértices en círculo,
flechas para aristas dirigidas, lazos, aristas paralelas y colores por
arista / vértice).  No importa tkinter: solo usa los métodos del canvas.
"""
from __future__ import annotations

import math

from views.grafo_calculos import Arco, fmt

C_NODO = "#647cff"
C_ARISTA = "#8b95a7"
C_MIN = "#16a34a"        # verde: mínimo
C_MAX = "#e11d48"        # rojo: máximo
C_RAMA = "#16a34a"
C_CUERDA = "#f97316"
C_AZUL = "#2563eb"
PALETA = ["#e11d48", "#2563eb", "#16a34a", "#f97316", "#9333ea", "#0891b2", "#ca8a04"]


def overlay_vacio() -> dict:
    """aristas: {nombre: (color, ancho)} · nodos: {v: color} · etiquetas: {v: texto}"""
    return {"aristas": {}, "nodos": {}, "etiquetas": {}, "leyenda": ""}


def posiciones(vertices: list[str], w: float, h: float) -> dict:
    w, h = max(240, w), max(180, h)
    n = max(1, len(vertices))
    cx, cy = w / 2, h / 2
    r = max(50, min(w, h) / 2 - 42)
    return {
        v: (cx + r * math.cos(2 * math.pi * i / n - math.pi / 2),
            cy + r * math.sin(2 * math.pi * i / n - math.pi / 2))
        for i, v in enumerate(vertices)
    }


def dibujar(canvas, vertices: list[str], arcos: list[Arco], overlay: dict,
            mostrar_nombre: bool = True, mostrar_peso: bool = True,
            vacio_texto: str = "Sin datos") -> None:
    canvas.delete("all")
    ancho, alto = canvas.winfo_width(), canvas.winfo_height()
    if not vertices:
        canvas.create_text(max(120, ancho / 2), max(80, alto / 2),
                           text=vacio_texto, font=("Arial", 13), fill="#777777")
        return

    pos = posiciones(vertices, ancho, alto)
    radio = 18 if len(vertices) <= 8 else 15
    ov_a = overlay.get("aristas", {})

    # Grupos de aristas paralelas para separarlas con curvas
    grupos: dict[frozenset, list[Arco]] = {}
    for a in arcos:
        grupos.setdefault(frozenset((a.desde, a.hasta)), []).append(a)

    orden = sorted(arcos, key=lambda a: a.nombre in ov_a)    # resaltadas encima
    for a in orden:
        p1, p2 = pos.get(a.desde), pos.get(a.hasta)
        if not p1 or not p2:
            continue
        color, grosor = ov_a.get(a.nombre, (C_ARISTA, 2))
        grupo = grupos[frozenset((a.desde, a.hasta))]
        k = grupo.index(a)
        desplaza = (k - (len(grupo) - 1) / 2) * 34
        flecha = "last" if a.dirigida else "none"

        if a.desde == a.hasta:                                # lazo
            x, y = p1
            canvas.create_line(x - 8, y - radio, x - 26 - 6 * k, y - radio - 34 - 6 * k,
                               x + 26 + 6 * k, y - radio - 34 - 6 * k, x + 8, y - radio,
                               smooth=True, fill=color, width=grosor, arrow=flecha)
            lx, ly = x, y - radio - 40 - 6 * k
        else:
            dx, dy = p2[0] - p1[0], p2[1] - p1[1]
            d = max(1.0, math.hypot(dx, dy))
            ux, uy = dx / d, dy / d
            nx, ny = -uy, ux
            mx, my = (p1[0] + p2[0]) / 2 + nx * desplaza, (p1[1] + p2[1]) / 2 + ny * desplaza
            ax, ay = p1[0] + ux * radio, p1[1] + uy * radio
            bx, by = p2[0] - ux * radio, p2[1] - uy * radio
            if abs(desplaza) < 1:
                canvas.create_line(ax, ay, bx, by, fill=color, width=grosor, arrow=flecha,
                                   arrowshape=(10, 12, 5))
            else:
                canvas.create_line(ax, ay, mx + nx * desplaza * 0.3, my + ny * desplaza * 0.3,
                                   bx, by, smooth=True, fill=color, width=grosor,
                                   arrow=flecha, arrowshape=(10, 12, 5))
            lx, ly = mx + nx * 9, my + ny * 9

        txt = []
        if mostrar_nombre:
            txt.append(a.nombre)
        if mostrar_peso:
            txt.append(f"({fmt(float(a.peso))})")
        if txt:
            t = canvas.create_text(lx, ly, text=" ".join(txt), font=("Arial", 9, "bold"),
                                   fill=color if grosor > 2 else "#374151")
            bb = canvas.bbox(t)
            if bb:
                r = canvas.create_rectangle(bb[0] - 2, bb[1] - 1, bb[2] + 2, bb[3] + 1,
                                            fill="#F7F7F7", outline="")
                canvas.tag_lower(r, t)

    nodos_ov = overlay.get("nodos", {})
    etiquetas = overlay.get("etiquetas", {})
    for v, (x, y) in pos.items():
        canvas.create_oval(x - radio, y - radio, x + radio, y + radio,
                           fill=nodos_ov.get(v, C_NODO), outline="#1f2937", width=2)
        canvas.create_text(x, y, text=v, font=("Arial", 10, "bold"), fill="white")
        if v in etiquetas:
            canvas.create_text(x, y + radio + 10, text=etiquetas[v],
                               font=("Arial", 9), fill="#111827")
