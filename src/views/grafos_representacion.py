from __future__ import annotations

import customtkinter as ctk

from views.base_view import BaseView
from views import grafo_calculos as calc
from views import grafo_lienzo as lienzo
from views.grafo_calculos import fmt
from views.grafo_editor import PanelEditor
from views.grafo_lienzo import C_MIN, C_MAX, C_RAMA, C_CUERDA, PALETA

EJEMPLO = {
    "tipo": "grafos_representacion",
    "vertices": ["A", "B", "C", "D", "E"],
    "aristas": [
        {"nombre": "e1", "desde": "A", "hasta": "B", "peso": 4, "dirigida": False},
        {"nombre": "e2", "desde": "A", "hasta": "C", "peso": 2, "dirigida": False},
        {"nombre": "e3", "desde": "B", "hasta": "C", "peso": 1, "dirigida": False},
        {"nombre": "e4", "desde": "B", "hasta": "D", "peso": 5, "dirigida": False},
        {"nombre": "e5", "desde": "C", "hasta": "D", "peso": 8, "dirigida": False},
        {"nombre": "e6", "desde": "D", "hasta": "E", "peso": 3, "dirigida": False},
        {"nombre": "e7", "desde": "C", "hasta": "E", "peso": 10, "dirigida": False},
    ],
}


def tabla(cabeceras: list[str], filas: list[list], etiquetas: list[str], esquina: str = "") -> str:
    celdas = [[str(x) for x in f] for f in filas]
    ancho = max([len(esquina)] + [len(e) for e in etiquetas] + [1]) + 1
    cw = max([len(c) for c in cabeceras] + [len(x) for f in celdas for x in f] + [1]) + 2
    lin = [esquina.ljust(ancho) + "".join(c.rjust(cw) for c in cabeceras)]
    for et, f in zip(etiquetas, celdas):
        lin.append(et.ljust(ancho) + "".join(x.rjust(cw) for x in f))
    return "\n".join(lin)


def tabla_num(cabeceras, filas, etiquetas, esquina=""):
    return tabla(cabeceras, [[fmt(x) if isinstance(x, float) else x for x in f] for f in filas],
                 etiquetas, esquina)


