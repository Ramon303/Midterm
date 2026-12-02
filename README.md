# steiner-llm: rutas compactas para que un LLM responda consultas de movilidad

**Equipo 7** · David Rangel Monsiváis, Damián Alejandro Gómez Mena, Gael Alexander Zaragoza Torres
TC2038 Análisis y Diseño de Algoritmos Avanzados (Gpo 603) · Tecnológico de Monterrey · Midterm 2 (M3 + M4)

Un LLM no puede recibir el mapa de una ciudad: el centro de Monterrey serializado son 254,893 tokens.
Este repositorio implementa una herramienta MCP, `plan_route`, que le entrega al LLM solo un subgrafo
podado (Árbol de Steiner + ruta óptima ordenada con Held–Karp) en **1,488 tokens en el centro (171× menos)**,
con la ruta **óptima en el 100% de las consultas** y decisiones **deterministas**.

| | tec (591 nodos) | corredor (2,204) | centro (11,509) |
|---|---|---|---|
| Tokens del mapa completo (B0) | 10,247 | 45,837 | 254,893 |
| Tokens del método final (M+) | 936 | 1,046 | 1,488 |
| Ahorro | 10.9× | 43.8× | 171× |
| ρ p95 de M+ (1 = óptima) | 1.000 | 1.000 | 1.000 |

Detalle: [`results/final/summary.md`](results/final/summary.md) (algoritmo) y
[`results/llm/summary.md`](results/llm/summary.md) (LLM).

---

## 1. Problema y motivación

Las consultas de navegación en lenguaje natural traen varios puntos de interés: *"del Tec a la Macroplaza
pasando por una farmacia y un banco"*. Mandarle el grafo vial completo al LLM:

- **no cabe** en ventanas de 128k o 200k tokens (centro: 254,893 tokens);
- **cuesta** de forma lineal en tokens, por consulta;
- **degrada la respuesta**: en nuestra evaluación, con el mapa completo el LLM reproduce la ruta con
  similitud 0.05 y tarda 90 s por respuesta (sección 7).

## 2. Pregunta de investigación e hipótesis

**Pregunta.** ¿Cuánto se puede reducir el contexto que recibe un LLM para planear una ruta con varios POI
sin perder calidad en la ruta ni en la respuesta?

**Hipótesis.** Un subgrafo construido con un Árbol de Steiner que conecta solo origen, destino y POI, más
la ruta óptima ordenada con Held–Karp, reduce los tokens en uno o dos órdenes de magnitud frente al grafo
completo, manteniendo la ruta óptima, y le permite al LLM seguir la ruta y absorber cambios de orden sin
volver a llamar a la herramienta.

**Entradas.** Grafo vial dirigido G = (V, E) de OpenStreetMap (tiempo de recorrido y nombre por arista);
consulta: origen s, destino t, POI P = {p1, …, pk}; calles prohibidas C (opcional); presupuesto B de tokens
(opcional). **Salidas.** Subgrafo H ⊆ G, ruta R de s a t que visita todo P, y su texto compacto.

## 3. Arquitectura

```mermaid
flowchart LR
    U[Usuario] -->|consulta en lenguaje natural| L[LLM local<br/>qwen2.5:7b vía Ollama]
    L -->|tool call: plan_route<br/>por MCP| S[src/mcp_server.py]
    S -->|coordenadas a nodos<br/>calles a evitar = C| P[src/system.py<br/>plan_route + presupuesto B]
    P --> A[M+: Steiner Mehlhorn<br/>+ ruta óptima R*<br/>+ reparación + Held–Karp]
    A --> Z[src/serialize.py<br/>contracción de cadenas<br/>+ calles_ruta]
    Z -->|texto ≤ B tokens| L
    L -->|instrucciones| U
```

El **algoritmo decide** qué calles entran al contexto y en qué orden se visitan los POI. El **LLM decide**
cómo interpretar la consulta y cómo redactar. Así, la parte que debe ser exacta y repetible es determinista
(sección 7.4).

## 4. Algoritmo y justificación

### 4.1 M+ (método final), paso a paso

1. **Restricciones C.** Se quitan las calles prohibidas: G_C. Si algún par de terminales que el orden de visita
   necesita queda sin camino, se responde `SIN RUTA` en vez de inventar una ruta.
2. **Ruta óptima R\*.** Un Dijkstra desde s y desde cada POI sobre G_C, y Held–Karp (programación dinámica
   O(2^k k²)) para el orden óptimo. Su tiempo se cuenta dentro de M+.
