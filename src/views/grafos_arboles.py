from __future__ import annotations

import math

import customtkinter as ctk

from views.base_view import BaseView
from views.persistence import save_json, load_json
from views import grafo_io
from views.grafo_modelo import Grafo
from views import grafo_algoritmos as alg
from views.grafo_algoritmos import fmt, clave

MAX_VERTICES = 12

# Colores
C_NODO = "#647cff"
C_ARISTA = "#8b95a7"
C_MIN = "#16a34a"      # árbol de expansión mínimo / camino mínimo
C_MAX = "#e11d48"      # árbol de expansión máximo / camino máximo
C_CENTRO = "#16a34a"
C_DIAMETRO = "#f97316"
C_EXCENT = "#e11d48"
C_MEDIANA = "#111827"
C_CAMINO_MIN = "#2563eb"


class GrafosArbolesView(BaseView):
    """Árboles como grafos: Floyd, excentricidad, centro, radio, diámetro,
    mediana, árbol de expansión mínimo/máximo, complemento y circuitos."""

    def __init__(self, master, *, view_manager, **kwargs):
        super().__init__(
            master,
            view_manager=view_manager,
            title="Árboles como Grafos",
            **kwargs,
        )
        self._grafo = Grafo()
        self._dirty = True
        self._D = None
        self._sig = None
        self._historial = []
        self._metricas = None

        # Lo que se dibuja (se actualiza con cada acción)
        self._overlay = self._overlay_vacio()
        self._resultado = None   # (titulo, vertices, aristas, overlay)

        self._build_ui()
        self._redibujar()

    # ---------------------------------------------------------
    # UI
    # ---------------------------------------------------------

    @staticmethod
    def _overlay_vacio():
        return {"nodos": {}, "aristas": {}, "etiquetas": {}, "leyenda": ""}

    def _btn(self, parent, text, command, width=90, gris=False, side="left"):
        kw = {}
        if gris:
            kw = dict(
                fg_color=("gray70", "gray30"),
                hover_color=("gray60", "gray40"),
                text_color=("black", "white"),
            )
        b = ctk.CTkButton(parent, text=text, width=width, height=32,
                          command=command, **kw)
        b.pack(side=side, padx=(0, 5) if side == "left" else (5, 0), pady=2)
        return b

    def _panel(self):
        frame = ctk.CTkFrame(
            self.content, corner_radius=12, fg_color=("gray92", "gray17"),
            border_width=2, border_color=("gray78", "gray30"),
        )
        frame.pack(fill="x", padx=10, pady=(0, 8))
        inner = ctk.CTkFrame(frame, fg_color="transparent")
        inner.pack(fill="x", padx=14, pady=10)
        return inner

    def _build_ui(self):
        self.use_scroll_content()
        self.add_title("Árboles como Grafos")
        self.add_subtitle(
            "Construye el grafo y calcula excentricidad, centro, árboles de expansión y caminos."
        )
        bold = ctk.CTkFont(size=12, weight="bold")

        # ---------------- Panel de creación (igual que las demás secciones) ----------------
        inner = self._panel()

        r1 = ctk.CTkFrame(inner, fg_color="transparent")
        r1.pack(fill="x", pady=(0, 7))
        ctk.CTkLabel(r1, text="Vértice:", font=bold).pack(side="left", padx=(0, 6))
        self._vertex_entry = ctk.CTkEntry(r1, width=100, height=32, placeholder_text="Ej: A")
        self._vertex_entry.pack(side="left", padx=(0, 6))
        self._btn(r1, "Añadir vértice", self._add_vertex, 110)
        self._btn(r1, "Eliminar vértice", self._remove_vertex, 115, gris=True)

        r2 = ctk.CTkFrame(inner, fg_color="transparent")
        r2.pack(fill="x", pady=(0, 7))
        ctk.CTkLabel(r2, text="Arista:", font=bold).pack(side="left", padx=(0, 6))
        self._from_entry = ctk.CTkEntry(r2, width=80, height=32, placeholder_text="Desde")
        self._from_entry.pack(side="left", padx=(0, 5))
        self._to_entry = ctk.CTkEntry(r2, width=80, height=32, placeholder_text="Hasta")
        self._to_entry.pack(side="left", padx=(0, 5))
        self._weight_entry = ctk.CTkEntry(r2, width=72, height=32, placeholder_text="Peso")
        self._weight_entry.pack(side="left", padx=(0, 5))
        self._btn(r2, "Añadir arista", self._add_edge, 105)
        self._btn(r2, "Eliminar arista", self._remove_edge, 110, gris=True)

        r3 = ctk.CTkFrame(inner, fg_color="transparent")
        r3.pack(fill="x")
        self._btn(r3, "Limpiar", self._clear, 100, gris=True)
        self._btn_save = self._btn(r3, "Guardar", self._on_save, 82, side="right")
        self._btn(r3, "Cargar", self._on_load, 82, side="right")

        self._status = ctk.CTkLabel(
            inner, text="Añade vértices y aristas con peso (grafo no dirigido).",
            font=ctk.CTkFont(size=12), text_color=("gray40", "gray65"), anchor="w",
        )
        self._status.pack(fill="x", pady=(7, 0))

        # ---------------- Panel de operaciones ----------------
        ops = self._panel()

        f1 = ctk.CTkFrame(ops, fg_color="transparent")
        f1.pack(fill="x")
        self._btn(f1, "Calcular todo", self._calcular_todo, 105)
        self._btn(f1, "Excentricidad", self._ver_excentricidad, 105)
        self._btn(f1, "Centro", self._ver_centro, 70)
        self._btn(f1, "Radio", self._ver_radio, 65)
        self._btn(f1, "Diámetro", self._ver_diametro, 80)
        self._btn(f1, "Mediana", self._ver_mediana, 75)

        f2 = ctk.CTkFrame(ops, fg_color="transparent")
        f2.pack(fill="x")
        self._btn(f2, "Árbol mín.", self._ver_arbol_min, 85)
        self._btn(f2, "Árbol máx.", self._ver_arbol_max, 85)
        self._btn(f2, "Complemento", self._ver_complemento, 105)
        self._btn(f2, "Circuitos", self._ver_circuitos, 80)

        f3 = ctk.CTkFrame(ops, fg_color="transparent")
        f3.pack(fill="x", pady=(4, 0))
        ctk.CTkLabel(f3, text="Camino:", font=bold).pack(side="left", padx=(0, 6))
        self._path_from = ctk.CTkEntry(f3, width=80, height=32, placeholder_text="Origen")
        self._path_from.pack(side="left", padx=(0, 5))
        self._path_to = ctk.CTkEntry(f3, width=80, height=32, placeholder_text="Destino")
        self._path_to.pack(side="left", padx=(0, 5))
        self._path_mode = ctk.CTkSegmentedButton(f3, values=["Mínimo", "Máximo"], width=140)
        self._path_mode.set("Mínimo")
        self._path_mode.pack(side="left", padx=(0, 6))
        self._btn(f3, "Buscar camino", self._ver_camino, 110)

        # Pestañas
        self._tabs = ctk.CTkTabview(self.content, height=520)
        self._tabs.pack(fill="x", padx=10, pady=(0, 8))
        t_grafo = self._tabs.add("Grafo")
        t_floyd = self._tabs.add("Floyd")
        t_res = self._tabs.add("Resultados")

        # --- Grafo: dos lienzos ---
        t_grafo.grid_columnconfigure(0, weight=3)
        t_grafo.grid_columnconfigure(1, weight=2)
        t_grafo.grid_rowconfigure(0, weight=1)

        self._canvas_main = self._make_canvas(t_grafo, "Grafo original", 0)
        self._canvas_res = self._make_canvas(t_grafo, "Resultado", 1)
        self._lbl_main = self._canvas_main._titulo
        self._lbl_res = self._canvas_res._titulo

        self._legend = ctk.CTkLabel(
            t_grafo, text="", font=ctk.CTkFont(size=12), anchor="w",
            text_color=("gray30", "gray70"),
        )
        self._legend.grid(row=1, column=0, columnspan=2, sticky="ew", padx=6, pady=(2, 0))

        # --- Floyd / Resultados: cuadros de texto monoespaciados ---
        mono = ctk.CTkFont(family="Courier New", size=12)
        self._txt_floyd = ctk.CTkTextbox(t_floyd, font=mono, wrap="none")
        self._txt_floyd.pack(fill="both", expand=True)
        self._txt_res = ctk.CTkTextbox(t_res, font=mono, wrap="word")
        self._txt_res.pack(fill="both", expand=True)
        self._set_text(self._txt_floyd, "Pulsa «Calcular todo» para ver las matrices de Floyd.")
        self._set_text(self._txt_res, "Pulsa «Calcular todo» para ver los resultados.")

    def _make_canvas(self, parent, titulo, col):
        frame = ctk.CTkFrame(parent, corner_radius=10, fg_color=("white", "gray13"),
                             border_width=1, border_color=("gray78", "gray30"))
        frame.grid(row=0, column=col, sticky="nsew", padx=4, pady=2)
        lbl = ctk.CTkLabel(frame, text=titulo, font=ctk.CTkFont(size=13, weight="bold"))
        lbl.pack(pady=(5, 2))
        canvas = ctk.CTkCanvas(frame, highlightthickness=0, bg="#F7F7F7")
        canvas.pack(fill="both", expand=True, padx=6, pady=(0, 6))
        canvas.bind("<Configure>", lambda _e: self._redibujar())
        frame.lienzo = canvas
        frame._titulo = lbl
        return frame

    @staticmethod
    def _set_text(box, text):
        box.configure(state="normal")
        box.delete("1.0", "end")
        box.insert("end", text)
        box.configure(state="disabled")

    def _msg(self, text):
        self._status.configure(text=text)

    # ---------------------------------------------------------
    # Edición
    # ---------------------------------------------------------

    def _modificado(self):
        self._dirty = True
        self._metricas = None
        self._overlay = self._overlay_vacio()
        self._resultado = None
        self._redibujar()

    def _add_vertex(self):
        nombre = self._vertex_entry.get().strip()
        if not nombre:
            return self._msg("Ingresa un nombre de vértice.")
        if len(self._grafo.vertices) >= MAX_VERTICES:
            return self._msg(f"El máximo es de {MAX_VERTICES} vértices.")
        if not self._grafo.agregar_vertice(nombre):
            return self._msg("Ese vértice ya existe.")
        self._vertex_entry.delete(0, "end")
        self._msg(f"Vértice {nombre} añadido.")
        self._modificado()

    def _remove_vertex(self):
        nombre = self._vertex_entry.get().strip()
        if not nombre:
            return self._msg("Ingresa el vértice que quieres eliminar.")
        if not self._grafo.eliminar_vertice(nombre):
            return self._msg("Ese vértice no existe.")
        self._vertex_entry.delete(0, "end")
        self._msg(f"Vértice {nombre} eliminado (y sus aristas).")
        self._modificado()

    def _add_edge(self):
        a = self._from_entry.get().strip()
        b = self._to_entry.get().strip()
        w = self._weight_entry.get().strip().replace(",", ".")
        if not a or not b:
            return self._msg("Ingresa los dos extremos de la arista.")
        if a == b:
            return self._msg("No se permiten lazos en este módulo.")
        if w == "":
            return self._msg("Ingresa el peso de la arista.")
        try:
            valor = float(w)
        except ValueError:
            return self._msg("El peso debe ser un número.")
        if valor < 0 or math.isnan(valor) or math.isinf(valor):
            return self._msg("El peso debe ser un número no negativo.")
        g = self._grafo
        if any(clave(e.desde, e.hasta) == clave(a, b) for e in g.aristas):
            return self._msg("Ya existe una arista entre esos vértices (elimínala primero).")
        nuevos = sum(1 for v in (a, b) if v not in g.vertices)
        if len(g.vertices) + nuevos > MAX_VERTICES:
            return self._msg(f"El máximo es de {MAX_VERTICES} vértices.")
        g.agregar_arista(a, b, fmt(valor), False)
        for e in (self._from_entry, self._to_entry, self._weight_entry):
            e.delete(0, "end")
        self._msg(f"Arista {a}—{b} ({fmt(valor)}) añadida.")
        self._modificado()

    def _remove_edge(self):
        a = self._from_entry.get().strip()
        b = self._to_entry.get().strip()
        if not a or not b:
            return self._msg("Ingresa los extremos de la arista.")
        if not self._grafo.eliminar_arista(a, b):
            return self._msg("Esa arista no existe.")
        self._from_entry.delete(0, "end")
        self._to_entry.delete(0, "end")
        self._msg(f"Arista {a}—{b} eliminada.")
        self._modificado()

    def _clear(self):
        self._grafo.limpiar()
        self._msg("Grafo limpiado.")
        self._set_text(self._txt_floyd, "Pulsa «Calcular todo» para ver las matrices de Floyd.")
        self._set_text(self._txt_res, "Pulsa «Calcular todo» para ver los resultados.")
        self._modificado()

    # ---------------------------------------------------------
    # Cálculo
    # ---------------------------------------------------------

    def _asegurar(self) -> bool:
        """Ejecuta Floyd si hace falta. False si el grafo está vacío."""
        g = self._grafo
        if not g.vertices:
            self._msg("El grafo está vacío.")
            return False
        if self._dirty or self._D is None:
            self._D, self._sig, self._historial = alg.floyd(g.vertices, g.aristas)
            self._metricas = alg.metricas(g.vertices, self._D)
            self._dirty = False
        return True

    def _requiere_conexo(self) -> bool:
        if not self._asegurar():
            return False
        if self._metricas is None:
            self._msg("El grafo no es conexo: excentricidad, centro, radio, diámetro "
                      "y mediana solo se definen en grafos conexos.")
            return False
        return True

    def _arbol(self, maximo):
        g = self._grafo
        return alg.kruskal(g.vertices, g.aristas, maximo)

    def _aristas_resaltadas(self, aristas, color, ancho=4):
        return {clave(a.desde, a.hasta): (color, ancho) for a in aristas}

    def _calcular_todo(self):
        if not self._asegurar():
            return
        g = self._grafo
        arbol_min, w_min, comp = self._arbol(False)
        arbol_max, w_max, _ = self._arbol(True)
        comp_edges = alg.complemento(g.vertices, g.aristas)

        self._set_text(self._txt_floyd, self._texto_floyd())
        self._set_text(self._txt_res, self._texto_resultados(arbol_min, w_min, arbol_max, w_max, comp_edges, comp))

        # Dibujo por defecto: árbol máximo en rojo sobre el grafo original
        self._overlay = self._overlay_vacio()
        self._overlay["aristas"] = self._aristas_resaltadas(arbol_max, C_MAX)
        self._overlay["leyenda"] = "Rojo = aristas del árbol de expansión MÁXIMO"
        if self._metricas:
            self._overlay["etiquetas"] = {v: f"e={fmt(x)}" for v, x in self._metricas["excentricidad"].items()}
        self._resultado = ("Árbol de expansión máximo", g.vertices, arbol_max,
                           {"aristas": self._aristas_resaltadas(arbol_max, C_MAX), "nodos": {}, "etiquetas": {}})
        aviso = "" if comp == 1 else f"  (grafo no conexo: {comp} componentes, se obtiene un bosque)"
        self._msg(f"Cálculo listo. Árbol máx = {fmt(w_max)}, árbol mín = {fmt(w_min)}.{aviso}")
        self._redibujar()

    def _texto_floyd(self) -> str:
        v = self._grafo.vertices
        ancho = max(3, max(len(x) for x in v) + 1,
                    max((len(fmt(x)) for fila in self._D for x in fila), default=1) + 1)
        for _, m in self._historial:
            for fila in m:
                for x in fila:
                    ancho = max(ancho, len(fmt(x)) + 2)

        def tabla(m, extra=None):
            enc = " " * ancho + "".join(x.rjust(ancho) for x in v)
            if extra:
                enc += "".join(h.rjust(ancho + 2) for h in extra[0])
            lineas = [enc]
            for i, nombre in enumerate(v):
                fila = nombre.ljust(ancho) + "".join(fmt(x).rjust(ancho) for x in m[i])
                if extra:
                    fila += "".join(c.rjust(ancho + 2) for c in extra[1][i])
                lineas.append(fila)
            return "\n".join(lineas)

        partes = ["ALGORITMO DE FLOYD  (Dij + Djk < Dik)\n"]
        for etiqueta, m in self._historial:
            partes.append(etiqueta)
            partes.append(tabla(m))
            partes.append("")
        partes.append("MATRIZ FINAL DE DISTANCIAS MÍNIMAS")
        if self._metricas:
            extra = (["Σ", "e(v)"],
                     [[fmt(self._metricas["sumas"][x]), fmt(self._metricas["excentricidad"][x])] for x in v])
            partes.append(tabla(self._D, extra))
            partes.append("\nΣ = suma de la fila (mediana = menor suma)   e(v) = excentricidad")
        else:
            partes.append(tabla(self._D))
            partes.append("\nGrafo no conexo: hay distancias ∞.")
        return "\n".join(partes)

    def _texto_resultados(self, arbol_min, w_min, arbol_max, w_max, comp_edges, comps):
        g = self._grafo
        m = self._metricas
        lin = []
        lin.append(f"Vértices: {len(g.vertices)}    Aristas: {len(g.aristas)}    Componentes: {comps}")
        if m:
            lin.append("")
            lin.append("MÉTRICAS (Floyd)")
            lin.append("Excentricidad: " + ", ".join(f"e({k})={fmt(x)}" for k, x in m["excentricidad"].items()))
            lin.append(f"Radio = {fmt(m['radio'])}    Diámetro = {fmt(m['diametro'])}")
            lin.append("Centro: " + ", ".join(m["centro"]))
            lin.append("Periferia (excentricidad = diámetro): " + ", ".join(m["periferia"]))
            lin.append("Mediana: " + ", ".join(m["mediana"])
                       + f"   (suma mínima = {fmt(min(m['sumas'].values()))})")
            if m["par_diametro"]:
                a, b = m["par_diametro"]
                ruta = alg.camino_floyd(g.vertices, self._sig, a, b)
                lin.append(f"Camino del diámetro {a}→{b}: " + " → ".join(ruta))
        else:
            lin.append("")
            lin.append("El grafo no es conexo: no se calculan excentricidad, radio, diámetro, centro ni mediana.")

        def fmt_arbol(lista):
            return ", ".join(f"{a.desde}-{a.hasta}({a.peso})" for a in lista) or "—"

        lin.append("")
        lin.append("ÁRBOLES DE EXPANSIÓN (Kruskal)")
        lin.append(f"Mínimo  (peso {fmt(w_min)}): {fmt_arbol(arbol_min)}")
        lin.append(f"Máximo  (peso {fmt(w_max)}): {fmt_arbol(arbol_max)}")
        lin.append("")
        lin.append(f"Rango = |ramas| = {len(arbol_min)}    Nulidad = |cuerdas| = {len(g.aristas) - len(arbol_min)}")

        for nombre, arbol in (("mínimo", arbol_min), ("máximo", arbol_max)):
            circ = alg.circuitos_fundamentales(g.vertices, arbol, g.aristas)
            lin.append("")
            lin.append(f"CIRCUITOS FUNDAMENTALES respecto al árbol {nombre}")
            if not circ:
                lin.append("  (no hay cuerdas: el grafo ya es un árbol/bosque)")
            for cuerda, ruta in circ:
                ciclo = ruta + [ruta[0]]
                lin.append(f"  cuerda {cuerda.desde}-{cuerda.hasta}: " + " → ".join(ciclo)
                           + f"   (peso {fmt(alg.peso_de_ruta(g.aristas, ciclo))})")

        lin.append("")
        lin.append(f"COMPLEMENTO: {len(comp_edges)} aristas")
        lin.append("  " + (", ".join(f"{a.desde}-{a.hasta}" for a in comp_edges) or "—"))
        return "\n".join(lin)

    # ---------------------------------------------------------
    # Acciones individuales (cada una pinta el grafo con colores)
    # ---------------------------------------------------------

    def _mostrar(self, overlay, texto, resultado=None):
        self._overlay = overlay
        if resultado is not None:
            self._resultado = resultado
        self._msg(texto)
        self._tabs.set("Grafo")
        self._redibujar()

    def _ver_excentricidad(self):
        if not self._requiere_conexo():
            return
        m = self._metricas
        mx = m["diametro"]
        ov = self._overlay_vacio()
        ov["etiquetas"] = {v: f"e={fmt(x)}" for v, x in m["excentricidad"].items()}
        ov["nodos"] = {v: C_EXCENT for v, x in m["excentricidad"].items() if x == mx}
        ov["leyenda"] = "Rojo = vértices con la excentricidad máxima (= diámetro)"
        self._mostrar(ov, "Excentricidad e(v) = máxima distancia mínima desde v a los demás vértices.")

    def _ver_centro(self):
        if not self._requiere_conexo():
            return
        m = self._metricas
        ov = self._overlay_vacio()
        ov["nodos"] = {v: C_CENTRO for v in m["centro"]}
        ov["etiquetas"] = {v: f"e={fmt(x)}" for v, x in m["excentricidad"].items()}
        ov["leyenda"] = "Verde = centro (mínima excentricidad)"
        kind = "Centro" if len(m["centro"]) == 1 else "Bicentro/centro"
        self._mostrar(ov, f"{kind}: {', '.join(m['centro'])}  (excentricidad {fmt(m['radio'])}).")

    def _ver_radio(self):
        if not self._requiere_conexo():
            return
        m = self._metricas
        ov = self._overlay_vacio()
        ov["nodos"] = {v: C_CENTRO for v in m["centro"]}
        ov["etiquetas"] = {v: f"e={fmt(x)}" for v, x in m["excentricidad"].items()}
        ov["leyenda"] = f"Radio = {fmt(m['radio'])} = menor excentricidad (vértices verdes)"
        self._mostrar(ov, f"Radio = {fmt(m['radio'])}.")

    def _ver_diametro(self):
        if not self._requiere_conexo():
            return
        m = self._metricas
        g = self._grafo
        a, b = m["par_diametro"] if m["par_diametro"] else (g.vertices[0], g.vertices[0])
        ruta = alg.camino_floyd(g.vertices, self._sig, a, b) or [a]
        ov = self._overlay_vacio()
        for i in range(len(ruta) - 1):
            ov["aristas"][clave(ruta[i], ruta[i + 1])] = (C_DIAMETRO, 5)
        ov["nodos"] = {v: C_DIAMETRO for v in ruta}
        ov["leyenda"] = f"Naranja = camino del diámetro {' → '.join(ruta)}"
        self._mostrar(ov, f"Diámetro = {fmt(m['diametro'])}  ({' → '.join(ruta)}).")

    def _ver_mediana(self):
        if not self._requiere_conexo():
            return
        m = self._metricas
        ov = self._overlay_vacio()
        ov["nodos"] = {v: C_MEDIANA for v in m["mediana"]}
        ov["etiquetas"] = {v: f"Σ={fmt(x)}" for v, x in m["sumas"].items()}
        ov["leyenda"] = "Negro = mediana (menor suma de distancias)"
        self._mostrar(ov, f"Mediana: {', '.join(m['mediana'])}  (suma = {fmt(min(m['sumas'].values()))}).")

    def _ver_arbol(self, maximo):
        if not self._asegurar():
            return
        g = self._grafo
        arbol, peso, comp = self._arbol(maximo)
        color = C_MAX if maximo else C_MIN
        nombre = "máximo" if maximo else "mínimo"
        ov = self._overlay_vacio()
        ov["aristas"] = self._aristas_resaltadas(arbol, color)
        ov["leyenda"] = (f"{'Rojo' if maximo else 'Verde'} = aristas del árbol de expansión "
                         f"{nombre.upper()} (peso total {fmt(peso)})")
        res = (f"Árbol de expansión {nombre} (peso {fmt(peso)})", g.vertices, arbol,
               {"aristas": self._aristas_resaltadas(arbol, color), "nodos": {}, "etiquetas": {}})
        aviso = "" if comp == 1 else f" Grafo no conexo: bosque de {comp} componentes."
        self._mostrar(ov, f"Árbol de expansión {nombre}: peso {fmt(peso)}.{aviso}", res)

    def _ver_arbol_min(self):
        self._ver_arbol(False)

    def _ver_arbol_max(self):
        self._ver_arbol(True)

    def _ver_complemento(self):
        if not self._asegurar():
            return
        g = self._grafo
        comp = alg.complemento(g.vertices, g.aristas)
        res = (f"Complemento ({len(comp)} aristas)", g.vertices, comp,
               {"aristas": {}, "nodos": {}, "etiquetas": {}})
        self._mostrar(self._overlay_vacio(), f"Complemento con {len(comp)} aristas.", res)

    def _ver_camino(self):
        if not self._asegurar():
            return
        g = self._grafo
        a = self._path_from.get().strip()
        b = self._path_to.get().strip()
        if a not in g.vertices or b not in g.vertices:
            return self._msg("Origen y destino deben ser vértices existentes.")
        maximo = self._path_mode.get() == "Máximo"
        if maximo:
            r = alg.camino_maximo(g.vertices, g.aristas, a, b)
            if r is None:
                return self._msg(f"No hay camino entre {a} y {b}.")
            peso, ruta = r
            color, nombre = C_MAX, "máximo (camino simple de mayor peso)"
        else:
            ruta = alg.camino_floyd(g.vertices, self._sig, a, b)
            if ruta is None:
                return self._msg(f"No hay camino entre {a} y {b}.")
            peso = self._D[g.vertices.index(a)][g.vertices.index(b)]
            color, nombre = C_CAMINO_MIN, "mínimo (Floyd)"
        ov = self._overlay_vacio()
        for i in range(len(ruta) - 1):
            ov["aristas"][clave(ruta[i], ruta[i + 1])] = (color, 5)
        ov["nodos"] = {v: color for v in ruta}
        ov["leyenda"] = f"Camino {nombre}: {' → '.join(ruta)}   peso = {fmt(peso)}"
        self._mostrar(ov, f"Camino {nombre}: {' → '.join(ruta)}  (peso {fmt(peso)}).")

    def _ver_circuitos(self):
        if not self._asegurar():
            return
        g = self._grafo
        arbol, _, _ = self._arbol(True)
        circ = alg.circuitos_fundamentales(g.vertices, arbol, g.aristas)
        if not circ:
            return self._msg("No hay cuerdas: el grafo no tiene circuitos.")
        paleta = ["#e11d48", "#2563eb", "#16a34a", "#f97316", "#9333ea", "#0891b2"]
        ov = self._overlay_vacio()
        # Arista del árbol en gris más grueso; cada circuito con su color
        ov["aristas"] = self._aristas_resaltadas(arbol, "#334155", 4)
        textos = []
        for i, (cuerda, ruta) in enumerate(circ):
            color = paleta[i % len(paleta)]
            ciclo = ruta + [ruta[0]]
            ov["aristas"][clave(cuerda.desde, cuerda.hasta)] = (color, 5)
            textos.append(f"{cuerda.desde}-{cuerda.hasta}: {' → '.join(ciclo)}")
        ov["leyenda"] = "Gris oscuro = árbol máximo; cada cuerda (arista fuera del árbol) en un color. " + "  |  ".join(textos)
        self._mostrar(ov, f"{len(circ)} circuito(s) fundamental(es) respecto al árbol máximo.")

    # ---------------------------------------------------------
    # Persistencia
    # ---------------------------------------------------------

    def _on_save(self):
        save_json(self, {"tipo": "grafos_arboles", "grafo": self._grafo.a_dict()},
                  "Guardar grafo")

    def _on_load(self):
        payload = load_json(self, "Cargar grafo")
        if payload is None:
            return
        try:
            d = grafo_io.elegir(self, grafo_io.extraer_grafos(payload), "Cargar grafo")
            if d is None:
                return
            g, avisos = grafo_io.a_grafo_arboles(d, MAX_VERTICES)
            self._grafo = g
            self._msg("Grafo cargado correctamente.")
            self._modificado()
            grafo_io.avisar(self, avisos)
        except (ValueError, TypeError, KeyError) as exc:
            self._msg(f"Archivo inválido: {exc}")

    # ---------------------------------------------------------
    # Dibujo
    # ---------------------------------------------------------

    def _redibujar(self):
        g = self._grafo
        self._dibujar_grafo(self._canvas_main.lienzo, g.vertices, g.aristas, self._overlay)
        self._legend.configure(text=self._overlay.get("leyenda", ""))
        if self._resultado:
            titulo, vs, aristas, ov = self._resultado
            self._lbl_res.configure(text=titulo)
            self._dibujar_grafo(self._canvas_res.lienzo, vs, aristas, ov, mostrar_peso=True)
        else:
            self._lbl_res.configure(text="Resultado")
            self._dibujar_grafo(self._canvas_res.lienzo, [], [], self._overlay_vacio())

    @staticmethod
    def _layout(vertices, w, h):
        w, h = max(240, w), max(180, h)
        n = len(vertices)
        cx, cy = w / 2, h / 2
        r = max(50, min(w, h) / 2 - 38)
        return {
            v: (cx + r * math.cos(2 * math.pi * i / max(1, n) - math.pi / 2),
                cy + r * math.sin(2 * math.pi * i / max(1, n) - math.pi / 2))
            for i, v in enumerate(vertices)
        }

    def _dibujar_grafo(self, canvas, vertices, aristas, overlay, mostrar_peso=True):
        canvas.delete("all")
        if not vertices:
            canvas.create_text(max(120, canvas.winfo_width() / 2),
                               max(80, canvas.winfo_height() / 2),
                               text="Sin datos", font=("Arial", 13), fill="#777777")
            return

        pos = self._layout(vertices, canvas.winfo_width(), canvas.winfo_height())
        radio = 18 if len(vertices) <= 8 else 15
        aristas_ov = overlay.get("aristas", {})

        # Primero las normales, luego las resaltadas (quedan encima)
        orden = sorted(aristas, key=lambda a: clave(a.desde, a.hasta) in aristas_ov)
        for a in orden:
            p1, p2 = pos.get(a.desde), pos.get(a.hasta)
            if not p1 or not p2:
                continue
            color, ancho = aristas_ov.get(clave(a.desde, a.hasta), (C_ARISTA, 2))
            dx, dy = p2[0] - p1[0], p2[1] - p1[1]
            d = max(1.0, math.hypot(dx, dy))
            ux, uy = dx / d, dy / d
            canvas.create_line(p1[0] + ux * radio, p1[1] + uy * radio,
                               p2[0] - ux * radio, p2[1] - uy * radio,
                               fill=color, width=ancho)
            if mostrar_peso and a.peso != "":
                mx, my = (p1[0] + p2[0]) / 2, (p1[1] + p2[1]) / 2
                t = canvas.create_text(mx, my, text=str(a.peso),
                                       font=("Arial", 9, "bold"),
                                       fill=color if ancho > 2 else "#374151")
                bb = canvas.bbox(t)
                if bb:
                    r = canvas.create_rectangle(bb[0] - 2, bb[1] - 1, bb[2] + 2, bb[3] + 1,
                                                fill="#F7F7F7", outline="")
                    canvas.tag_lower(r, t)

        nodos_ov = overlay.get("nodos", {})
        etiquetas = overlay.get("etiquetas", {})
        for v, (x, y) in pos.items():
            fill = nodos_ov.get(v, C_NODO)
            canvas.create_oval(x - radio, y - radio, x + radio, y + radio,
                               fill=fill, outline="#1f2937", width=2)
            canvas.create_text(x, y, text=v, font=("Arial", 10, "bold"), fill="white")
            if v in etiquetas:
                canvas.create_text(x, y + radio + 9, text=etiquetas[v],
                                   font=("Arial", 9), fill="#111827")
