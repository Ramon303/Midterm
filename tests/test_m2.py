"""Pruebas del Midterm 2 sobre una ciudad sintética (no requieren OSM ni red).
Cubren: optimalidad de Held–Karp sobre el H final (corrección del M1), reparaciones solo de pares
necesarios, restricciones C, mejora L2 (M+), casos límite y determinismo de las decisiones."""
import itertools
import random

import pytest

from algorithms import (dijkstra, ordered_route, is_valid_route, route_cost, needed_pairs, normalize_query,
                        restrict, edges_named, feasible_pairs, undirected, steiner_mehlhorn,
                        tree_to_directed)
from methods import m_steiner, m_plus, optimal_route, optimal_cost, b1_concat, ref_path, NO_ROUTE
from road import Road


def city(n=9, seed=7):
    """Cuadrícula n×n: calles horizontales de un sentido que alternan (como un centro histórico)
    y avenidas verticales de doble sentido. Es fuertemente conexa."""
    rng = random.Random(seed)
    w, name, xy = {}, {}, {}
    node = lambda r, c: r * n + c  # noqa: E731
    for r in range(n):
        for c in range(n):
            xy[node(r, c)] = (-100.30 + c * 0.001, 25.65 + r * 0.001)
    for r in range(n):
        for c in range(n - 1):
            a, b = node(r, c), node(r, c + 1)
            e = (a, b) if r % 2 == 0 else (b, a)
            w[e], name[e] = rng.uniform(10, 40), f"Calle {r}"
    for c in range(n):
        for r in range(n - 1):
            a, b = node(r, c), node(r + 1, c)
            t = rng.uniform(10, 40)
            for e in ((a, b), (b, a)):
                w[e], name[e] = t, f"Avenida {c}"
    return Road(w, name, xy)


@pytest.fixture(scope="module")
def road():
    return city()


def queries(road, count=25, k_max=5, seed=11):
    rng = random.Random(seed)
    nodes = sorted(road.xy)
    return [rng.sample(nodes, rng.randint(0, k_max) + 2) for _ in range(count)]


def best_order_in(road, sub, s, t, pois):
    """Fuerza bruta: mejor costo s -> permutación(P) -> t usando distancias del subgrafo `sub`."""
    H = road.subgraph(sub).adj
    D = {}
    for a in [s, *pois]:
        dist, _, _ = dijkstra(H, [a])
        for b in [*pois, t]:
            if a != b:
                D[a, b] = dist.get(b, float("inf"))
    if not pois:
        return D[s, t]
    return min(sum(D[x] for x in zip((s, *p), (*p, t))) for p in itertools.permutations(pois))


def test_held_karp_is_optimal_on_final_subgraph(road):
    """Corrección del M1: tras las reparaciones, la ruta es la óptima DENTRO del H que se entrega."""
    adj, wu = undirected(road)
    for s, t, *pois in queries(road):
        tree = steiner_mehlhorn(adj, wu, [s, t, *pois])
        route, cost, sub, _ = ordered_route(road, tree_to_directed(road, tree), s, t, pois)
        assert is_valid_route(road, route, s, t, pois)
        assert set(zip(route, route[1:])) <= sub
        assert cost == pytest.approx(route_cost(road, route))
        assert cost == pytest.approx(best_order_in(road, sub, s, t, pois))


def test_repairs_only_for_needed_pairs():
    """Held–Karp nunca consulta t -> x ni x -> s: esos pares no se reparan."""
    pairs = needed_pairs(1, 9, [2, 3])
    assert (9, 2) not in pairs and (2, 1) not in pairs and (9, 1) not in pairs
    assert len(pairs) == (2 + 1) ** 2 - 2


def test_constraints_are_respected(road):
    banned = edges_named(road, {"Avenida 4"})
    G = restrict(road, banned)
    for s, t, *pois in queries(road, count=15):
        for fn in (m_steiner, m_plus, b1_concat, ref_path):
            out = fn(road, s, t, pois, forbidden=banned)
            if out["route"] is None:
                assert out["text"] == NO_ROUTE
                continue
            assert is_valid_route(G, out["route"], s, t, pois)
            assert not set(zip(out["route"], out["route"][1:])) & banned
            assert not set(out["edges"]) & banned


def test_infeasible_constraints_are_reported_not_invented(road):
    s, t = 0, 40
    cut = {e for e in road.w if e[1] == t}  # nadie puede entrar al destino
    assert not feasible_pairs(restrict(road, cut), s, t, [])
    assert optimal_route(road, s, t, [], forbidden=cut) == (float("inf"), None)
    for fn in (m_steiner, m_plus, b1_concat, ref_path):
        out = fn(road, s, t, [], forbidden=cut)
        assert out["route"] is None and out["text"] == NO_ROUTE


def test_m_plus_reaches_optimal_cost(road):
    """Mejora L2: con R* dentro del subgrafo, Held–Karp sobre D_H encuentra el óptimo (ρ = 1)."""
    for s, t, *pois in queries(road):
        out = m_plus(road, s, t, pois)
        assert route_cost(road, out["route"]) == pytest.approx(optimal_cost(road, s, t, pois))


def test_m_never_beats_optimal(road):
    for s, t, *pois in queries(road):
        out = m_steiner(road, s, t, pois)
        assert route_cost(road, out["route"]) >= optimal_cost(road, s, t, pois) - 1e-9


def test_edge_cases(road):
    # k = 0
    out = m_steiner(road, 0, 80, [])
    assert is_valid_route(road, out["route"], 0, 80, [])
    # POI repetidos o iguales a s / t
    assert normalize_query(0, 80, [5, 5, 0, 80, 7]) == [5, 7]
    out = m_steiner(road, 0, 80, [5, 5, 0, 80, 7])
    assert is_valid_route(road, out["route"], 0, 80, [5, 7])
    # origen = destino sin POI
    assert m_steiner(road, 3, 3, [])["route"] == [3]
    assert optimal_route(road, 3, 3, []) == (0.0, [3])
    # origen = destino con POI (ir y volver)
    out = m_plus(road, 3, 3, [50, 70])
    assert is_valid_route(road, out["route"], 3, 3, [50, 70])
    assert route_cost(road, out["route"]) == pytest.approx(optimal_cost(road, 3, 3, [50, 70]))


def test_tiny_budget_is_flagged_not_violated(road):
    out = m_steiner(road, 0, 80, [10, 44], budget=1)
    assert out["fits"] is False and is_valid_route(road, out["route"], 0, 80, [10, 44])


def test_algorithmic_decisions_are_reproducible(road):
    """Mismas entradas -> mismo árbol, misma H, mismo orden, mismo texto."""
    for s, t, *pois in queries(road, count=10):
        a, b = m_plus(road, s, t, pois), m_plus(road, s, t, pois)
        assert a["tree"] == b["tree"] and a["edges"] == b["edges"]
        assert a["route"] == b["route"] and a["text"] == b["text"]
