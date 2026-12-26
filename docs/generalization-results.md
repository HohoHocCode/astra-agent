# X01 transfer results

**STRESS_ONLY.** X01 recovered four correct answers on new check
projects with controlled history. With the lessons produced by Astra,
Hybrid and X01 each achieved 12/16 at four calls. X01 made no change
to the learned decisions. Keep the current default.

The 32 synthetic projects and hand-written answers were frozen in
`27751d8`, the decision criteria in `c62538e` and the measurement
code in `c9aa144` before the first full check run. The baseline is
`6e30178`. See the [reproduction guide](generalization.md).

## Paired outcomes

| History | Split | Cap | Stateless | Hybrid | Index | X01 | Original-only | Hint-only |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Controlled | Dev | 4 | 11 | 9 | 9 | 13 | 13 | 13 |
| Controlled | Check | 4 | 10 | 7 | 7 | 11 | 11 | 11 |
| Learned | Dev | 4 | 11 | 14 | 14 | 14 | 14 | 14 |
| Learned | Check | 4 | 10 | 12 | 12 | 12 | 12 | 12 |
| Either | Dev | 12 | 16 | 16 | 16 | 16 | 16 | 16 |
| Either | Check | 12 | 15 | 15 | 15 | 15 | 15 | 15 |

Each cell counts correct outcomes out of 16 projects and includes two
correct refusals. With learned history on check at four calls, X01 solved
10/14 answerable tasks. With controlled history it solved 9/14, up from
5/14 for Hybrid. The four controlled gains were Y03, Y04, Y07 and Y08,
covering misleading starts and longer valid detours. The change from
7/16 to 11/16 is **25 percentage points**. Both four-call X01 scores
were 12.5 percentage points lower on check than on development.

X01 lost no correct result, refusal, useful suggestion or protected
evidence and produced no false completion. It saved zero net calls on
jointly correct pairs. The twelve-call behavior matched Hybrid within
each history. A shared score of 15/16 does not imply identical errors
across histories. A separate diagnostic replay of cold learning found
Y12 stopped after five tool calls when the planner reached its attempt
limit. Controlled Hybrid stopped on Y03 after six calls. The planner
reports both as budget exhaustion. Neither case was removed.

## What was available to learn?

One cold run per project produced 30 episodes and five projects with a
route lesson. Two unsafe requests produced no episode. Coverage was 3/16
on development and 2/16 on check. The latter two suggestions helped at
both budgets. One of the four learned check applications met the full
two-edge eligibility condition, and its proposed branch was the direct
one. X01 never needed to suppress a learned suggestion.

| Check history | Pairs | Retrieved | Applied | Helpful | Harmful | Neutral | Prevented |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Controlled | 32 | 24 | 16 | 4 | 10 | 2 | 4 |
| Learned | 32 | 4 | 4 | 4 | 0 | 0 | 0 |

The learned prevention rate has a zero denominator. The experiment
cannot estimate it. Controlled history was engineered to contain faults
and cannot estimate the frequency of real mistakes. All five learned
routes across both splits helped at both caps. A single recovery on an
unchanged snapshot is a narrow test of a memory system.

## Work and cost

The study ran 1,536 investigations in 768 distinct cells. It separately
ran 104 masks, 32 cold learning tasks, 64 calibration investigations and
16 calibration masks. A no-op reproduced Hybrid and the intentional
regression lost one correct answer. Both run orders agreed on quality.
The 18 fault drills passed separately.

### Check at four calls

The quality and tool columns count one outcome per project. The timing
columns use both orders, 32 observations per method. The paired column is
the median of within-project, within-order time differences versus Hybrid.
The `candidate` row represents X01. The final two methods inspect one
edge each. The additional lookups use the existing static catalog.

| History | Method | Correct / 16 | Calls | Revisions | Edge checks | p50 ms | p95 ms | Paired ms |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| controlled | stateless | 10 | 60 | 3 | 0 | 4.849 | 6.630 | -0.565 |
| controlled | hybrid | 7 | 60 | 2 | 0 | 5.285 | 9.631 | 0.000 |
| controlled | index | 7 | 60 | 2 | 14 | 5.494 | 7.979 | -0.016 |
| controlled | candidate | 11 | 60 | 1 | 14 | 5.334 | 8.257 | 0.005 |
| controlled | original_only | 11 | 60 | 1 | 7 | 5.234 | 8.945 | -0.059 |
| controlled | hint_only | 11 | 60 | 1 | 7 | 5.369 | 9.150 | -0.147 |
| learned | stateless | 10 | 60 | 3 | 0 | 4.492 | 8.344 | -0.819 |
| learned | hybrid | 12 | 60 | 1 | 0 | 5.855 | 8.421 | 0.000 |
| learned | index | 12 | 60 | 1 | 2 | 6.381 | 13.370 | 0.129 |
| learned | candidate | 12 | 60 | 1 | 2 | 6.118 | 11.964 | 0.089 |
| learned | original_only | 12 | 60 | 1 | 1 | 5.659 | 10.068 | -0.307 |
| learned | hint_only | 12 | 60 | 1 | 1 | 5.994 | 12.249 | 0.016 |

### Full evaluation on Windows

The first frozen full evaluation took 43.312 s including 7.555 s of
calibration, 0.862 s of preparation, 34.639 s of execution and auditing,
and 0.256 s for rollback and cleanup. The Windows job peaked at 46.64 MiB
with no remaining children. Decision time includes recall and planning.
The following intervals are components of the total, so do not add them
back into the wall time.

- Cold learning used 131 tool calls and 322 ms including extraction.
- Recreating history in primary sessions took 1,940 ms for controlled
  trials and 1,657 ms for learned trials.
- The 84 controlled masks took 566 ms of decision time and the 20
  learned masks took 137 ms.
- Host grading within the batches took 2,393 ms.

The [timing protocol](generalization-metrics.md) uses repeated orders to
check consistency. Small differences in wall time are sensitive to machine
load. No timing threshold was used to rescue a negative transfer result.

Each one-edge alternative matched X01 accuracy while halving direct edge
checks. Their first reads could differ. See the [ablation study](ablation-study.md).
There is no demonstrated general speed benefit. Synthetic Python call
graphs cannot establish quality on live model output or public benchmarks.
