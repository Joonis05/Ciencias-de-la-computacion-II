"""
Cálculos de grafos (dirigidos o no, ponderados o no) para las vistas
"Representación de la Información" y "Floyd".  No depende de la interfaz,
así que se puede probar sola.

Las aristas se identifican con un nombre único (e1, e2, ...), de modo que
también se soportan aristas paralelas.
"""
from __future__ import annotations

from collections import deque
from dataclasses import dataclass

INF = float("inf")


# ---------------------------------------------------------------
# Modelo
# ---------------------------------------------------------------

@dataclass(frozen=True)
class Arco:
    nombre: str
    desde: str
    hasta: str
    peso: float = 1.0
    dirigida: bool = False


def fmt(valor: float) -> str:
    if valor == INF:
        return "∞"
    if valor == -INF:
        return "-∞"
    if float(valor).is_integer():
        return str(int(valor))
    return f"{valor:.2f}".rstrip("0").rstrip(".")


def siguiente_nombre(arcos: list[Arco]) -> str:
    usados = {a.nombre for a in arcos}
    i = 1
    while f"e{i}" in usados:
        i += 1
    return f"e{i}"


def vecinos_salida(a: Arco, v: str):
    """Extremos a los que se puede ir desde v usando la arista a."""
    if a.desde == v:
        yield a.hasta
    if not a.dirigida and a.hasta == v and a.desde != v:
        yield a.desde


def es_conexo(vertices: list[str], arcos: list[Arco]) -> bool:
    """Conectividad ignorando direcciones."""
    if not vertices:
        return True
    ady = {v: set() for v in vertices}
    for a in arcos:
        ady[a.desde].add(a.hasta)
        ady[a.hasta].add(a.desde)
    vistos, pila = {vertices[0]}, [vertices[0]]
    while pila:
        u = pila.pop()
        for w in ady[u]:
            if w not in vistos:
                vistos.add(w)
                pila.append(w)
    return len(vistos) == len(vertices)


def hay_circuito_dirigido(vertices: list[str], arcos: list[Arco]) -> bool:
    """True si el grafo (tratando las aristas no dirigidas como bidireccionales)
    tiene algún ciclo en el que se pueda dar vueltas (para el Floyd máximo)."""
    for a in arcos:
        if not a.dirigida and a.desde != a.hasta:
            return True          # una arista no dirigida ya permite ir y volver
        if a.desde == a.hasta:
            return True
    ady = {v: [] for v in vertices}
    for a in arcos:
        ady[a.desde].append(a.hasta)
    color = {v: 0 for v in vertices}

    def dfs(u):
        color[u] = 1
        for w in ady[u]:
            if color[w] == 1:
                return True
            if color[w] == 0 and dfs(w):
                return True
        color[u] = 2
        return False

    return any(color[v] == 0 and dfs(v) for v in vertices)


# ---------------------------------------------------------------
# Floyd (mínimo o máximo) con historial y reconstrucción de caminos
# ---------------------------------------------------------------

def floyd(vertices: list[str], arcos: list[Arco], maximo: bool = False):
    """
    Floyd–Warshall.  Mínimo: Dik + Dkj < Dij.  Máximo: Dik + Dkj > Dij.
    Devuelve (D, sig, historial)
      D          matriz final (∞ / -∞ si no hay camino)
      sig        matriz de "siguiente vértice" para reconstruir caminos
      historial  [(etiqueta, matriz)] D0 y una matriz por cada k.
    El modo máximo solo es exacto cuando no hay circuitos que se puedan
    recorrer (grafo dirigido acíclico); la vista lo avisa y usa búsqueda
    exhaustiva de camino simple en los demás casos.
    """
    vacio = -INF if maximo else INF
    mejor = (lambda x, y: x > y) if maximo else (lambda x, y: x < y)
    n = len(vertices)
    idx = {v: i for i, v in enumerate(vertices)}
    D = [[0 if i == j else vacio for j in range(n)] for i in range(n)]
    sig: list[list[int | None]] = [[None] * n for _ in range(n)]

    for a in arcos:
        i, j = idx[a.desde], idx[a.hasta]
        if i == j:
            continue
        w = float(a.peso)
        if mejor(w, D[i][j]):
            D[i][j] = w
            sig[i][j] = j
        if not a.dirigida and mejor(w, D[j][i]):
            D[j][i] = w
            sig[j][i] = i

    historial = [("Matriz inicial D0", [f[:] for f in D])]
    for k in range(n):
        for i in range(n):
            if D[i][k] == vacio:
                continue
            for j in range(n):
                if D[k][j] == vacio:
                    continue
                if i == j:
                    continue
                cand = D[i][k] + D[k][j]
                if mejor(cand, D[i][j]):
                    D[i][j] = cand
                    sig[i][j] = sig[i][k]
        historial.append((f"J = {k + 1}  (intermedio {vertices[k]})", [f[:] for f in D]))
    return D, sig, historial


