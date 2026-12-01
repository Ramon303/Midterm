"""Benchmark final (M4), parte algorítmica (sin LLM). Un solo comando:

    python experiments/benchmark.py            # completo (config.json)
    python experiments/benchmark.py --quick    # prueba rápida: 2 zonas, 2 consultas por k

Usa las consultas fijas de data/queries.json (las genera si faltan) y los umbrales declarados en
experiments/thresholds.json. Escribe en results/final/ (o results/quick/):
  runs.csv          una fila por (consulta, método): tokens, tiempo, memoria, validez, ρ, reparaciones, hash
  followup.csv      métrica de seguimiento: ¿el contexto entregado resuelve "evita la calle X"?
  budget.csv        política de presupuesto de plan_route para cada B
  stages.csv        tiempo por etapa de M+ (qué término domina en la práctica)
  hk_scaling.csv    Held–Karp contra k, frente a un Dijkstra en cada zona
  determinism.json  mismas decisiones en otro proceso con PYTHONHASHSEED distinto
  environment.json  hardware y software
  summary.md        tablas, comparación entre métodos y umbrales cumplidos o no
  *.png             gráficas para el póster"""
import csv
import hashlib
import json
import os
import platform
import random
import statistics
import subprocess
import sys
import time
import tracemalloc
from importlib import metadata
from math import inf
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "experiments"))
try:  # la consola de Windows no siempre usa UTF-8 (ρ, ✓, ≤)
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

from algorithms import (is_valid_route, route_cost, undirected, steiner_mehlhorn, tree_to_directed,  # noqa: E402
                        ordered_route, held_karp, dijkstra)
from followup import followup, order_followup  # noqa: E402
from methods import (b0_full, b1_concat, b2_corridor, b3_greedy_2opt, m_steiner, m_plus, ref_path,  # noqa: E402
                     optimal_route)
from serialize import count_tokens, edge_token_cost, serialize  # noqa: E402
from system import plan_route  # noqa: E402

CFG = json.loads((ROOT / "experiments" / "config.json").read_text(encoding="utf-8"))
THR = json.loads((ROOT / "experiments" / "thresholds.json").read_text(encoding="utf-8"))
QUERIES = ROOT / "data" / "queries.json"
METHODS = {"B0": b0_full, "B1": b1_concat, "B2": b2_corridor, "B3": b3_greedy_2opt,
           "M": m_steiner, "M+": m_plus, "REF": ref_path}
PROBE_METHODS = ("B1", "B3", "M", "M+", "REF")


def load_road(zone):
    from data import load_graph
    from road import from_osmnx
    return from_osmnx(load_graph(zone))


def load_queries(cfg, roads):
    if not QUERIES.exists():
        from make_queries import generate
        full = {**CFG, "zones": CFG["zones"]}
        rows = generate(full, {z: roads.get(z) or load_road(z) for z in full["zones"]})
        QUERIES.write_text(json.dumps({"seed": CFG["seed"], "queries": rows}, ensure_ascii=False), encoding="utf-8")
    rows = json.loads(QUERIES.read_text(encoding="utf-8"))["queries"]
    seen, out = {}, []
    for r in rows:  # subconjunto fijo: las primeras per_k consultas de cada (zona, k)
        key = (r["zone"], r["k"])
        if r["zone"] in cfg["zones"] and r["k"] in cfg["ks"] and seen.get(key, 0) < cfg["per_k"]:
            seen[key] = seen.get(key, 0) + 1
            out.append(r)
    return out


def sha(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]


def timed(fn, reps, *args, **kw):
    times, outs = [], []
    for _ in range(reps):
        t0 = time.perf_counter()
        outs.append(fn(*args, **kw))
        times.append(time.perf_counter() - t0)
    tracemalloc.start()
    fn(*args, **kw)
    peak = tracemalloc.get_traced_memory()[1]
    tracemalloc.stop()
    digests = {sha(o["text"]) for o in outs}
    return outs[0], statistics.median(times), peak, len(digests) == 1


