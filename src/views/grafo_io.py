"""
Carga universal de grafos.

Cada sección de Grafos guarda su JSON con una forma distinta:

  * grafos_operaciones : {"grafos": {"A": g, "B": g}, "resultado": g, ...}
  * grafos_productos   : {"A": g, "B": g, "resultado": g, ...}
  * grafos_arboles     : {"grafo": g}
  * grafos_representacion / grafos_floyd : g directamente (con "nombre" en aristas)

Este módulo reconoce cualquiera de ellas, extrae los grafos que contenga y los
adapta a lo que necesita la pantalla que está cargando (pesos numéricos o
texto, aristas dirigidas o no, límite de vértices, etc.).
Si algo no encaja se corrige y se avisa, en lugar de rechazar el archivo.
"""
from __future__ import annotations

import math
from tkinter import messagebox

import customtkinter as ctk

from views.grafo_modelo import Grafo
from views.grafo_calculos import Arco, fmt, siguiente_nombre


# ---------------------------------------------------------------
# 1. Extraer grafos de cualquier archivo
# ---------------------------------------------------------------

def _es_grafo(d) -> bool:
    return (isinstance(d, dict) and isinstance(d.get("vertices"), list)
            and isinstance(d.get("aristas", []), list))


def extraer_grafos(data) -> list[tuple[str, dict]]:
    """Devuelve [(etiqueta, dict_del_grafo), ...] con todo grafo encontrado."""
    if not isinstance(data, dict):
        raise ValueError("El archivo no tiene la estructura de un grafo.")

    encontrados: list[tuple[str, dict]] = []

    def agregar(etiqueta, d):
        if _es_grafo(d):
            encontrados.append((etiqueta, d))

    # grafo suelto (editor de Representación / Floyd)
    if _es_grafo(data):
        agregar("Grafo", data)

    # Operaciones: {"grafos": {"A":..,"B":..}}
    grafos = data.get("grafos")
    if isinstance(grafos, dict):
        for k in ("A", "B"):
            agregar(f"Grafo {k}", grafos.get(k))

    # Productos: {"A":..,"B":..}
    for k in ("A", "B"):
        agregar(f"Grafo {k}", data.get(k))

    # Árboles: {"grafo": ..}
    agregar("Grafo", data.get("grafo"))

    agregar("Resultado", data.get("resultado"))

    # quitar etiquetas repetidas (p. ej. A aparece dos veces si el formato mezcla)
    vistos, unicos = set(), []
    for et, d in encontrados:
        if et in vistos:
            continue
        vistos.add(et)
        unicos.append((et, d))

    if not unicos:
        raise ValueError("El archivo no contiene ningún grafo.")
    return unicos


# ---------------------------------------------------------------
# 2. Normalizar: lista de vértices + lista de aristas homogéneas
# ---------------------------------------------------------------

def _a_peso(valor):
    """float, o None si la arista no tiene peso / no es numérico."""
    if valor is None:
        return None
    if isinstance(valor, str):
        valor = valor.strip().replace(",", ".")
        if valor == "":
            return None
    try:
        p = float(valor)
    except (TypeError, ValueError):
        return "texto"
    if math.isnan(p) or math.isinf(p):
        return "texto"
    return p


def normalizar(d: dict, *, mayusculas: bool = False):
    """Lee un grafo en cualquier formato.

    Devuelve (vertices, aristas) donde cada arista es un dict
    {nombre, desde, hasta, peso(float|None|"texto"), dirigida}.
    """
    def nom(v):
        v = str(v).strip()
        return v.upper() if mayusculas else v

    vertices: list[str] = []
    for v in d.get("vertices", []):
        n = nom(v)
        if not n:
            continue
        if n in vertices:
            raise ValueError(f"El vértice «{n}» está repetido"
                             + (" (al pasar a mayúsculas)." if mayusculas else "."))
        vertices.append(n)

    aristas = []
    for e in d.get("aristas", []):
        if not isinstance(e, dict):
            continue
        a, b = nom(e.get("desde", "")), nom(e.get("hasta", ""))
        if not a or not b:
            continue
        for v in (a, b):                       # vértices sólo mencionados en aristas
            if v not in vertices:
                vertices.append(v)
        aristas.append({
            "nombre": str(e.get("nombre") or ""),
            "desde": a, "hasta": b,
            "peso": _a_peso(e.get("peso")),
            "dirigida": bool(e.get("dirigida", False)),
        })
    return vertices, aristas


# ---------------------------------------------------------------
# 3. Adaptar al destino
# ---------------------------------------------------------------

