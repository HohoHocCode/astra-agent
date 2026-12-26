# R01 on 48 unfamiliar Python projects

**LIMITED_GENERALIZATION.** At twelve calls R01 improved Mixed Check from
19/24 to 21/24, a gain of 8.33 percentage points. The rule helped two
projects across two families. The [registered decision](recovery-transfer-methodology.md)
required at least three. R01 and Adaptive both scored 2/8 on Stress Check.
The default planner stays unchanged.

## Reproduction record

The baseline is `120c866`. The [registry](../src/astra/recovery_transfer_registry.py)
pinned its dependencies at `2fee2cd`. Inputs and labels were committed at
`c3259b3`, scoring at `e47d4dc`, and the experiment seal at `99c1d4f`.
The first complete measurement ran at `bfb82aa`. Dev and Check had
separate authors. No policy was tuned on the new projects.

The host found 48 distinct snapshots and 48 distinct structural signatures
and checked 53 accepted paths against the bounded source graphs. A signature
summarizes AST node types and degrees. Distinct signatures alone cannot
establish that the projects represent a real workload.

Each full run comprised 48 projects, three caps, five strategies and two
orders, or 1,440 timed trials. All 144 separate Adaptive replays matched.
The [Markdown run](recovery-generalization.md) reproduced all twelve rows.

| Cohort | Cap | Adaptive | Shallow | Budget | Index | R01 | Gained | Lost |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Mixed Dev | 4 | 3/8 | 3/8 | 3/8 | 3/8 | 3/8 | 0 | 0 |
| Mixed Dev | 6 | 7/8 | 7/8 | 7/8 | 7/8 | 7/8 | 0 | 0 |
| Mixed Dev | 12 | 7/8 | 7/8 | 7/8 | 7/8 | 7/8 | 0 | 0 |
| Stress Dev | 4 | 0/8 | 0/8 | 0/8 | 0/8 | 0/8 | 0 | 0 |
| Stress Dev | 6 | 1/8 | 1/8 | 1/8 | 1/8 | 1/8 | 0 | 0 |
| Stress Dev | 12 | 3/8 | 4/8 | 4/8 | 3/8 | 3/8 | 0 | 0 |
| Mixed Check | 4 | 7/24 | 7/24 | 7/24 | 7/24 | 7/24 | 0 | 0 |
| Mixed Check | 6 | 15/24 | 16/24 | 16/24 | 15/24 | 16/24 | 1 | 0 |
| Mixed Check | 12 | 19/24 | 20/24 | 20/24 | 19/24 | 21/24 | 2 | 0 |
| Stress Check | 4 | 0/8 | 0/8 | 0/8 | 0/8 | 0/8 | 0 | 0 |
| Stress Check | 6 | 1/8 | 0/8 | 0/8 | 1/8 | 1/8 | 0 | 0 |
| Stress Check | 12 | 2/8 | 0/8 | 0/8 | 2/8 | 2/8 | 0 | 0 |

Outcomes include correct refusals. At 12 calls on Mixed Check, Adaptive
solved 16 of 20 answerable requests and R01 solved 18. Both handled
three of four required refusals. In the head-to-head comparison R01
won once, lost zero times and tied 23 times against each simpler rule.
Both simpler rules also solved G07 and G13. R01's advantage over them
came from keeping a correct result they lost. The index control matched
Adaptive throughout.

## How often did R01 change the decision?

| Check group | Pairs | Dead end | Opportunity | Eligible | Changed | Helpful | Harmful |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Mixed | 72 | 28 | 17 | 9 | 3 | 3 | 0 |
| Stress | 24 | 22 | 14 | 14 | 0 | 0 | 0 |

The three helpful changes were G07 at six and twelve calls and G13 at
twelve. Thus three improved pairs represent two projects. Precision on
Mixed was 3/3 and on Stress was undefined. The absence of observed harm
provides little assurance with so few interventions. No measured R01
loss, false completion, evidence violation or four-call drift was found.

## Cost on Check

| Metric | Mixed Adaptive | Mixed R01 | Stress Adaptive | Stress R01 |
| --- | ---: | ---: | ---: | ---: |
| Tool calls | 320 | 323 | 121 | 121 |
| Revisions | 28 | 28 | 22 | 22 |
| Extra edge checks | 0 | 14 | 0 | 20 |
| Names scanned | 0 | 84 | 0 | 286 |
| Request bytes | 1,509,663 | 1,530,742 | 622,897 | 622,897 |
| Final evidence bytes | 6,496 | 6,515 | 2,212 | 2,212 |
| Median ms | 6.2803 | 6.4520 | 9.3869 | 8.4260 |
| P95 ms | 11.8344 | 11.8741 | 14.6314 | 15.8148 |
| Median paired difference in ms | 0 | +0.0278 | 0 | -1.1484 |

Across both Check groups R01 used three more calls and 34 additional
edge checks. All three extra tool calls and 21,079 extra request bytes
belonged to new correct outcomes. On the 44 jointly correct pairs both
arms used 191 calls. No call saving was demonstrated. The medians and
tails move in different directions on Stress. The timing sample does
not support a speed claim.

The [failure analysis](recovery-transfer-failure-analysis.md) examines
the nine remaining stops at twelve calls. Read the [metric definitions](recovery-transfer-metrics.md)
and [decision record](decisions/0015-recovery-generalization.md) before
interpreting this as evidence about deployment. All projects are synthetic.
No real model or external benchmark ran.
