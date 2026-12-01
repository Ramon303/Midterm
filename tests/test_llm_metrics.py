"""Pruebas de las métricas del LLM (no requieren Ollama)."""
from llm_metrics import norm, collapse, parse_answer, fidelity, invented, agreement, streets_in_text, street_sequence
from test_m2 import city


def test_norm_and_collapse():
    assert norm("  Av. Eugenio   GARZA Sáda ") == "av. eugenio garza sada"
    assert collapse(["a", "a", "b", "a"]) == ["a", "b", "a"]


def test_parse_answer():
    seq, ok = parse_answer('{"calles": ["Av. Juárez", "av. juarez", "Calle 5"], "instrucciones": "..."}')
    assert ok and seq == ["av. juarez", "calle 5"]
    assert parse_answer("esto no es json") == ([], False)
    assert parse_answer('{"calles": "Juárez"}') == ([], False)


def test_fidelity_and_invented():
    text = "O=0 D=1 P=2\nruta:0>3>1\nAv. Juárez|0>3|40\nCalle 5|3<>1|20"
    assert streets_in_text(text) == {"av. juarez", "calle 5"}
    assert fidelity(["av. juarez", "calle 5"], ["av. juarez", "calle 5"]) == (True, 1.0)
    exact, sim = fidelity(["av. juarez"], ["av. juarez", "calle 5"])
    assert not exact and 0 < sim < 1
    assert invented(["av. juarez", "calle inventada"], text) == ["calle inventada"]


def test_agreement():
    assert agreement([["a"], ["a"], ["a"]]) == 1.0
    assert agreement([["a"], ["b"]]) == 0.0
    assert agreement([["a"]]) == 1.0


def test_street_sequence_follows_route():
    road = city()
    route = [0, 1, 2, 11]  # Calle 0 (horizontal) y luego Avenida 2 (vertical)
    assert street_sequence(road, route) == ["calle 0", "avenida 2"]


def test_named_drops_unnamed_segments():
    from llm_metrics import named
    seq = ["buenos aires", "sin nombre (residential)", "buenos aires", "habana"]
    assert named(seq) == ["buenos aires", "habana"]
