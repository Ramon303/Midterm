"""Evaluación con LLM (M4): fidelidad, consumo, latencia y consistencia, en condiciones controladas.

    python experiments/llm_eval.py --quick   # prueba: 1 consulta por zona, 1 repetición (~2 min)
    python experiments/llm_eval.py           # completo (~1–2 h con una RTX 3050); se puede reanudar

Requiere Ollama corriendo con el modelo de config.json ("llm.model"). Para controlar las condiciones,
el texto de la herramienta se calcula en el mismo proceso (mismas consultas fijas, mismo texto para todas
las repeticiones); el recorrido de punta a punta por MCP está en experiments/mcp_demo.py.

Cada llamada se guarda en results/llm/calls.jsonl en cuanto termina: si se interrumpe, al volver a
correr se salta lo que ya está. Al final escribe results/llm/summary.md y gráficas."""
import hashlib
import json
import statistics
import sys
import time
from math import inf
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

from llm_metrics import street_sequence, parse_answer, fidelity, invented, agreement, named  # noqa: E402
from methods import b0_full, b1_concat, b3_greedy_2opt, ref_path  # noqa: E402
from serialize import count_tokens, edge_token_cost  # noqa: E402
from system import plan_route  # noqa: E402

CFG = json.loads((ROOT / "experiments" / "config.json").read_text(encoding="utf-8"))
L = CFG["llm"]
THR = json.loads((ROOT / "experiments" / "thresholds.json").read_text(encoding="utf-8"))
URL = L.get("url", "http://localhost:11434")

SYSTEM = (
    "Eres un asistente de navegación en Monterrey. Recibes la salida de la herramienta plan_route, un mapa "
    "compacto: 'O=a D=b P=c,d' son los ids del origen, el destino y los puntos a visitar; 'ruta:a>x>c>...' es "
    "la ruta recomendada (ids de nodos); 'calles_ruta:' (si aparece) es esa misma ruta en nombres de calle; "
    "cada línea 'Calle|a>b|segundos' es un tramo de esa calle de un solo sentido de a hacia b, y "
    "'Calle|a<>b|segundos' es de doble sentido. Usa SOLO calles que aparezcan en el texto. Responde SOLO con "
    "un JSON: {\"calles\": [nombres de calle en el orden en que se recorren, sin repetir consecutivas]}.")


def tool_text(method, road, tok, q):
    """Texto de la herramienta. 'M+ids' es M+ con el formato del piloto (ruta solo con ids, sin nombres)."""
    s, t, pois = q["s"], q["t"], q["pois"]
    if method in ("M+", "M+ids"):
        out = plan_route(road, s, t, pois, budget=inf, tok=tok)
        if method == "M+ids":
            from serialize import serialize
            return serialize(road, out["edges"], s, t, pois, out["route"], route_names=False), out["route"]
    else:
        out = {"B0": b0_full, "B1": b1_concat, "B3": b3_greedy_2opt, "REF": ref_path}[method](road, s, t, pois)
    return out["text"], out["route"]


def ask(text, temperature, seed, num_ctx):
    user = ("Llévame del origen al destino pasando por todos los puntos P. Si hay ruta recomendada, síguela. "
            "Dame solo la lista de calles.\n\n" + text)
    body = {"model": L["model"], "stream": False, "format": "json",
            "messages": [{"role": "system", "content": SYSTEM}, {"role": "user", "content": user}],
            "options": {"temperature": temperature, "top_p": L["top_p"], "seed": seed,
                        "num_ctx": num_ctx, "num_predict": L["num_predict"]}}
    t0 = time.perf_counter()
    r = requests.post(f"{URL}/api/chat", json=body, timeout=900)
    wall = time.perf_counter() - t0
    r.raise_for_status()
    d = r.json()
    return {"raw": d["message"]["content"], "in_tokens_model": d.get("prompt_eval_count"),
            "out_tokens": d.get("eval_count"), "latency_s": wall,
            "model_s": (d.get("total_duration") or 0) / 1e9, "load_s": (d.get("load_duration") or 0) / 1e9}


def model_info():
    try:
        tags = requests.get(f"{URL}/api/tags", timeout=10).json()["models"]
        m = next(x for x in tags if x["name"] == L["model"])
        ver = requests.get(f"{URL}/api/version", timeout=10).json().get("version")
        return {"model": m["name"], "digest": m["digest"], "size_gb": round(m["size"] / 1e9, 2),
                "quantization": m.get("details", {}).get("quantization_level"), "ollama_version": ver}
    except Exception as e:  # noqa: BLE001
        sys.exit(f"No pude hablar con Ollama en {URL} o no está el modelo {L['model']}: {e}")


