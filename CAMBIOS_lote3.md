# Lote 3: LLM + MCP (M4)

## Prueba piloto y ajuste (antes de la corrida final)

La primera prueba rápida (`results/llm_piloto/`) dio **fidelidad 0%** con todos los métodos: con la ruta
solo como ids (`ruta:0>17>5`), el modelo de 7B no logra traducirla a calles; además escribía instrucciones
largas, llegaba al límite de 512 tokens y el JSON quedaba cortado. Cada llamada tardaba 20–30 s.

Ajustes, **sin tocar los umbrales**:
1. `serialize` agrega `calles_ruta:` (la ruta en nombres de calle). Cambia el texto de la herramienta para
   todos los métodos con ruta, por eso se vuelve a correr el benchmark algorítmico.
2. El LLM solo devuelve la lista de calles (`num_predict` 256).
3. Se agrega **M+ids** (M+ con el formato del piloto) para medir el efecto del formato con el mismo modelo.
4. B0 (grafo completo, ~1 min por llamada) con 1 repetición por temperatura.

Hallazgo: el formato de salida de la herramienta es parte del mecanismo de calidad (M3).

### Piloto 2 (`results/llm_piloto2/`)

Con `calles_ruta`, la similitud de M+ subió de 0.20–0.41 (M+ids) a 0.55–0.72, y ninguna respuesta inventó
calles. La fidelidad exacta siguió en 0%: las rutas tienen 24–44 cambios de calle con nombre (consultas entre
intersecciones al azar, con zigzags como "Carlota Vargas > Delicias > Carlota Vargas"), y el modelo de 7B
omite tramos cortos. Ajustes finales, **sin tocar el umbral**:
1. La fidelidad se mide sobre calles **con nombre**: los tramos "sin nombre (...)" de OSM no son instrucciones
   que una persona daría. Se reporta también la similitud con todas las calles.
2. `num_predict` 400 (algunas respuestas se cortaban en 256).
3. Repeticiones: 2 a T = 0 (el modelo es determinista a T = 0) y 3 a T = 0.7, para que la corrida dure ~1.5 h.

## Archivos

| Archivo | Qué hace |
|---|---|
| `src/mcp_server.py` | **Servidor MCP** con la herramienta `plan_route`. Recibe coordenadas, las ubica en el grafo (nodo más cercano), aplica "calles a evitar" y responde con M+ y la política de presupuesto |
| `src/llm_metrics.py` | Métricas de la respuesta del LLM: fidelidad, calles inventadas y consistencia |
| `experiments/llm_eval.py` | **Evaluación controlada con el LLM**: las mismas consultas fijas y el mismo texto en cada repetición; T = 0 (3 rep.) y T = 0.7 (5 rep.); se puede reanudar |
| `experiments/mcp_demo.py` | **Recorrido de punta a punta**: usuario → LLM → `plan_route` por MCP → LLM → respuesta; mide el costo de comunicación de MCP |
| `src/serialize.py` | Línea `calles_ruta:` con la ruta en nombres de calle |
| `experiments/config.json` | Sección `llm`: modelo, temperaturas, repeticiones, semillas, contexto |
| `requirements-llm.txt` | Paquetes extra para MCP |
| `tests/test_llm_metrics.py` | 5 pruebas de las métricas (no necesitan Ollama) |

## Qué mide (lo que pidió el profe en el documento del M1)

| Pide | Cómo se mide |
|---|---|
| Fidelidad de las instrucciones | ¿El LLM narra exactamente la secuencia de calles de la ruta que le dio la herramienta? (exacta y similitud) + calles inventadas |
| Consumo | Tokens de entrada (o200k y los del modelo) y de salida; costo (local = 0 USD; opcional un precio de referencia) |
| Latencia | Tiempo de punta a punta de cada llamada |
| Consistencia | Fracción de pares de repeticiones con la misma secuencia de calles |
| Integración MCP | `mcp_demo.py`: el LLM decide llamar a la herramienta por MCP; se mide el costo de comunicación |

Métodos que se le mandan al LLM: B0 (solo en tec, en las otras zonas no cabe), B1, B3, M+, M+ids y REF.
5 consultas por zona (una por cada k) → ~610 llamadas.

## Cómo correrlo (en la PC con la RTX 3050)

```powershell
pip install -r requirements-llm.txt
python -m pytest                          # 27 pruebas
python experiments/llm_eval.py --quick    # ~2–5 min
python experiments/llm_eval.py            # ~1–1.5 h; si se corta, se vuelve a correr y sigue
python experiments/mcp_demo.py            # ~1 min
```

Resultados en `results/llm/`: `summary.md`, `calls.jsonl`, `model.json`, `mcp_demo.json` y gráficas.
