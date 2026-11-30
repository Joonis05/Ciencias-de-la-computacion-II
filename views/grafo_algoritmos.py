"""
Algoritmos de grafos ponderados NO dirigidos usados por la vista
"Árboles como Grafos".  No depende de la interfaz, así que se puede probar solo.
"""
from __future__ import annotations

from collections import deque

from views.grafo_modelo import Arista, Grafo

INF = float("inf")


# ---------------------------------------------------------------
# Utilidades
# ---------------------------------------------------------------

def peso_num(arista: Arista) -> float:
    return float(arista.peso)


def fmt(valor: float) -> str:
    """Formatea un número: entero si lo es, ∞ si es infinito."""
    if valor == INF:
        return "∞"
    if float(valor).is_integer():
        return str(int(valor))
    return f"{valor:.2f}".rstrip("0").rstrip(".")


def clave(a: str, b: str) -> frozenset:
    return frozenset((a, b))


# ---------------------------------------------------------------
# Floyd–Warshall (mínimo) con historial de iteraciones
# ---------------------------------------------------------------

def floyd(vertices: list[str], aristas: list[Arista]):
    """
    Devuelve (D, siguiente, historial).
      D          matriz final de distancias mínimas.
      siguiente  para reconstruir caminos.
      historial  [(etiqueta, matriz)] : D0 inicial y una matriz por cada
                 vértice intermedio k (igual que la tabla J=1..n del simulador).
    """
    n = len(vertices)
    idx = {v: i for i, v in enumerate(vertices)}
    D = [[0 if i == j else INF for j in range(n)] for i in range(n)]
    sig: list[list[int | None]] = [[None] * n for _ in range(n)]

    for a in aristas:
        i, j = idx[a.desde], idx[a.hasta]
        w = peso_num(a)
        if i != j and w < D[i][j]:
            D[i][j] = D[j][i] = w
            sig[i][j] = j
            sig[j][i] = i

    historial = [("Matriz inicial D0", [fila[:] for fila in D])]
    for k in range(n):
        for i in range(n):
            if D[i][k] == INF:
                continue
            for j in range(n):
                if D[k][j] == INF:
                    continue
                if D[i][k] + D[k][j] < D[i][j]:
                    D[i][j] = D[i][k] + D[k][j]
                    sig[i][j] = sig[i][k]
        historial.append((f"Iteración k = {vertices[k]}", [fila[:] for fila in D]))
    return D, sig, historial


def camino_floyd(vertices, sig, origen: str, destino: str) -> list[str] | None:
    i, j = vertices.index(origen), vertices.index(destino)
    if i == j:
        return [origen]
    if sig[i][j] is None:
        return None
    camino = [origen]
    while i != j:
        i = sig[i][j]
        camino.append(vertices[i])
    return camino


# ---------------------------------------------------------------
# Métricas (excentricidad, radio, diámetro, centro, mediana)
# ---------------------------------------------------------------

def es_conexo(vertices, aristas) -> bool:
    g = Grafo(vertices)
    g.aristas = list(aristas)
    return g.es_conexo()


def metricas(vertices: list[str], D: list[list[float]]) -> dict | None:
    """None si el grafo no es conexo (las métricas no están definidas)."""
    n = len(vertices)
    if n == 0:
        return None
    for i in range(n):
        for j in range(n):
            if D[i][j] == INF:
                return None

    exc = [max((D[i][j] for j in range(n) if j != i), default=0) for i in range(n)]
    sumas = [sum(fila) for fila in D]
    radio, diametro = min(exc), max(exc)
    min_suma = min(sumas)

    par_diametro = None
    for i in range(n):
        for j in range(i + 1, n):
            if D[i][j] == diametro:
                par_diametro = (vertices[i], vertices[j])
                break
        if par_diametro:
            break

    return {
        "excentricidad": {v: exc[i] for i, v in enumerate(vertices)},
        "sumas": {v: sumas[i] for i, v in enumerate(vertices)},
        "radio": radio,
        "diametro": diametro,
        "centro": [v for i, v in enumerate(vertices) if exc[i] == radio],
        "periferia": [v for i, v in enumerate(vertices) if exc[i] == diametro],
        "mediana": [v for i, v in enumerate(vertices) if sumas[i] == min_suma],
        "par_diametro": par_diametro,
    }


