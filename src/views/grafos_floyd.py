from __future__ import annotations

import customtkinter as ctk

from views.base_view import BaseView
from views import grafo_calculos as calc
from views import grafo_lienzo as lienzo
from views.grafo_calculos import fmt, INF
from views.grafo_editor import PanelEditor
from views.grafo_lienzo import C_MIN, C_MAX, PALETA
from views.grafos_representacion import tabla, tabla_num

C_AMBOS = "#9333ea"

EJEMPLO = {
    "tipo": "grafos_floyd",
    "vertices": ["A", "B", "C", "D", "E"],
    "aristas": [
        {"nombre": "e1", "desde": "A", "hasta": "B", "peso": 3, "dirigida": True},
        {"nombre": "e2", "desde": "A", "hasta": "C", "peso": 1, "dirigida": True},
        {"nombre": "e3", "desde": "B", "hasta": "C", "peso": 2, "dirigida": True},
        {"nombre": "e4", "desde": "B", "hasta": "D", "peso": 4, "dirigida": True},
        {"nombre": "e5", "desde": "C", "hasta": "D", "peso": 9, "dirigida": True},
        {"nombre": "e6", "desde": "C", "hasta": "E", "peso": 6, "dirigida": True},
        {"nombre": "e7", "desde": "D", "hasta": "E", "peso": 2, "dirigida": True},
    ],
}


