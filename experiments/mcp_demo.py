"""Recorrido de punta a punta del sistema: usuario -> LLM (Ollama) -> herramienta por MCP -> LLM -> respuesta.

    python experiments/mcp_demo.py

1. Lanza src/mcp_server.py como servidor MCP (stdio) y lee su lista de herramientas.
2. Le pasa la herramienta al LLM (tool calling de Ollama) junto con una consulta en lenguaje natural.
3. Cuando el LLM pide plan_route, la ejecuta por MCP y le devuelve el resultado.
4. Mide el costo de comunicación de MCP: la misma llamada por MCP contra la llamada directa en Python.
Escribe results/llm/mcp_demo.json."""
import asyncio
import json
import statistics
import sys
import time
from pathlib import Path

import requests
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

CFG = json.loads((ROOT / "experiments" / "config.json").read_text(encoding="utf-8"))
L = CFG["llm"]
URL = L.get("url", "http://localhost:11434")

# Consulta de ejemplo (coordenadas aproximadas dentro de la zona "tec").
QUERY = ("Estoy en el Tec de Monterrey (25.6515, -100.2895) y quiero ir a (25.6435, -100.2850) pasando "
         "antes por (25.6560, -100.2830) y por (25.6470, -100.2930). Zona: tec. ¿Por dónde me voy?")
ARGS = {"zona": "tec", "origen": [25.6515, -100.2895], "destino": [25.6435, -100.2850],
        "pois": [[25.6560, -100.2830], [25.6470, -100.2930]]}


def chat(messages, tools=None):
    body = {"model": L["model"], "stream": False, "messages": messages,
            "options": {"temperature": 0.0, "seed": L["seeds_from"], "num_ctx": L["num_ctx"]}}
    if tools:
        body["tools"] = tools
    r = requests.post(f"{URL}/api/chat", json=body, timeout=900)
    r.raise_for_status()
    return r.json()


async def main():
    params = StdioServerParameters(command=sys.executable, args=[str(ROOT / "src" / "mcp_server.py")])
    report = {"query": QUERY}
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            listed = await session.list_tools()
            tools = [{"type": "function", "function": {"name": t.name, "description": t.description,
                                                       "parameters": t.inputSchema}} for t in listed.tools]
            report["tools"] = [t.name for t in listed.tools]
            print("Herramientas MCP:", report["tools"])

            messages = [{"role": "user", "content": QUERY}]
            t0 = time.perf_counter()
            first = chat(messages, tools)
            calls = first["message"].get("tool_calls") or []
            report["llm_called_tool"] = bool(calls)
            messages.append(first["message"])
            for c in calls:
                args = c["function"]["arguments"]
                print("El LLM pidió", c["function"]["name"], json.dumps(args, ensure_ascii=False))
                res = await session.call_tool(c["function"]["name"], arguments=args)
                text = res.content[0].text
                from serialize import count_tokens
                report["tool_text_tokens"] = count_tokens(text)
                messages.append({"role": "tool", "content": text, "tool_name": c["function"]["name"]})
            final = chat(messages)
            report["end_to_end_s"] = round(time.perf_counter() - t0, 2)
            report["answer"] = final["message"]["content"]
            report["tokens"] = {"entrada": (first.get("prompt_eval_count") or 0) + (final.get("prompt_eval_count") or 0),
                                "salida": (first.get("eval_count") or 0) + (final.get("eval_count") or 0)}
            print("\nRespuesta del LLM:\n", report["answer"])

            # Costo de comunicación de MCP (la primera llamada incluye cargar el grafo en el servidor).
            await session.call_tool("plan_route", arguments=ARGS)
            mcp_t = []
            for _ in range(20):
                t0 = time.perf_counter()
                await session.call_tool("plan_route", arguments=ARGS)
                mcp_t.append(time.perf_counter() - t0)
    import mcp_server
    mcp_server.plan_route(**ARGS)  # calentar
    direct_t = []
    for _ in range(20):
        t0 = time.perf_counter()
        mcp_server.plan_route(**ARGS)
        direct_t.append(time.perf_counter() - t0)
    report["mcp_ms_mediana"] = round(1e3 * statistics.median(mcp_t), 2)
    report["directo_ms_mediana"] = round(1e3 * statistics.median(direct_t), 2)
    report["overhead_mcp_ms"] = round(report["mcp_ms_mediana"] - report["directo_ms_mediana"], 2)
    print(f"\nplan_route por MCP: {report['mcp_ms_mediana']} ms · directo: {report['directo_ms_mediana']} ms · "
          f"costo de comunicación: {report['overhead_mcp_ms']} ms (de punta a punta: {report['end_to_end_s']} s)")
    out = ROOT / "results" / "llm"
    out.mkdir(parents=True, exist_ok=True)
    (out / "mcp_demo.json").write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    asyncio.run(main())
