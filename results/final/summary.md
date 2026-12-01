# Resultados del benchmark final (parte algorítmica)

Equipo: AMD64 Family 25 Model 80 Stepping 0, AuthenticAMD · 12 hilos · 15.9 GB RAM · Windows-10-10.0.19045-SP0 · Python 3.13.12. Tokenizador o200k_base.

Repeticiones por medición: 5 (tiempo = mediana). Consultas fijas: data/queries.json.

## Recursos y calidad por método

| Zona (n) | Método | Tokens (mediana) | ms (mediana) | KB pico | Rutas válidas | ρ media | ρ p95 | Reparaciones | Determinista |
|---|---|---:|---:|---:|---:|---:|---:|---:|:---:|
| tec (591) | B0 | 10,247 | 3.8 | 361 | — | — | — | — | sí |
| tec (591) | B1 | 682 | 1.3 | 122 | 50/50 | 1.250 | 1.652 | — | sí |
| tec (591) | B2 | 4,055 | 4.7 | 191 | 23/50 | 1.012 | 1.033 | — | sí |
| tec (591) | B3 | 654 | 2.1 | 159 | 50/50 | 1.002 | 1.023 | — | sí |
| tec (591) | M | 1,032 | 4.9 | 337 | 50/50 | 1.180 | 1.666 | 5.0 | sí |
| tec (591) | M+ | 936 | 5.3 | 298 | 50/50 | 1.000 | 1.000 | 0.7 | sí |
| tec (591) | REF | 654 | 2.1 | 159 | 50/50 | 1.000 | 1.000 | — | sí |
| corredor (2204) | B0 | 45,837 | 16.4 | 1,807 | — | — | — | — | sí |
| corredor (2204) | B1 | 865 | 4.9 | 489 | 50/50 | 1.270 | 1.870 | — | sí |
| corredor (2204) | B2 | 9,572 | 12.1 | 349 | 8/50 | 1.142 | 1.313 | — | sí |
| corredor (2204) | B3 | 727 | 7.3 | 628 | 50/50 | 1.009 | 1.072 | — | sí |
| corredor (2204) | M | 1,190 | 14.9 | 1,541 | 50/50 | 1.154 | 1.577 | 5.6 | sí |
| corredor (2204) | M+ | 1,046 | 17.0 | 1,353 | 50/50 | 1.000 | 1.000 | 1.0 | sí |
| corredor (2204) | REF | 741 | 7.5 | 628 | 50/50 | 1.000 | 1.000 | — | sí |
| centro (11509) | B0 | 254,893 | 100.2 | 9,735 | — | — | — | — | sí |
| centro (11509) | B1 | 1,190 | 30.4 | 2,494 | 50/50 | 1.219 | 1.598 | — | sí |
| centro (11509) | B2 | 21,920 | 56.2 | 985 | 0/50 | — | — | — | sí |
| centro (11509) | B3 | 977 | 66.9 | 4,854 | 50/50 | 1.003 | 1.030 | — | sí |
| centro (11509) | M | 1,733 | 114.5 | 7,958 | 50/50 | 1.269 | 1.810 | 7.2 | sí |
| centro (11509) | M+ | 1,488 | 126.7 | 7,982 | 50/50 | 1.000 | 1.000 | 1.0 | sí |
| centro (11509) | REF | 977 | 66.9 | 4,854 | 50/50 | 1.000 | 1.000 | — | sí |

Ahorro de tokens de M+ frente a B0 (mediana B0 / mediana M+): tec 10.9×, corredor 43.8×, centro 171.4×.

Throughput de M+ (consultas por segundo, 1 hilo): tec 189.7, corredor 58.8, centro 7.9.

## Seguimiento: cambios del usuario sin volver a llamar a la herramienta

Orden: "mejor visita primero el POI p" (k ≥ 2). Evitar calle: "evita la calle X" (X está en la ruta propuesta).