def camino_floyd(vertices, sig, origen: str, destino: str) -> list[str] | None:
    i, j = vertices.index(origen), vertices.index(destino)
    if i == j:
        return [origen]
    if sig[i][j] is None:
        return None
    ruta, guarda = [origen], 0
    while i != j:
        i = sig[i][j]
        ruta.append(vertices[i])
        guarda += 1
        if guarda > len(vertices) + 1:
            return None
    return ruta


def mejor_arista_entre(arcos: list[Arco], u: str, v: str, maximo: bool) -> Arco | None:
    """Arista que realmente se usa para ir de u a v en un camino."""
    cand = [a for a in arcos
            if (a.desde == u and a.hasta == v) or (not a.dirigida and a.desde == v and a.hasta == u)]
    if not cand:
        return None
    return (max if maximo else min)(cand, key=lambda a: float(a.peso))


def aristas_de_ruta(arcos: list[Arco], ruta: list[str], maximo: bool) -> list[Arco]:
    res = []
    for i in range(len(ruta) - 1):
        a = mejor_arista_entre(arcos, ruta[i], ruta[i + 1], maximo)
        if a is not None:
            res.append(a)
    return res


class LimiteExcedido(Exception):
    """La búsqueda exhaustiva superó el presupuesto de pasos."""


def _adyacencia(vertices, arcos: list[Arco]):
    ady = {v: [] for v in vertices}
    for a in arcos:
        for v in {a.desde, a.hasta}:
            for w in vecinos_salida(a, v):
                ady[v].append((w, float(a.peso)))
    return ady


def _camino_simple(vertices, arcos, origen, destino, maximo, presupuesto):
    ady = _adyacencia(vertices, arcos)
    mejor: list = [None, None]
    gastado = [0]

    def dfs(u, vistos, ruta, peso):
        gastado[0] += 1
        if gastado[0] > presupuesto:
            raise LimiteExcedido()
        if not maximo and mejor[0] is not None and peso >= mejor[0]:
            return
        if u == destino:
            if mejor[0] is None or (peso > mejor[0] if maximo else peso < mejor[0]):
                mejor[0], mejor[1] = peso, ruta[:]
            return
        for w, p in ady[u]:
            if w not in vistos:
                vistos.add(w)
                ruta.append(w)
                dfs(w, vistos, ruta, peso + p)
                ruta.pop()
                vistos.discard(w)

    dfs(origen, {origen}, [origen], 0.0)
    return None if mejor[0] is None else (mejor[0], mejor[1])


def camino_maximo_simple(vertices, arcos: list[Arco], origen: str, destino: str,
                         presupuesto: int = 400_000):
    """Camino simple de mayor peso (búsqueda exhaustiva). (peso, ruta) o None.
    Lanza LimiteExcedido si el grafo es tan denso que tardaría demasiado."""
    return _camino_simple(vertices, arcos, origen, destino, True, presupuesto)


def camino_minimo_simple(vertices, arcos: list[Arco], origen: str, destino: str,
                         presupuesto: int = 400_000):
    """Mismo recorrido pero minimizando (solo para contrastar con Floyd)."""
    return _camino_simple(vertices, arcos, origen, destino, False, presupuesto)