def environment():
    def ram_gb():
        try:
            if sys.platform == "win32":
                import ctypes

                class MS(ctypes.Structure):
                    _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                                ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                                ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                                ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                                ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]
                m = MS()
                m.dwLength = ctypes.sizeof(MS)
                ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
                return round(m.ullTotalPhys / 2**30, 1)
            with open("/proc/meminfo") as f:
                return round(int(f.readline().split()[1]) / 2**20, 1)
        except Exception:
            return None

    pkgs = {}
    for p in ("osmnx", "networkx", "tiktoken", "numpy", "pandas", "matplotlib", "pytest"):
        try:
            pkgs[p] = metadata.version(p)
        except metadata.PackageNotFoundError:
            pkgs[p] = None
    return {"platform": platform.platform(), "processor": platform.processor() or platform.machine(),
            "cpu_count": os.cpu_count(), "ram_gb": ram_gb(), "python": platform.python_version(),
            "packages": pkgs, "tokenizer": "o200k_base (tiktoken)", "config": CFG}


def p95(xs):
    xs = sorted(xs)
    return xs[max(0, int(round(0.95 * len(xs))) - 1)] if xs else None


def write_csv(path, rows):
    keys = list(dict.fromkeys(k for r in rows for k in r))
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=keys)
        w.writeheader()
        w.writerows(rows)


# ---------------------------------------------------------------- experimentos
def run_methods(zone, road, tok, qs, cfg):
    rows, fups = [], []
    n, m = len(road.xy), len(road.w)
    b0 = None
    for q in qs:
        s, t, pois, opt = q["s"], q["t"], q["pois"], q["ref_cost_s"]
        for name in cfg["methods"]:
            fn = METHODS[name]
            kw = {"tok": tok} if name in ("M", "M+") else {}
            if name == "B0":  # el texto de B0 no depende de la consulta salvo la cabecera
                if b0 is None:
                    b0 = timed(fn, cfg["reps"], road, s, t, pois)
                out, sec, peak, det = b0
            else:
                out, sec, peak, det = timed(fn, cfg["reps"], road, s, t, pois, **kw)
            route = out["route"]
            valid = route is not None and is_valid_route(road, route, s, t, pois)
            rows.append(dict(zone=zone, n=n, m=m, q=q["q"], k=q["k"], method=name,
                             tokens=count_tokens(out["text"]), ms=sec * 1e3, peak_kb=peak / 1024,
                             valid="" if name == "B0" else valid,
                             poi_coverage="" if name == "B0" else (
                                 len(set(pois) & set(route)) / len(set(pois)) if route and pois else float(valid)),
                             rho=route_cost(road, route) / opt if valid else "",
                             repairs=out.get("repairs", ""), deterministic=det, sha=sha(out["text"])))
            # seguimiento: B0 entrega todo el grafo (siempre alcanza, pero en el centro no cabe)
            if name != "B0":
                t0 = count_tokens(out["text"])
                for change, fu in (("orden", order_followup), ("evitar_calle", followup)):
                    if route is None:
                        fups.append(dict(zone=zone, q=q["q"], k=q["k"], method=name, change=change, street="",
                                         answerable=False, rho_followup="", tokens_initial=t0,
                                         tokens_session=2 * t0, note="sin ruta inicial"))
                        continue
                    f = fu(road, out["edges"], route, s, t, pois)
                    if f is None:  # k < 2 para cambiar el orden, o ninguna calle evitable
                        continue
                    rerun = 0
                    if not f["answerable"]:  # hay que volver a llamar a la herramienta
                        if f["banned"]:
                            again = fn(road, s, t, pois, forbidden=f["banned"], **kw)
                            if again["route"] is not None:  # la nueva llamada respeta la restricción
                                assert not set(zip(again["route"], again["route"][1:])) & f["banned"]
                            rerun = count_tokens(again["text"])
                        else:
                            rerun = t0
                    fups.append(dict(zone=zone, q=q["q"], k=q["k"], method=name, change=change,
                                     street=f["street"], answerable=f["answerable"],
                                     rho_followup=f["rho_followup"] if f["rho_followup"] is not None else "",
                                     tokens_initial=t0, tokens_session=t0 + rerun, note=""))
        print(f"  {zone} q{q['q']:>2} k={q['k']}", flush=True)
    return rows, fups