3. **Árbol de Steiner (Mehlhorn).** Dijkstra multifuente desde los terminales, grafo de distancias entre
   regiones vecinas, MST con Kruskal/DSU, expansión a caminos y poda de hojas no terminales. Aproximación
   2(1 − 1/ℓ) del Steiner óptimo. Se calcula sobre la versión no dirigida de G_C.
4. **H = T ∪ R\* y ruta ordenada en dos fases.**
   - *Fase 1, reparación:* para cada par (a, b) que Held–Karp consulta (de {s} ∪ P hacia P ∪ {t}) sin camino
     dirigido en H (calles de un sentido), se agrega el camino mínimo de G_C. H solo crece: una pasada basta.
   - *Fase 2, distancias:* con H fijo, un Dijkstra por terminal sobre H da D_H, y Held–Karp es exacto sobre D_H.
5. **Serialización.** Ids locales cortos, contracción de cadenas de la misma calle, la ruta como ids
   (`ruta:`) y como nombres de calle (`calles_ruta:`).
6. **Presupuesto B (asignación de recursos).** Si el texto no cabe en B, se manda solo R\* (se sacrifica el
   contexto, nunca la calidad); si ni eso cabe, se entrega marcado como fuera de presupuesto.

### 4.2 Temas del curso que integra

| Módulo del curso | Tema | Dónde se usa |
|---|---|---|
| 3. Grafos | Dijkstra | Distancias, reparaciones, R\*, B1 |
| 1. Técnicas de diseño | Programación dinámica | Held–Karp (orden exacto de los POI) |
| 1. Técnicas de diseño | Algoritmos ávidos | Kruskal en Mehlhorn; vecino más cercano en B3 |
| 5. Búsqueda avanzada | Mejora iterativa (hill-climbing) | 2-opt en B3 |
| 4. Geometría computacional | Búsqueda geométrica | Nodo más cercano a una coordenada (MCP); corredor de B2 |
| 6. Cómputo de alto desempeño | Paralelismo | Los Dijkstra de la fase 2 y de R\* son independientes (sección 4.4) |

### 4.3 Qué se garantiza y qué es meta

| Propiedad | Tipo | Bajo qué supuesto |
|---|---|---|
| La ruta usa solo aristas de G_C, empieza en s, termina en t y visita todo P | **Garantía** | G_C tiene camino dirigido para cada par necesario; si no, `SIN RUTA` |
| Held–Karp da el orden óptimo dentro del H que se entrega | **Garantía** | Distancias de la fase 2, calculadas sobre el H final |
| M+ entrega la ruta óptima en G_C (ρ = 1) | **Garantía** | H ⊇ R\*, así que D_H = D_G en los pares necesarios |
| Cualquier orden de visita de los POI es realizable dentro de H | **Garantía** | Fase 1: H conecta todo par de {s} ∪ P hacia P ∪ {t} |
| Mismas entradas → mismo árbol, misma H, misma ruta, mismo texto | **Garantía** | Desempates fijos; verificado con hash entre procesos |
| ρ p95 ≤ 1.10 para M (solo el árbol) | Meta | No garantizado: Mehlhorn es aproximado y la ruta queda limitada a H |
| El texto cabe en B | Meta | Si no cabe, se marca `fits=False` |
| Fidelidad y consistencia del LLM | Meta | Dependen del modelo (sección 7) |

### 4.4 Complejidad

Con n nodos, m aristas, k POI, ℓ = k + 2 terminales y r reparaciones:

- R\*: (k + 1) Dijkstra en G_C, O((k + 1)(n + m) log n), más Held–Karp O(2^k k²) en tiempo y O(2^k k) en memoria.
- Steiner de Mehlhorn: O(m log n). Simetrizar G (implementación): O(m log m) por el ordenamiento.
- Ruta ordenada: fase 1, r reparaciones de O(m log n) cada una; fase 2, (k + 1) Dijkstra sobre H, O(|H| log |H|).
- Total de M+: O((k + 1 + r) m log n + 2^k k²). Memoria: O(n + m + 2^k k).

**Qué término domina depende de n, k y r** (medido en `results/final/`): en el centro con k ≤ 6 domina R\*
(67 ms de 127), seguido de simetrizar (33 ms); con k = 12, Held–Karp solo tarda 107 ms, más que un
Dijkstra completo en el centro (17 ms). Las reparaciones bajaron de 14–16 por consulta (M1) a ~1 en M+.

**Paralelismo.** Los k + 1 Dijkstra de R\* y los de la fase 2 no comparten estado (H ya no cambia), así que
se pueden repartir entre hilos sin comunicación, salvo reunir la matriz D de O(k²) números. No se implementó:
M+ responde en 5–127 ms en un solo hilo.

