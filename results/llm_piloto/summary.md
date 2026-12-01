# Evaluación con LLM

Modelo qwen2.5:7b (Q4_K_M, digest 845dbda0ea48), Ollama 0.40.19, local. top_p=1.0, semillas desde 2038, num_predict=512. Mismo texto de la herramienta en todas las repeticiones.

Fidelidad: el LLM narra exactamente la secuencia de calles de la ruta que le dio la herramienta (para B0, que no trae ruta, se compara con la ruta óptima). Similitud: SequenceMatcher en [0, 1]. Inventadas: calles que menciona y no están en el texto. Consistencia: pares de repeticiones con la misma secuencia.

| Zona | Método | T | Llamadas | Fidelidad exacta | Similitud | Inventadas/resp. | JSON válido | Tokens entrada (o200k / modelo) | Tokens salida | Latencia s (mediana) | Consistencia |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| tec | B0 | 0.0 | 1 | 0% | 0.00 | 0.00 | 0% | 10,251 / 14236 | 512 | 102.0 | 1.00 |
| tec | B0 | 0.7 | 1 | 0% | 0.06 | 0.00 | 100% | 10,251 / 14236 | 344 | 50.3 | 1.00 |
| tec | B1 | 0.0 | 1 | 0% | 0.25 | 0.00 | 100% | 644 / 1019 | 491 | 30.3 | 1.00 |
| tec | B1 | 0.7 | 1 | 0% | 0.23 | 0.00 | 100% | 644 / 1019 | 475 | 24.2 | 1.00 |
| tec | B3 | 0.0 | 1 | 0% | 0.27 | 0.00 | 100% | 579 / 932 | 295 | 17.1 | 1.00 |
| tec | B3 | 0.7 | 1 | 0% | 0.21 | 1.00 | 100% | 579 / 932 | 323 | 17.2 | 1.00 |
| tec | M+ | 0.0 | 1 | 0% | 0.00 | 0.00 | 0% | 667 / 1035 | 512 | 28.7 | 1.00 |
| tec | M+ | 0.7 | 1 | 0% | 0.00 | 0.00 | 0% | 667 / 1035 | 512 | 27.3 | 1.00 |
| tec | REF | 0.0 | 1 | 0% | 0.25 | 0.00 | 100% | 579 / 932 | 355 | 19.1 | 1.00 |
| tec | REF | 0.7 | 1 | 0% | 0.21 | 1.00 | 100% | 579 / 932 | 323 | 17.8 | 1.00 |
| corredor | B1 | 0.0 | 1 | 0% | 0.00 | 0.00 | 0% | 821 / 1272 | 512 | 32.8 | 1.00 |
| corredor | B1 | 0.7 | 1 | 0% | 0.18 | 0.00 | 100% | 821 / 1272 | 395 | 21.2 | 1.00 |
| corredor | B3 | 0.0 | 1 | 0% | 0.00 | 0.00 | 0% | 642 / 1042 | 512 | 27.4 | 1.00 |
| corredor | B3 | 0.7 | 1 | 0% | 0.23 | 0.00 | 100% | 642 / 1042 | 485 | 24.8 | 1.00 |
| corredor | M+ | 0.0 | 1 | 0% | 0.00 | 0.00 | 0% | 694 / 1108 | 512 | 27.6 | 1.00 |
| corredor | M+ | 0.7 | 1 | 0% | 0.00 | 0.00 | 0% | 694 / 1108 | 512 | 27.3 | 1.00 |
| corredor | REF | 0.0 | 1 | 0% | 0.44 | 0.00 | 100% | 533 / 899 | 487 | 26.6 | 1.00 |
| corredor | REF | 0.7 | 1 | 0% | 0.39 | 0.00 | 100% | 533 / 899 | 441 | 22.8 | 1.00 |
| centro | B1 | 0.0 | 1 | 0% | 0.00 | 0.00 | 0% | 670 / 1033 | 512 | 28.3 | 1.00 |
| centro | B1 | 0.7 | 1 | 0% | 0.26 | 1.00 | 100% | 670 / 1033 | 399 | 21.7 | 1.00 |
| centro | B3 | 0.0 | 1 | 0% | 0.31 | 0.00 | 100% | 562 / 905 | 297 | 17.8 | 1.00 |
| centro | B3 | 0.7 | 1 | 0% | 0.27 | 0.00 | 100% | 562 / 905 | 244 | 13.5 | 1.00 |
| centro | M+ | 0.0 | 1 | 0% | 0.00 | 0.00 | 0% | 871 / 1291 | 512 | 29.4 | 1.00 |
| centro | M+ | 0.7 | 1 | 0% | 0.21 | 0.00 | 100% | 871 / 1291 | 415 | 23.6 | 1.00 |
| centro | REF | 0.0 | 1 | 0% | 0.31 | 0.00 | 100% | 562 / 905 | 297 | 15.5 | 1.00 |
| centro | REF | 0.7 | 1 | 0% | 0.27 | 0.00 | 100% | 562 / 905 | 244 | 16.9 | 1.00 |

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
| Fidelidad (T=0) | REF | 0% | ≥ 95% | ✗ |
| Consistencia (T=0) | REF | 1.00 | ≥ 0.9 | ✓ |