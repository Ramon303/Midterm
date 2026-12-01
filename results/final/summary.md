# Resultados del benchmark final (parte algorítmica)

Equipo: AMD64 Family 25 Model 80 Stepping 0, AuthenticAMD · 12 hilos · 15.9 GB RAM · Windows-10-10.0.19045-SP0 · Python 3.13.12. Tokenizador o200k_base.

Repeticiones por medición: 5 (tiempo = mediana). Consultas fijas: data/queries.json.

## Recursos y calidad por método

| Zona (n) | Método | Tokens (mediana) | ms (mediana) | KB pico | Rutas válidas | ρ media | ρ p95 | Reparaciones | Determinista |
|---|---|---:|---:|---:|---:|---:|---:|---:|:---:|
| tec (591) | B0 | 10,247 | 3.5 | 361 | — | — | — | — | sí |
| tec (591) | B1 | 508 | 1.4 | 122 | 50/50 | 1.250 | 1.652 | — | sí |
| tec (591) | B2 | 4,055 | 5.1 | 191 | 23/50 | 1.012 | 1.033 | — | sí |
| tec (591) | B3 | 476 | 2.1 | 159 | 50/50 | 1.002 | 1.023 | — | sí |
| tec (591) | M | 838 | 4.8 | 337 | 50/50 | 1.180 | 1.666 | 5.0 | sí |
| tec (591) | M+ | 758 | 5.3 | 298 | 50/50 | 1.000 | 1.000 | 0.7 | sí |
| tec (591) | REF | 476 | 2.1 | 159 | 50/50 | 1.000 | 1.000 | — | sí |
| corredor (2204) | B0 | 45,837 | 14.7 | 1,807 | — | — | — | — | sí |
| corredor (2204) | B1 | 622 | 4.9 | 489 | 50/50 | 1.270 | 1.870 | — | sí |
| corredor (2204) | B2 | 9,572 | 12.7 | 349 | 8/50 | 1.142 | 1.313 | — | sí |
| corredor (2204) | B3 | 530 | 7.5 | 628 | 50/50 | 1.009 | 1.072 | — | sí |
| corredor (2204) | M | 988 | 15.3 | 1,541 | 50/50 | 1.154 | 1.577 | 5.6 | sí |
| corredor (2204) | M+ | 838 | 17.4 | 1,353 | 50/50 | 1.000 | 1.000 | 1.0 | sí |
| corredor (2204) | REF | 537 | 8.1 | 628 | 50/50 | 1.000 | 1.000 | — | sí |
| centro (11509) | B0 | 254,893 | 112.7 | 9,735 | — | — | — | — | sí |
| centro (11509) | B1 | 854 | 29.2 | 2,494 | 50/50 | 1.219 | 1.598 | — | sí |
| centro (11509) | B2 | 21,920 | 54.8 | 985 | 0/50 | — | — | — | sí |
| centro (11509) | B3 | 702 | 63.0 | 4,854 | 50/50 | 1.003 | 1.030 | — | sí |
| centro (11509) | M | 1,422 | 98.5 | 7,958 | 50/50 | 1.269 | 1.810 | 7.2 | sí |
| centro (11509) | M+ | 1,192 | 117.6 | 7,982 | 50/50 | 1.000 | 1.000 | 1.0 | sí |
| centro (11509) | REF | 702 | 61.0 | 4,854 | 50/50 | 1.000 | 1.000 | — | sí |

Ahorro de tokens de M+ frente a B0 (mediana B0 / mediana M+): tec 13.5×, corredor 54.7×, centro 213.8×.

Throughput de M+ (consultas por segundo, 1 hilo): tec 187.7, corredor 57.4, centro 8.5.

## Seguimiento: cambios del usuario sin volver a llamar a la herramienta

Orden: "mejor visita primero el POI p" (k ≥ 2). Evitar calle: "evita la calle X" (X está en la ruta propuesta).

