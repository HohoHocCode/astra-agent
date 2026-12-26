# Measuring recovery transfer

The question is whether R01 recovers correct outcomes on new Mixed projects at
the same call budget as Adaptive and also beats both simpler alternatives.
Stress projects test deliberately difficult situations. The
[transfer grader](../src/astra/recovery_transfer_decision.py) keeps the two
groups separate when deciding how far the evidence goes.

## Unit of comparison

Each project runs under Adaptive, Shallow, Budget, Index and R01 at caps of
4, 6 and 12 tool calls. The two execution orders give repeated timings.
Correctness and tool counts use one observation per project, arm and cap
after checking that both orders agree. Each project contributes three pairs
per arm to a pooled result and one pair per arm at a given cap.

| Partition | Mixed projects | Stress projects | Pairs per arm | Timed runs across all arms |
| --- | --- | --- | --- | --- |
| Dev | 8 | 8 | 48 | 480 |
| Check | 24 | 8 | 96 | 960 |
| Full | 32 | 16 | 144 | 1,440 |

Use Dev for development. Freeze the experiment before an approved full run
and keep Check out of tuning. Check is a partition of the full run. The
grader accepts only the registered Dev sequence or the complete sequence.

## Validation and reporting

The [recovery grader](../src/astra/recovery_decision.py) supplies the same
grid validation and split metrics used in [the recovery study](recovery-metrics.md).
A missing or duplicate cell, failed proof, invalid field, refusal label
disagreement or order-dependent behavior invalidates the experiment. Index
must reproduce Adaptive behavior and match the number of R01 edge checks.
The grader raises `AstraError` on an invalid grid before assigning a verdict.

The `all` block covers the supplied projects. Dev always has `dev`, `mixed_dev`
and `stress_dev` blocks. Full runs add `check`, `mixed_check` and `stress_check`.
Each block reports pooled metrics and separate `by_cap` results. Count correct
refusals in accuracy and use success rate for answerable projects. Both
orders contribute to timing. Report timing, context, evidence and index
checks alongside correctness to make the costs visible.

At 12 calls, `mixed_gains_12` counts Mixed Check projects where R01 is correct
and Adaptive is wrong. `gain_families` lists their distinct registered families.
For each of Shallow and Budget, `head_to_head` uses **all 24** Mixed Check
projects at 12 calls. A win means only R01 is correct, a loss means only the
other arm is correct and a tie means both have the same correctness. For
example, three wins and three losses against Budget fail the strict win
condition even if R01 beats Shallow. Dev runs leave these Check counts at
zero and the family list empty.

## Verdict in priority order

1. **REGRESSION** takes precedence if R01 loses a correct outcome or a correct
   refusal, falsely completes a task, drops protected evidence, changes behavior
   at four calls or increases net calls on jointly correct pairs against Adaptive.
   Apply the veto to every reported split, pooled and at each cap. This catches
   an increase in Stress Check even if savings in Mixed Check offset it. A
   regression by a control arm alone does not veto R01.
2. **GENERALIZATION_SUPPORTED** requires at least three Mixed Check gains
   against Adaptive at 12 calls across at least two families. In that same
   group and cap, R01 must have more wins than losses against Shallow and
   separately against Budget.
3. **LIMITED_GENERALIZATION** covers any remaining Mixed Check gain at any
   cap. Stress gains cannot supply a missing Mixed project or family.
4. **STRESS_ONLY** requires a Stress Check gain and no Mixed Check gain.
5. **EFFICIENCY_ONLY** requires no Check gains and at least 5% fewer tool
   calls on jointly correct Check pairs pooled over both groups and all caps.
   Sum Adaptive calls on these pairs as the denominator. It must be positive.
   Compare integer totals before rounding. Six calls saved out of 120 qualify.
6. **INCONCLUSIVE** covers all remaining valid results, including every
   Dev-only run that passes the regression checks.

These verdicts describe fixed local synthetic projects. They give no estimate
of performance on an external benchmark or real model traffic. Adoption
requires separate review.