## 5. Del M1–M2 al M3–M4

| Hito | Qué se hizo |
|---|---|
| **M1** (Midterm 1) | Algoritmo base: Steiner consciente de tokens, ruta ordenada con reparación, serialización con contracción. Pruebas contra NetworkX |
| **M2** (Midterm 1) | Evaluación controlada sin LLM: 150 consultas fijas, 3 zonas, B0/B1/B2/M/REF, determinismo por hash |
| **M3** (este Midterm) | Corrección de Held–Karp en dos fases; restricciones C; M+ (mejora L2) para cumplir la calidad; política de presupuesto B; umbrales declarados antes de correr (`experiments/thresholds.json`) |
| **M4** (este Midterm) | Clásico de clase B3; benchmark final con un comando; métrica de cambios del usuario; servidor MCP; evaluación con LLM local (fidelidad, tokens, latencia, consistencia) |

### Respuesta a la retroalimentación del Midterm 1

| Comentario del profesor | Qué se hizo |
|---|---|
| Las reparaciones modifican H mientras se calcula la matriz de distancias | Held–Karp en dos fases (4.1). El error era real: en 5 de 100 consultas la ruta no era la mejor de su propio H. Prueba: `test_held_karp_is_optimal_on_final_subgraph` |
| La validez requiere conectividad tras las restricciones | Restricciones C con verificación y respuesta `SIN RUTA`. Prueba: `test_infeasible_constraints_are_reported_not_invented` |
| Distinguir metas de garantías | Tabla 4.3 y `experiments/thresholds.json` |
| No se puede concluir que domina m log n solo porque k ≤ 12 | Tiempo por etapa y Held–Karp contra k (4.4, `held_karp_vs_k.png`) |
| Analizar tokens contra calidad frente a B1 | `tradeoff_tokens_calidad.png` y la métrica de cambios del usuario (7.2) |
| La ruta óptima no es una cota inferior de tokens | REF se describe como referencia de calidad |
| Calcular R\* es parte del sistema | Su tiempo está dentro de M+ (`ruta optima` en `stages.csv`) |
| Comprobar experimentalmente las mejoras | L2 medida (M contra M+); L1 no se implementó y queda como trabajo futuro |
| Los resultados no se reprodujeron | Un comando por experimento; corrió en dos equipos distintos (sección 9) |
| Completar MCP y evaluar fidelidad, consumo, latencia y consistencia | `src/mcp_server.py`, `experiments/llm_eval.py`, `experiments/mcp_demo.py` |

### Cambios respecto al plan del M1

| Plan del paper | Qué pasó | Razón |
|---|---|---|
| L2 (T ∪ R\*) | Hecho: es M+ | — |
| Restricciones C (peajes, tipo de vía) | Hecho por nombre de calle | Peajes y tipo de vía de OSM, trabajo futuro |
| Held–Karp contra vecino más cercano + 2-opt | Hecho: B3 | — |
| Presupuesto B adaptativo según k | Cambió: subgrafo completo y, si no cabe, solo la ruta | Más simple, y la calidad queda garantizada |
| Mejora L1 y λ por relajación lagrangiana | No se hizo | λ no reduce tokens (resultado negativo del M1) |
| Dreyfus–Wagner y KMB contra Mehlhorn | No se hizo | La rúbrica pide un clásico visto en clase; no están en los módulos |
| Dijkstra contra A\* | No se hizo | Tiempo |
| LLM: 10 repeticiones y 3 paráfrasis | 2 repeticiones a T = 0 y 3 a T = 0.7, sin paráfrasis | Tiempo de GPU (~2 h por corrida) |
| Escala hasta Monterrey–Saltillo | 3 zonas, hasta 11,509 nodos | Tiempo |
| *(no planeado)* | Métrica de cambios del usuario, `calles_ruta`, M+ids | Hallazgos al medir |

## 6. Métodos comparados

Todos usan el mismo serializador, así que las diferencias vienen solo de qué calles se seleccionan.

| Método | Qué le manda al LLM | Papel |
|---|---|---|
| **B0** | El grafo completo | Baseline sin optimizar |
| **B1** | Dijkstra tramo por tramo en el orden en que el usuario nombró los POI | Clásico de clase (Dijkstra) |
| **B2** | Calles a menos de 250 m de la poligonal (tipo RAG) | Recuperación geométrica |
| **B3** | Dijkstra + vecino más cercano (greedy) + 2-opt (hill-climbing), solo la ruta | Clásico de clase |
| **M** | Árbol de Steiner + reparación + Held–Karp | Método del M1, corregido |
| **M+** | M con la ruta óptima dentro del subgrafo | **Método final** |
| **REF** | Solo la ruta óptima | Referencia de calidad |
| **M+ids** | M+ sin `calles_ruta` (formato del piloto) | Solo en la evaluación con LLM |