| Zona | Método | Cambio | Se resuelve con el contexto entregado | ρ de esa respuesta (media) | Tokens de la sesión (mediana) |
|---|---|---|---:|---:|---:|
| tec | B1 | orden | 14/40 (35%) | 1.411 | 938 |
| tec | B1 | evitar_calle | 0/50 (0%) | — | 1,039 |
| tec | B2 | orden | 17/44 (39%) | 1.049 | 6,472 |
| tec | B2 | evitar_calle | 16/50 (32%) | 1.034 | 6,840 |
| tec | B3 | orden | 0/40 (0%) | — | 1,004 |
| tec | B3 | evitar_calle | 0/50 (0%) | — | 958 |
| tec | M | orden | 40/40 (100%) | 1.239 | 890 |
| tec | M | evitar_calle | 3/50 (6%) | 1.114 | 1,721 |
| tec | M+ | orden | 40/40 (100%) | 1.302 | 826 |
| tec | M+ | evitar_calle | 0/50 (0%) | — | 1,502 |
| tec | REF | orden | 1/40 (2%) | 1.632 | 995 |
| tec | REF | evitar_calle | 0/50 (0%) | — | 958 |
| corredor | B1 | orden | 17/40 (42%) | 1.800 | 1,088 |
| corredor | B1 | evitar_calle | 0/50 (0%) | — | 1,350 |
| corredor | B2 | orden | 3/45 (7%) | 1.097 | 19,262 |
| corredor | B2 | evitar_calle | 7/50 (14%) | 1.161 | 17,686 |
| corredor | B3 | orden | 3/40 (8%) | 1.529 | 1,116 |
| corredor | B3 | evitar_calle | 0/50 (0%) | — | 1,083 |
| corredor | M | orden | 40/40 (100%) | 1.236 | 1,068 |
| corredor | M | evitar_calle | 3/50 (6%) | 1.175 | 2,022 |
| corredor | M+ | orden | 40/40 (100%) | 1.380 | 940 |
| corredor | M+ | evitar_calle | 1/50 (2%) | 1.338 | 1,702 |
| corredor | REF | orden | 1/40 (2%) | 1.518 | 1,143 |
| corredor | REF | evitar_calle | 0/50 (0%) | — | 1,092 |
| centro | B1 | orden | 9/40 (22%) | 1.915 | 1,651 |
| centro | B1 | evitar_calle | 0/50 (0%) | — | 1,832 |
| centro | B2 | orden | 0/50 (0%) | — | 43,841 |
| centro | B2 | evitar_calle | 0/50 (0%) | — | 43,841 |
| centro | B3 | orden | 1/40 (2%) | 1.686 | 1,677 |
| centro | B3 | evitar_calle | 0/50 (0%) | — | 1,511 |
| centro | M | orden | 40/40 (100%) | 1.413 | 1,750 |
| centro | M | evitar_calle | 5/50 (10%) | 1.326 | 2,950 |
| centro | M+ | orden | 40/40 (100%) | 1.540 | 1,426 |
| centro | M+ | evitar_calle | 0/50 (0%) | — | 2,410 |
| centro | REF | orden | 1/40 (2%) | 1.686 | 1,730 |
| centro | REF | evitar_calle | 0/50 (0%) | — | 1,511 |

## Presupuesto de tokens (política de plan_route)

| Zona | B | Nivel subgrafo | Nivel ruta | Fuera de presupuesto | ρ media |
|---|---|---:|---:|---:|---:|
| tec | sin límite | 50/50 | 0/50 | 0/50 | 1.000 |
| tec | 2000 | 50/50 | 0/50 | 0/50 | 1.000 |
| tec | 1000 | 47/50 | 3/50 | 0/50 | 1.000 |
| tec | 500 | 10/50 | 40/50 | 20/50 | 1.000 |
| corredor | sin límite | 50/50 | 0/50 | 0/50 | 1.000 |
| corredor | 2000 | 50/50 | 0/50 | 0/50 | 1.000 |
| corredor | 1000 | 34/50 | 16/50 | 0/50 | 1.000 |
| corredor | 500 | 10/50 | 40/50 | 29/50 | 1.000 |
| centro | sin límite | 50/50 | 0/50 | 0/50 | 1.000 |
| centro | 2000 | 47/50 | 3/50 | 0/50 | 1.000 |
| centro | 1000 | 22/50 | 28/50 | 10/50 | 1.000 |
| centro | 500 | 2/50 | 48/50 | 36/50 | 1.000 |

## Tiempo por etapa de M+ (mediana, ms)

| Zona | ruta optima | simetrizar | steiner | reparacion y held karp | serializar | tokenizar |
|---|---:|---:|---:|---:|---:|---:|
| tec | 1.8 | 0.8 | 0.7 | 1.1 | 0.4 | 0.2 |
| corredor | 7.2 | 4.1 | 2.8 | 2.9 | 0.7 | 0.3 |
| centro | 65.1 | 30.7 | 22.1 | 11.0 | 1.3 | 0.4 |

Held–Karp aislado contra k: k=2: 0.0 ms, k=4: 0.0 ms, k=6: 0.2 ms, k=8: 1.4 ms, k=10: 9.7 ms, k=12: 95.8 ms. Un Dijkstra completo: tec 0.7 ms, corredor 2.7 ms, centro 17.8 ms.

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