def main():
    quick = "--quick" in sys.argv
    outdir = ROOT / "results" / ("llm_quick" if quick else "llm")
    outdir.mkdir(parents=True, exist_ok=True)
    info = model_info()
    (outdir / "model.json").write_text(json.dumps({**info, "sampling": {k: L[k] for k in (
        "temperatures", "reps", "top_p", "seeds_from", "num_predict", "num_ctx")}}, indent=2), encoding="utf-8")
    print(f"Modelo {info['model']} ({info['quantization']}, digest {info['digest'][:12]}), Ollama {info['ollama_version']}")

    from data import load_graph
    from road import from_osmnx
    qs = json.loads((ROOT / "data" / "queries.json").read_text(encoding="utf-8"))["queries"]
    per_k = 1
    zones = CFG["zones"]
    reps = {float(T): (1 if quick else n) for T, n in zip(L["temperatures"], L["reps"])}
    log = outdir / "calls.jsonl"
    done = set()
    if log.exists():
        for line in log.read_text(encoding="utf-8").splitlines():
            r = json.loads(line)
            done.add((r["zone"], r["q"], r["method"], r["temperature"], r["rep"]))
    for zone in zones:
        road = from_osmnx(load_graph(zone))
        tok = edge_token_cost(road)
        seen, Z = {}, []
        for q in qs:
            if q["zone"] == zone and seen.get(q["k"], 0) < per_k:
                seen[q["k"]] = seen.get(q["k"], 0) + 1
                Z.append(q)
        if quick:
            Z = Z[2:3]  # una consulta con k = 3
        methods = [m for m in L["methods"] if m != "B0" or zone in L["b0_zones"]]
        for q in Z:
            for method in methods:
                text, route = tool_text(method, road, tok, q)
                ref_seq = street_sequence(road, route if route else q["ref_route"])
                n_in = count_tokens(text)
                num_ctx = L["num_ctx"] if n_in < L["num_ctx"] - 1500 else L["num_ctx_large"]
                for T, n in reps.items():
                    if method == "B0":  # cada llamada con el grafo completo tarda ~1 min: menos repeticiones
                        n = min(n, dict(zip(map(float, L["temperatures"]), L.get("reps_b0", L["reps"])))[T])
                    for rep in range(n):
                        key = (zone, q["q"], method, T, rep)
                        if key in done:
                            continue
                        a = ask(text, T, L["seeds_from"] + rep, num_ctx)
                        seq, ok_json = parse_answer(a["raw"])
                        exact, sim = fidelity(seq, ref_seq)
                        exact_n, sim_n = fidelity(named(seq), named(ref_seq))
                        row = dict(zone=zone, q=q["q"], k=q["k"], method=method, temperature=T, rep=rep,
                                   in_tokens_o200k=n_in, in_tokens_model=a["in_tokens_model"],
                                   out_tokens=a["out_tokens"], latency_s=round(a["latency_s"], 3),
                                   model_s=round(a["model_s"], 3), load_s=round(a["load_s"], 3), num_ctx=num_ctx,
                                   json_ok=ok_json, exact=exact, similarity=round(sim, 4),
                                   exact_named=exact_n, similarity_named=round(sim_n, 4),
                                   invented=len(invented(seq, text)), n_streets_ref=len(ref_seq), n_named_ref=len(named(ref_seq)),
                                   answer=seq, answer_sha=hashlib.sha256(json.dumps(seq).encode()).hexdigest()[:12])
                        with open(log, "a", encoding="utf-8") as f:
                            f.write(json.dumps(row, ensure_ascii=False) + "\n")
                        print(f"  {zone} q{q['q']} {method:>5} T={T} r{rep}: exacta={exact_n} sim={sim_n:.2f} "
                              f"in={n_in} out={a['out_tokens']} {a['latency_s']:.1f}s", flush=True)
    summarize(log, outdir, info)