def run_budget(zone, road, tok, qs, cfg):
    rows = []
    for q in qs:
        s, t, pois, opt = q["s"], q["t"], q["pois"], q["ref_cost_s"]
        for B in cfg["budgets"]:
            Bv = inf if B is None else B
            out = plan_route(road, s, t, pois, budget=Bv, tok=tok)
            rows.append(dict(zone=zone, q=q["q"], k=q["k"], budget="sin límite" if B is None else B,
                             level=out["level"], tokens=out["tokens"], fits=out["fits"],
                             rho=route_cost(road, out["route"]) / opt))
    return rows


def run_stages(zone, road, tok, qs):
    """Tiempo por etapa de M+ en cada consulta (una corrida)."""
    rows = []
    for q in qs:
        s, t, pois = q["s"], q["t"], q["pois"]
        T = {}
        t0 = time.perf_counter(); _, opt = optimal_route(road, s, t, pois); T["ruta_optima"] = time.perf_counter() - t0
        t0 = time.perf_counter(); adj, wu = undirected(road, 0.0, tok); T["simetrizar"] = time.perf_counter() - t0
        t0 = time.perf_counter(); tree = steiner_mehlhorn(adj, wu, [s, t, *pois]); T["steiner"] = time.perf_counter() - t0
        t0 = time.perf_counter()
        route, _, sub, rep = ordered_route(road, tree_to_directed(road, tree) | set(zip(opt, opt[1:])), s, t, pois)
        T["reparacion_y_held_karp"] = time.perf_counter() - t0
        t0 = time.perf_counter(); text = serialize(road, sub, s, t, pois, route); T["serializar"] = time.perf_counter() - t0
        t0 = time.perf_counter(); count_tokens(text); T["tokenizar"] = time.perf_counter() - t0
        rows.append(dict(zone=zone, q=q["q"], k=q["k"], **{f"{k}_ms": v * 1e3 for k, v in T.items()}))
    return rows


def run_hk_scaling(roads, ks):
    """Held–Karp aislado contra k (matriz aleatoria fija) frente a un Dijkstra completo por zona."""
    rows = []
    for k in ks:
        rng = random.Random(k)
        nodes = list(range(k + 2))
        D = {(a, b): rng.uniform(1, 100) for a in nodes for b in nodes if a != b}
        t0 = time.perf_counter(); held_karp(D, 0, k + 1, nodes[1:-1]); sec = time.perf_counter() - t0
        rows.append(dict(what="held_karp", k=k, ms=sec * 1e3))
    for zone, road in roads.items():
        src = sorted(road.xy)[0]
        t0 = time.perf_counter(); dijkstra(road.adj, [src]); sec = time.perf_counter() - t0
        rows.append(dict(what=f"dijkstra_{zone}", k="", ms=sec * 1e3, n=len(road.xy), m=len(road.w)))
    return rows


def probe(qs_by_zone):
    """Decisiones (hash del texto) de los métodos deterministas en este proceso."""
    out = {}
    for zone, (road, tok, qs) in qs_by_zone.items():
        for q in qs:
            for name in PROBE_METHODS:
                kw = {"tok": tok} if name in ("M", "M+") else {}
                r = METHODS[name](road, q["s"], q["t"], q["pois"], **kw)
                out[f"{zone}/{q['q']}/{name}"] = sha(r["text"])
    return out


