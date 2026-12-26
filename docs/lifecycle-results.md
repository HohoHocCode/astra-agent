# Phase 1.16 · What did the route contribute?

**Quality returned 105 correct outcomes in 128 check cells, up from 96 with Hybrid.**
It prevented 21 of 28 harmful applications while preserving all 56 useful
ones on this split. The check includes deliberately bad hints to exercise
recovery. These are synthetic investigations on the Windows CPU harness.

[Protocol](lifecycle-benchmark.md) fixed at `fe77ba3`. The paired evaluator
and policy histories were locked at `139d2fd` before scoring check. Run
`py -3.13 -I -B -S scripts/measure.py quality-evaluate` to reproduce the grid.
The [CLI guide](memory-lifecycle.md) explains per-task diagnostics.

## Check results

16 projects × four simulated days × two budgets. Each correct outcome
requires the registered path and verification or the expected refusal.
Matched differences are medians of per-cell elapsed time minus Hybrid.

| Policy | Correct / 128 | Calls | Revisions | Applied | Median ms | Paired ms |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Off | 76 | 576 | 88 | 0 | 6.1805 | −1.1497 |
| Stateless | 80 | 580 | 88 | 0 | 6.3025 | −0.9280 |
| Hybrid | 96 | 560 | 60 | 88 | 7.3493 | 0 |
| Selective | 96 | 560 | 60 | 88 | 7.1954 | −0.1834 |
| Quality | 105 | 533 | 39 | 67 | 7.9195 | +0.3872 |

The nine additional correct outcomes came at the four-call cap, from
32/64 to 41/64. At twelve calls both policies scored 64/64. Quality used
289 calls versus 316 and 20 revisions versus 32 at that cap. Across the 96
cells both solved correctly, Quality saved 27 calls and 12 revisions.
It lost no correct answers or refusals. The eight correct stops include
missing-symbol and unsafe requests.

Latency is descriptive. One timing per cell measures the planner and
policy checks, excluding history preparation, indexing, scoring and the
extra control run. The arm order rotates. Generating a counterfactual costs
an additional investigation. No end-to-end speedup is established.

## Attribution versus prevention

| Result | Development | Check | Combined |
| --- | ---: | ---: | ---: |
| Primary investigations | 640 | 640 | 1,280 |
| Extra masked runs | 88 | 88 | 176 |
| Helpful predictions confirmed | 56/56 | 56/56 | 112/112 |
| Harmful effects identified after the pair | 28/28 | 28/28 | 56/56 |
| Harmful uses prevented before execution | 21/28 | 21/28 | 42/56 |
| Useful hints suppressed | 0/56 | 0/56 | 0/112 |
| Recovered successes incorrectly credited | 0/16 | 0/16 | 0/32 |
| Damaged proofs detected | 8/8 | 8/8 | 16/16 |
| Unresolved pairs | 4 | 4 | 8 |
| No baseline application | 40 | 40 | 80 |

Across the 256 baseline cells, Hybrid had 112 direct successes, 32 recovered
successes and 32 failed uses. In eight pairs both runs hit the same
four-call cap without completing the task. Coverage was 168/176
(95.45%). No blocked use, false completion or budget overrun was recorded.
The prevention rate of 75% reflects the cost of observing a first harmful
use. Retrospective agreement checks a deterministic comparison against
registered paths. It does not estimate a learned predictor's accuracy.

Combined correct counts were Off 152, Stateless 160, Hybrid 192, Selective
192 and Quality 210, each out of 256. Quality used 1,066 calls and 78 revisions
against 1,120 and 120 for Hybrid. It added a paired median 0.5311 ms per
primary investigation. Selective setup used 84 episode writes versus 148,
with no change to measured routes or results.

## What was lost by forgetting?

The separate [retention trace](retention-policy.md) uses ten observations
and five disk rotations per method. Times are median / nearest-rank p95 ms.
With five samples the p95 is the maximum. Logical bytes count encoded field
values. Every SQLite file still occupied **65,536 bytes**.

| Method | Kept | Logical bytes | Write ms | Read ms | Useful routes lost |
| --- | ---: | ---: | ---: | ---: | ---: |
| Full | 10 | 4,825 | 84.32 / 91.64 | 5.13 / 6.29 | 0 |
| Selective | 6 | 3,800 | 55.71 / 99.91 | 4.48 / 22.85 | 0 |
| Age | 6 | 2,822 | 49.95 / 53.40 | 4.95 / 6.33 | 1 |
| Quality | 7 | 4,055 | 64.02 / 65.56 | 4.88 / 5.44 | 0 |
| Conservative | 8 | 4,312 | 72.31 / 72.89 | 4.92 / 5.30 | 0 |

Selective, quality and conservative omitted 100%, 75% and 50% of the four
ordinary events, respectively. All retained the critical evidence and
failure lineage in this small trace. Audit gaps remain. The age-only control
lost a proof and the useful old route.

## Limits and decision

All registered candidate gates passed. Development and check share
templates, route naming and injected fault patterns. Repeated days and
budgets are correlated. Neither the apparent precision nor the absolute
7.03 percentage point gain is evidence for unrestricted repositories,
a real model or an external benchmark. The [decision](decisions/0010-experience-lifecycle.md)
keeps all new behavior experimental and leaves owner storage untouched.