class GrafosRepresentacionView(BaseView):
    """Representación de la información: matrices de distancia (Floyd), incidencia,
    adyacencia, circuitos, circuitos fundamentales, conjuntos de corte y
    conjuntos de corte fundamentales, con el grafo coloreado paso a paso."""

    def __init__(self, master, *, view_manager, **kwargs):
        super().__init__(master, view_manager=view_manager,
                         title="Representación de la Información", **kwargs)
        self._overlay = lienzo.overlay_vacio()
        self._pasos: list[tuple[str, dict]] = []
        self._paso_i = -1
        self._build_ui()
        self._redibujar()

    # ------------------------------------------------------------ UI
    def _btn(self, parent, text, command, width=90):
        b = ctk.CTkButton(parent, text=text, width=width, height=32, command=command)
        b.pack(side="left", padx=(0, 5), pady=2)
        return b

    def _build_ui(self):
        self.use_scroll_content()
        self.add_title("Representación de la Información")
        self.add_subtitle(
            "Construye el grafo y obtén sus matrices, circuitos y conjuntos de corte."
        )

        self._ed = PanelEditor(self.content, tipo="grafos_representacion",
                               on_change=self._modificado,
                               ejemplo=EJEMPLO)
        self._ed.pack(fill="x", padx=10, pady=(0, 8))

        ops = ctk.CTkFrame(self.content, corner_radius=12, fg_color=("gray92", "gray17"),
                           border_width=2, border_color=("gray78", "gray30"))
        ops.pack(fill="x", padx=10, pady=(0, 8))
        inner = ctk.CTkFrame(ops, fg_color="transparent")
        inner.pack(fill="x", padx=14, pady=10)

        f0 = ctk.CTkFrame(inner, fg_color="transparent")
        f0.pack(fill="x")
        ctk.CTkLabel(f0, text="Árbol de expansión:", font=ctk.CTkFont(size=12, weight="bold")
                     ).pack(side="left", padx=(0, 5))
        self._modo = ctk.CTkSegmentedButton(f0, values=["Mínimo", "Máximo"], width=140,
                                            command=lambda _v: self._modificado_modo())
        self._modo.set("Mínimo")
        self._modo.pack(side="left", padx=(0, 10))
        self._btn(f0, "Calcular todo", self._todo, 105)
        self._btn(f0, "Árbol (ramas/cuerdas)", self._op_arbol, 150)

        f1 = ctk.CTkFrame(inner, fg_color="transparent")
        f1.pack(fill="x")
        self._btn(f1, "Distancias (Floyd)", self._op_distancias, 125)
        self._btn(f1, "Incidencia", self._op_incidencia, 80)
        self._btn(f1, "Adyac. vértices", self._op_ady_v, 105)
        self._btn(f1, "Adyac. aristas", self._op_ady_a, 100)
        self._btn(f1, "Circuitos dirigidos (Floyd)", self._op_circ_floyd, 175)

        f2 = ctk.CTkFrame(inner, fg_color="transparent")
        f2.pack(fill="x")
        self._btn(f2, "Circuitos", self._op_circuitos, 75)
        self._btn(f2, "Circuitos fundamentales", self._op_circ_fund, 150)
        self._btn(f2, "Conjuntos de corte", self._op_cortes, 125)
        self._btn(f2, "Cortes fundamentales", self._op_cortes_fund, 140)

        self._estado = self._ed.lbl_estado

        self._tabs = ctk.CTkTabview(self.content, height=520)
        self._tabs.pack(fill="x", padx=10, pady=(0, 8))
        t_grafo = self._tabs.add("Grafo")
        t_res = self._tabs.add("Matrices y resultados")

        marco = ctk.CTkFrame(t_grafo, corner_radius=10, fg_color=("white", "gray13"),
                             border_width=1, border_color=("gray78", "gray30"))
        marco.pack(fill="both", expand=True, padx=4, pady=2)
        self._cv_grafo = ctk.CTkCanvas(marco, highlightthickness=0, bg="#F7F7F7")
        self._cv_grafo.pack(fill="both", expand=True, padx=6, pady=6)
        self._cv_grafo.bind("<Configure>", lambda _e: self._redibujar())

        nav = ctk.CTkFrame(t_grafo, fg_color="transparent")
        nav.pack(fill="x", pady=(2, 0))
        ctk.CTkButton(nav, text="◀ Anterior", width=90, height=28,
                      command=lambda: self._ir(-1)).pack(side="left", padx=(4, 4))
        ctk.CTkButton(nav, text="Siguiente ▶", width=90, height=28,
                      command=lambda: self._ir(1)).pack(side="left", padx=(0, 8))
        self._lbl_paso = ctk.CTkLabel(nav, text="", font=ctk.CTkFont(size=12), anchor="w",
                                      justify="left", wraplength=640)
        self._lbl_paso.pack(side="left", fill="x", expand=True)
        self._leyenda = ctk.CTkLabel(t_grafo, text="", font=ctk.CTkFont(size=12), anchor="w",
                                     text_color=("gray30", "gray70"), wraplength=820, justify="left")
        self._leyenda.pack(fill="x", padx=6, pady=(2, 0))

        self._caja_txt = ctk.CTkTextbox(t_res, font=ctk.CTkFont(family="Courier New", size=12), wrap="none")
        self._caja_txt.pack(fill="both", expand=True)
        self._poner_texto("Elige una operación para ver su matriz o resultado.")

    # ---------------------------------------------------- utilidades
    @property
    def _V(self):
        return self._ed.vertices

    @property
    def _E(self):
        return self._ed.arcos

    def _msg(self, texto):
        self._ed.decir(texto)

    def _poner_texto(self, texto):
        self._caja_txt.configure(state="normal")
        self._caja_txt.delete("1.0", "end")
        self._caja_txt.insert("end", texto)
        self._caja_txt.configure(state="disabled")

    def _maximo(self) -> bool:
        return self._modo.get() == "Máximo"

    def _modificado(self):
        self._pasos, self._paso_i = [], -1
        self._overlay = lienzo.overlay_vacio()
        self._lbl_paso.configure(text="")
        self._poner_texto("El grafo cambió. Elige una operación para ver su matriz o resultado.")
        self._redibujar()

    def _modificado_modo(self):
        self._msg(f"Árbol de expansión {self._modo.get().lower()} seleccionado "
                  "(afecta circuitos y cortes fundamentales).")

    def _hay_grafo(self) -> bool:
        if not self._V:
            self._msg("El grafo está vacío.")
            return False
        return True

    def _hay_aristas(self) -> bool:
        if not self._hay_grafo():
            return False
        if not self._E:
            self._msg("El grafo no tiene aristas.")
            return False
        return True

    def _arbol(self):
        return calc.kruskal(self._V, self._E, self._maximo())

    def _ov_arbol(self, ramas, cuerdas):
        ov = lienzo.overlay_vacio()
        for a in ramas:
            ov["aristas"][a.nombre] = (C_RAMA, 4)
        for a in cuerdas:
            ov["aristas"][a.nombre] = (C_CUERDA, 3)
        ov["leyenda"] = "Verde = ramas del árbol · Naranja = cuerdas"
        return ov

    def _ov_conjunto(self, nombres, color, base=None, nodos=None):
        ov = lienzo.overlay_vacio()
        if base:
            ov["aristas"].update(base)
        for n in nombres:
            ov["aristas"][n] = (color, 5)
        for v in calc.vertices_de(self._E, nombres):
            ov["nodos"][v] = color
        if nodos:
            ov["nodos"].update(nodos)
        return ov

    # ------------------------------------------------------- pasos
    def _mostrar(self, texto, pasos, ir_a="Matrices y resultados"):
        self._poner_texto(texto)
        self._pasos, self._paso_i = pasos, (0 if pasos else -1)
        self._aplicar_paso()
        self._tabs.set(ir_a)

    def _aplicar_paso(self):
        if 0 <= self._paso_i < len(self._pasos):
            desc, ov = self._pasos[self._paso_i]
            self._overlay = ov
            self._lbl_paso.configure(text=f"Paso {self._paso_i + 1}/{len(self._pasos)} — {desc}")
        else:
            self._overlay = lienzo.overlay_vacio()
            self._lbl_paso.configure(text="")
        self._redibujar()

    def _ir(self, d):
        if not self._pasos:
            return self._msg("Primero elige una operación con pasos.")
        self._paso_i = max(0, min(len(self._pasos) - 1, self._paso_i + d))
        self._aplicar_paso()

    def _redibujar(self):
        lienzo.dibujar(self._cv_grafo, self._V, self._E, self._overlay,
                       mostrar_peso=any(float(a.peso) != 1.0 for a in self._E))
        self._leyenda.configure(text=self._overlay.get("leyenda", ""))

    # -------------------------------------------------- operaciones
    def _txt_distancias(self):
        V = self._V
        D, sig, hist = calc.floyd(V, self._E)
        partes = ["MATRIZ DE DISTANCIAS — ALGORITMO DE FLOYD   (Dik + Dkj < Dij)\n"]
        for et, m in hist:
            partes += [et, tabla_num(V, m, V), ""]
        conexo = all(x != calc.INF for f in D for x in f)
        partes.append("MATRIZ FINAL DE DISTANCIAS MÍNIMAS")
        partes.append(tabla_num(V, D, V))
        if not conexo:
            partes.append("\n∞ = no existe camino (en grafos dirigidos respeta el sentido de las aristas).")
        return "\n".join(partes)

    def _op_distancias(self):
        if not self._hay_grafo():
            return
        self._mostrar(self._txt_distancias(), [])
        self._msg("Matriz de distancias calculada con Floyd.")

    def _txt_incidencia(self):
        V, E = self._V, self._E
        M = calc.matriz_incidencia(V, E)
        return ("MATRIZ DE INCIDENCIA  (filas = vértices, columnas = aristas)\n"
                "No dirigida: 1 en ambos extremos.   Dirigida: +1 sale, −1 entra.\n\n"
                + tabla([a.nombre for a in E], M, V))

    def _op_incidencia(self):
        if not self._hay_aristas():
            return
        self._mostrar(self._txt_incidencia(), [])
        self._msg("Matriz de incidencia lista.")

    def _txt_ady_v(self):
        V = self._V
        return ("MATRIZ DE ADYACENCIA DE VÉRTICES\n"
                "Aij = número de aristas que unen i con j (dirigidas: de i hacia j).\n\n"
                + tabla(V, calc.matriz_adyacencia_vertices(V, self._E), V))

    def _op_ady_v(self):
        if not self._hay_grafo():
            return
        self._mostrar(self._txt_ady_v(), [])
        self._msg("Matriz de adyacencia de vértices lista.")

    def _txt_ady_a(self):
        nombres = [a.nombre for a in self._E]
        return ("MATRIZ DE ADYACENCIA DE ARISTAS\n"
                "1 si comparten un vértice. Con aristas dirigidas: +1 si en el vértice común\n"
                "ambas salen o ambas entran, −1 si una sale y la otra entra.\n\n"
                + tabla(nombres, calc.matriz_adyacencia_aristas(self._E), nombres))

    def _op_ady_a(self):
        if not self._hay_aristas():
            return
        self._mostrar(self._txt_ady_a(), [])
        self._msg("Matriz de adyacencia de aristas lista.")

    # ---- Árbol
    def _txt_arbol(self):
        ramas, cuerdas, total, comps = self._arbol()
        nom = self._modo.get().upper()
        lin = [f"ÁRBOL DE EXPANSIÓN {nom} (Kruskal)",
               "Ramas   : " + (", ".join(f"{a.nombre}({a.desde}-{a.hasta}, {fmt(a.peso)})" for a in ramas) or "—"),
               "Cuerdas : " + (", ".join(f"{a.nombre}({a.desde}-{a.hasta}, {fmt(a.peso)})" for a in cuerdas) or "—"),
               f"Peso total = {fmt(total)}",
               f"Rango = |ramas| = {len(ramas)}      Nulidad = |cuerdas| = {len(cuerdas)}"]
        if comps > 1:
            lin.append(f"Grafo no conexo: se obtiene un bosque de {comps} componentes.")
        return "\n".join(lin)

    def _op_arbol(self):
        if not self._hay_grafo():
            return
        ramas, cuerdas, total, comps = self._arbol()
        ov = self._ov_arbol(ramas, cuerdas)
        color = C_MAX if self._maximo() else C_MIN
        for a in ramas:
            ov["aristas"][a.nombre] = (color, 5)
        ov["leyenda"] = (f"{'Rojo' if self._maximo() else 'Verde'} = ramas del árbol de expansión "
                         f"{self._modo.get().upper()} (peso {fmt(total)}) · Naranja = cuerdas")
        self._mostrar(self._txt_arbol(),
                      [(f"Árbol de expansión {self._modo.get().lower()}, peso {fmt(total)}", ov)],
                      ir_a="Grafo")
        self._msg(f"Árbol {self._modo.get().lower()}: peso {fmt(total)}.")

    # ---- Circuitos
    def _peso_aristas(self, nombres):
        por = {a.nombre: float(a.peso) for a in self._E}
        return sum(por[n] for n in nombres)

    def _info_circuitos(self):
        circ = calc.circuitos_simples(self._V, self._E)
        nombres = [a.nombre for a in self._E]
        pesos = [self._peso_aristas(c) for c in circ]
        lin = [f"CIRCUITOS (ciclos simples, sin importar el sentido): {len(circ)}\n"]
        for i, (c, p) in enumerate(zip(circ, pesos), 1):
            lin.append(f"C{i} = {{{', '.join(c)}}}   peso = {fmt(p)}")
        if circ:
            lin += ["", "MATRIZ DE CIRCUITOS (fila = circuito, columna = arista)",
                    tabla(nombres, calc.matriz_conjuntos(nombres, circ), [f"C{i}" for i in range(1, len(circ) + 1)])]
        return circ, pesos, "\n".join(lin)

    def _op_circuitos(self):
        if not self._hay_aristas():
            return
        circ, pesos, texto = self._info_circuitos()
        if not circ:
            self._mostrar(texto + "\nEl grafo no tiene circuitos (es un árbol o bosque).", [])
            return self._msg("No hay circuitos.")
        pasos = []
        imin, imax = pesos.index(min(pesos)), pesos.index(max(pesos))
        ov = lienzo.overlay_vacio()
        for idx, color in ((imax, C_MAX), (imin, C_MIN)):
            for n in circ[idx]:
                ov["aristas"][n] = (color, 5)
        ov["leyenda"] = (f"Verde = circuito de MENOR peso C{imin + 1} ({fmt(pesos[imin])}) · "
                         f"Rojo = circuito de MAYOR peso C{imax + 1} ({fmt(pesos[imax])})")
        pasos.append((f"Resumen: menor peso C{imin + 1}, mayor peso C{imax + 1}", ov))
        for i, (c, p) in enumerate(zip(circ, pesos)):
            color = C_MIN if i == imin else C_MAX if i == imax else PALETA[i % len(PALETA)]
            o = self._ov_conjunto(c, color)
            o["leyenda"] = f"C{i + 1} = {{{', '.join(c)}}}   peso {fmt(p)}"
            pasos.append((f"Circuito C{i + 1}: {', '.join(c)} (peso {fmt(p)})", o))
        self._mostrar(texto, pasos, ir_a="Grafo")
        self._msg(f"{len(circ)} circuito(s). Usa Anterior/Siguiente para recorrerlos.")

    def _info_fund(self):
        ramas, cuerdas, total, comps = self._arbol()
        fund = calc.circuitos_fundamentales(self._V, ramas, cuerdas)
        nombres = [a.nombre for a in self._E]
        lin = [self._txt_arbol(), "", f"CIRCUITOS FUNDAMENTALES respecto al árbol {self._modo.get().lower()}"]
        for i, (c, ciclo) in enumerate(fund, 1):
            lin.append(f"Cf{i} (cuerda {c.nombre}) = {{{', '.join(ciclo)}}}   peso = {fmt(self._peso_aristas(ciclo))}")
        if fund:
            lin += ["", "MATRIZ DE CIRCUITOS FUNDAMENTALES",
                    tabla(nombres, calc.matriz_conjuntos(nombres, [c for _, c in fund]),
                          [f"Cf{i}" for i in range(1, len(fund) + 1)])]
        else:
            lin.append("(no hay cuerdas: el grafo ya es un árbol/bosque)")
        return ramas, cuerdas, fund, "\n".join(lin)

    def _op_circ_fund(self):
        if not self._hay_aristas():
            return
        ramas, cuerdas, fund, texto = self._info_fund()
        pasos = []
        base = {a.nombre: ("#94a3b8", 3) for a in ramas}
        for i, (c, ciclo) in enumerate(fund):
            color = PALETA[i % len(PALETA)]
            o = self._ov_conjunto(ciclo, color, base={**base})
            o["aristas"][c.nombre] = (color, 6)
            o["leyenda"] = (f"Gris = ramas del árbol {self._modo.get().lower()} · "
                            f"Cf{i + 1}: cuerda {c.nombre} + camino en el árbol = {{{', '.join(ciclo)}}}")
            pasos.append((f"Cf{i + 1}: cuerda {c.nombre} → {', '.join(ciclo)}", o))
        if not pasos:
            pasos = [("El grafo no tiene cuerdas", self._ov_arbol(ramas, cuerdas))]
        self._mostrar(texto, pasos, ir_a="Grafo")
        self._msg(f"{len(fund)} circuito(s) fundamental(es) respecto al árbol {self._modo.get().lower()}.")

    # ---- Cortes
    def _ov_corte(self, corte, color, S=None):
        o = self._ov_conjunto(corte, color)
        o["nodos"] = {}
        comps = calc.partes_de_corte(self._V, self._E, corte)
        tonos = ["#2563eb", "#f59e0b", "#9333ea", "#0891b2"]
        for k, comp in enumerate(comps):
            for v in comp:
                o["nodos"][v] = tonos[k % len(tonos)]
        return o, comps

    def _op_cortes(self):
        if not self._hay_aristas():
            return
        cortes = calc.conjuntos_de_corte(self._V, self._E)
        if cortes is None:
            return self._msg("Demasiados vértices para enumerar todos los cortes.")
        nombres = [a.nombre for a in self._E]
        pesos = [self._peso_aristas(c) for c in cortes]
        lin = [f"CONJUNTOS DE CORTE (minimales): {len(cortes)}\n"]
        for i, (c, p) in enumerate(zip(cortes, pesos), 1):
            etiqueta = "  ← puente" if len(c) == 1 else ""
            lin.append(f"Cc{i} = {{{', '.join(c)}}}   peso = {fmt(p)}{etiqueta}")
        if cortes:
            lin += ["", "MATRIZ DE CONJUNTOS DE CORTE (fila = corte, columna = arista)",
                    tabla(nombres, calc.matriz_conjuntos(nombres, cortes),
                          [f"Cc{i}" for i in range(1, len(cortes) + 1)])]
        pasos = []
        if cortes:
            imin, imax = pesos.index(min(pesos)), pesos.index(max(pesos))
            for i, c in enumerate(cortes):
                color = C_MIN if i == imin else C_MAX if i == imax else PALETA[i % len(PALETA)]
                o, comps = self._ov_corte(c, color)
                tag = " (MENOR peso)" if i == imin else " (MAYOR peso)" if i == imax else ""
                o["leyenda"] = (f"Cc{i + 1} = {{{', '.join(c)}}}{tag} · aristas del corte en color, "
                                "vértices coloreados por la parte en que quedan")
                pasos.append((f"Corte Cc{i + 1}: {', '.join(c)} (peso {fmt(pesos[i])}){tag}", o))
        else:
            lin.append("El grafo no tiene aristas que cortar.")
        self._mostrar("\n".join(lin), pasos, ir_a="Grafo" if pasos else "Matrices y resultados")
        self._msg(f"{len(cortes)} conjunto(s) de corte.")

    def _op_cortes_fund(self):
        if not self._hay_aristas():
            return
        ramas, cuerdas, total, comps = self._arbol()
        fund = calc.cortes_fundamentales(self._V, ramas, self._E)
        nombres = [a.nombre for a in self._E]
        lin = [self._txt_arbol(), "",
               f"CONJUNTOS DE CORTE FUNDAMENTALES respecto al árbol {self._modo.get().lower()}"]
        pasos = []
        for i, (r, corte, (S, T)) in enumerate(fund, 1):
            lin.append(f"Cc{i} (rama {r.nombre}) = {{{', '.join(corte)}}}   "
                       f"partes: {{{', '.join(S)}}} | {{{', '.join(T)}}}")
            color = PALETA[(i - 1) % len(PALETA)]
            o, _ = self._ov_corte(corte, color)
            o["aristas"][r.nombre] = (color, 6)
            o["leyenda"] = (f"Cc{i}: se quita la rama {r.nombre} del árbol {self._modo.get().lower()} → "
                            f"corte {{{', '.join(corte)}}}")
            pasos.append((f"Corte fundamental Cc{i} de la rama {r.nombre}: {', '.join(corte)}", o))
        if fund:
            lin += ["", "MATRIZ DE CONJUNTOS DE CORTE FUNDAMENTALES",
                    tabla(nombres, calc.matriz_conjuntos(nombres, [c for _, c, _ in fund]),
                          [f"Cc{i}" for i in range(1, len(fund) + 1)])]
        else:
            lin.append("(el árbol no tiene ramas)")
            pasos = [("Sin ramas", self._ov_arbol(ramas, cuerdas))]
        self._mostrar("\n".join(lin), pasos, ir_a="Grafo")
        self._msg(f"{len(fund)} corte(s) fundamental(es).")

    # ---- Circuitos dirigidos con Floyd
    def _op_circ_floyd(self):
        if not self._hay_aristas():
            return
        V, E = self._V, self._E
        if not any(a.dirigida for a in E):
            return self._msg("Este análisis usa aristas dirigidas (marca «Dirigida» al añadirlas).")
        D, hist, circuitos = calc.circuitos_floyd(V, E)
        lin = ["CIRCUITOS DIRIGIDOS CON FLOYD (la diagonal empieza en ∞: Dii = circuito mínimo que vuelve a i)\n"]
        for et, m in hist:
            lin += [et, tabla_num(V, m, V), ""]
        lin.append("CIRCUITO MÍNIMO POR VÉRTICE")
        if not circuitos:
            lin.append("No hay circuitos dirigidos (el grafo dirigido es acíclico).")
        for v, (peso, ruta) in circuitos.items():
            lin.append(f"{v}: {' → '.join(ruta)}   peso = {fmt(peso)}")
        pasos = []
        if circuitos:
            mejor = min(circuitos.items(), key=lambda kv: kv[1][0])
            peor = max(circuitos.items(), key=lambda kv: kv[1][0])
            vistos = set()
            for v, (peso, ruta) in sorted(circuitos.items(), key=lambda kv: kv[1][0]):
                clave = frozenset(zip(ruta, ruta[1:]))
                if clave in vistos:
                    continue
                vistos.add(clave)
                aristas = calc.aristas_de_ruta(E, ruta, False)
                color = C_MIN if peso == mejor[1][0] else C_MAX if peso == peor[1][0] else PALETA[len(vistos) % len(PALETA)]
                o = self._ov_conjunto([a.nombre for a in aristas], color)
                o["leyenda"] = f"Circuito {' → '.join(ruta)} (peso {fmt(peso)}) · verde = el más corto, rojo = el más largo"
                pasos.append((f"Circuito {' → '.join(ruta)} (peso {fmt(peso)})", o))
        self._mostrar("\n".join(lin), pasos, ir_a="Grafo" if pasos else "Matrices y resultados")
        self._msg(f"{len(circuitos)} vértice(s) están en algún circuito dirigido.")

    # ---- Todo
    def _todo(self):
        if not self._hay_aristas():
            return
        circ, _, t_circ = self._info_circuitos()
        _, _, _, t_fund = self._info_fund()
        ramas, cuerdas, _, _ = self._arbol()
        cortes = calc.conjuntos_de_corte(self._V, self._E)
        nombres = [a.nombre for a in self._E]
        t_cortes = "(demasiados vértices)"
        if cortes is not None:
            t_cortes = f"CONJUNTOS DE CORTE: {len(cortes)}\n" + "\n".join(
                f"Cc{i} = {{{', '.join(c)}}}" for i, c in enumerate(cortes, 1))
        fund_c = calc.cortes_fundamentales(self._V, ramas, self._E)
        t_cf = "CORTES FUNDAMENTALES\n" + "\n".join(
            f"Cc{i} (rama {r.nombre}) = {{{', '.join(c)}}}" for i, (r, c, _) in enumerate(fund_c, 1))
        sep = "\n\n" + "=" * 60 + "\n\n"
        texto = sep.join([self._txt_distancias(), self._txt_incidencia(), self._txt_ady_v(),
                          self._txt_ady_a(), t_circ, t_fund, t_cortes, t_cf])
        ov = self._ov_arbol(ramas, cuerdas)
        self._mostrar(texto, [("Árbol de expansión (ramas en verde, cuerdas en naranja)", ov)])
        self._msg("Todo calculado. Revisa la pestaña «Matrices y resultados» y cada botón para ver los pasos.")
