# Interpreting the Y evaluation

The question is whether the two-edge rule X01 recovers answers on new
structures when the normal planner produced its own lessons. Injected
mistakes exercise fault handling. They cannot establish the prevalence
of a particular failure in ordinary learning.

## Denominators

The [benchmark](generalization-benchmark.md) has 32 projects in eight
families. Development and check each contain 16 projects. Each project
runs with two histories, two call budgets, six methods and two orders.
This gives 1,536 primary investigations in 768 distinct cells. A
development-only evaluation covers 768 investigations in 384 cells.
Learning runs, masked controls and calibration are accounted for separately.

The [decision module](../src/astra/generalization_decision.py) accepts only
the registered development or full grid. Every history has a report for
`dev` and `all`. A full evaluation adds `check` in each history. The
all-project report overlaps the split reports. Never sum them together.

The unit of accuracy is one project at one budget, method and history.
Both orders must agree on outcomes. Only one contributes to correctness,
calls, revisions, first reads and hint use. Both contribute to timing.
Correct refusals count as correct. A project where learning yielded no
lesson stays in the denominator. The learned check decision at four
calls therefore has **16 opportunities**, even if few hints were used.

## Read one block

`methods` and `by_cap` use the [paired detector](regression-detection.md).
Each of X01, Original-only and Hint-only is compared against the same
Stateless, Hybrid and Index Control observations. The two simpler rules
are diagnostic. A loss under a simpler rule does not constitute a loss
under X01. An invalid measurement in any method invalidates the grid.

For every method the `ablation` table includes the following fields.

| Field | Meaning |
| --- | --- |
| `accuracy` | Fraction correct from 0 to 1, including correct refusals |
| `lost_correct` | Correct Hybrid answers or refusals lost by this method |
| `first_changed` | First definition read differs from X01, including a missing read on one side |
| `suppressed` | Hybrid applied a hint and this method did not |
| `helpful_suppressed` | Subset where the masked control showed a useful Hybrid hint |

For Stateless, suppressed counts reflect the lack of a memory policy.
A changed first read can still lead to a valid answer. Compare both
behavior and accuracy before concluding that a single-edge rule suffices.
The difference `gap_pp` is development accuracy minus check accuracy in
percentage points, separately for each history, budget and method.
Positive values indicate lower accuracy on check. Timing uses the median,
nearest-rank p95 and the median of within-pair differences from Hybrid.

## Decision order

1. The host rejects malformed, duplicate, missing or inconsistent trials,
   failed proof audits and changes in Stateless behavior between histories.
   The runner reports an invalid experiment when the grid cannot be trusted.
2. A regression under X01 in either history or partition takes precedence
   over any improvement. This includes lost correct answers or refusals,
   false completions, suppressed helpful hints, lost protected evidence,
   increased net calls on jointly correct pairs or changed behavior at
   twelve calls. Development savings cannot cancel a check regression.
3. With no regression, count unique new correct answers relative to
   Hybrid at four calls on learned check projects. Group their project
   keys by the preregistered family. Two gains from one family still
   cover only one family.
4. Use the following outcomes. The top-level verdict governs transfer.
   A local `QUALIFIED` in a paired report describes only that subset.

| Verdict | Evidence after validity and preservation checks |
| --- | --- |
| `GENERALIZATION_SUPPORTED` | At least two learned check gains from at least two families |
| `LIMITED_GENERALIZATION` | At least one learned check gain with insufficient structural breadth |
| `STRESS_ONLY` | Controlled check gains only |
| `INCONCLUSIVE` | No check gain in either history, or development only |

A positive result is bounded by the synthetic population. A lack of
learned gains can reflect missing opportunities to intervene. Inspect
history coverage before inferring that the rule is useless. No verdict
installs a policy, changes a default or authorizes automated adoption.
