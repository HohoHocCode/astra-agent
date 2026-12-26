# Reading the G measurements

The JSON report uses a pair as its unit of quality measurement. A pair is
one project at one tool budget. The order reversal repeats the same
projects. It only adds timing observations. See the [design](recovery-transfer-methodology.md).

## Decision coverage

The [coverage counters](../src/astra/recovery_transfer_coverage.py) describe
the R01 run. Counts are also available by cap. Rates for dead ends,
opportunities, eligibility and intervention each divide by all pairs in
the selected group, including expected refusals. Multiple events in one
run count once for each stage reached.

| Field | Criterion |
| --- | --- |
| dead | At least one insufficient-evidence replacement attempt after a read. |
| opportunity | A known option met the structural lower bounds on a retry. |
| eligible | The forward trace had competing points, a projected lockout and enough budget for a probe. |
| interventions | R01 actually revised a different origin than Adaptive would choose. |
| helpful, harmful, neutral | Correctness improved, fell or stayed unchanged on an intervention. |
| precision | Helpful interventions divided by all interventions. Undefined values are JSON null. |
| missed | R01 failed and another registered arm proved a correct completion at the same cap. |
| recovered | R01 reached a correct completion after a dead end, including outcomes Adaptive also solved. |
| tied_edges | Both probed alternatives had a direct edge to the unique target. |

The safety checks require identical Adaptive and Index behavior. R01
without a switch must reproduce Adaptive's trace. The host reconstructs
the probe from the current index, verifies the probe cost and checks
both execution orders for identical decisions, excluding timing.

## Outcomes and costs

- `splits` uses the [existing paired definitions](recovery-metrics.md).
  Accuracy includes expected refusals. Success rate divides correct
  completions by answerable tasks. The head-to-head counters compare
  R01 against Shallow and Budget separately on Mixed Check at 12 calls.
- `costs` records the maximum encoded request size, successful definition
  reads, read dispatches after the first attempt, names scanned, reused
  evidence and discarded steps. Repeated reuse counts each time.
- `jointly_correct` and `new_correct` show deltas for each arm minus
  Adaptive. Positive calls mean more work. In the preservation gate,
  `calls_saved_both_correct` uses the reverse sign. Only jointly correct
  pairs contribute to that gate.
- Request bytes sum actual encoded requests across turns. Evidence bytes
  sum final ledger sizes. Edge checks are priced separately from tool
  calls. Timing covers the investigation on a fresh, already built index.
  It excludes baseline replay, host grading, workspace setup and disposal.
- `failures` records observed causes and associated route properties.
  [Tags](recovery-transfer-failure-analysis.md) can overlap. A matching
  route in the oracle alone cannot establish a preventable failure.

Run-level memory comes from the Windows Job wrapper in
[scripts/measure.py](../scripts/measure.py). It measures peak job commit
and parent working set separately. See the [verification record](verification.md).
