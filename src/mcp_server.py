"""Servidor MCP con la herramienta plan_route (sistema final del M4).

El LLM (cliente MCP) le pasa coordenadas; el servidor las ubica en el grafo (búsqueda del nodo más
cercano, búsqueda geométrica), aplica las calles a evitar como restricciones C y responde con el texto
compacto de plan_route (M+ con la política de presupuesto).

Uso directo (stdio, lo lanza el cliente): python src/mcp_server.py
Requiere: pip install -r requirements-llm.txt"""
import sys
import warnings
from math import cos, radians
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
warnings.filterwarnings("ignore")  # en stdio, stdout es del protocolo; no queremos ruido en stderr

from mcp.server.fastmcp import FastMCP  # noqa: E402

from algorithms import edges_named  # noqa: E402
from serialize import edge_token_cost  # noqa: E402
from system import plan_route as _plan_route  # noqa: E402

mcp = FastMCP("rutas-steiner", log_level="WARNING")
_CACHE = {}


def _road(zona):
    if zona not in _CACHE:
        from data import load_graph
        from road import from_osmnx
        road = from_osmnx(load_graph(zona))
        _CACHE[zona] = (road, edge_token_cost(road))
    return _CACHE[zona]


def nearest_node(road, lat, lon):
    """Nodo más cercano a (lat, lon). Búsqueda lineal O(n) con distancia equirrectangular."""
    k = cos(radians(lat))
    return min(road.xy, key=lambda n: ((road.xy[n][0] - lon) * k) ** 2 + (road.xy[n][1] - lat) ** 2)


@mcp.tool()
def plan_route(zona: str, origen: list[float], destino: list[float], pois: list[list[float]] | None = None,
               presupuesto: int | None = None, evitar_calles: list[str] | None = None) -> str:
    """Planea una ruta en auto de origen a destino pasando por todos los POI (en el mejor orden).

    zona: "tec", "corredor" o "centro" (Monterrey). origen, destino y cada POI: [latitud, longitud].
    presupuesto: máximo de tokens de esta respuesta (opcional). evitar_calles: nombres de calles a evitar.
    Responde un mapa compacto: 'O=0 D=1 P=2,3' (ids de origen, destino y POI), 'ruta:0>7>2>...' (ruta
    óptima) y líneas 'Calle|a>b|segundos' (un sentido) o 'Calle|a<>b|segundos' (doble sentido)."""
    road, tok = _road(zona)
    s = nearest_node(road, *origen)
    t = nearest_node(road, *destino)
    p = [nearest_node(road, *x) for x in (pois or [])]
    banned = edges_named(road, evitar_calles) if evitar_calles else None
    out = _plan_route(road, s, t, p, budget=presupuesto if presupuesto else float("inf"),
                      forbidden=banned, tok=tok)
    note = "" if out["fits"] else "\n(aviso: la ruta excede el presupuesto de tokens)"
    return out["text"] + note


if __name__ == "__main__":
    for z in sys.argv[1:]:  # zonas a precargar antes de aceptar llamadas, p. ej. "tec"
        _road(z)
    mcp.run()  # transporte stdio