# ---------------------------------------------------------------
# Árboles de expansión (Kruskal) – mínimo y máximo
# ---------------------------------------------------------------

def kruskal(vertices: list[str], aristas: list[Arista], maximo: bool = False):
    """
    Devuelve (aristas_del_arbol, peso_total, componentes).
    Si el grafo no es conexo devuelve un bosque (componentes > 1).
    """
    padre = {v: v for v in vertices}

    def buscar(x):
        while padre[x] != x:
            padre[x] = padre[padre[x]]
            x = padre[x]
        return x

    elegidas: list[Arista] = []
    total = 0.0
    for a in sorted(aristas, key=peso_num, reverse=maximo):
        ra, rb = buscar(a.desde), buscar(a.hasta)
        if ra != rb:
            padre[ra] = rb
            elegidas.append(a)
            total += peso_num(a)

    componentes = len({buscar(v) for v in vertices})
    return elegidas, total, componentes


def complemento(vertices: list[str], aristas: list[Arista]) -> list[Arista]:
    existentes = {clave(a.desde, a.hasta) for a in aristas}
    resultado = []
    for i, a in enumerate(vertices):
        for b in vertices[i + 1:]:
            if clave(a, b) not in existentes:
                resultado.append(Arista(a, b, ""))
    return resultado


# ---------------------------------------------------------------
# Circuitos fundamentales (cuerda + camino en el árbol)
# ---------------------------------------------------------------

def circuitos_fundamentales(vertices, arbol: list[Arista], todas: list[Arista]):
    """
    Para cada cuerda (arista fuera del árbol) devuelve
    (cuerda, [vértices del circuito en orden]).
    """
    en_arbol = {clave(a.desde, a.hasta) for a in arbol}
    ady: dict[str, list[str]] = {v: [] for v in vertices}
    for a in arbol:
        ady[a.desde].append(a.hasta)
        ady[a.hasta].append(a.desde)

    def camino(origen, destino):
        previo = {origen: None}
        cola = deque([origen])
        while cola:
            u = cola.popleft()
            if u == destino:
                break
            for w in ady[u]:
                if w not in previo:
                    previo[w] = u
                    cola.append(w)
        ruta, actual = [], destino
        while actual is not None:
            ruta.append(actual)
            actual = previo[actual]
        return ruta[::-1]

    resultado = []
    for a in todas:
        if clave(a.desde, a.hasta) in en_arbol:
            continue
        ruta = camino(a.desde, a.hasta)
        resultado.append((a, ruta))
    return resultado


# ---------------------------------------------------------------
# Camino de peso MÁXIMO (camino simple) por búsqueda exhaustiva
# ---------------------------------------------------------------

def camino_maximo(vertices, aristas, origen: str, destino: str):
    """
    Camino simple de mayor peso entre origen y destino.
    Es exacto (DFS); para ≤ 12 vértices es instantáneo.
    Devuelve (peso, [vértices]) o None si no hay camino.
    """
    ady: dict[str, list[tuple[str, float]]] = {v: [] for v in vertices}
    for a in aristas:
        w = peso_num(a)
        ady[a.desde].append((a.hasta, w))
        ady[a.hasta].append((a.desde, w))

    mejor: list = [None, None]

    def dfs(u, visitados, ruta, peso):
        if u == destino:
            if mejor[0] is None or peso > mejor[0]:
                mejor[0], mejor[1] = peso, ruta[:]
            return
        for w, p in ady[u]:
            if w not in visitados:
                visitados.add(w)
                ruta.append(w)
                dfs(w, visitados, ruta, peso + p)
                ruta.pop()
                visitados.discard(w)

    dfs(origen, {origen}, [origen], 0.0)
    if mejor[0] is None:
        return None
    return mejor[0], mejor[1]


def peso_de_ruta(aristas, ruta: list[str]) -> float:
    pesos = {clave(a.desde, a.hasta): peso_num(a) for a in aristas}
    return sum(pesos[clave(ruta[i], ruta[i + 1])] for i in range(len(ruta) - 1))
