# What a session costs from an empty database

Each check session has 16 investigations across four projects. Rotate
five policies across five runs at each repeat rate, giving 1,600 probes.
On a first occurrence, memory policies request learning. On repeats they
only read. Hybrid skips unnecessary writes on simple tasks. No injected
conflicts or preloaded stores participate. Changed and disputed cases
use ordinary inputs in these sessions.

Both Stateless and Hybrid answered all 16 at every rate. Lookup time
includes opening and validating the store. Write time includes extraction.
Session time sums each investigation from index construction through the
memory report. It excludes the external grader, temporary directory setup
and process launch.

| Repeat rate | Calls, Stateless → Hybrid | Revisions | Hybrid first + repeat calls | Writes | Median read / write ms |
| --- | --- | --- | --- | ---: | ---: |
| 0% | 87 → 87 | 12 → 12 | 87 + 0 | 12 | 74.940 / 171.029 |
| 25% | 87 → 81 | 12 → 9 | 65 + 16 | 9 | 74.211 / 134.970 |
| 50% | 88 → 76 | 12 → 6 | 44 + 32 | 6 | 75.606 / 97.575 |
| 75% | 88 → 70 | 12 → 3 | 22 + 48 | 3 | 51.545 / 45.288 |

Hybrid made 12 lookup attempts per session. Median paired overhead is
the median of each rotation's Hybrid time minus its matched Stateless
time. It can differ from subtracting the two marginal medians.

| Repeats | Stateless median / p95 ms | Hybrid median / p95 ms | Median paired overhead ms |
| --- | ---: | ---: | ---: |
| 0% | 271.500 / 297.509 | 510.546 / 588.374 | +239.046 |
| 25% | 281.722 / 366.207 | 480.368 / 549.958 | +198.646 |
| 50% | 297.093 / 336.587 | 450.182 / 518.686 | +170.855 |
| 75% | 238.188 / 283.924 | 334.316 / 345.987 | +75.302 |

The first sampled rate with fewer calls was **25%**. No sampled rate
showed elapsed-time savings. At 75% repeats, 18 avoided calls still
left 75.302 ms of median paired overhead. Holding everything else
constant, each avoided call would need roughly 4.18 ms of additional
latency to offset it. This is a sensitivity calculation only.

The mix of individual tasks changes between schedules. Compare policies
within a row. The result cannot locate an exact threshold between rates.
The five-run p95 is the slowest run. No production latency or model
token savings can be inferred.
