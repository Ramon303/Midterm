"""Genera las consultas fijas de evaluación y sus respuestas de referencia verificables.
Mismas 150 consultas del M1 (semilla 2038): 3 zonas × k ∈ {1,2,3,4,6} × 10.
Salida: data/queries.json. Uso: python experiments/make_queries.py"""
import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from data import load_graph  # noqa: E402
from methods import optimal_route  # noqa: E402
from road import from_osmnx  # noqa: E402

OUT = ROOT / "data" / "queries.json"


def generate(cfg, roads=None):
    rows = []
    for zone in cfg["zones"]:
        road = roads[zone] if roads else from_osmnx(load_graph(zone))
        rng = random.Random(f"{cfg['seed']}-{zone}")
        nodes = sorted(road.xy)
        q = 0
        for k in cfg["ks"]:
            for _ in range(cfg["per_k"]):
                s, t, *pois = rng.sample(nodes, k + 2)
                cost, route = optimal_route(road, s, t, pois)
                rows.append({"zone": zone, "q": q, "k": k, "s": s, "t": t, "pois": pois,
                             "ref_cost_s": round(cost, 6), "ref_route": route})
                q += 1
    return rows


if __name__ == "__main__":
    cfg = json.loads((ROOT / "experiments" / "config.json").read_text(encoding="utf-8"))
    rows = generate(cfg)
    OUT.write_text(json.dumps({"seed": cfg["seed"], "queries": rows}, ensure_ascii=False), encoding="utf-8")
    print(f"{len(rows)} consultas -> {OUT}")
