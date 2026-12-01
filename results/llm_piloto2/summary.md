# Evaluación con LLM

Modelo qwen2.5:7b (Q4_K_M, digest 845dbda0ea48), Ollama 0.40.19, local. top_p=1.0, semillas desde 2038, num_predict=256. Mismo texto de la herramienta en todas las repeticiones.

Fidelidad: el LLM narra exactamente la secuencia de calles de la ruta que le dio la herramienta (para B0, que no trae ruta, se compara con la ruta óptima). Similitud: SequenceMatcher en [0, 1]. Inventadas: calles que menciona y no están en el texto. Consistencia: pares de repeticiones con la misma secuencia.

| Zona | Método | T | Llamadas | Fidelidad exacta | Similitud | Inventadas/resp. | JSON válido | Tokens entrada (o200k / modelo) | Tokens salida | Latencia s (mediana) | Consistencia |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| tec | B0 | 0.0 | 1 | 0% | 0.00 | 0.00 | 0% | 10,251 / 14250 | 256 | 74.3 | 1.00 |
| tec | B0 | 0.7 | 1 | 0% | 0.07 | 1.00 | 100% | 10,251 / 14250 | 142 | 21.2 | 1.00 |
| tec | B1 | 0.0 | 1 | 0% | 0.60 | 0.00 | 100% | 922 / 1362 | 246 | 19.4 | 1.00 |
| tec | B1 | 0.7 | 1 | 0% | 0.37 | 0.00 | 100% | 922 / 1362 | 217 | 11.8 | 1.00 |
| tec | B3 | 0.0 | 1 | 0% | 0.37 | 0.00 | 100% | 826 / 1236 | 168 | 11.3 | 1.00 |
| tec | B3 | 0.7 | 1 | 0% | 0.54 | 0.00 | 100% | 826 / 1236 | 231 | 12.7 | 1.00 |
| tec | M+ | 0.0 | 1 | 0% | 0.55 | 0.00 | 100% | 914 / 1339 | 128 | 10.3 | 1.00 |
| tec | M+ | 0.7 | 1 | 0% | 0.41 | 0.00 | 100% | 914 / 1339 | 126 | 9.3 | 1.00 |
| tec | M+ids | 0.0 | 1 | 0% | 0.21 | 0.00 | 100% | 667 / 1049 | 256 | 17.7 | 1.00 |
| tec | M+ids | 0.7 | 1 | 0% | 0.21 | 0.00 | 100% | 667 / 1049 | 153 | 9.9 | 1.00 |
| tec | REF | 0.0 | 1 | 0% | 0.37 | 0.00 | 100% | 826 / 1236 | 168 | 10.7 | 1.00 |
| tec | REF | 0.7 | 1 | 0% | 0.54 | 0.00 | 100% | 826 / 1236 | 231 | 15.9 | 1.00 |
| corredor | B1 | 0.0 | 1 | 0% | 0.00 | 0.00 | 0% | 1,156 / 1699 | 256 | 20.0 | 1.00 |
| corredor | B1 | 0.7 | 1 | 0% | 0.63 | 0.00 | 100% | 1,156 / 1699 | 233 | 16.1 | 1.00 |
| corredor | B3 | 0.0 | 1 | 0% | 0.37 | 0.00 | 100% | 900 / 1382 | 218 | 15.0 | 1.00 |
| corredor | B3 | 0.7 | 1 | 0% | 0.54 | 0.00 | 100% | 900 / 1382 | 246 | 16.8 | 1.00 |
| corredor | M+ | 0.0 | 1 | 0% | 0.72 | 0.00 | 100% | 891 / 1370 | 174 | 14.8 | 1.00 |
| corredor | M+ | 0.7 | 1 | 0% | 0.75 | 0.00 | 100% | 891 / 1370 | 179 | 10.2 | 1.00 |
| corredor | M+ids | 0.0 | 1 | 0% | 0.41 | 0.00 | 100% | 694 / 1122 | 256 | 15.7 | 1.00 |
| corredor | M+ids | 0.7 | 1 | 0% | 0.36 | 0.00 | 100% | 694 / 1122 | 241 | 12.9 | 1.00 |
| corredor | REF | 0.0 | 1 | 0% | 0.69 | 0.00 | 100% | 730 / 1161 | 165 | 11.9 | 1.00 |
| corredor | REF | 0.7 | 1 | 0% | 0.74 | 0.00 | 100% | 730 / 1161 | 181 | 13.2 | 1.00 |
| centro | B1 | 0.0 | 1 | 0% | 0.41 | 0.00 | 100% | 931 / 1343 | 237 | 18.9 | 1.00 |
| centro | B1 | 0.7 | 1 | 0% | 0.43 | 0.00 | 100% | 931 / 1343 | 159 | 11.5 | 1.00 |
| centro | B3 | 0.0 | 1 | 0% | 0.67 | 0.00 | 100% | 805 / 1198 | 176 | 14.0 | 1.00 |
| centro | B3 | 0.7 | 1 | 0% | 0.63 | 0.00 | 100% | 805 / 1198 | 145 | 10.5 | 1.00 |
| centro | M+ | 0.0 | 1 | 0% | 0.65 | 0.00 | 100% | 1,114 / 1584 | 186 | 15.8 | 1.00 |
| centro | M+ | 0.7 | 1 | 0% | 0.71 | 0.00 | 100% | 1,114 / 1584 | 226 | 15.8 | 1.00 |
| centro | M+ids | 0.0 | 1 | 0% | 0.20 | 0.00 | 100% | 871 / 1305 | 222 | 17.5 | 1.00 |
| centro | M+ids | 0.7 | 1 | 0% | 0.21 | 0.00 | 100% | 871 / 1305 | 211 | 15.0 | 1.00 |
| centro | REF | 0.0 | 1 | 0% | 0.67 | 0.00 | 100% | 805 / 1198 | 176 | 12.7 | 1.00 |
| centro | REF | 0.7 | 1 | 0% | 0.63 | 0.00 | 100% | 805 / 1198 | 145 | 10.6 | 1.00 |

Costo: el modelo corre local (0 USD por consulta). Para un costo de referencia, poner un precio público en config.json → llm.precio_usd_por_millon.

## Umbrales del LLM (declarados en experiments/thresholds.json)

| Umbral | Método | Valor | Meta | ¿Se cumple? |
|---|---|---:|---:|:---:|
| Fidelidad (T=0) | B0 | 0% | ≥ 95% | ✗ |
| Consistencia (T=0) | B0 | 1.00 | ≥ 0.9 | ✓ |
| Fidelidad (T=0) | B1 | 0% | ≥ 95% | ✗ |
| Consistencia (T=0) | B1 | 1.00 | ≥ 0.9 | ✓ |
| Fidelidad (T=0) | B3 | 0% | ≥ 95% | ✗ |
| Consistencia (T=0) | B3 | 1.00 | ≥ 0.9 | ✓ |
| Fidelidad (T=0) | M+ | 0% | ≥ 95% | ✗ |
| Consistencia (T=0) | M+ | 1.00 | ≥ 0.9 | ✓ |
| Fidelidad (T=0) | M+ids | 0% | ≥ 95% | ✗ |
| Consistencia (T=0) | M+ids | 1.00 | ≥ 0.9 | ✓ |
| Fidelidad (T=0) | REF | 0% | ≥ 95% | ✗ |
| Consistencia (T=0) | REF | 1.00 | ≥ 0.9 | ✓ |