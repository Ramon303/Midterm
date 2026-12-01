"""Métodos comparados. Cada uno devuelve el texto que iría al prompt y, si aplica, la ruta.
B0 grafo completo · B1 caminos mínimos concatenados en el orden de la consulta ·
B2 recuperación local tipo RAG (corredor espacial) · M Steiner consciente de tokens + ruta ordenada ·
M+ = M con la ruta óptima agregada al subgrafo (L2) · REF solo la ruta óptima (referencia de calidad) ·
B3 clásico de clase: Dijkstra + vecino más cercano (greedy) + 2-opt (hill-climbing), solo la ruta.
Todos aceptan `forbidden`: aristas dirigidas prohibidas (restricciones C); se trabaja sobre G_C."""
from math import cos, radians, inf

from algorithms import (dijkstra, walk_back, undirected, steiner_mehlhorn, ordered_route,
                        tree_to_directed, route_cost, held_karp, restrict, normalize_query,
                        needed_pairs, nearest_neighbor_order, two_opt)
from serialize import serialize, count_tokens, edge_token_cost

LAMBDAS = (0.0, 0.5, 1.0, 2.0, 4.0, 8.0, 16.0)


NO_ROUTE = "SIN RUTA: con estas restricciones no existe un camino que conecte origen, POI y destino."


def _infeasible():
    return {"text": NO_ROUTE, "route": None, "edges": set(), "tree": set(), "lam": None,
            "repairs": 0, "fits": True, "feasible": False}


def b0_full(road, s, t, pois, forbidden=None):
    road = restrict(road, forbidden)
    pois = normalize_query(s, t, pois)
    return {"text": serialize(road, road.w.keys(), s, t, pois), "route": None, "edges": set(road.w)}


def b1_concat(road, s, t, pois, forbidden=None):
    """Dijkstra tramo por tramo en el orden en que el usuario nombró los POI (sin optimizar el orden)."""
    road = restrict(road, forbidden)
    pois = normalize_query(s, t, pois)
    seq, route = [s] + list(pois) + [t], [s]
    for a, b in zip(seq, seq[1:]):
        dist, pred, _ = dijkstra(road.adj, [a], target=b)
        if b not in dist:
            return _infeasible()
        route += walk_back(pred, b)[1:]
    edges = set(zip(route, route[1:]))
    return {"text": serialize(road, edges, s, t, pois, route), "route": route, "edges": edges}


def _meters(p, q, lat0):
    k = 111_320.0
    return ((p[0] - q[0]) * k * cos(radians(lat0)), (p[1] - q[1]) * k)


def _dist_to_segment(p, a, b, lat0):
    ax, ay = _meters(a, p, lat0)
    bx, by = _meters(b, p, lat0)
    dx, dy = bx - ax, by - ay
    L = dx * dx + dy * dy
    u = 0.0 if L == 0 else max(0.0, min(1.0, -(ax * dx + ay * dy) / L))
    x, y = ax + u * dx, ay + u * dy
    return (x * x + y * y) ** 0.5


def b2_corridor(road, s, t, pois, delta=250.0, forbidden=None):
    """Recupera las calles a menos de delta metros de la poligonal s -> POI -> t (orden de la consulta).
    No garantiza conectividad: si el subgrafo no conecta los terminales la ruta es inválida."""
    road = restrict(road, forbidden)
    pois = normalize_query(s, t, pois)
    seq = [road.xy[n] for n in [s] + list(pois) + [t]]
    lat0 = seq[0][1]
    near = {n for n, p in road.xy.items()
            if min(_dist_to_segment(p, a, b, lat0) for a, b in zip(seq, seq[1:])) <= delta}
    edges = {e for e in road.w if e[0] in near and e[1] in near}
    res = ordered_route(road, edges, s, t, pois, repair=False)
    route = res[0] if res else None
    return {"text": serialize(road, edges, s, t, pois), "route": route, "edges": edges}