class GrafosFloydView(BaseView):
    """Algoritmo de Floyd: matrices por iteración, camino mínimo y máximo
    dibujados con color sobre el grafo, y circuitos dirigidos."""

    def __init__(self, master, *, view_manager, **kwargs):
        super().__init__(master, view_manager=view_manager, title="Floyd", **kwargs)
        self._overlay = lienzo.overlay_vacio()
        self._build_ui()
        self._redibujar()

    # ------------------------------------------------------------ UI
    def _btn(self, parent, text, command, width=90):
        b = ctk.CTkButton(parent, text=text, width=width, height=32, command=command)
        b.pack(side="left", padx=(0, 5), pady=2)
        return b

    def _build_ui(self):
        self.use_scroll_content()
        self.add_title("Algoritmo de Floyd")
        self.add_subtitle(
            "Construye el grafo y encuentra caminos mínimos y máximos con Floyd."
        )
        self._ed = PanelEditor(self.content, tipo="grafos_floyd", on_change=self._modificado,
                               ejemplo=EJEMPLO, dirigido_por_defecto=True)
        self._ed.pack(fill="x", padx=10, pady=(0, 8))

        ops = ctk.CTkFrame(self.content, corner_radius=12, fg_color=("gray92", "gray17"),
                           border_width=2, border_color=("gray78", "gray30"))
        ops.pack(fill="x", padx=10, pady=(0, 8))
        inner = ctk.CTkFrame(ops, fg_color="transparent")
        inner.pack(fill="x", padx=14, pady=10)

        f1 = ctk.CTkFrame(inner, fg_color="transparent")
        f1.pack(fill="x")
        bold = ctk.CTkFont(size=12, weight="bold")
        ctk.CTkLabel(f1, text="Camino:", font=bold).pack(side="left", padx=(0, 5))
        self._e_origen = ctk.CTkEntry(f1, width=62, height=30, placeholder_text="Origen")
        self._e_origen.pack(side="left", padx=(0, 4))
        self._e_destino = ctk.CTkEntry(f1, width=62, height=30, placeholder_text="Destino")
        self._e_destino.pack(side="left", padx=(0, 4))
        self._modo = ctk.CTkSegmentedButton(f1, values=["Mínimo", "Máximo", "Ambos"], width=210)
        self._modo.set("Mínimo")
        self._modo.pack(side="left", padx=(0, 6))
        self._btn(f1, "Buscar camino", self._buscar, 110)

        f2 = ctk.CTkFrame(inner, fg_color="transparent")
        f2.pack(fill="x")
        self._btn(f2, "Matrices de Floyd", self._ver_floyd, 125)
        self._btn(f2, "Todos los caminos", self._ver_todos, 125)
        self._btn(f2, "Circuitos (Floyd)", self._ver_circuitos, 125)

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
        self._leyenda = ctk.CTkLabel(t_grafo, text="", font=ctk.CTkFont(size=12), anchor="w",
                                     text_color=("gray30", "gray70"), wraplength=820, justify="left")
        self._leyenda.pack(fill="x", padx=6, pady=(2, 0))

        self._caja_txt = ctk.CTkTextbox(t_res, font=ctk.CTkFont(family="Courier New", size=12), wrap="none")
        self._caja_txt.pack(fill="both", expand=True)
        self._poner_texto("Pulsa «Matrices de Floyd» para ver las iteraciones.")

    # ---------------------------------------------------- utilidades
    @property
    def _V(self):
        return self._ed.vertices

    @property
    def _E(self):
        return self._ed.arcos

    def _msg(self, t):
        self._ed.decir(t)

    def _poner_texto(self, texto):
        self._caja_txt.configure(state="normal")
        self._caja_txt.delete("1.0", "end")
        self._caja_txt.insert("end", texto)
        self._caja_txt.configure(state="disabled")

    def _modificado(self):
        self._overlay = lienzo.overlay_vacio()
        self._poner_texto("El grafo cambió. Vuelve a ejecutar la operación.")
        self._redibujar()

    def _redibujar(self):
        lienzo.dibujar(self._cv_grafo, self._V, self._E, self._overlay,
                       mostrar_peso=any(float(a.peso) != 1.0 for a in self._E))
        self._leyenda.configure(text=self._overlay.get("leyenda", ""))

    def _hay(self) -> bool:
        if not self._V or not self._E:
            self._msg("Añade al menos un vértice y una arista.")
            return False
        return True

    def _mostrar(self, ov, texto=None, tab="Grafo"):
        self._overlay = ov
        if texto is not None:
            self._poner_texto(texto)
        self._tabs.set(tab)
        self._redibujar()

    # ------------------------------------------------------ caminos
    def _camino(self, a: str, b: str, maximo: bool):
        """(peso, ruta, metodo) · None si no hay camino · lanza LimiteExcedido."""
        V, E = self._V, self._E
        if not maximo:
            D, sig, _ = calc.floyd(V, E)
            ruta = calc.camino_floyd(V, sig, a, b)
            if ruta is None:
                return None
            return D[V.index(a)][V.index(b)], ruta, "Floyd (Dik + Dkj < Dij)"
        if not calc.hay_circuito_dirigido(V, E):
            D, sig, _ = calc.floyd(V, E, True)
            ruta = calc.camino_floyd(V, sig, a, b)
            if ruta is None:
                return None
            return D[V.index(a)][V.index(b)], ruta, "Floyd máximo (Dik + Dkj > Dij; grafo sin circuitos)"
        r = calc.camino_maximo_simple(V, E, a, b)
        if r is None:
            return None
        return r[0], r[1], "búsqueda exhaustiva de camino simple (el grafo tiene circuitos)"

    def _buscar(self):
        if not self._hay():
            return
        a, b = self._e_origen.get().strip().upper(), self._e_destino.get().strip().upper()
        if a not in self._V or b not in self._V:
            return self._msg("Origen y destino deben ser vértices existentes.")
        if a == b:
            return self._msg("Elige un origen y un destino distintos.")
        modo = self._modo.get()
        res = {}
        try:
            for nombre, maximo in (("Mínimo", False), ("Máximo", True)):
                if modo in (nombre, "Ambos"):
                    res[nombre] = self._camino(a, b, maximo)
        except calc.LimiteExcedido:
            return self._msg("El camino máximo exige explorar demasiados caminos en este grafo "
                             "(muy denso). Prueba con menos aristas.")
        if all(r is None for r in res.values()):
            return self._msg(f"No hay camino de {a} a {b}"
                             + (" (recuerda respetar el sentido de las aristas dirigidas)." if any(e.dirigida for e in self._E) else "."))

        ov = lienzo.overlay_vacio()
        lineas, partes = [f"CAMINOS DE {a} A {b}\n"], []
        usadas: dict[str, set] = {}
        for nombre, r in res.items():
            if r is None:
                lineas.append(f"{nombre}: no hay camino.")
                continue
            peso, ruta, metodo = r
            aristas = calc.aristas_de_ruta(self._E, ruta, nombre == "Máximo")
            usadas[nombre] = {x.nombre for x in aristas}
            color = C_MIN if nombre == "Mínimo" else C_MAX
            for x in aristas:
                ov["aristas"][x.nombre] = (color, 6)
            for v in ruta:
                ov["nodos"][v] = color
            acum, pasos = 0.0, []
            for i, x in enumerate(aristas):
                acum += float(x.peso)
                ov["etiquetas"][ruta[i + 1]] = f"{fmt(acum)}"
            lineas.append(f"{nombre}: {' → '.join(ruta)}   peso = {fmt(peso)}")
            lineas.append(f"   aristas: {', '.join(x.nombre for x in aristas)}   método: {metodo}")
            partes.append(f"{'Verde' if nombre == 'Mínimo' else 'Rojo'} = camino {nombre.lower()} "
                          f"{' → '.join(ruta)} (peso {fmt(peso)})")
        if len(usadas) == 2:
            for n in usadas["Mínimo"] & usadas["Máximo"]:
                ov["aristas"][n] = (C_AMBOS, 6)
            if usadas["Mínimo"] & usadas["Máximo"]:
                partes.append("Morado = aristas comunes a ambos")
        ov["nodos"][a], ov["nodos"][b] = "#111827", "#111827"
        ov["leyenda"] = "  ·  ".join(partes) + "   ·   Negro = origen/destino · números = peso acumulado"
        self._mostrar(ov, "\n".join(lineas))
        self._msg(" | ".join(partes))

    # ----------------------------------------------------- matrices
    def _ver_floyd(self):
        if not self._hay():
            return
        V = self._V
        D, sig, hist = calc.floyd(V, self._E)
        partes = ["ALGORITMO DE FLOYD — mínimo camino entre todos los pares   (Dik + Dkj < Dij)\n"]
        for et, m in hist:
            partes += [et, tabla_num(V, m, V), ""]
        partes += ["MATRIZ FINAL DE DISTANCIAS MÍNIMAS", tabla_num(V, D, V),
                   "\n∞ = no hay camino (en aristas dirigidas se respeta el sentido)."]
        self._mostrar(lienzo.overlay_vacio(), "\n".join(partes), tab="Matrices y resultados")
        self._msg("Matrices de Floyd calculadas (D0 y una por cada vértice intermedio J).")

    def _ver_todos(self):
        if not self._hay():
            return
        V, E = self._V, self._E
        D, sig, _ = calc.floyd(V, E)
        lin = ["CAMINO MÍNIMO ENTRE TODOS LOS PARES (Floyd)\n"]
        for i, a in enumerate(V):
            for j, b in enumerate(V):
                if i == j:
                    continue
                ruta = calc.camino_floyd(V, sig, a, b)
                lin.append(f"{a} → {b}: " + (f"{' → '.join(ruta)}   peso = {fmt(D[i][j])}"
                                             if ruta else "no hay camino"))
        if not calc.hay_circuito_dirigido(V, E):
            Dm, sm, _ = calc.floyd(V, E, True)
            lin += ["", "CAMINO MÁXIMO ENTRE TODOS LOS PARES (Floyd con Dik + Dkj > Dij; grafo sin circuitos)\n"]
            for i, a in enumerate(V):
                for j, b in enumerate(V):
                    if i == j:
                        continue
                    ruta = calc.camino_floyd(V, sm, a, b)
                    lin.append(f"{a} → {b}: " + (f"{' → '.join(ruta)}   peso = {fmt(Dm[i][j])}"
                                                 if ruta else "no hay camino"))
            lin += ["", "MATRIZ FINAL DE DISTANCIAS MÁXIMAS", tabla(V, [[fmt(x) if abs(x) != INF else "—" for x in f] for f in Dm], V)]
        else:
            lin += ["", "(El grafo tiene circuitos o aristas no dirigidas: el camino máximo se calcula "
                        "por búsqueda de camino simple al elegir origen y destino.)"]
        self._mostrar(lienzo.overlay_vacio(), "\n".join(lin), tab="Matrices y resultados")
        self._msg("Tabla de caminos entre todos los pares lista.")

    # ---------------------------------------------------- circuitos
    def _ver_circuitos(self):
        if not self._hay():
            return
        V, E = self._V, self._E
        if not any(a.dirigida for a in E):
            return self._msg("Los circuitos con Floyd usan aristas dirigidas (marca «Dirigida»). "
                             "Para ciclos no dirigidos usa Grafos › Representación.")
        D, hist, circ = calc.circuitos_floyd(V, E)
        lin = ["CIRCUITOS DIRIGIDOS CON FLOYD (diagonal inicial ∞; Dii = circuito mínimo por i)\n"]
        for et, m in hist:
            lin += [et, tabla_num(V, m, V), ""]
        lin.append("CIRCUITO MÍNIMO POR VÉRTICE")
        if not circ:
            lin.append("No hay circuitos dirigidos.")
            self._mostrar(lienzo.overlay_vacio(), "\n".join(lin))
            return self._msg("El grafo dirigido no tiene circuitos.")
        for v, (peso, ruta) in circ.items():
            lin.append(f"{v}: {' → '.join(ruta)}   peso = {fmt(peso)}")
        mejor = min(circ.values(), key=lambda x: x[0])
        peor = max(circ.values(), key=lambda x: x[0])
        ov = lienzo.overlay_vacio()
        # Se pinta el circuito más corto (verde) y el más largo (rojo)
        for peso, ruta, color in ((peor[0], peor[1], C_MAX), (mejor[0], mejor[1], C_MIN)):
            for x in calc.aristas_de_ruta(E, ruta, False):
                ov["aristas"][x.nombre] = (color, 6)
            for v in ruta:
                ov["nodos"][v] = color
        ov["leyenda"] = (f"Verde = circuito de menor peso {' → '.join(mejor[1])} ({fmt(mejor[0])}) · "
                         f"Rojo = circuito (mínimo por vértice) de mayor peso {' → '.join(peor[1])} ({fmt(peor[0])})")
        self._mostrar(ov, "\n".join(lin))
        self._msg("Circuitos encontrados con Floyd.")
