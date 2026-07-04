# Latency Profile Report

This report summarizes the latency measurements collected during synthetic load profiling.

## Results

| load_level | p50 | p95 | p99 | error_rate |
|------------|-----|-----|-----|------------|
| 1 | 16.90 | 32.79 | 40.74 | 0.00 |
| 5 | 8.94 | 31.41 | 33.27 | 0.01 |
| 10 | 24.71 | 50.38 | 71.77 | 0.00 |
| 25 | 71.68 | 218.07 | 257.21 | 0.00 |
| 50 | 109.52 | 152.86 | 158.74 | 0.00 |

## Latency Chart

![Latency vs Load](charts\latency-vs-load.png)

## Latency Knee

The latency knee was identified at load level **25**. A derivative threshold of **20 ms** was used. The observed p95 derivative at the knee was **167.69 ms**.

## Analysis

Latency generally increased with higher concurrent load. The p95 and p99 latency curves increased more rapidly than p50, indicating that tail latency becomes more significant under heavier traffic. Error rates remained low throughout the experiment, suggesting that the service maintained functional correctness while latency became the primary scalability concern.