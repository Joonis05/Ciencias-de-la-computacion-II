"""
Panel reutilizable para construir un grafo (vértices + aristas con peso,
dirigidas o no) con guardar / cargar / ejemplo.  Lo usan las vistas
"Representación de la Información" y "Floyd".
"""
from __future__ import annotations

import math

import customtkinter as ctk

from views.grafo_calculos import Arco, fmt, siguiente_nombre
from views.persistence import save_json, load_json
from views import grafo_io

MAX_VERTICES = 12


class PanelEditor(ctk.CTkFrame):

    def __init__(self, master, *, tipo: str, on_change, ejemplo=None,
                 dirigido_por_defecto: bool = False, **kwargs):
        super().__init__(master, corner_radius=12, fg_color=("gray92", "gray17"),
                         border_width=2, border_color=("gray78", "gray30"), **kwargs)
        self.tipo = tipo
        self.vertices: list[str] = []
        self.arcos: list[Arco] = []
        self._on_change = on_change
        self._ejemplo = ejemplo
        self._build(dirigido_por_defecto)

    # ------------------------------------------------------------ UI
    GRIS = dict(fg_color=("gray70", "gray30"), hover_color=("gray60", "gray40"),
                text_color=("black", "white"))

    def _btn(self, parent, text, command, width=90, gris=False, side="left"):
        kw = self.GRIS if gris else {}
        b = ctk.CTkButton(parent, text=text, width=width, height=32, command=command, **kw)
        b.pack(side=side, padx=(0, 5) if side == "left" else (5, 0))
        return b

    def _build(self, dirigido_por_defecto: bool):
        inner = ctk.CTkFrame(self, fg_color="transparent")
        inner.pack(fill="x", padx=14, pady=10)
        bold = ctk.CTkFont(size=12, weight="bold")

        # -------- Fila 1: vértices --------
        r1 = ctk.CTkFrame(inner, fg_color="transparent")
        r1.pack(fill="x", pady=(0, 7))
        ctk.CTkLabel(r1, text="Vértice:", font=bold).pack(side="left", padx=(0, 6))
        self._e_vert = ctk.CTkEntry(r1, width=100, height=32, placeholder_text="Ej: A")
        self._e_vert.pack(side="left", padx=(0, 6))
        self._btn(r1, "Añadir vértice", self._add_vertex, 110)
        self._btn(r1, "Eliminar vértice", self._del_vertex, 115, gris=True)

        # -------- Fila 2: aristas --------
        r2 = ctk.CTkFrame(inner, fg_color="transparent")
        r2.pack(fill="x", pady=(0, 7))
        ctk.CTkLabel(r2, text="Arista:", font=bold).pack(side="left", padx=(0, 6))
        self._e_desde = ctk.CTkEntry(r2, width=80, height=32, placeholder_text="Desde")
        self._e_desde.pack(side="left", padx=(0, 5))
        self._e_hasta = ctk.CTkEntry(r2, width=80, height=32, placeholder_text="Hasta")
        self._e_hasta.pack(side="left", padx=(0, 5))
        self._e_peso = ctk.CTkEntry(r2, width=72, height=32, placeholder_text="Peso")
        self._e_peso.pack(side="left", padx=(0, 5))
        self._var_dirigida = ctk.BooleanVar(value=dirigido_por_defecto)
        ctk.CTkCheckBox(r2, text="Dirigida", variable=self._var_dirigida,
                        font=ctk.CTkFont(size=12)).pack(side="left", padx=(0, 5))
        self._btn(r2, "Añadir arista", self._add_edge, 105)
        self._btn(r2, "Eliminar arista", self._del_edge, 110, gris=True)

        # -------- Fila 3: limpiar / ejemplo / guardar / cargar --------
        r3 = ctk.CTkFrame(inner, fg_color="transparent")
        r3.pack(fill="x")
        self._btn(r3, "Limpiar", self.limpiar, 100, gris=True)
        if self._ejemplo is not None:
            self._btn(r3, "Ejemplo", self._cargar_ejemplo, 90, gris=True)
        self._btn(r3, "Guardar", self._guardar, 82, side="right")
        self._btn(r3, "Cargar", self._cargar, 82, side="right")

        # -------- Estado --------
        self.lbl_estado = ctk.CTkLabel(
            inner, text="Listo para trabajar con el grafo.", font=ctk.CTkFont(size=12),
            text_color=("gray40", "gray65"), anchor="w", justify="left", wraplength=840)
        self.lbl_estado.pack(fill="x", pady=(7, 0))

    def decir(self, texto: str):
        self.lbl_estado.configure(text=texto)

    def _msg(self, texto):
        self.decir(texto)

    # ------------------------------------------------------- edición
    def _cambio(self):
        self._on_change()

    def _add_vertex(self):
        nombre = self._e_vert.get().strip().upper()
        if not nombre:
            return self._msg("Ingresa un nombre de vértice.")
        if nombre in self.vertices:
            return self._msg("Ese vértice ya existe.")
        if len(self.vertices) >= MAX_VERTICES:
            return self._msg(f"El máximo es de {MAX_VERTICES} vértices.")
        self.vertices.append(nombre)
        self._e_vert.delete(0, "end")
        self._msg(f"Vértice {nombre} añadido.")
        self._cambio()

    def _del_vertex(self):
        nombre = self._e_vert.get().strip().upper()
        if nombre not in self.vertices:
            return self._msg("Ese vértice no existe.")
        self.vertices.remove(nombre)
        self.arcos = [a for a in self.arcos if nombre not in (a.desde, a.hasta)]
        self._e_vert.delete(0, "end")
        self._msg(f"Vértice {nombre} eliminado (y sus aristas).")
        self._cambio()

    def _add_edge(self):
        a = self._e_desde.get().strip().upper()
        b = self._e_hasta.get().strip().upper()
        w = self._e_peso.get().strip().replace(",", ".")
        if not a or not b:
            return self._msg("Ingresa los dos extremos de la arista.")
        peso = 1.0
        if w != "":
            try:
                peso = float(w)
            except ValueError:
                return self._msg("El peso debe ser un número.")
            if peso < 0 or math.isnan(peso) or math.isinf(peso):
                return self._msg("El peso debe ser un número no negativo.")
        nuevos = sum(1 for v in {a, b} if v not in self.vertices)
        if len(self.vertices) + nuevos > MAX_VERTICES:
            return self._msg(f"El máximo es de {MAX_VERTICES} vértices.")
        dirigida = bool(self._var_dirigida.get())
        if any(e.desde == a and e.hasta == b and e.dirigida == dirigida and float(e.peso) == peso
               or (not dirigida and not e.dirigida and e.desde == b and e.hasta == a
                   and float(e.peso) == peso) for e in self.arcos):
            return self._msg("Ya existe una arista idéntica.")
        for v in (a, b):
            if v not in self.vertices:
                self.vertices.append(v)
        nom = siguiente_nombre(self.arcos)
        self.arcos.append(Arco(nom, a, b, peso, dirigida))
        for e in (self._e_desde, self._e_hasta, self._e_peso):
            e.delete(0, "end")
        self._msg(f"Arista {nom}: {a}{'→' if dirigida else '—'}{b} ({fmt(peso)}) añadida.")
        self._cambio()

    def _del_edge(self):
        a = self._e_desde.get().strip().upper()
        b = self._e_hasta.get().strip().upper()
        if not a:
            return self._msg("Ingresa los extremos de la arista (o su nombre, p. ej. e3, en «Desde»).")
        for i, e in enumerate(self.arcos):
            por_nombre = (b == "" and e.nombre.upper() == a)
            por_extremos = (b != "" and ((e.desde == a and e.hasta == b)
                                         or (not e.dirigida and e.desde == b and e.hasta == a)))
            if por_nombre or por_extremos:
                del self.arcos[i]
                for en in (self._e_desde, self._e_hasta, self._e_peso):
                    en.delete(0, "end")
                self._msg(f"Arista {e.nombre} eliminada.")
                return self._cambio()
        self._msg("Esa arista no existe.")

    def limpiar(self):
        self.vertices.clear()
        self.arcos.clear()
        self._msg("Grafo limpiado.")
        self._cambio()

    # ------------------------------------------------- persistencia
    def a_dict(self) -> dict:
        return {
            "tipo": self.tipo,
            "vertices": list(self.vertices),
            "aristas": [{"nombre": a.nombre, "desde": a.desde, "hasta": a.hasta,
                         "peso": a.peso, "dirigida": a.dirigida} for a in self.arcos],
        }

    def cargar_dict(self, data: dict):
        vs = [str(v).strip().upper() for v in data.get("vertices", [])]
        if len(set(vs)) != len(vs) or any(not v for v in vs):
            raise ValueError("Hay vértices repetidos o vacíos.")
        if len(vs) > MAX_VERTICES:
            raise ValueError(f"Máximo {MAX_VERTICES} vértices.")
        arcos, nombres = [], set()
        for e in data.get("aristas", []):
            d, h = str(e["desde"]).strip().upper(), str(e["hasta"]).strip().upper()
            if d not in vs or h not in vs:
                raise ValueError("Una arista usa un vértice que no existe.")
            peso = float(e.get("peso", 1))
            if peso < 0:
                raise ValueError("Pesos negativos no permitidos.")
            nom = str(e.get("nombre") or "")
            if not nom or nom in nombres:
                nom = siguiente_nombre(arcos)
            nombres.add(nom)
            arcos.append(Arco(nom, d, h, peso, bool(e.get("dirigida", False))))
        self.vertices, self.arcos = vs, arcos

    def _guardar(self):
        save_json(self, self.a_dict(), "Guardar grafo")

    def _cargar(self):
        data = load_json(self, "Cargar grafo")
        if data is None:
            return
        try:
            d = grafo_io.elegir(self, grafo_io.extraer_grafos(data), "Cargar grafo")
            if d is None:
                return
            vs, arcos, avisos = grafo_io.a_editor(d, MAX_VERTICES)
            self.vertices, self.arcos = vs, arcos
            self._msg("Grafo cargado correctamente.")
            self._cambio()
            grafo_io.avisar(self, avisos)
        except (ValueError, TypeError, KeyError) as exc:
            self._msg(f"Archivo inválido: {exc}")

    def _cargar_ejemplo(self):
        self.cargar_dict(self._ejemplo)
        self._msg("Grafo de ejemplo cargado.")
        self._cambio()
