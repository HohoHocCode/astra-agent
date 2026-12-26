# Phase 1.15 storage results

**RAM met the registered targets against per-operation Hybrid.** Reusing
a disk connection reduced cost, but missed two targets at 75% repeats.
None of the three Hybrid variants beat Stateless on median paired
elapsed time at any sampled repeat rate.

Windows CPython 3.13.1, CPU only. The [protocol](storage-benchmark.md)
was registered at `c0f916f` and the four arms fixed at `98dfe5e` before
the check run. The 5,120 investigations used the public E17–E32 inputs
with the documented [E30 correction](experience-benchmark.md#erratum-after-the-first-check-run).
Every arm answered all 16 tasks correctly in each schedule. Hybrid
variants matched per-task outcomes, calls, revisions and route choices.

## Session time

Median / nearest-rank p95 in milliseconds over 20 repetitions. Each row
uses the same ordered schedule for every arm. The clock includes setup,
source construction, indexing, planning, storage, evidence audit, grading
and connection teardown. It excludes creating and removing the temporary
directory and interpreter startup. Compare within this experiment. The
earlier 1.14 timer excluded some harness work.

| Repeats | Stateless | Hybrid disk | Retained disk | RAM |
| --- | ---: | ---: | ---: | ---: |
| 0% | 192.93 / 249.11 | 371.21 / 432.30 | 294.46 / 433.46 | 212.00 / 293.07 |
| 25% | 190.16 / 230.89 | 316.42 / 375.73 | 285.40 / 359.88 | 208.32 / 278.88 |
| 50% | 194.73 / 232.99 | 277.47 / 295.41 | 235.03 / 286.24 | 184.81 / 229.13 |
| 75% | 171.62 / 196.99 | 217.03 / 257.40 | 202.76 / 242.05 | 180.04 / 212.16 |

## Storage activity and memory cost

The three Hybrid variants made identical application writes. Each retained
mode opened one connection. The first read from an absent store opens none.
The last three columns show median exclusive memory milliseconds.

| Repeats | Calls, Stateless → Hybrid | Writes | Opens, original → retained | Hybrid disk | Retained disk | RAM |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 0% | 87 → 87 | 12 | 23 → 1 | 165.22 | 106.14 | 24.44 |
| 25% | 87 → 81 | 9 | 20 → 1 | 129.94 | 90.53 | 21.74 |
| 50% | 88 → 76 | 6 | 17 → 1 | 98.37 | 64.20 | 17.12 |
| 75% | 88 → 70 | 3 | 14 → 1 | 60.87 | 44.25 | 13.80 |

| Mode | Repeats | Fewer opens | Lower memory cost | Lower session time | All targets |
| --- | ---: | ---: | ---: | ---: | --- |
| Retained disk | 50% | 94.12% | 34.74% | 15.30% | Yes |
| Retained disk | 75% | 92.86% | 27.30% | 6.57% | No |
| RAM | 50% | 94.12% | 82.60% | 33.40% | Yes |
| RAM | 75% | 92.86% | 77.32% | 17.04% | Yes |

These target percentages compare marginal medians against ordinary Hybrid.
The break-even analysis below uses the median of within-rotation differences.

## Did saving calls save time?

| Repeats | RAM minus Stateless, paired median ms | RAM faster in | Extra latency per avoided call to tie |
| --- | ---: | ---: | ---: |
| 0% | +26.47 | 1/20 | No calls saved |
| 25% | +16.66 | 4/20 | 2.78 ms |
| 50% | +13.23 | 5/20 | 1.10 ms |
| 75% | +10.18 | 6/20 | 0.57 ms |

At 50%, RAM had a lower standalone median than Stateless while losing
15 of 20 pairs. Marginal medians need not come from the same rotation.
For the latency decision, the matched result takes priority. At 75% the
18 avoided calls would each need about 0.57 ms of additional latency to
offset the observed paired difference, holding other costs fixed. This
sensitivity calculation is not a model latency prediction.

The inputs and repetition mix are synthetic, timing varies by machine
and the RAM arm discards history on close. See [profiling](memory-profiling.md),
[scaling](memory-performance.md), [admission](storage-policy.md) and the
[decision record](decisions/0009-memory-optimization.md).