# ---------------------------------------------------------------
# Árbol de expansión (Kruskal, mínimo o máximo) -> ramas / cuerdas
# ---------------------------------------------------------------

def kruskal(vertices, arcos: list[Arco], maximo: bool = False):
    padre = {v: v for v in vertices}

    def buscar(x):
        while padre[x] != x:
            padre[x] = padre[padre[x]]
            x = padre[x]
        return x

    ramas: list[Arco] = []
    total = 0.0
    for a in sorted(arcos, key=lambda e: float(e.peso), reverse=maximo):
        if a.desde == a.hasta:
            continue
        ra, rb = buscar(a.desde), buscar(a.hasta)
        if ra != rb:
            padre[ra] = rb
            ramas.append(a)
            total += float(a.peso)
    comps = len({buscar(v) for v in vertices})
    nombres = {a.nombre for a in ramas}
    cuerdas = [a for a in arcos if a.nombre not in nombres]
    return ramas, cuerdas, total, comps


def _camino_en_arbol(vertices, ramas: list[Arco], origen, destino):
    """Aristas (nombres) del camino único en el árbol entre dos vértices."""
    ady = {v: [] for v in vertices}
    for a in ramas:
        ady[a.desde].append((a.hasta, a.nombre))
        ady[a.hasta].append((a.desde, a.nombre))
    previo = {origen: None}
    cola = deque([origen])
    while cola:
        u = cola.popleft()
        if u == destino:
            break
        for w, nom in ady[u]:
            if w not in previo:
                previo[w] = (u, nom)
                cola.append(w)
    if destino not in previo:
        return None
    nombres, actual = [], destino
    while previo[actual] is not None:
        u, nom = previo[actual]
        nombres.append(nom)
        actual = u
    return nombres[::-1]


# ---------------------------------------------------------------
# Circuitos
# ---------------------------------------------------------------

def circuitos_simples(vertices, arcos: list[Arco], limite: int = 400):
    """
    Todos los circuitos (ciclos simples) como conjuntos de nombres de aristas.
    Se consideran las aristas sin dirección (circuitos del grafo subyacente),
    como en la teoría de circuitos fundamentales.  Incluye lazos y aristas paralelas.
    """
    orden = {v: i for i, v in enumerate(vertices)}
    resultado: dict[frozenset, list[str]] = {}

    for a in arcos:                       # lazos
        if a.desde == a.hasta:
            resultado[frozenset([a.nombre])] = [a.nombre]

    ady = {v: [] for v in vertices}
    for a in arcos:
        if a.desde != a.hasta:
            ady[a.desde].append((a.hasta, a.nombre))
            ady[a.hasta].append((a.desde, a.nombre))

    def dfs(inicio, u, vistos, ruta):
        if len(resultado) >= limite:
            return
        for w, nom in ady[u]:
            if nom in ruta:
                continue
            if w == inicio and len(ruta) >= 1:
                ciclo = ruta + [nom]
                clave = frozenset(ciclo)
                if len(ciclo) >= 2 and clave not in resultado:
                    resultado[clave] = ciclo
            elif w not in vistos and orden[w] > orden[inicio]:
                vistos.add(w)
                ruta.append(nom)
                dfs(inicio, w, vistos, ruta)
                ruta.pop()
                vistos.discard(w)

    for v in vertices:
        dfs(v, v, {v}, [])
    lista = [sorted(c, key=lambda x: (len(x), x)) for c in resultado.values()]
    lista.sort(key=lambda c: (len(c), c))
    return lista


def circuitos_fundamentales(vertices, ramas: list[Arco], cuerdas: list[Arco]):
    """Por cada cuerda: [(cuerda, [nombres de aristas del circuito])]."""
    res = []
    for c in cuerdas:
        if c.desde == c.hasta:
            res.append((c, [c.nombre]))
            continue
        ruta = _camino_en_arbol(vertices, ramas, c.desde, c.hasta)
        if ruta is not None:
            res.append((c, ruta + [c.nombre]))
    return res


