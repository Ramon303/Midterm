"""Métrica de seguimiento: ¿el contexto que ya se entregó alcanza para resolver un cambio del usuario
sin volver a llamar a la herramienta?

Cambio evaluado: "evita la calle X", donde X es la calle con más tiempo acumulado en la ruta que el
mismo método propuso (la que el usuario está viendo) y cuya prohibición todavía deja una ruta posible.
Respuesta de referencia: la ruta óptima en G sin X. Se responde "dentro del contexto" si el subgrafo
entregado, sin X, todavía conecta los terminales en el orden que se necesita (sin reparar con G).

Es determinista y no usa LLM: mide la capacidad del contexto, no la del modelo."""
from algorithms import restrict, edges_named, ordered_route, route_cost, normalize_query
from methods import optimal_route


def pick_street(road, route, s, t, pois):
    """Calle de `route` con más tiempo acumulado cuya prohibición deja ruta posible. (nombre, aristas, costo*)."""
    totals = {}
    for e in zip(route, route[1:]):
        totals[road.name[e]] = totals.get(road.name[e], 0.0) + road.w[e]
    for name, _ in sorted(totals.items(), key=lambda x: (-x[1], x[0])):
        banned = edges_named(road, {name})
        cost, r = optimal_route(road, s, t, pois, forbidden=banned)
        if r is not None:
            return name, banned, cost
    return None


def followup(road, edges, route, s, t, pois):
    """edges: lo que el método entregó; route: la ruta que propuso. Devuelve un dict o None si la ruta
    no tiene ninguna calle que se pueda evitar."""
    pois = normalize_query(s, t, pois)
    picked = pick_street(road, route, s, t, pois)
    if picked is None:
        return None
    name, banned, opt = picked
    G = restrict(road, banned)
    res = ordered_route(G, set(edges) - banned, s, t, pois, repair=False)
    if res is None:
        return {"street": name, "banned": banned, "answerable": False, "rho_followup": None}
    return {"street": name, "banned": banned, "answerable": True,
            "rho_followup": route_cost(G, res[0]) / opt}


def _table(adj, s, t, pois):
    """Distancias dirigidas desde {s} ∪ P en la adyacencia dada (las faltantes no aparecen)."""
    from algorithms import dijkstra
    D = {}
    for a in [s, *pois]:
        dist, _, _ = dijkstra(adj, [a])
        for b in [*pois, t]:
            if a != b and b in dist:
                D[a, b] = dist[b]
    return D


def _cost_first(D, s, t, p, rest):
    """Mejor costo s -> p -> (orden óptimo de rest) -> t, o None si falta algún par."""
    from algorithms import held_karp
    need = [(s, p)] + [(a, b) for a in [p, *rest] for b in [*rest, t] if a != b]
    if any(e not in D for e in need):
        return None
    return D[s, p] + held_karp(D, p, t, list(rest))[0]


def order_followup(road, edges, route, s, t, pois):
    """Cambio "mejor visita primero el POI p", con p = el último POI que visita la ruta propuesta.
    Se resuelve dentro del contexto si el subgrafo entregado tiene camino para cada par que pide el
    nuevo orden. Por construcción, el H de M/M+ tiene camino para TODO par (a, b) de {s} ∪ P hacia
    P ∪ {t} (fase 1 de ordered_route), así que cualquier orden de visita es realizable sin nueva llamada."""
    pois = normalize_query(s, t, pois)
    if len(pois) < 2:
        return None
    seen = [n for n in dict.fromkeys(route) if n in set(pois)]
    p = seen[-1]
    rest = [x for x in pois if x != p]
    opt = _cost_first(_table(road.adj, s, t, pois), s, t, p, rest)
    got = _cost_first(_table(road.subgraph(set(edges)).adj, s, t, pois), s, t, p, rest)
    return {"street": f"primero {p}", "banned": set(), "answerable": got is not None,
            "rho_followup": got / opt if got is not None else None}