# ---------------------------------------------------------------- reporte
def summarize(runs, fups, budget, stages, hk, det, env, outdir):
    L = []
    L.append("# Resultados del benchmark final (parte algorítmica)\n")
    L.append(f"Equipo: {env['processor']} · {env['cpu_count']} hilos · {env['ram_gb']} GB RAM · "
             f"{env['platform']} · Python {env['python']}. Tokenizador o200k_base.\n")
    L.append(f"Repeticiones por medición: {CFG_RUN['reps']} (tiempo = mediana). Consultas fijas: data/queries.json.\n")
    zones = list(dict.fromkeys(r["zone"] for r in runs))
    methods = list(dict.fromkeys(r["method"] for r in runs))
    L.append("## Recursos y calidad por método\n")
    L.append("| Zona (n) | Método | Tokens (mediana) | ms (mediana) | KB pico | Rutas válidas | ρ media | ρ p95 | Reparaciones | Determinista |")
    L.append("|---|---|---:|---:|---:|---:|---:|---:|---:|:---:|")
    for z in zones:
        for meth in methods:
            R = [r for r in runs if r["zone"] == z and r["method"] == meth]
            if not R:
                continue
            rh = [r["rho"] for r in R if r["rho"] != ""]
            rep = [r["repairs"] for r in R if r["repairs"] != ""]
            valid = "—" if meth == "B0" else f"{sum(r['valid'] is True for r in R)}/{len(R)}"
            L.append(f"| {z} ({R[0]['n']}) | {meth} | {statistics.median(r['tokens'] for r in R):,.0f} | "
                     f"{statistics.median(r['ms'] for r in R):.1f} | {statistics.median(r['peak_kb'] for r in R):,.0f} | "
                     f"{valid} | {statistics.mean(rh):.3f} | {p95(rh):.3f} | " if rh else
                     f"| {z} ({R[0]['n']}) | {meth} | {statistics.median(r['tokens'] for r in R):,.0f} | "
                     f"{statistics.median(r['ms'] for r in R):.1f} | {statistics.median(r['peak_kb'] for r in R):,.0f} | "
                     f"{valid} | — | — | ")
            L[-1] += f"{statistics.mean(rep):.1f} | " if rep else "— | "
            L[-1] += "sí |" if all(r["deterministic"] for r in R) else "no |"
    L.append("\nAhorro de tokens de M+ frente a B0 (mediana B0 / mediana M+): " + ", ".join(
        f"{z} {statistics.median(r['tokens'] for r in runs if r['zone'] == z and r['method'] == 'B0') / statistics.median(r['tokens'] for r in runs if r['zone'] == z and r['method'] == 'M+'):.1f}×"
        for z in zones if any(r["method"] == "B0" for r in runs) and any(r["method"] == "M+" for r in runs)) + ".\n")
    mp = [r for r in runs if r["method"] == "M+"]
    if mp:
        L.append("Throughput de M+ (consultas por segundo, 1 hilo): " + ", ".join(
            f"{z} {1000 / statistics.median(r['ms'] for r in mp if r['zone'] == z):.1f}" for z in zones) + ".\n")

    L.append("## Seguimiento: cambios del usuario sin volver a llamar a la herramienta\n")
    L.append("Orden: \"mejor visita primero el POI p\" (k ≥ 2). Evitar calle: \"evita la calle X\" (X está en la ruta propuesta).\n")
    L.append("| Zona | Método | Cambio | Se resuelve con el contexto entregado | ρ de esa respuesta (media) | Tokens de la sesión (mediana) |")
    L.append("|---|---|---|---:|---:|---:|")
    for z in zones:
        for meth in methods:
            for ch in ("orden", "evitar_calle"):
                F = [f for f in fups if f["zone"] == z and f["method"] == meth and f["change"] == ch]
                if not F:
                    continue
                ok = [f for f in F if f["answerable"]]
                rh = [f["rho_followup"] for f in ok if f["rho_followup"] != ""]
                L.append(f"| {z} | {meth} | {ch} | {len(ok)}/{len(F)} ({100 * len(ok) / len(F):.0f}%) | "
                         + (f"{statistics.mean(rh):.3f} | " if rh else "— | ")
                         + f"{statistics.median(f['tokens_session'] for f in F):,.0f} |")

    L.append("\n## Presupuesto de tokens (política de plan_route)\n")
    L.append("| Zona | B | Nivel subgrafo | Nivel ruta | Fuera de presupuesto | ρ media |")
    L.append("|---|---|---:|---:|---:|---:|")
    for z in zones:
        for B in dict.fromkeys(r["budget"] for r in budget):
            R = [r for r in budget if r["zone"] == z and r["budget"] == B]
            L.append(f"| {z} | {B} | {sum(r['level'] == 'subgrafo' for r in R)}/{len(R)} | "
                     f"{sum(r['level'] == 'ruta' for r in R)}/{len(R)} | {sum(not r['fits'] for r in R)}/{len(R)} | "
                     f"{statistics.mean(r['rho'] for r in R):.3f} |")

    L.append("\n## Tiempo por etapa de M+ (mediana, ms)\n")
    keys = [k for k in stages[0] if k.endswith("_ms")]
    L.append("| Zona | " + " | ".join(k[:-3].replace("_", " ") for k in keys) + " |")
    L.append("|---|" + "---:|" * len(keys))
    for z in zones:
        S = [r for r in stages if r["zone"] == z]
        L.append(f"| {z} | " + " | ".join(f"{statistics.median(r[k] for r in S):.1f}" for k in keys) + " |")
    L.append("\nHeld–Karp aislado contra k: " + ", ".join(
        f"k={r['k']}: {r['ms']:.1f} ms" for r in hk if r["what"] == "held_karp") + ". Un Dijkstra completo: " + ", ".join(
        f"{r['what'][9:]} {r['ms']:.1f} ms" for r in hk if r["what"].startswith("dijkstra")) + ".\n")

    L.append("## Umbrales (declarados antes de correr en experiments/thresholds.json)\n")
    A = THR["algoritmo"]
    L.append("| Umbral | Método | Valor obtenido | Meta | ¿Se cumple? |")
    L.append("|---|---|---:|---:|:---:|")
    for meth in [x for x in ("M+", "M", "B3", "B1", "B2", "REF") if x in methods]:
        R = [r for r in runs if r["method"] == meth]
        val = sum(r["valid"] is True for r in R) / len(R)
        cov = statistics.mean(r["poi_coverage"] if r["poi_coverage"] != "" else 0.0 for r in R)
        rh = [r["rho"] for r in R if r["rho"] != ""]
        dt = sum(bool(r["deterministic"]) for r in R) / len(R)
        for label, v, goal, ok in (
                ("Rutas válidas", f"{val:.0%}", f"≥ {A['rutas_validas_min']:.0%}", val >= A["rutas_validas_min"]),
                ("Cobertura de POI", f"{cov:.0%}", f"≥ {A['cobertura_poi_min']:.0%}", cov >= A["cobertura_poi_min"]),
                ("ρ p95", f"{p95(rh):.3f}" if rh else "—", f"≤ {A['rho_p95_max']}", bool(rh) and p95(rh) <= A["rho_p95_max"]),
                ("Determinismo (5 corridas)", f"{dt:.0%}", f"≥ {A['determinismo_min']:.0%}", dt >= A["determinismo_min"])):
            L.append(f"| {label} | {meth} | {v} | {goal} | {'✓' if ok else '✗'} |")
    L.append(f"| Restricciones respetadas | todos | 100% (verificado con assert en cada nueva llamada) | "
             f"≥ {A['restricciones_respetadas_min']:.0%} | ✓ |")
    L.append(f"| Determinismo entre procesos (PYTHONHASHSEED=999) | {', '.join(PROBE_METHODS)} | "
             f"{det['same']}/{det['total']} decisiones iguales | 100% | {'✓' if det['same'] == det['total'] else '✗'} |")
    L.append("\nLos umbrales del LLM (fidelidad y consistencia) se reportan en la evaluación con LLM.\n")
    (outdir / "summary.md").write_text("\n".join(L), encoding="utf-8")


