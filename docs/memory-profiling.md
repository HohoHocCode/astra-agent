# Profiling Hybrid memory

Run `py -3.13 -I -B -S run.py experience profile` from a Windows checkout.
Twenty empty-start development sessions cover four repeat rates five
times each, for 320 investigations. Hybrid retains its per-operation
disk connections. This experiment uses no owner history.

## How to read the report

`memory_profiler.Profiler` uses a local synchronous clock and a stack of
nested spans. On return, a parent subtracts its child durations. Only
numeric totals and fixed counters are exported. No queries, SQL text,
paths, snippets or record values are collected by the profiler.

| Group | What is timed |
| --- | --- |
| path_check | Checked directory, file and sidecar resolution |
| connection_open, connection_setup | SQLite connect and configuration |
| begin, schema_check, limits | Starting transactions, checking schema and enforcing caps |
| lookup, validation | Retrieval outside eligibility checks, then eligibility separately |
| extraction, record | Rebuilding evidence and admitting observations |
| commit, rollback, close | Ending transactions and releasing handles |

`memory_ms` sums the exclusive spans. `other_ms` is the remaining
session time, including ordinary planning, auditing, wrapper and timer
overhead. The planner's inclusive read and write clocks form a separate
view. Never add those to the exclusive spans. A failed operation can
still contribute an attempted span. Experiments reject hidden fallback.

## Local development measurements

| Repeats | Opens | Writes | Median read ms | Median write ms | Median exclusive memory ms |
| --- | ---: | ---: | ---: | ---: | ---: |
| 0% | 23 | 12 | 53.495 | 116.770 | 163.580 |
| 25% | 20 | 9 | 49.582 | 82.422 | 124.971 |
| 50% | 17 | 6 | 43.492 | 62.817 | 100.237 |
| 75% | 14 | 3 | 44.479 | 39.213 | 76.667 |

Writing accounted for 61.56% of summed inclusive read and write time.
Across all 20 sessions, commit spans took 576.63 ms, checked paths
448.57 ms, connection opening 423.81 ms, record admission 345.69 ms
and extraction 82.05 ms. We therefore ran the separate
[admission experiment](storage-policy.md).

Five independent subprocess samples measured empty Python at 64.72 ms
median and 72.75 ms p95. A full P11 CLI call with memory off took
357.55 ms median and 385.97 ms p95. The latter includes imports and
the investigation. These are round trips, outside the storage workload.
At five samples p95 is the maximum. A persistent connection within one
process cannot save startup costs of another process.
