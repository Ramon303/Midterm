# Lote 1: correcciones del algoritmo (M3)

Archivos: `src/algorithms.py`, `src/methods.py`, `tests/test_m2.py` (nuevo).

## Qué cambia y qué comentario del profe atiende

| Cambio | Dónde | Comentario del profe |
|---|---|---|
| `ordered_route` en dos fases: 1) reparar hasta que H conecte los pares necesarios; 2) recalcular D con Dijkstra sobre el **H final** y luego Held–Karp | `algorithms.py` | Q2 (los 3): "las reparaciones modifican H mientras se calcula la matriz; debe recalcularse" |
| Solo se reparan los pares que Held–Karp consulta: de {s} ∪ P hacia P ∪ {t} (nunca t → x ni x → s) | `needed_pairs` | Q3: costo de las reparaciones |
| Restricciones C (aristas prohibidas): `restrict`, `edges_named`, `feasible_pairs`; todos los métodos aceptan `forbidden=` y devuelven `SIN RUTA` si no hay camino | `algorithms.py`, `methods.py` | Q2 (Damián): "la validez requiere conectividad tras aplicar las restricciones" |
| Mejora L2 = método **M+** (`m_plus`): H' = T ∪ R*, con R* calculada dentro del método (su tiempo cuenta) | `methods.py` | Q5: "calcular la ruta óptima debe contabilizarse como parte del sistema" |
| Casos límite: POI repetidos o iguales a s/t, k = 0, s = t | `normalize_query` | Rúbrica: pruebas de casos límite |
| REF documentada como referencia de calidad, no cota inferior de tokens | `ref_path` | Q4 (Damián, David) |

Los Dijkstra de la fase 2 trabajan sobre un H que ya no cambia, así que son independientes
(paralelizables sin comunicación, salvo juntar la matriz D de O(k²) números). Esto también responde
el comentario de Q3 sobre paralelismo.

## Cómo verificar

```bash
python -m pytest            # las 6 pruebas originales + 9 nuevas
```

## Vista previa en sus grafos reales (tec y corredor, las 100 consultas del M1)

Medido sobre los `.graphml` del repo. Los tokens **no** se midieron aquí; eso sale de su corrida
con `tiktoken`.

| | M1 (antes) | M corregido | M+ (L2) |
|---|---|---|---|
| Reparaciones por consulta (media) | 13.9 / 16.4 | 5.0 / 5.6 | **0.7 / 1.0** |
| Aristas en H (mediana) | 171 / 322 | 134 / 228 | **127 / 197** |
| ρ media | 1.049 / 1.025 | 1.180 / 1.154 | **1.000 / 1.000** |
| ρ p95 | 1.236 / 1.110 | 1.634 / 1.577 | **1.000 / 1.000** |
| Consultas con ruta NO óptima dentro de su propio H | 2 / 3 | 0 / 0 | 0 / 0 |

Lectura:
- El bug era real: en 5 de 100 consultas el M1 entregaba una ruta peor que la mejor dentro de su propio subgrafo.
- Las reparaciones de más del M1 "tapaban" la calidad del árbol: agregaban caminos mínimos de G que de paso mejoraban la ruta.
  Al quitarlas, H es más chico pero ρ empeora. Es un hallazgo honesto para el póster y el examen.
- **M+ cumple ρ = 1 por construcción y entrega menos aristas que el M1.** Es el candidato a método final.