| Zona | Método | Cambio | Se resuelve con el contexto entregado | ρ de esa respuesta (media) | Tokens de la sesión (mediana) |
|---|---|---|---:|---:|---:|
| tec | B1 | orden | 14/40 (35%) | 1.411 | 1,300 |
| tec | B1 | evitar_calle | 0/50 (0%) | — | 1,418 |
| tec | B2 | orden | 17/44 (39%) | 1.049 | 6,472 |
| tec | B2 | evitar_calle | 16/50 (32%) | 1.034 | 6,840 |
| tec | B3 | orden | 0/40 (0%) | — | 1,377 |
| tec | B3 | evitar_calle | 0/50 (0%) | — | 1,296 |
| tec | M | orden | 40/40 (100%) | 1.239 | 1,106 |
| tec | M | evitar_calle | 3/50 (6%) | 1.114 | 2,088 |
| tec | M+ | orden | 40/40 (100%) | 1.302 | 1,012 |
| tec | M+ | evitar_calle | 0/50 (0%) | — | 1,885 |
| tec | REF | orden | 1/40 (2%) | 1.632 | 1,349 |
| tec | REF | evitar_calle | 0/50 (0%) | — | 1,296 |
| corredor | B1 | orden | 17/40 (42%) | 1.800 | 1,488 |
| corredor | B1 | evitar_calle | 0/50 (0%) | — | 1,808 |
| corredor | B2 | orden | 3/45 (7%) | 1.097 | 19,262 |
| corredor | B2 | evitar_calle | 7/50 (14%) | 1.161 | 17,686 |
| corredor | B3 | orden | 3/40 (8%) | 1.529 | 1,544 |
| corredor | B3 | evitar_calle | 0/50 (0%) | — | 1,484 |
| corredor | M | orden | 40/40 (100%) | 1.236 | 1,302 |
| corredor | M | evitar_calle | 3/50 (6%) | 1.175 | 2,502 |
| corredor | M+ | orden | 40/40 (100%) | 1.380 | 1,118 |
| corredor | M+ | evitar_calle | 1/50 (2%) | 1.338 | 2,108 |
| corredor | REF | orden | 1/40 (2%) | 1.518 | 1,581 |
| corredor | REF | evitar_calle | 0/50 (0%) | — | 1,484 |
| centro | B1 | orden | 9/40 (22%) | 1.915 | 2,284 |
| centro | B1 | evitar_calle | 0/50 (0%) | — | 2,534 |
| centro | B2 | orden | 0/50 (0%) | — | 43,841 |
| centro | B2 | evitar_calle | 0/50 (0%) | — | 43,841 |
| centro | B3 | orden | 1/40 (2%) | 1.686 | 2,384 |
| centro | B3 | evitar_calle | 0/50 (0%) | — | 2,108 |
| centro | M | orden | 40/40 (100%) | 1.413 | 2,136 |
| centro | M | evitar_calle | 5/50 (10%) | 1.326 | 3,718 |
| centro | M+ | orden | 40/40 (100%) | 1.540 | 1,770 |
| centro | M+ | evitar_calle | 0/50 (0%) | — | 2,985 |
| centro | REF | orden | 1/40 (2%) | 1.686 | 2,417 |
| centro | REF | evitar_calle | 0/50 (0%) | — | 2,108 |

## Presupuesto de tokens (política de plan_route)

| Zona | B | Nivel subgrafo | Nivel ruta | Fuera de presupuesto | ρ media |
|---|---|---:|---:|---:|---:|
| tec | sin límite | 50/50 | 0/50 | 0/50 | 1.000 |
| tec | 2000 | 50/50 | 0/50 | 0/50 | 1.000 |
| tec | 1000 | 29/50 | 21/50 | 3/50 | 1.000 |
| tec | 500 | 7/50 | 43/50 | 33/50 | 1.000 |
| corredor | sin límite | 50/50 | 0/50 | 0/50 | 1.000 |
| corredor | 2000 | 49/50 | 1/50 | 0/50 | 1.000 |
| corredor | 1000 | 23/50 | 27/50 | 11/50 | 1.000 |
| corredor | 500 | 7/50 | 43/50 | 36/50 | 1.000 |
| centro | sin límite | 50/50 | 0/50 | 0/50 | 1.000 |
| centro | 2000 | 33/50 | 17/50 | 0/50 | 1.000 |
| centro | 1000 | 13/50 | 37/50 | 24/50 | 1.000 |
| centro | 500 | 2/50 | 48/50 | 44/50 | 1.000 |