## 7. Resultados

### 7.1 Recursos y calidad (150 consultas, 5 repeticiones)

| Método | Tokens tec | Tokens corredor | Tokens centro | Rutas válidas | ρ p95 |
|---|---|---|---|---|---|
| B0 | 10,247 | 45,837 | 254,893 | — | — |
| B1 | 682 | 865 | 1,190 | 100% | 1.682 |
| B2 | 4,055 | 9,572 | 21,920 | 21% | 1.160 |
| B3 | 654 | 727 | 977 | 100% | 1.030 |
| M | 1,032 | 1,190 | 1,733 | 100% | 1.666 |
| **M+** | **936** | **1,046** | **1,488** | **100%** | **1.000** |
| REF | 654 | 741 | 977 | 100% | 1.000 |

![Tokens contra tamaño del grafo](results/final/tokens_por_zona.png)
![Compromiso tokens contra calidad](results/final/tradeoff_tokens_calidad.png)

### 7.2 Cambios del usuario sin volver a llamar a la herramienta

REF usa ~35% menos tokens que M+ para una sola pregunta, con la misma calidad. El valor del subgrafo
aparece cuando el usuario cambia algo:

| Cambio | M+ | REF (solo la ruta) |
|---|---|---|
| "Mejor visita primero tal POI" | **100%** en las 3 zonas | 2% |
| Tokens de la conversación completa (centro, mediana) | **1,770** | 2,417 |
| "Evita tal calle" | 0–2% | 0% |

![Seguimiento](results/final/seguimiento.png)

### 7.3 Presupuesto de tokens

Con B = 1,000 en el centro, 13 de 50 consultas reciben el subgrafo completo, 37 solo la ruta y 24 quedan
marcadas como fuera de presupuesto; **ρ = 1 en todas**. Ver `presupuesto.png`.

### 7.4 Evaluación con el LLM

Modelo `qwen2.5:7b` (Q4_K_M) local con Ollama; 5 consultas por zona (k = 1, 2, 3, 4, 6); mismo texto de la
herramienta en cada repetición. Similitud = SequenceMatcher entre la secuencia de calles con nombre que
narra el LLM y la de la ruta que recibió.

| Método | Similitud tec (T = 0) | Similitud corredor | Similitud centro | Latencia (mediana) |
|---|---|---|---|---|
| B0, mapa completo | 0.05 | no cabe | no cabe | 90.5 s |
| M+ids, ruta solo en ids | 0.32 | 0.27 | 0.18 | 14–16 s |
| **M+, con `calles_ruta`** | **0.83** | **0.46** | **0.66** | **11–18 s** |
| REF | 0.78 | 0.62 | 0.63 | 11–12 s |

- **Sin poda, el LLM no puede:** con B0 solo el 40% de las respuestas a T = 0 fue un JSON válido.
- **El formato de la herramienta importa tanto como la poda:** con los nombres de calle, la similitud de
  M+ es 2.5–3.5 veces la de M+ids.
- **El algoritmo es determinista y el LLM no:** el algoritmo tomó las mismas decisiones en 150 de 150
  consultas entre procesos; el LLM, aun a T = 0, repitió la misma respuesta solo en el 53–93% de los pares.

**Recorrido completo por MCP** (`results/llm/mcp_demo.json`): el LLM decidió llamar a `plan_route` con las
coordenadas correctas; la consulta completa tardó 26.1 s. `plan_route` tarda 4.6 ms directo y 7.7 ms por MCP:
el costo de comunicación de MCP es 3.1 ms, menos del 0.02% del tiempo total, que domina el LLM.git status

### 7.5 Umbrales declarados antes de correr

| Umbral (`experiments/thresholds.json`) | M+ | ¿Se cumple? |
|---|---|---|
| Rutas válidas = 100% | 100% | ✓ |
| Cobertura de POI = 100% | 100% | ✓ |
| ρ p95 ≤ 1.10 | 1.000 | ✓ |
| Restricciones respetadas = 100% | 100% | ✓ |
| Determinismo = 100% | 150/150 | ✓ |
| Fidelidad exacta del LLM a T = 0 ≥ 95% | 0% (similitud 0.65) | ✗ |
| Consistencia del LLM a T = 0 ≥ 0.9 | 0.73 | ✗ |

Los umbrales del LLM no se cumplen con un modelo local de 7B. Se reportan tal cual: no se ajustaron después
de ver resultados. Las dos pruebas piloto que llevaron a agregar `calles_ruta` están en
`results/llm_piloto/` y `results/llm_piloto2/` (ver `CAMBIOS_lote3.md`).

