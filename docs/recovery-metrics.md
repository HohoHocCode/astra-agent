# Reading the recovery experiment

The primary question is whether R01 recovers correct outcomes that Adaptive misses on the
same project with the same tool budget. The [grader](../src/astra/recovery_decision.py)
compares five arms at 4, 6 and 12 calls. The experiment explicitly selects Adaptive at
four calls to check behavioral parity. The production default stays unchanged.

## What counts as an observation

One project at one cap gives one paired comparison. Two execution orders measure timing
variation. The full grid has 32 projects, 96 pairs per arm and 960 timed runs. A Dev-only
run uses 16 projects and 480 timed runs. The grader accepts the registered Dev set or
the full set. It rejects partial or duplicate grids.

The host checks proof and scores each row before aggregation. A failed proof audit, an
invalid measurement, a changed refusal label, or inconsistent behavior between orders
invalidates the experiment. Context is bounded by 65,536 bytes per sent request and
16,384 bytes of effective evidence may remain in the ledger. Index must reproduce
Adaptive's behavior, including its tool use, revisions, context, evidence and trace.
Index and R01 must perform the same number of edge checks, either zero or two. A timing
difference is allowed. The runner surfaces a grading error as `INVALID_EXPERIMENT`.

## Reading each block

`splits` contains `all`, `dev` and, for the full run, `check`. Each split pools its caps
and also exposes `by_cap` with keys `4`, `6` and `12`. A project can therefore contribute
three pairs to a pooled block. Each `methods` entry uses one order for counts and both
orders for timing.

| Metric | Meaning |
| --- | --- |
| `correct`, `accuracy` | Correct outcomes including expected refusals, and their fraction of all pairs. |
| `solved`, `answerable`, `success_rate` | Correct answers, answerable projects at the given caps, and the fraction solved. The rate is null when none are answerable. |
| `refusals`, `correct_refusals` | Cases requiring refusal and the subset handled correctly. |
| `calls`, `revisions`, `index_checks` | Total tool calls, plan revisions and separately charged edge checks. |
| `context_bytes`, `evidence_bytes` | Sum of encoded request sizes across turns and sum of final live evidence sizes across pairs. |
| `p50_ms`, `p95_ms` | Median and nearest-rank 95th percentile across timed runs. |
| `paired_ms_vs_adaptive` | Median of arm time minus Adaptive time for the same project, cap and execution order. Positive values indicate slower execution. |

`comparisons` reports Shallow, Budget, Index and R01 separately against Adaptive.
The block also exposes the R01 comparison directly. `gain_cases` records each
incorrect-to-correct transition. `regression_cases` lists the project, cap and reasons.
A lost refusal also counts as a lost correct outcome. A false completion occurs when
an arm declares completion with an incorrect answer or when refusal was expected.

`preventable_cases` records an answerable Adaptive failure only when Shallow, Budget
or R01 actually completes the same project correctly at the same cap and preserves
protected evidence. Multiple successful witnesses count as one preventable failure.
Unused calls or a success at a higher cap provide no such evidence.

## Verdict in priority order

1. **REGRESSION** if R01 loses any correct outcome, loses a correct refusal, reports
   a false completion, drops protected evidence, changes behavior at four calls, or
   increases net tool calls on pairs where both arms were correct. These checks apply
   to every split, both per cap and pooled. Savings in one cap cannot cover an increase
   in another.
2. **RECOVERY_SUPPORTED** if Check has at least two gains at 12 calls across at least
   two registered families. `check_gains_12` and `gain_families` show that evidence.
3. **LIMITED_RECOVERY** for any remaining Check gain. For example, two gains in one
   family or a gain only at six calls qualify here.
4. **EFFICIENCY_ONLY** if there are no Check gains and R01 saves at least 5% of
   Adaptive tool calls on jointly correct Check pairs pooled across all caps. The
   denominator must be positive. The gate compares integer totals before rounding.
5. **INCONCLUSIVE** otherwise. Dev alone can reveal a regression but cannot establish
   a positive result.

Savings are Adaptive calls minus candidate calls on jointly correct pairs. A new
success earns no savings credit. Timing, bytes, edge checks and the other arms'
comparisons help explain trade-offs. They carry no independent vote in the verdict.
These labels describe a fixed local experiment and do not authorize a deployment change.