## Tiempo por etapa de M+ (mediana, ms)

| Zona | ruta optima | simetrizar | steiner | reparacion y held karp | serializar | tokenizar |
|---|---:|---:|---:|---:|---:|---:|
| tec | 1.9 | 0.9 | 0.8 | 1.2 | 0.5 | 0.2 |
| corredor | 6.8 | 3.5 | 2.7 | 2.8 | 0.7 | 0.3 |
| centro | 66.9 | 33.2 | 22.9 | 11.0 | 1.4 | 0.5 |

Held–Karp aislado contra k: k=2: 0.0 ms, k=4: 0.0 ms, k=6: 0.2 ms, k=8: 1.4 ms, k=10: 9.8 ms, k=12: 106.7 ms. Un Dijkstra completo: tec 0.7 ms, corredor 2.5 ms, centro 16.5 ms.

## Umbrales (declarados antes de correr en experiments/thresholds.json)

| Umbral | Método | Valor obtenido | Meta | ¿Se cumple? |
|---|---|---:|---:|:---:|
| Rutas válidas | M+ | 100% | ≥ 100% | ✓ |
| Cobertura de POI | M+ | 100% | ≥ 100% | ✓ |
| ρ p95 | M+ | 1.000 | ≤ 1.1 | ✓ |
| Determinismo (5 corridas) | M+ | 100% | ≥ 100% | ✓ |
| Rutas válidas | M | 100% | ≥ 100% | ✓ |
| Cobertura de POI | M | 100% | ≥ 100% | ✓ |
| ρ p95 | M | 1.666 | ≤ 1.1 | ✗ |
| Determinismo (5 corridas) | M | 100% | ≥ 100% | ✓ |
| Rutas válidas | B3 | 100% | ≥ 100% | ✓ |
| Cobertura de POI | B3 | 100% | ≥ 100% | ✓ |
| ρ p95 | B3 | 1.030 | ≤ 1.1 | ✓ |
| Determinismo (5 corridas) | B3 | 100% | ≥ 100% | ✓ |
| Rutas válidas | B1 | 100% | ≥ 100% | ✓ |
| Cobertura de POI | B1 | 100% | ≥ 100% | ✓ |
| ρ p95 | B1 | 1.682 | ≤ 1.1 | ✗ |
| Determinismo (5 corridas) | B1 | 100% | ≥ 100% | ✓ |
| Rutas válidas | B2 | 21% | ≥ 100% | ✗ |
| Cobertura de POI | B2 | 21% | ≥ 100% | ✗ |
| ρ p95 | B2 | 1.160 | ≤ 1.1 | ✗ |
| Determinismo (5 corridas) | B2 | 100% | ≥ 100% | ✓ |
| Rutas válidas | REF | 100% | ≥ 100% | ✓ |
| Cobertura de POI | REF | 100% | ≥ 100% | ✓ |
| ρ p95 | REF | 1.000 | ≤ 1.1 | ✓ |
| Determinismo (5 corridas) | REF | 100% | ≥ 100% | ✓ |
| Restricciones respetadas | todos | 100% (verificado con assert en cada nueva llamada) | ≥ 100% | ✓ |
| Determinismo entre procesos (PYTHONHASHSEED=999) | B1, B3, M, M+, REF | 150/150 decisiones iguales | 100% | ✓ |

Los umbrales del LLM (fidelidad y consistencia) se reportan en la evaluación con LLM.