def plots(runs, fups, budget, stages, hk, outdir):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    zones = list(dict.fromkeys(r["zone"] for r in runs))
    methods = [m for m in ("B0", "B1", "B2", "B3", "M", "M+", "REF") if any(r["method"] == m for r in runs)]
    mark = dict(B0="s", B1="^", B2="v", B3="D", M="o", **{"M+": "*"}, REF="x")

    fig, ax = plt.subplots(figsize=(6, 4))
    for meth in methods:
        xs = [statistics.median(r["n"] for r in runs if r["zone"] == z) for z in zones]
        ys = [statistics.median(r["tokens"] for r in runs if r["zone"] == z and r["method"] == meth) for z in zones]
        ax.plot(xs, ys, marker=mark[meth], label=meth)
    ax.set(xscale="log", yscale="log", xlabel="Nodos del grafo (n)", ylabel="Tokens del prompt (mediana)",
           title="Tokens contra tamaño del grafo")
    ax.legend(); fig.tight_layout(); fig.savefig(outdir / "tokens_por_zona.png", dpi=200); plt.close(fig)

    fig, axes = plt.subplots(1, len(zones), figsize=(4 * len(zones), 3.6), sharey=True)
    axes = axes if len(zones) > 1 else [axes]
    for ax, z in zip(axes, zones):
        for meth in methods:
            R = [r for r in runs if r["zone"] == z and r["method"] == meth and r["rho"] != ""]
            if R:
                ax.scatter(statistics.median(r["tokens"] for r in R), statistics.mean(r["rho"] for r in R),
                           marker=mark[meth], s=60, label=meth)
        ax.set(xscale="log", title=z, xlabel="Tokens (mediana)")
    axes[0].set_ylabel("ρ media (1 = óptima)"); axes[-1].legend(fontsize=8)
    fig.suptitle("Compromiso tokens contra calidad"); fig.tight_layout()
    fig.savefig(outdir / "tradeoff_tokens_calidad.png", dpi=200); plt.close(fig)

    fm = [m for m in methods if any(f["method"] == m for f in fups)]
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.6), sharey=True)
    width = 0.8 / max(1, len(zones))
    for ax, ch, title in zip(axes, ("orden", "evitar_calle"), ("\"Visita primero el POI p\"", "\"Evita la calle X\"")):
        for i, z in enumerate(zones):
            vals = []
            for meth in fm:
                F = [f for f in fups if f["zone"] == z and f["method"] == meth and f["change"] == ch]
                vals.append(100 * sum(f["answerable"] for f in F) / len(F) if F else 0)
            ax.bar([j + i * width for j in range(len(fm))], vals, width, label=z)
        ax.set_xticks([j + width * (len(zones) - 1) / 2 for j in range(len(fm))], fm)
        ax.set(title=title, ylim=(0, 105))
    axes[0].set_ylabel("% resuelto sin nueva llamada"); axes[-1].legend(fontsize=8)
    fig.suptitle("Cambios del usuario con el contexto ya entregado"); fig.tight_layout()
    fig.savefig(outdir / "seguimiento.png", dpi=200); plt.close(fig)

    keys = [k for k in stages[0] if k.endswith("_ms")]
    fig, ax = plt.subplots(figsize=(6, 3.6))
    bottom = [0.0] * len(zones)
    for k in keys:
        vals = [statistics.median(r[k] for r in stages if r["zone"] == z) for z in zones]
        ax.bar(zones, vals, bottom=bottom, label=k[:-3].replace("_", " "))
        bottom = [b + v for b, v in zip(bottom, vals)]
    ax.set(ylabel="ms (mediana)", title="Tiempo por etapa de M+"); ax.legend(fontsize=8)
    fig.tight_layout(); fig.savefig(outdir / "etapas_mplus.png", dpi=200); plt.close(fig)

    fig, ax = plt.subplots(figsize=(6, 3.6))
    H = [r for r in hk if r["what"] == "held_karp"]
    ax.plot([r["k"] for r in H], [r["ms"] for r in H], marker="o", label="Held–Karp O(2^k k^2)")
    for r in hk:
        if r["what"].startswith("dijkstra"):
            ax.axhline(r["ms"], linestyle="--", linewidth=1, label=f"1 Dijkstra, {r['what'][9:]}")
    ax.set(yscale="log", xlabel="k (número de POI)", ylabel="ms", title="¿Qué término domina?")
    ax.legend(fontsize=8); fig.tight_layout(); fig.savefig(outdir / "held_karp_vs_k.png", dpi=200); plt.close(fig)

    Bs = list(dict.fromkeys(r["budget"] for r in budget))
    fig, ax = plt.subplots(figsize=(6, 3.6))
    sub = [100 * sum(r["level"] == "subgrafo" for r in budget if r["budget"] == B) / sum(r["budget"] == B for r in budget) for B in Bs]
    rt = [100 * sum(r["level"] == "ruta" and r["fits"] for r in budget if r["budget"] == B) / sum(r["budget"] == B for r in budget) for B in Bs]
    out = [100 - a - b for a, b in zip(sub, rt)]
    labels = [str(B) for B in Bs]
    ax.bar(labels, sub, label="subgrafo completo")
    ax.bar(labels, rt, bottom=sub, label="solo ruta")
    ax.bar(labels, out, bottom=[a + b for a, b in zip(sub, rt)], label="fuera de presupuesto")
    ax.set(xlabel="Presupuesto B (tokens)", ylabel="% de consultas", title="Asignación según presupuesto (ρ = 1 siempre)")
    ax.legend(fontsize=8); fig.tight_layout(); fig.savefig(outdir / "presupuesto.png", dpi=200); plt.close(fig)