def summarize(log, outdir, info):
    rows = [json.loads(x) for x in log.read_text(encoding="utf-8").splitlines()]
    price = L.get("precio_usd_por_millon") or {}
    zones = list(dict.fromkeys(r["zone"] for r in rows))
    methods = [m for m in L["methods"] if any(r["method"] == m for r in rows)]
    temps = sorted({r["temperature"] for r in rows})
    out = ["# Evaluación con LLM\n",
           f"Modelo {info['model']} ({info['quantization']}, digest {info['digest'][:12]}), Ollama "
           f"{info['ollama_version']}, local. top_p={L['top_p']}, semillas desde {L['seeds_from']}, "
           f"num_predict={L['num_predict']}. Mismo texto de la herramienta en todas las repeticiones.\n",
           "Fidelidad: el LLM narra exactamente la secuencia de calles con nombre de la ruta que le dio la "
           "herramienta (para B0, que no trae ruta, se compara con la ruta óptima). Los tramos 'sin nombre' de OSM "
           "se excluyen de ambas secuencias. Similitud: SequenceMatcher en [0, 1] (con y sin tramos sin nombre). "
           "Inventadas: calles que menciona y no están en el texto. Consistencia: pares de repeticiones con la "
           "misma secuencia.\n",
           "| Zona | Método | T | Llamadas | Fidelidad exacta | Similitud (con nombre) | Similitud (todas) | "
           "Calles en la ruta | Inventadas/resp. | JSON válido | Tokens entrada (o200k / modelo) | Tokens salida | "
           "Latencia s (mediana) | Consistencia |",
           "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for z in zones:
        for m in methods:
            for T in temps:
                R = [r for r in rows if r["zone"] == z and r["method"] == m and r["temperature"] == T]
                if not R:
                    continue
                groups = {}
                for r in R:
                    groups.setdefault(r["q"], []).append(r["answer"])
                cons = statistics.mean(agreement(g) for g in groups.values())
                mi = [r["in_tokens_model"] for r in R if r["in_tokens_model"]]
                out.append(
                    f"| {z} | {m} | {T} | {len(R)} | {statistics.mean(r['exact_named'] for r in R):.0%} | "
                    f"{statistics.mean(r['similarity_named'] for r in R):.2f} | {statistics.mean(r['similarity'] for r in R):.2f} | "
                    f"{statistics.median(r['n_named_ref'] for r in R):.0f} | {statistics.mean(r['invented'] for r in R):.2f} | "
                    f"{statistics.mean(r['json_ok'] for r in R):.0%} | {statistics.median(r['in_tokens_o200k'] for r in R):,.0f} / "
                    f"{max(mi) if mi else '—'} | {statistics.median(r['out_tokens'] or 0 for r in R):,.0f} | "
                    f"{statistics.median(r['latency_s'] for r in R):.1f} | {cons:.2f} |")
    if price.get("entrada") is not None:
        out.append(f"\nCosto de referencia (precio público configurado: {price}):")
        for m in methods:
            R = [r for r in rows if r["method"] == m]
            usd = statistics.mean((r["in_tokens_o200k"] * price["entrada"] + (r["out_tokens"] or 0) * price["salida"]) / 1e6 for r in R)
            out.append(f"- {m}: {usd * 1000:.3f} USD por cada 1,000 consultas")
    else:
        out.append("\nCosto: el modelo corre local (0 USD por consulta). Para un costo de referencia, poner un precio "
                   "público en config.json → llm.precio_usd_por_millon.")
    A = THR["llm"]
    out.append("\n## Umbrales del LLM (declarados en experiments/thresholds.json)\n")
    out.append("| Umbral | Método | Valor | Meta | ¿Se cumple? |")
    out.append("|---|---|---:|---:|:---:|")
    for m in methods:
        R = [r for r in rows if r["method"] == m and r["temperature"] == 0.0]
        if not R:
            continue
        fid = statistics.mean(r["exact_named"] for r in R)
        sim = statistics.mean(r["similarity_named"] for r in R)
        groups = {}
        for r in R:
            groups.setdefault((r["zone"], r["q"]), []).append(r["answer"])
        cons = statistics.mean(agreement(g) for g in groups.values())
        out.append(f"| Fidelidad exacta (T=0) | {m} | {fid:.0%} (similitud {sim:.2f}) | ≥ {A['fidelidad_T0_min']:.0%} | {'✓' if fid >= A['fidelidad_T0_min'] else '✗'} |")
        out.append(f"| Consistencia (T=0) | {m} | {cons:.2f} | ≥ {A['consistencia_T0_min']} | {'✓' if cons >= A['consistencia_T0_min'] else '✗'} |")
    (outdir / "summary.md").write_text("\n".join(out), encoding="utf-8")
    try:
        plots(rows, methods, outdir)
    except Exception as e:  # noqa: BLE001
        print("No se pudieron hacer las gráficas:", e)
    print("\n".join(out))


def plots(rows, methods, outdir):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    R0 = [r for r in rows if r["temperature"] == 0.0]
    fig, ax = plt.subplots(figsize=(6, 3.6))
    ax.bar(methods, [100 * statistics.mean(r["exact_named"] for r in R0 if r["method"] == m) if any(
        r["method"] == m for r in R0) else 0 for m in methods], label="exacta")
    ax.plot(methods, [100 * statistics.mean(r["similarity_named"] for r in R0 if r["method"] == m) if any(
        r["method"] == m for r in R0) else 0 for m in methods], "ko-", label="similitud")
    ax.axhline(100 * THR["llm"]["fidelidad_T0_min"], linestyle="--", color="gray", label="umbral")
    ax.set(ylabel="%", ylim=(0, 105), title="Fidelidad del LLM a la ruta (T = 0)")
    ax.legend(fontsize=8); fig.tight_layout(); fig.savefig(outdir / "fidelidad.png", dpi=200); plt.close(fig)
    fig, ax = plt.subplots(figsize=(6, 3.6))
    for m in methods:
        R = [r for r in rows if r["method"] == m]
        ax.scatter([r["in_tokens_o200k"] for r in R], [r["latency_s"] for r in R], label=m, s=14)
    ax.set(xscale="log", xlabel="Tokens de entrada", ylabel="Latencia de punta a punta (s)",
           title="Latencia contra tokens de entrada")
    ax.legend(fontsize=8); fig.tight_layout(); fig.savefig(outdir / "latencia_tokens.png", dpi=200); plt.close(fig)


if __name__ == "__main__":
    main()