def m_steiner(road, s, t, pois, budget=inf, lambdas=LAMBDAS, tok=None, forbidden=None,
              add_optimal=False):
    """Método propuesto. Barre λ en orden creciente y devuelve el primer resultado cuyo texto
    cabe en el presupuesto B (el de menor λ, es decir, el que más prioriza el costo de ruta).
    Si ninguno cabe, devuelve el último con fits=False (el sistema lo reporta como fuera de presupuesto).
    add_optimal=True es M+ (mejora L2): H' = T ∪ R*, con R* calculada aquí mismo sobre G_C, de modo
    que su costo de cómputo se mide como parte del método. Garantiza ρ = 1."""
    G = restrict(road, forbidden)
    pois = normalize_query(s, t, pois)
    tok = tok or edge_token_cost(road)
    extra = set()
    if add_optimal:
        _, opt = optimal_route(G, s, t, pois)
        if opt is None:
            return _infeasible()
        extra = set(zip(opt, opt[1:]))
    out = None
    for lam in lambdas:
        adj, wu = undirected(G, lam, tok)
        try:
            tree = steiner_mehlhorn(adj, wu, [s, t, *pois])
        except ValueError:  # las restricciones separan a los terminales
            return _infeasible()
        res = ordered_route(G, tree_to_directed(G, tree) | extra, s, t, pois)
        if res is None:
            return _infeasible()
        route, _, sub, repairs = res
        text = serialize(G, sub, s, t, pois, route)
        out = {"text": text, "route": route, "edges": sub, "tree": tree, "lam": lam, "repairs": repairs,
               "feasible": True}
        if count_tokens(text) <= budget:
            out["fits"] = True
            return out
    out["fits"] = False
    return out


def m_plus(road, s, t, pois, **kw):
    """M+ = M con la mejora L2 (ruta óptima dentro del subgrafo)."""
    return m_steiner(road, s, t, pois, add_optimal=True, **kw)


def _pair_paths(road, s, t, pois):
    """Distancias y caminos mínimos en `road` para los pares que consulta el orden de visita.
    Devuelve (D, P) o None si algún par no tiene camino."""
    pairs = needed_pairs(s, t, pois)
    D, P = {}, {}
    for a in dict.fromkeys(x for x, _ in pairs):
        dist, pred, _ = dijkstra(road.adj, [a])
        for x, b in pairs:
            if x == a:
                if b not in dist:
                    return None
                D[a, b], P[a, b] = dist[b], walk_back(pred, b)
    return D, P


def _stitch(P, order):
    route = [order[0]]
    for a, b in zip(order, order[1:]):
        route += P[a, b][1:]
    return route


def optimal_route(road, s, t, pois, forbidden=None):
    """Referencia exacta: Held–Karp sobre distancias dirigidas de Dijkstra en G_C completo.
    Devuelve (costo, ruta), o (inf, None) si las restricciones dejan algún par sin camino."""
    road = restrict(road, forbidden)
    pois = normalize_query(s, t, pois)
    if s == t and not pois:
        return 0.0, [s]
    res = _pair_paths(road, s, t, pois)
    if res is None:
        return inf, None
    D, P = res
    cost, order = held_karp(D, s, t, pois)
    return cost, _stitch(P, order)


def b3_greedy_2opt(road, s, t, pois, forbidden=None):
    """B3, clásico de clase: mismas distancias de Dijkstra que REF, pero el orden de los POI sale de
    vecino más cercano (greedy, O(k^2)) mejorado con 2-opt (hill-climbing) en vez de Held–Karp
    (exacto, O(2^k k^2)). Entrega solo la ruta. Mide cuánto aporta el orden exacto."""
    road = restrict(road, forbidden)
    pois = normalize_query(s, t, pois)
    if s == t and not pois:
        route = [s]
    else:
        res = _pair_paths(road, s, t, pois)
        if res is None:
            return _infeasible()
        D, P = res
        _, order = two_opt(D, nearest_neighbor_order(D, s, t, pois))
        route = _stitch(P, order)
    edges = set(zip(route, route[1:]))
    return {"text": serialize(road, edges, s, t, pois, route), "route": route, "edges": edges}


def optimal_cost(road, s, t, pois, forbidden=None):
    return optimal_route(road, s, t, pois, forbidden)[0]


def ref_path(road, s, t, pois, forbidden=None):
    """REF: solo la ruta óptima, sin red alrededor. Es la referencia de CALIDAD (ρ = 1); no es una
    cota inferior de tokens: una ruta más lenta puede serializarse con menos texto."""
    road = restrict(road, forbidden)
    pois = normalize_query(s, t, pois)
    route = optimal_route(road, s, t, pois)[1]
    if route is None:
        return _infeasible()
    edges = set(zip(route, route[1:]))
    return {"text": serialize(road, edges, s, t, pois, route), "route": route, "edges": edges}


__all__ = ["b0_full", "b1_concat", "b2_corridor", "b3_greedy_2opt", "m_steiner", "m_plus", "optimal_cost",
           "optimal_route", "ref_path", "route_cost", "NO_ROUTE"]