# ---------------------------------------------------------------
# Conjuntos de corte
# ---------------------------------------------------------------

def _componentes(vertices, arcos: list[Arco], excluidas: set[str]):
    ady = {v: set() for v in vertices}
    for a in arcos:
        if a.nombre in excluidas:
            continue
        ady[a.desde].add(a.hasta)
        ady[a.hasta].add(a.desde)
    vistos, comps = set(), []
    for v in vertices:
        if v in vistos:
            continue
        comp, pila = [], [v]
        vistos.add(v)
        while pila:
            u = pila.pop()
            comp.append(u)
            for w in ady[u]:
                if w not in vistos:
                    vistos.add(w)
                    pila.append(w)
        comps.append(comp)
    return comps


def n_componentes(vertices, arcos: list[Arco], excluidas: set[str] | None = None) -> int:
    return len(_componentes(vertices, arcos, excluidas or set()))


def conjuntos_de_corte(vertices, arcos: list[Arco], limite_vertices: int = 12):
    """
    Todos los conjuntos de corte (cortes minimales): conjuntos de aristas
    cuya eliminación aumenta el número de componentes y que no contienen
    un corte propio.  Se obtienen de las biparticiones (S, V−S) con S y V−S
    conexos dentro de su componente.  Devuelve lista de listas de nombres.
    """
    n = len(vertices)
    if n > limite_vertices:
        return None
    base = n_componentes(vertices, arcos)
    cortes: dict[frozenset, list[str]] = {}
    idx = {v: i for i, v in enumerate(vertices)}

    for mascara in range(1, 1 << n):
        if mascara & 1 == 0:
            continue                      # fija el vértice 0 en S para no repetir
        S = {v for v in vertices if mascara >> idx[v] & 1}
        T = set(vertices) - S
        if not T:
            continue
        cruce = [a.nombre for a in arcos if (a.desde in S) != (a.hasta in S)]
        if not cruce:
            continue
        if n_componentes(vertices, arcos, set(cruce)) == base + 1:
            cortes[frozenset(cruce)] = sorted(cruce)
    return sorted(cortes.values(), key=lambda c: (len(c), c))


def cortes_fundamentales(vertices, ramas: list[Arco], arcos: list[Arco]):
    """Por cada rama: (rama, [nombres de aristas del corte], (S, T))."""
    res = []
    for r in ramas:
        comps = _componentes(vertices, ramas, {r.nombre})
        lado = next((c for c in comps if r.desde in c), [r.desde])
        S = set(lado)
        corte = [a.nombre for a in arcos if (a.desde in S) != (a.hasta in S)]
        res.append((r, corte, (sorted(S), sorted(set(vertices) - S))))
    return res


# ---------------------------------------------------------------
# Matrices
# ---------------------------------------------------------------

def matriz_incidencia(vertices, arcos: list[Arco]):
    """Filas = vértices, columnas = aristas.  Dirigida: +1 sale, −1 entra.
    No dirigida: 1 en ambos extremos.  Lazo: 2 (no dirigido) / 0 (dirigido, ±)."""
    M = [[0] * len(arcos) for _ in vertices]
    idx = {v: i for i, v in enumerate(vertices)}
    for j, a in enumerate(arcos):
        i, k = idx[a.desde], idx[a.hasta]
        if a.dirigida:
            if i == k:
                M[i][j] = 0
            else:
                M[i][j], M[k][j] = 1, -1
        else:
            if i == k:
                M[i][j] = 2
            else:
                M[i][j] = M[k][j] = 1
    return M


def matriz_adyacencia_vertices(vertices, arcos: list[Arco]):
    """Cuenta de aristas de i a j (no dirigidas cuentan en ambos sentidos)."""
    n = len(vertices)
    idx = {v: i for i, v in enumerate(vertices)}
    M = [[0] * n for _ in range(n)]
    for a in arcos:
        i, j = idx[a.desde], idx[a.hasta]
        M[i][j] += 1
        if not a.dirigida and i != j:
            M[j][i] += 1
    return M


