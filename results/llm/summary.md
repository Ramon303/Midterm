# Evaluación con LLM

Modelo qwen2.5:7b (Q4_K_M, digest 845dbda0ea48), Ollama 0.40.19, local. top_p=1.0, semillas desde 2038, num_predict=400. Mismo texto de la herramienta en todas las repeticiones.

Fidelidad: el LLM narra exactamente la secuencia de calles con nombre de la ruta que le dio la herramienta (para B0, que no trae ruta, se compara con la ruta óptima). Los tramos 'sin nombre' de OSM se excluyen de ambas secuencias. Similitud: SequenceMatcher en [0, 1] (con y sin tramos sin nombre). Inventadas: calles que menciona y no están en el texto. Consistencia: pares de repeticiones con la misma secuencia.

| Zona | Método | T | Llamadas | Fidelidad exacta | Similitud (con nombre) | Similitud (todas) | Calles en la ruta | Inventadas/resp. | JSON válido | Tokens entrada (o200k / modelo) | Tokens salida | Latencia s (mediana) | Consistencia |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| tec | B0 | 0.0 | 5 | 0% | 0.05 | 0.04 | 30 | 0.00 | 40% | 10,251 / 14252 | 400 | 90.5 | 1.00 |
| tec | B0 | 0.7 | 5 | 0% | 0.13 | 0.12 | 30 | 0.20 | 100% | 10,251 / 14252 | 70 | 13.2 | 1.00 |
| tec | B1 | 0.0 | 10 | 40% | 0.70 | 0.63 | 30 | 0.00 | 100% | 692 / 1611 | 182 | 15.9 | 0.40 |
| tec | B1 | 0.7 | 15 | 20% | 0.65 | 0.60 | 30 | 0.13 | 93% | 692 / 1611 | 193 | 13.2 | 0.20 |
| tec | B3 | 0.0 | 10 | 40% | 0.76 | 0.70 | 30 | 0.00 | 100% | 610 / 1259 | 168 | 11.9 | 0.60 |
| tec | B3 | 0.7 | 15 | 20% | 0.79 | 0.74 | 30 | 0.00 | 100% | 610 / 1259 | 180 | 12.8 | 0.20 |
| tec | M+ | 0.0 | 10 | 0% | 0.83 | 0.76 | 30 | 0.00 | 100% | 914 / 1473 | 142 | 11.0 | 0.60 |
| tec | M+ | 0.7 | 15 | 0% | 0.77 | 0.70 | 30 | 0.13 | 100% | 914 / 1473 | 133 | 9.4 | 0.40 |
| tec | M+ids | 0.0 | 10 | 0% | 0.32 | 0.30 | 30 | 0.00 | 100% | 667 / 1279 | 213 | 15.5 | 0.20 |
| tec | M+ids | 0.7 | 15 | 0% | 0.30 | 0.29 | 30 | 0.00 | 93% | 667 / 1279 | 231 | 15.4 | 0.00 |
| tec | REF | 0.0 | 10 | 40% | 0.78 | 0.72 | 30 | 0.00 | 100% | 610 / 1236 | 168 | 11.2 | 1.00 |
| tec | REF | 0.7 | 15 | 20% | 0.75 | 0.69 | 30 | 0.00 | 100% | 610 / 1236 | 155 | 11.1 | 0.20 |
| corredor | B1 | 0.0 | 10 | 0% | 0.42 | 0.38 | 40 | 0.20 | 80% | 967 / 2449 | 288 | 17.1 | 0.60 |
| corredor | B1 | 0.7 | 15 | 0% | 0.40 | 0.36 | 40 | 0.20 | 80% | 967 / 2449 | 277 | 14.9 | 0.20 |
| corredor | B3 | 0.0 | 10 | 0% | 0.45 | 0.41 | 33 | 0.20 | 80% | 841 / 2042 | 218 | 11.7 | 1.00 |
| corredor | B3 | 0.7 | 15 | 0% | 0.46 | 0.41 | 33 | 0.20 | 87% | 841 / 2042 | 227 | 12.1 | 0.07 |
| corredor | M+ | 0.0 | 10 | 0% | 0.46 | 0.41 | 32 | 0.00 | 80% | 891 / 3134 | 174 | 10.7 | 0.80 |
| corredor | M+ | 0.7 | 15 | 0% | 0.55 | 0.49 | 32 | 0.27 | 93% | 891 / 3134 | 202 | 11.3 | 0.07 |
| corredor | M+ids | 0.0 | 10 | 0% | 0.27 | 0.25 | 32 | 0.00 | 80% | 694 / 2655 | 256 | 14.1 | 0.80 |
| corredor | M+ids | 0.7 | 15 | 0% | 0.25 | 0.22 | 32 | 0.07 | 73% | 694 / 2655 | 256 | 14.3 | 0.20 |
| corredor | REF | 0.0 | 10 | 0% | 0.62 | 0.57 | 32 | 0.20 | 100% | 730 / 1964 | 199 | 11.2 | 0.80 |
| corredor | REF | 0.7 | 15 | 0% | 0.49 | 0.45 | 32 | 0.20 | 87% | 730 / 1964 | 159 | 9.4 | 0.07 |
| centro | B1 | 0.0 | 10 | 0% | 0.69 | 0.57 | 24 | 0.00 | 100% | 931 / 2567 | 252 | 15.1 | 0.60 |
| centro | B1 | 0.7 | 15 | 0% | 0.57 | 0.47 | 24 | 0.07 | 87% | 931 / 2567 | 298 | 15.5 | 0.13 |
| centro | B3 | 0.0 | 10 | 0% | 0.64 | 0.54 | 24 | 0.00 | 80% | 805 / 2327 | 231 | 12.2 | 0.60 |
| centro | B3 | 0.7 | 15 | 0% | 0.63 | 0.53 | 24 | 0.00 | 87% | 805 / 2327 | 196 | 10.6 | 0.33 |
| centro | M+ | 0.0 | 10 | 0% | 0.66 | 0.57 | 24 | 0.00 | 80% | 1,114 / 3164 | 283 | 18.0 | 0.80 |
| centro | M+ | 0.7 | 15 | 0% | 0.74 | 0.62 | 24 | 0.00 | 100% | 1,114 / 3164 | 204 | 11.9 | 0.07 |
| centro | M+ids | 0.0 | 10 | 0% | 0.18 | 0.16 | 24 | 0.10 | 60% | 871 / 2696 | 278 | 15.0 | 0.80 |
| centro | M+ids | 0.7 | 15 | 0% | 0.20 | 0.17 | 24 | 0.20 | 73% | 871 / 2696 | 253 | 13.5 | 0.20 |
| centro | REF | 0.0 | 10 | 0% | 0.63 | 0.53 | 24 | 0.00 | 80% | 805 / 2235 | 231 | 12.3 | 1.00 |
| centro | REF | 0.7 | 15 | 0% | 0.67 | 0.57 | 24 | 0.13 | 93% | 805 / 2235 | 196 | 10.5 | 0.27 |