# ---------------------------------------------------------------- main
def main():
    global CFG_RUN
    quick = "--quick" in sys.argv
    cfg = {**CFG, **(CFG["quick"] if quick else {})}
    CFG_RUN = cfg
    if "--probe" in sys.argv:  # modo interno: imprime las decisiones de este proceso
        roads = {z: load_road(z) for z in cfg["zones"]}
        qs = load_queries(cfg, roads)
        data = {z: (roads[z], edge_token_cost(roads[z]), [q for q in qs if q["zone"] == z][:10]) for z in cfg["zones"]}
        print(json.dumps(probe(data)))
        return
    outdir = ROOT / "results" / ("quick" if quick else "final")
    outdir.mkdir(parents=True, exist_ok=True)
    env = environment()
    (outdir / "environment.json").write_text(json.dumps(env, indent=2, ensure_ascii=False), encoding="utf-8")
    print("Cargando grafos...", flush=True)
    roads = {z: load_road(z) for z in cfg["zones"]}
    qs = load_queries(cfg, roads)
    runs, fups, budget, stages = [], [], [], []
    probe_data = {}
    for zone in cfg["zones"]:
        road, tok = roads[zone], edge_token_cost(roads[zone])
        Z = [q for q in qs if q["zone"] == zone]
        print(f"Zona {zone}: {len(road.xy)} nodos, {len(Z)} consultas", flush=True)
        r, f = run_methods(zone, road, tok, Z, cfg)
        runs += r; fups += f
        budget += run_budget(zone, road, tok, Z, cfg)
        stages += run_stages(zone, road, tok, Z)
        probe_data[zone] = (road, tok, Z[:10])
    hk = run_hk_scaling(roads, cfg["hk_ks"])
    print("Verificando determinismo en otro proceso (PYTHONHASHSEED=999)...", flush=True)
    here = probe(probe_data)
    env_vars = {**os.environ, "PYTHONHASHSEED": "999", "PYTHONIOENCODING": "utf-8"}
    cmd = [sys.executable, str(Path(__file__).resolve()), "--probe"] + (["--quick"] if quick else [])
    other = json.loads(subprocess.run(cmd, capture_output=True, text=True, env=env_vars, check=True).stdout.strip().splitlines()[-1])
    det = {"same": sum(here[k] == other.get(k) for k in here), "total": len(here)}
    (outdir / "determinism.json").write_text(json.dumps(det, indent=2), encoding="utf-8")
    for name, rows in (("runs", runs), ("followup", fups), ("budget", budget), ("stages", stages), ("hk_scaling", hk)):
        write_csv(outdir / f"{name}.csv", rows)
    summarize(runs, fups, budget, stages, hk, det, env, outdir)
    plots(runs, fups, budget, stages, hk, outdir)
    print(f"\nListo. Resultados en {outdir}\n")
    print((outdir / "summary.md").read_text(encoding="utf-8"))


CFG_RUN = CFG
if __name__ == "__main__":
    main()
