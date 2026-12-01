# Lote 2: clásico de clase, política de presupuesto, seguimiento y benchmark final (M3 + M4)

## Archivos

| Archivo | Nuevo o cambia | Qué hace |
|---|---|---|
| `src/algorithms.py` | cambia | `nearest_neighbor_order` (greedy, módulo 1) y `two_opt` (hill-climbing, módulo 5) |
| `src/methods.py` | cambia | **B3** = Dijkstra + vecino más cercano + 2-opt (clásico de clase); `optimal_route` reorganizado sin cambiar resultados |
| `src/system.py` | nuevo | `plan_route`: la herramienta final con la **política de presupuesto** |
| `src/followup.py` | nuevo | Métrica de **seguimiento**: ¿el contexto entregado resuelve un cambio del usuario sin otra llamada? |
| `experiments/config.json` | nuevo | Zonas, k, repeticiones, métodos y presupuestos del benchmark |
| `experiments/thresholds.json` | nuevo | Umbrales **declarados antes de correr** (los mismos del paper del M1) |
| `experiments/make_queries.py` | nuevo | Guarda las 150 consultas fijas y su respuesta de referencia en `data/queries.json` |
| `experiments/benchmark.py` | nuevo | Benchmark final con **un solo comando** |
| `tests/test_m4.py` | nuevo | 7 pruebas: B3, presupuesto, seguimiento |
| `.gitignore` | cambia | Ignora `results/quick/` |

`run_prelim.py` y `plots.py` del M1 no se tocan: quedan como historia del M1.

## Política de presupuesto (asignación de recursos, M3)

`plan_route(..., budget=B)`:
1. **Subgrafo** (M+ = árbol + ruta óptima) si cabe en B.
2. Si no cabe, **solo la ruta óptima**: se sacrifica el contexto, nunca la calidad.
3. Si ni la ruta cabe, se entrega marcada como fuera de presupuesto. Recortarla la haría inválida.

En todos los niveles ρ = 1. El nivel "ruta con contexto mínimo" que habíamos platicado se quitó: no
hay una forma algorítmica clara de definirlo, y λ no reduce tokens (resultado negativo del M1).

## Seguimiento 📌 (lo que deben saber explicar)

Dos cambios del usuario, medidos sin LLM:
- **"Mejor visita primero el POI p"**: M y M+ lo resuelven en el **100%** de los casos *por construcción*
  (la fase 1 deja camino para todo par de terminales, así que cualquier orden es realizable). REF y B3
  (solo la ruta) casi nunca: hay que volver a llamar a la herramienta. La sesión completa (respuesta +
  cambio) cuesta menos tokens con M+ que con REF.
- **"Evita la calle X"**: ninguno lo resuelve bien (M+ ~0%). Un árbol tiene **un solo camino** entre
  dos puntos: si quitas una calle de ese camino, no queda alternativa. Es una **limitación honesta** y
  da el trabajo futuro: agregar caminos alternativos (rutas disjuntas) al subgrafo.

## Cómo correrlo

```powershell
python -m pytest                              # 22 pruebas
python experiments/benchmark.py --quick       # prueba rápida (~1 min)
python experiments/benchmark.py               # completo -> results/final/
```

La primera vez crea `data/queries.json`. El completo tarda bastante en el centro (11,509 nodos):
dejarlo corriendo. Al final imprime `results/final/summary.md`.