Costo: el modelo corre local (0 USD por consulta). Para un costo de referencia, poner un precio público en config.json → llm.precio_usd_por_millon.

## Umbrales del LLM (declarados en experiments/thresholds.json)

| Umbral | Método | Valor | Meta | ¿Se cumple? |
|---|---|---:|---:|:---:|
| Fidelidad exacta (T=0) | B0 | 0% (similitud 0.05) | ≥ 95% | ✗ |
| Consistencia (T=0) | B0 | 1.00 | ≥ 0.9 | ✓ |
| Fidelidad exacta (T=0) | B1 | 13% (similitud 0.60) | ≥ 95% | ✗ |
| Consistencia (T=0) | B1 | 0.53 | ≥ 0.9 | ✗ |
| Fidelidad exacta (T=0) | B3 | 13% (similitud 0.62) | ≥ 95% | ✗ |
| Consistencia (T=0) | B3 | 0.73 | ≥ 0.9 | ✗ |
| Fidelidad exacta (T=0) | M+ | 0% (similitud 0.65) | ≥ 95% | ✗ |
| Consistencia (T=0) | M+ | 0.73 | ≥ 0.9 | ✗ |
| Fidelidad exacta (T=0) | M+ids | 0% (similitud 0.26) | ≥ 95% | ✗ |
| Consistencia (T=0) | M+ids | 0.60 | ≥ 0.9 | ✗ |
| Fidelidad exacta (T=0) | REF | 13% (similitud 0.68) | ≥ 95% | ✗ |
| Consistencia (T=0) | REF | 0.93 | ≥ 0.9 | ✓ |