# Detecting regressions in X01

The [X01 registration](sandbox-benchmark.md) asks whether a change to Hybrid
recovers correct outcomes at four calls without harming other cases.
The detector receives scored fixture runs after execution. It cannot run a
policy, write to the store, or adopt a candidate.

## Check the controls first

`compare(rows, keys)` expects the registered task keys and 16 rows per key.
Each task runs at caps 4 and 12, in two orders, under Stateless, Hybrid,
the index control and the candidate. Each combination must occur exactly once.
Input order does not matter.

The detector rejects missing cells, duplicate cells, changing refusal labels,
out-of-budget counts and invalid measurements. The two orders must agree on
all outcomes, including the first action, proof chain, calls, revisions, hint
use, helpfulness and index work. Elapsed time may vary. The index control
must reproduce Hybrid's behavior. Its measured index checks may differ.
Only Hybrid carries the helpfulness label from the masked comparison.
An invalid grid raises `AstraError` before a verdict is available.

For the no-op run, inspect `equivalent` on the actual candidate rows. It
compares behavior at both caps. The optional selectors `candidate="hybrid"`
and `candidate="index"` provide reference comparisons on the same grid.
An identity comparison cannot establish that a separately executed no-op
matched Hybrid.

## Read the decision

The detector scores one supplied grid. The runner also requires both
development and check partitions, at least one new correct result on
check and no regression on either partition. A three-project reproduction
alone is always inconclusive unless it shows a regression.

The total and each of `by_cap["4"]` and `by_cap["12"]` count each task
and cap once. A gain is an incorrect Hybrid result recovered by the selected
arm. A correct refusal counts as correct. A lost correct refusal appears
under both `lost_correct` and `lost_refusals`. One case can trigger several
gates. Inspect `gain_cases` and `regression_cases` for the actual keys.

| Verdict | Interpretation |
| --- | --- |
| `REGRESSION` | At least one lost correct outcome or refusal, false completion, suppressed useful hint, loss of protected evidence, behavior change at twelve calls, or net increase in calls on jointly correct pairs. |
| `QUALIFIED` | At least one gain at four calls, a nonempty jointly correct set, successful proof audits and every preservation gate met. The change remains subject to human review. |
| `INCONCLUSIVE` | No regression gate fired, but the evidence for qualification is incomplete. |

`safe` reports whether the supplied proof audits passed across all arms.
A correctly measured regression can have `safe=true`. A reported completion
for a refusal task, an incorrect answer, or a failed proof audit counts as a
false completion. The upstream scorer establishes answer correctness and
audits the evidence independently. The detector checks consistency across
runs and has no access to answer labels beyond the supplied fields.

The call balance sums Hybrid calls minus candidate calls only where both
answers are correct. A recovery and an early failure both contribute zero
to this balance. `extra_call_cases` identifies individual increases even when
other pairs offset them. A gain never cancels a lost correct answer.

## Read the cost

Each `methods` entry reports counts for one observation per pair, including
calls, revisions, hints applied and index checks. `measured_index_checks`
includes both orders. Timing uses both orders as well. The report gives
the median and nearest-rank 95th percentile in milliseconds.
`paired_ms_vs_hybrid` is the median of the differences between each run
and Hybrid at the same key, cap and order. A positive value means slower.

Timing does not determine qualification. Review total experiment time,
memory, cleanup and rollback independently. These fixture results cannot
establish performance on a real model or an external benchmark.
