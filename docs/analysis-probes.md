# Matched observations for self-analysis

Each series runs two registered source snapshots at one tool cap, either
four or twelve. The simulated days are 1 and 7. The experiment creates a
new in-memory SQLite session for every series. A setup record can identify
one route in the initial snapshot or an older snapshot. Its history is
synthetic. It never represents a measured recovery or an independent vote.

## Reading a comparison

| Arm | What the planner receives |
| --- | --- |
| Stateless | Size preflight only |
| Hybrid | Size preflight and ordinary exact route recall |
| Quality | Hybrid with the earlier observations of this Quality policy |
| Masked | A separate Hybrid replay hiding exactly the route applied by Hybrid |

All three primary investigations run before the masked control. An
unchanged candidate order needs no control. When Quality applies a route
the harness checks that its ID matches Hybrid's before sharing the control.
The [1.16 comparison](experience-attribution.md) uses the policy's own
runtime result. A suspension leaves the next Hybrid investigation intact.
No expected answer, task key or diagnosis is passed into the planner.

For example, a failed four-call investigation and a successful four-call
control provide evidence of harm. If both hit the cap, the paired effect
remains unknown. A fresh twelve-call series starts with no observations
from the four-call series.

## Measurement boundaries

- `ms` measures the planner and policy. `elapsed_ms` includes the probe's
  evidence audit. Both are per investigation. The control is timed separately.
  End-to-end timing must also cover indexing, setup, attribution and cleanup.
- `stale` reports a mismatch between the seeded snapshot and the current
  snapshot. It does not imply use of the old route.
- `oversized` means at least one input file exceeds the tool byte limit.
  It does not prove that a read exceeded the limit. Hybrid and Quality
  report actual size interventions through their selector. Stateless
  has no selector to record this flag.
- Every probe checks the planner's limits and citations. The snapshot
  is checked again after all arms, and the session closes before return.
  The probe has no option to open an owner database or a repository path.
