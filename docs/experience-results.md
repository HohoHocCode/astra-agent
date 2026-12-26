# Phase 1.14 results

**Use Hybrid selectively for repeated ambiguous investigations.**
At 12 calls per task, the eight independent route cases used 39 calls
with warm Hybrid and 51 with Stateless. Both solved all eight. Hybrid
still took longer on the measured CPU workload.

Windows CPython 3.13.1. The [protocol](experience-benchmark.md) was
committed at `9ecceab`. Selection logic was fixed before scoring the check
projects. The initial run at `64b21cd` failed with four E30 flags. The
[documented regrade](experience-benchmark.md#erratum-after-the-first-check-run)
at `2e17034` retains the original flags. All tables below use the corrected
answer key. The projects are synthetic and share a generation scheme.

## Warm route subset, 12 calls

| Split | Tasks | Stateless calls → Hybrid | Reduction | Revisions | Hybrid reordered |
| --- | ---: | ---: | ---: | ---: | ---: |
| Development | 8 | 52 → 38 | 26.92% | 8 → 1 | 7 |
| Independent check | 8 | 51 → 39 | 23.53% | 8 → 2 | 6 |

The check reduction in revisions was 75%. Both splits exceeded the 10%
call and 30% revision thresholds. No earlier correct off, stateless or
general outcome was lost to Hybrid in the paired 640-cell grid. The
corrected oracle recorded zero false completions and zero invalid uses.
There were no Hybrid lookups on single-choice controls.

## All 32 cases

Each cell shows correct answers / total calls / revisions. The planner
is Adaptive for every cell, including at the four-call cap.

| Policy | Cold 4 | Warm 4 | Cold 12 | Warm 12 |
| --- | --- | --- | --- | --- |
| Off | 8 / 124 / 28 | 8 / 124 / 28 | 29 / 184 / 33 | 29 / 184 / 33 |
| Stateless | 8 / 120 / 24 | 8 / 120 / 24 | 32 / 175 / 24 | 32 / 175 / 24 |
| Route | 8 / 124 / 28 | 14 / 124 / 15 | 29 / 184 / 33 | 29 / 158 / 20 |
| General | 8 / 124 / 28 | 14 / 120 / 11 | 29 / 184 / 33 | 29 / 149 / 11 |
| Hybrid | 8 / 120 / 24 | 14 / 120 / 11 | 32 / 175 / 24 | 32 / 149 / 11 |

The full warm 12-call reduction versus Stateless was 26/175 or 14.86%.
At four calls, the same 120 calls yielded six more complete answers.
Three ordinary learning passes (E06, E18 and E30) exhausted a retry on
an oversized leaf after switching routes. They remain in every comparison.
Cold Hybrid has no learned advantage. At 12 calls it reached the same
outcomes as Stateless while attempting 24 lookups.

## Five warm passes on the independent 16 cases

Median and nearest-rank p95 are milliseconds per pass. The 400 probes
exclude 618.706 ms of shared one-time preparation. The 16-case pass
is assembled from per-case timings with rotated policy order.

| Policy | Correct | Calls | Revisions | Lookups | Median ms | p95 ms |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Off | 14 | 91 | 16 | 0 | 248.711 | 253.418 |
| Stateless | 16 | 87 | 12 | 0 | 244.415 | 256.127 |
| Route | 14 | 79 | 10 | 12 | 291.289 | 313.670 |
| General | 14 | 75 | 6 | 16 | 293.520 | 306.466 |
| Hybrid | 16 | 75 | 6 | 12 | 278.482 | 289.088 |

Five samples make p95 the maximum. These observations measure local
scripted tools. See [session costs](experience-cost-analysis.md) for
learning overhead and a different starting condition.