## 8. Limitaciones y trabajo futuro

- **"Evita tal calle"** casi nunca se resuelve con el contexto: un árbol tiene un solo camino entre dos
  puntos. *Mejora:* agregar a H caminos alternativos (rutas disjuntas por tramo) y medir tokens contra
  porcentaje de cambios resueltos.
- **Fidelidad del LLM con rutas largas** (24–44 cambios de calle con k = 6). *Mejora:* simplificar zigzags
  cortos en `calles_ruta` (A > B > A cuando B dura pocos segundos) y repetir `llm_eval.py`; probar un modelo
  mayor.
- **λ no controla los tokens** (resultado negativo del M1). *Mejora:* cobrar tokens por cambio de calle (L1),
  sin suponer monotonía: se verificaría con correlación de Spearman.
- **POI concretos, no categorías** ("una farmacia"): Group Steiner Tree, como se planteó en el M1.
- Consultas entre intersecciones al azar; 3 zonas; tiempos estáticos de OSM.

## 9. Reproducir

Python 3.12 o 3.13. Probado en Windows 10 con un i3-8130U (12 GB) y con un Ryzen de 12 hilos (16 GB) +
RTX 3050 de 6 GB.

```powershell
git clone https://github.com/Ramon303/Midterm.git
cd Midterm
py -m venv .venv
.venv\Scripts\Activate.ps1                  # Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
python -m pytest                            # 28 pruebas
python experiments/benchmark.py --quick     # ~1 min
python experiments/benchmark.py             # ~10 min -> results/final/
```

Evaluación con LLM (requiere [Ollama](https://ollama.com) y una GPU; ~2 h con una RTX 3050 6GB VRAM):

```powershell
pip install -r requirements-llm.txt
ollama pull qwen2.5:7b
python experiments/llm_eval.py --quick      # ~5 min
python experiments/llm_eval.py              # -> results/llm/ (se puede reanudar)
python experiments/mcp_demo.py              # recorrido de punta a punta por MCP
```

- Los grafos de `data/*.graphml` están versionados, porque OSM cambia a diario.
- Las 150 consultas y sus respuestas de referencia están en `data/queries.json` (semilla 2038).
- Configuración en `experiments/config.json`; hardware y versiones de cada corrida en
  `results/final/environment.json` y `results/llm/model.json`.
- Los tiempos varían entre equipos; tokens, rutas, ρ y hashes no.

## 10. Estructura

```
src/
  road.py          grafo dirigido propio y conversión desde OSMnx
  algorithms.py    Dijkstra, Steiner de Mehlhorn, Held–Karp, ruta ordenada en dos fases,
                   restricciones C, vecino más cercano y 2-opt
  serialize.py     serialización con contracción de cadenas y calles_ruta; conteo o200k_base
  methods.py       B0, B1, B2, B3, M, M+, REF
  system.py        plan_route con la política de presupuesto
  followup.py      métrica de cambios del usuario
  llm_metrics.py   fidelidad, calles inventadas, consistencia
  mcp_server.py    servidor MCP con la herramienta plan_route
  data.py          descarga y caché de grafos de OSM
tests/             28 pruebas (NetworkX y fuerza bruta como oráculos)
experiments/
  config.json, thresholds.json   configuración y umbrales declarados
  make_queries.py, benchmark.py  consultas fijas y benchmark algorítmico
  llm_eval.py, mcp_demo.py       evaluación con LLM y demo por MCP
  run_prelim.py, plots.py        experimento preliminar del M1 (histórico)
results/
  final/           benchmark algorítmico (CSV, summary.md, gráficas)
  llm/             evaluación con LLM; llm_piloto*/ pruebas piloto
paper/             paper del Midterm 1 (LaTeX)
CAMBIOS_lote*.md   bitácora de cambios del Midterm 2, con el motivo de cada uno
```

## 11. Uso de herramientas de IA

Parte del código y la documentación del Midterm 2 se desarrolló con asistencia de Claude (Anthropic). El
equipo definió el proyecto, revisó y ejecutó cada cambio y validó los resultados en sus equipos; el motivo
de cada cambio está en `CAMBIOS_lote*.md`.

## Referencias

Las citas de métodos (Mehlhorn 1988, Kou–Markowsky–Berman 1981, Held–Karp 1962, Dreyfus–Wagner 1971),
datos (OpenStreetMap, OSMnx) y trabajo previo (MCP, "Lost in the Middle") están en
[`paper/refs.bib`](paper/refs.bib).
