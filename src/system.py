"""Sistema final (M3): la herramienta `plan_route` que el LLM llama vía MCP.

Política de asignación de recursos (presupuesto B de tokens para el texto de la herramienta):
  nivel 1, "subgrafo": M+ = Árbol de Steiner + ruta óptima R* (+ reparaciones). Da contexto extra
           para que el LLM resuelva cambios del usuario sin volver a llamar a la herramienta.
  nivel 2, "ruta":     solo R*. Se sacrifica el contexto, nunca la calidad.
  Si ni la ruta cabe en B, se entrega la ruta marcada fits=False: recortarla la haría inválida.
En los dos niveles la ruta es la óptima (ρ = 1): la calidad no depende del presupuesto.
λ se fija en 0 porque el barrido de λ no reduce tokens (resultado negativo del M1/M2)."""
from math import inf

from algorithms import restrict, normalize_query
from methods import m_plus, NO_ROUTE
from serialize import serialize, count_tokens

LEVELS = ("subgrafo", "ruta")


def plan_route(road, s, t, pois, budget=inf, forbidden=None, tok=None):
    pois = normalize_query(s, t, pois)
    full = m_plus(road, s, t, pois, forbidden=forbidden, tok=tok, lambdas=(0.0,))
    if not full.get("feasible", True):
        return {**full, "level": None, "tokens": count_tokens(NO_ROUTE), "fits": True}
    n = count_tokens(full["text"])
    if n <= budget:
        return {**full, "level": "subgrafo", "tokens": n, "fits": True}
    G = restrict(road, forbidden)
    route = full["route"]
    edges = set(zip(route, route[1:]))
    text = serialize(G, edges, s, t, pois, route)
    n = count_tokens(text)
    return {**full, "text": text, "edges": edges, "level": "ruta", "tokens": n, "fits": n <= budget}