def matriz_adyacencia_aristas(arcos: list[Arco]):
    """1 si dos aristas comparten un vértice (0 en la diagonal).  Si alguna es
    dirigida: +1 cuando el vértice común es del mismo tipo (ambas salen o
    ambas entran), −1 cuando es de tipos distintos."""
    m = len(arcos)
    M = [[0] * m for _ in range(m)]
    for i in range(m):
        for j in range(m):
            if i == j:
                continue
            a, b = arcos[i], arcos[j]
            comunes = {a.desde, a.hasta} & {b.desde, b.hasta}
            if not comunes:
                continue
            if a.dirigida or b.dirigida:
                v = sorted(comunes)[0]
                sa = 1 if v == a.desde else -1
                sb = 1 if v == b.desde else -1
                M[i][j] = 1 if sa * sb > 0 else -1
            else:
                M[i][j] = 1
    return M


def matriz_conjuntos(nombres_aristas: list[str], conjuntos: list[list[str]]):
    """Filas = conjuntos (circuitos o cortes), columnas = aristas; 1 si pertenece."""
    pos = {n: i for i, n in enumerate(nombres_aristas)}
    M = []
    for c in conjuntos:
        fila = [0] * len(nombres_aristas)
        for nom in c:
            fila[pos[nom]] = 1
        M.append(fila)
    return M


def vertices_de(arcos: list[Arco], nombres: list[str] | set[str]) -> list[str]:
    por = {a.nombre: a for a in arcos}
    res: list[str] = []
    for n in nombres:
        a = por.get(n)
        if a:
            for v in (a.desde, a.hasta):
                if v not in res:
                    res.append(v)
    return res


# ---------------------------------------------------------------
# Circuitos dirigidos con Floyd (diagonal en ∞)
# ---------------------------------------------------------------

def circuitos_floyd(vertices, arcos: list[Arco]):
    """
    Circuito de menor peso que pasa por cada vértice, usando Floyd
    con la diagonal inicializada en ∞ (así D[i][i] es el peso del circuito
    más corto que vuelve a i).  Devuelve (D, historial, circuitos) donde
    circuitos = {vértice: (peso, [vértices del circuito cerrado])} solo para
    los vértices que están en algún circuito dirigido.
    Aristas no dirigidas se toman como ida y vuelta (un lazo i→j→i cuenta
    como circuito de longitud 2 solo si hay dos aristas distintas; para no
    contar ese "falso" circuito se ignoran las no dirigidas aquí).
    """
    vacio = INF
    mejor = (lambda x, y: x < y)
    n = len(vertices)
    idx = {v: i for i, v in enumerate(vertices)}
    D = [[vacio] * n for _ in range(n)]
    sig: list[list[int | None]] = [[None] * n for _ in range(n)]
    for a in arcos:
        if not a.dirigida:
            continue
        i, j = idx[a.desde], idx[a.hasta]
        w = float(a.peso)
        if mejor(w, D[i][j]):
            D[i][j] = w
            sig[i][j] = j
    historial = [("Matriz inicial (diagonal ∞)", [f[:] for f in D])]
    for k in range(n):
        for i in range(n):
            if D[i][k] == vacio:
                continue
            for j in range(n):
                if D[k][j] == vacio:
                    continue
                cand = D[i][k] + D[k][j]
                if mejor(cand, D[i][j]):
                    D[i][j] = cand
                    sig[i][j] = sig[i][k]
        historial.append((f"J = {k + 1}  (intermedio {vertices[k]})", [f[:] for f in D]))
    circuitos = {}
    for i, v in enumerate(vertices):
        if D[i][i] == vacio:
            continue
        ruta, actual, guarda = [v], sig[i][i], 0
        while actual is not None and guarda <= n + 1:
            ruta.append(vertices[actual])
            if actual == i:
                break
            actual = sig[actual][i]
            guarda += 1
        circuitos[v] = (D[i][i], ruta)
    return D, historial, circuitos


def partes_de_corte(vertices, arcos: list[Arco], corte: list[str]):
    """Componentes que quedan al quitar las aristas del corte."""
    return _componentes(vertices, arcos, set(corte))
