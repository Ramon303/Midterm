"""Recorrido de punta a punta del sistema: usuario -> LLM (Ollama) -> herramienta por MCP -> LLM -> respuesta.

    python experiments/mcp_demo.py

1. Lanza src/mcp_server.py como servidor MCP (stdio) y lee su lista de herramientas.
2. Mide el costo de comunicación de MCP: la misma llamada a plan_route por MCP contra la llamada directa.
3. Le pasa la herramienta al LLM (tool calling de Ollama) con una consulta en lenguaje natural; cuando el LLM
   pide plan_route, la ejecuta por MCP y le devuelve el resultado para que redacte la respuesta.
Cada paso imprime cuánto tardó y tiene un tiempo límite, para que nunca se quede esperando sin avisar.
Escribe results/llm/mcp_demo.json (se guarda después de cada paso)."""
import asyncio
import json
import os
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

from serialize import count_tokens  # noqa: E402

CFG = json.loads((ROOT / "experiments" / "config.json").read_text(encoding="utf-8"))
L = CFG["llm"]
URL = L.get("url", "http://localhost:11434")
OUT = ROOT / "results" / "llm" / "mcp_demo.json"
LOG = ROOT / "results" / "llm" / "mcp_server_stderr.log"
TOOL_TIMEOUT_S = 180
LLM_TIMEOUT_S = 300

# Consulta de ejemplo (coordenadas dentro de la zona "tec").
QUERY = ("Estoy en el Tec de Monterrey (25.6515, -100.2895) y quiero ir a (25.6435, -100.2850) pasando "
         "antes por (25.6560, -100.2830) y por (25.6470, -100.2930). Zona: tec. ¿Por dónde me voy? "
         "Responde con una lista corta de calles.")
ARGS = {"zona": "tec", "origen": [25.6515, -100.2895], "destino": [25.6435, -100.2850],
        "pois": [[25.6560, -100.2830], [25.6470, -100.2930]]}


def save(report):
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")


def step(msg):
    print(msg, flush=True)


def chat(messages, tools=None):
    body = {"model": L["model"], "stream": False, "messages": messages,
            "options": {"temperature": 0.0, "seed": L["seeds_from"], "num_ctx": L["num_ctx"],
                        "num_predict": L["num_predict"]}}  # sin límite, un modelo chico puede no parar
    if tools:
        body["tools"] = tools
    r = requests.post(f"{URL}/api/chat", json=body, timeout=(10, LLM_TIMEOUT_S))
    r.raise_for_status()
    return r.json()


async def timed_call(session, args):
    t0 = time.perf_counter()
    res = await asyncio.wait_for(session.call_tool("plan_route", arguments=args), TOOL_TIMEOUT_S)
    return res, time.perf_counter() - t0


async def main():
    # Mismo entorno que este proceso (el SDK solo pasa unas pocas variables por defecto). El servidor
    # precarga el mapa de tec antes de aceptar llamadas. Su stderr va a un archivo para diagnóstico.
    params = StdioServerParameters(command=sys.executable, args=[str(ROOT / "src" / "mcp_server.py"), "tec"],
                                   cwd=str(ROOT), env=dict(os.environ))
    report = {"query": QUERY}
    LOG.parent.mkdir(parents=True, exist_ok=True)
    errlog = open(LOG, "w", encoding="utf-8")
    step("1/5 Iniciando el servidor MCP (precarga el mapa de tec, ~10–30 s)...")
    async with stdio_client(params, errlog=errlog) as (read, write):
        async with ClientSession(read, write) as session:
            await asyncio.wait_for(session.initialize(), 180)
            listed = await session.list_tools()
            tools = [{"type": "function", "function": {"name": t.name, "description": t.description,
                                                       "parameters": t.inputSchema}} for t in listed.tools]
            report["tools"] = [t.name for t in listed.tools]
            step(f"    Herramientas MCP: {report['tools']}")

            step("2/5 Primera llamada a plan_route por MCP...")
            try:
                res, sec = await timed_call(session, ARGS)
            except (asyncio.TimeoutError, TimeoutError):
                errlog.flush()
                step(f"    La herramienta no respondió en {TOOL_TIMEOUT_S} s. Mensajes del servidor en {LOG}:")
                step(LOG.read_text(encoding="utf-8", errors="replace")[-3000:] or "    (vacío)")
                raise SystemExit(1)
            text = res.content[0].text
            report["primera_llamada_s"] = round(sec, 2)
            report["tool_text_tokens"] = count_tokens(text)
            step(f"    Listo en {sec:.1f} s; la herramienta respondió {report['tool_text_tokens']} tokens")
            save(report)

            step("3/5 Midiendo 20 llamadas por MCP...")
            mcp_t = []
            for _ in range(20):
                mcp_t.append((await timed_call(session, ARGS))[1])
            report["mcp_ms_mediana"] = round(1e3 * statistics.median(mcp_t), 2)
            step(f"    Mediana por MCP: {report['mcp_ms_mediana']} ms")
            save(report)

            step("4/5 Consulta de punta a punta con el LLM (puede tardar 1–2 min)...")
            try:
                messages = [{"role": "user", "content": QUERY}]
                t0 = time.perf_counter()
                first = chat(messages, tools)
                calls = first["message"].get("tool_calls") or []
                report["llm_called_tool"] = bool(calls)
                messages.append(first["message"])
                step(f"    El LLM respondió en {time.perf_counter() - t0:.1f} s; pidió herramienta: {bool(calls)}")
                for c in calls:
                    args = c["function"]["arguments"]
                    report["llm_tool_args"] = args
                    step(f"    El LLM pidió {c['function']['name']} {json.dumps(args, ensure_ascii=False)}")
                    res, sec = await timed_call(session, args)
                    step(f"    plan_route respondió por MCP en {sec:.2f} s")
                    messages.append({"role": "tool", "content": res.content[0].text,
                                     "tool_name": c["function"]["name"]})
                step("    Esperando la respuesta final del LLM...")
                final = chat(messages)
                report["end_to_end_s"] = round(time.perf_counter() - t0, 2)
                report["answer"] = final["message"]["content"]
                report["tokens_llm"] = {
                    "entrada": (first.get("prompt_eval_count") or 0) + (final.get("prompt_eval_count") or 0),
                    "salida": (first.get("eval_count") or 0) + (final.get("eval_count") or 0)}
                step(f"    De punta a punta: {report['end_to_end_s']} s\n\nRespuesta del LLM:\n{report['answer']}\n")
            except Exception as e:  # noqa: BLE001  (el costo de MCP ya quedó medido)
                report["llm_error"] = repr(e)
                step(f"    El paso con el LLM falló: {e!r}")
            save(report)

    step("5/5 Midiendo 20 llamadas directas en Python (sin MCP)...")
    import mcp_server
    mcp_server.plan_route(**ARGS)  # calentar
    direct_t = []
    for _ in range(20):
        t0 = time.perf_counter()
        mcp_server.plan_route(**ARGS)
        direct_t.append(time.perf_counter() - t0)
    report["directo_ms_mediana"] = round(1e3 * statistics.median(direct_t), 2)
    report["overhead_mcp_ms"] = round(report["mcp_ms_mediana"] - report["directo_ms_mediana"], 2)
    save(report)
    step(f"\nplan_route por MCP: {report['mcp_ms_mediana']} ms · directo: {report['directo_ms_mediana']} ms · "
         f"costo de comunicación de MCP: {report['overhead_mcp_ms']} ms")
    step(f"Guardado en {OUT}")


if __name__ == "__main__":
    asyncio.run(main())