def a_grafo_texto(d: dict, max_vertices: int | None = None):
    """Para Operaciones / Productos: Grafo con peso como texto (puede ir vacío)."""
    vs, aristas = normalizar(d)
    if max_vertices and len(vs) > max_vertices:
        raise ValueError(f"El grafo tiene {len(vs)} vértices y el máximo es {max_vertices}.")
    g = Grafo(vs)
    for e in aristas:
        p = e["peso"]
        peso = "" if p is None else str(e["peso"]) if p == "texto" else fmt(p)
        g.agregar_arista(e["desde"], e["hasta"], peso, e["dirigida"])
    return g, []


def a_grafo_arboles(d: dict, max_vertices: int):
    """Para Árboles como Grafos: no dirigido, sin lazos, peso numérico obligatorio,
    una sola arista por par de vértices."""
    vs, aristas = normalizar(d)
    if len(vs) > max_vertices:
        raise ValueError(f"El grafo tiene {len(vs)} vértices y el máximo es {max_vertices}.")
    avisos = []
    g = Grafo(vs)
    hay_dir = sin_peso = lazos = repetidas = 0
    vistos = set()
    for e in aristas:
        if e["desde"] == e["hasta"]:
            lazos += 1
            continue
        par = frozenset((e["desde"], e["hasta"]))
        if par in vistos:
            repetidas += 1
            continue
        vistos.add(par)
        p = e["peso"]
        if p is None or p == "texto":
            sin_peso += 1
            p = 1.0
        if p < 0:
            raise ValueError("Hay pesos negativos y no están permitidos.")
        hay_dir += e["dirigida"]
        g.agregar_arista(e["desde"], e["hasta"], fmt(p), False)
    if hay_dir:
        avisos.append(f"{hay_dir} arista(s) dirigida(s) pasaron a no dirigidas")
    if sin_peso:
        avisos.append(f"{sin_peso} arista(s) sin peso numérico quedaron con peso 1")
    if lazos:
        avisos.append(f"se omitieron {lazos} lazo(s)")
    if repetidas:
        avisos.append(f"se omitieron {repetidas} arista(s) paralela(s)")
    return g, avisos


def a_editor(d: dict, max_vertices: int):
    """Para el PanelEditor (Representación / Floyd): (vertices, [Arco], avisos)."""
    vs, aristas = normalizar(d, mayusculas=True)
    if len(vs) > max_vertices:
        raise ValueError(f"El grafo tiene {len(vs)} vértices y el máximo es {max_vertices}.")
    arcos: list[Arco] = []
    usados: set[str] = set()
    sin_peso = 0
    for e in aristas:
        p = e["peso"]
        if p is None or p == "texto":
            sin_peso += 1
            p = 1.0
        if p < 0:
            raise ValueError("Hay pesos negativos y no están permitidos.")
        nombre = e["nombre"]
        if not nombre or nombre in usados:
            nombre = siguiente_nombre(arcos)
        usados.add(nombre)
        arcos.append(Arco(nombre, e["desde"], e["hasta"], float(p), e["dirigida"]))
    avisos = []
    if sin_peso:
        avisos.append(f"{sin_peso} arista(s) sin peso numérico quedaron con peso 1")
    return vs, arcos, avisos


# ---------------------------------------------------------------
# 4. Elegir cuál grafo cargar cuando el archivo trae varios
# ---------------------------------------------------------------

def elegir(parent, candidatos: list[tuple[str, dict]], titulo: str):
    """Si hay más de un grafo pregunta cuál usar. Devuelve el dict o None."""
    if len(candidatos) == 1:
        return candidatos[0][1]

    elegido = {"d": None}
    win = ctk.CTkToplevel(parent)
    win.title(titulo)
    win.geometry("340x%d" % (110 + 44 * len(candidatos)))
    win.resizable(False, False)
    win.transient(parent.winfo_toplevel())
    ctk.CTkLabel(win, text="El archivo contiene varios grafos.\n¿Cuál quieres cargar?",
                 font=ctk.CTkFont(size=13)).pack(pady=(14, 8))

    def pick(d):
        elegido["d"] = d
        win.destroy()

    for et, d in candidatos:
        n_v, n_a = len(d.get("vertices", [])), len(d.get("aristas", []))
        ctk.CTkButton(win, text=f"{et}  ({n_v} vért., {n_a} aristas)", height=34,
                      command=lambda d=d: pick(d)).pack(fill="x", padx=20, pady=3)
    win.after(100, win.grab_set)
    parent.wait_window(win)
    return elegido["d"]


def avisar(parent, avisos: list[str]):
    if avisos:
        messagebox.showinfo("Grafo adaptado",
                            "El grafo se cargó con estos ajustes:\n\n• " + "\n• ".join(avisos),
                            parent=parent)
