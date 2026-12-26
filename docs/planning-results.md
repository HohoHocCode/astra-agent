# Planning results on two synthetic Python projects

**The call budget changed which policy worked best.** At four calls, Fixed
solved 19 of 20 answerable tasks. Adaptive solved seven. At twelve calls,
Adaptive solved all 20, one more than Fixed. It used 0.666 more calls per
task on average, including the four negative tasks.

| Ceiling | Policy | Solved | Correct stops | Coverage | Mean calls | Mean time |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 4 | Fixed | 19/20 | 4/4 | 98.75% | 3.542 | 8.758 ms |
| 4 | Static | 7/20 | 3/4 | 69.17% | 3.417 | 8.902 ms |
| 4 | Adaptive | 7/20 | 3/4 | 69.17% | 3.417 | 9.283 ms |
| 12 | Fixed | 19/20 | 4/4 | 98.75% | 3.542 | 8.481 ms |
| 12 | Static | 16/20 | 4/4 | 87.92% | 3.958 | 9.741 ms |
| 12 | Adaptive | 20/20 | 4/4 | 100% | 4.208 | 10.492 ms |

There were zero false completions across 144 cells, each run twice.
The four-call planners exhausted their budget before establishing the
expected missing-evidence outcome on P14. A failure to answer and an
incorrect claim of success are counted separately.

## Development and check splits

| Twelve-call ceiling | Fixed | Static | Adaptive |
| --- | ---: | ---: | ---: |
| Development, 14 answerable | 13 | 11 | 14 |
| Ticket check, 6 answerable | 6 | 5 | 6 |

All three handled both negative queries in each split at the twelve-call
ceiling. Adaptive recovered four of four designated cases, replacing a
wrong candidate once and narrowing oversized module reads three times.
Across the 24 runs it retained five earlier citations through revisions,
discarded five step IDs and emitted 50 definition citations. Three citations
were outside the final chains. Peak serialized Agent request was 7,671 bytes.

The check split gives no evidence of a success advantage over Fixed at
twelve calls. Static versus Adaptive gained four solved tasks overall, or
20 percentage points. This contrast uses the same scoped read tools.
At four calls the original compact context often contained more useful
definitions than the planner could read individually.

One Windows run using CPython 3.13.1 recorded a 23.98 MiB peak job commit,
33.56 MiB peak parent working set and no remaining children. The two memory
figures measure different quantities. Timing is illustrative. The requests
use a bounded English grammar and named anchors. The results do not measure
an LLM, arbitrary project understanding or autonomous software repair.

[Reproduction and scoring](planning-evaluation.md) · [Try P11](planning-engine.md)
