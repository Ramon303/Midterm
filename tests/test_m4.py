"""Pruebas del sistema final (M4): clásico B3, política de presupuesto y métrica de seguimiento."""
import itertools
import random

import pytest

from algorithms import nearest_neighbor_order, two_opt, path_cost, is_valid_route, route_cost, edges_named
from followup import followup
from methods import b3_greedy_2opt, ref_path, b0_full, m_plus, optimal_cost
from system import plan_route
from test_m2 import city, queries


@pytest.fixture(scope="module")
def road():
    return city()


def test_two_opt_never_worse_than_greedy_and_never_beats_exact():
    rng = random.Random(5)
    for k in range(1, 7):
        nodes = list(range(k + 2))
        D = {(a, b): rng.uniform(1, 50) for a in nodes for b in nodes if a != b}
        s, t, mids = 0, k + 1, nodes[1:-1]
        nn = nearest_neighbor_order(D, s, t, mids)
        c2, o2 = two_opt(D, nn)
        best = min(path_cost(D, (s, *p, t)) for p in itertools.permutations(mids))
        assert sorted(o2[1:-1]) == sorted(mids) and o2[0] == s and o2[-1] == t
        assert c2 <= path_cost(D, nn) + 1e-9
        assert c2 >= best - 1e-9


def test_b3_route_is_valid_and_not_better_than_optimal(road):
    for s, t, *pois in queries(road):
        out = b3_greedy_2opt(road, s, t, pois)
        assert is_valid_route(road, out["route"], s, t, pois)
        assert route_cost(road, out["route"]) >= optimal_cost(road, s, t, pois) - 1e-9


def test_budget_policy_degrades_context_never_quality(road):
    for s, t, *pois in queries(road, count=10):
        opt = optimal_cost(road, s, t, pois)
        full = plan_route(road, s, t, pois)
        assert full["level"] == "subgrafo" and full["fits"]
        for B in (full["tokens"], full["tokens"] - 1, 1):
            out = plan_route(road, s, t, pois, budget=B)
            assert route_cost(road, out["route"]) == pytest.approx(opt)  # ρ = 1 con cualquier presupuesto
            assert out["level"] == ("subgrafo" if B >= full["tokens"] else "ruta")
            assert out["fits"] == (out["tokens"] <= B)


def test_followup_route_only_cannot_absorb_a_change(road):
    """Con solo la ruta, prohibir una de sus calles la corta: hay que volver a llamar a la herramienta."""
    for s, t, *pois in queries(road, count=10):
        out = ref_path(road, s, t, pois)
        f = followup(road, out["edges"], out["route"], s, t, pois)
        if f is not None:
            assert f["answerable"] is False


def test_followup_full_graph_always_answers_optimally(road):
    for s, t, *pois in queries(road, count=10):
        route = ref_path(road, s, t, pois)["route"]
        f = followup(road, b0_full(road, s, t, pois)["edges"], route, s, t, pois)
        if f is not None:
            assert f["answerable"] and f["rho_followup"] == pytest.approx(1.0)


def test_followup_answer_avoids_the_street(road):
    for s, t, *pois in queries(road, count=10):
        out = m_plus(road, s, t, pois)
        f = followup(road, out["edges"], out["route"], s, t, pois)
        if f is not None and f["answerable"]:
            assert f["rho_followup"] >= 1 - 1e-9
            assert f["banned"] == edges_named(road, {f["street"]})


def test_any_visit_order_is_answerable_inside_m_plus(road):
    """Propiedad de la fase 1: H tiene camino para todo par (a, b) de {s} ∪ P hacia P ∪ {t}, así que
    cambiar el orden de visita nunca requiere otra llamada. Con solo la ruta (REF) no se garantiza."""
    from followup import order_followup
    for s, t, *pois in queries(road, count=15):
        if len(set(pois) - {s, t}) < 2:
            continue
        out = m_plus(road, s, t, pois)
        f = order_followup(road, out["edges"], out["route"], s, t, pois)
        assert f["answerable"] and f["rho_followup"] >= 1 - 1e-9
