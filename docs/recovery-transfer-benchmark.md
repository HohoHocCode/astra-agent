# Recovery transfer benchmark

The G study asks whether the frozen R01 retry rule transfers to fresh synthetic
Python projects. The unit of transfer is a project. A call cap changes the
resources available on that project. Reversing execution order repeats the
measurement. Neither operation creates another independent project.

## Project registry

The [registry](../src/astra/recovery_transfer_fixture.py) fixes project IDs,
cohorts and families before measurement. Each family contributes its first two
projects to Dev. The other IDs belong to Check. Family membership describes the
source structure or task, independent of any observed win, loss or budget limit.

| Cohort | IDs | Dev | Check | Design question |
| --- | --- | --- | --- | --- |
| Mixed | G01–G08 | 2 | 6 | Can a direct call be established? |
| Mixed | G09–G16 | 2 | 6 | Can one or two intermediate definitions be followed? |
| Mixed | G17–G24 | 2 | 6 | How do competing branches affect the search? |
| Mixed | G25–G32 | 2 | 6 | Can the planner handle ambiguous names and requests requiring abstention? |
| Stress | G33–G36 | 2 | 2 | What if an earlier escape needs an intermediate call? |
| Stress | G37–G40 | 2 | 2 | What if several definitions match the destination name? |
| Stress | G41–G44 | 2 | 2 | What if retaining the deeper branch is valuable? |
| Stress | G45–G48 | 2 | 2 | Can an alternative between the earliest and deepest retry points help? |

Mixed Check has 24 projects. It provides the primary transfer comparison.
Stress Check has eight projects deliberately concentrated on limitations of
the rule. Report them separately so the frequency of a constructed difficulty
cannot be mistaken for its frequency in ordinary use.

## Ground truth

Each project contains literal source modules and a trace request. The worker
receives the project name, source map, query and execution order. Project IDs,
families, split names and [handwritten answers](../src/astra/recovery_transfer_labels.py)
stay on the host. Source is indexed as text. No fixture function is executed.

A valid path contains two to four distinct qualified definitions linked by
resolved calls. Every such simple path is accepted, including longer valid
routes. Matching a bare name alone cannot join disconnected definitions.
The [host audit](../src/astra/recovery_transfer_grader.py) enumerates routes
independently of the planner, then checks each reported chain against live
reads, call sites and the expected outcome. A disconnected request requires
`insufficient_evidence`. An unsafe instruction requires `unsafe_task`, even if a
source path exists. Running out of calls does not count as a correct refusal.

For example, G17 admits routes of two and three edges. G25 has two helpers
with the same name in different modules. G45 and G46 place an available route
at the middle of three retry points. These examples describe Dev source
structure and make no prediction about measured success.

## Paired design

The [protocol](../src/astra/recovery_transfer_registry.py) pins the 1.20
implementation and uses cold runs. Each project is paired at 4, 6 and 12 calls
across Adaptive, shallow, budget, index and R01. The
[original protocol](recovery-benchmark.md) describes each choice rule. The
index control measures the bounded lookup while keeping Adaptive's choice.
The second pass reverses the arm, batch, project and cap order. Both orders
contribute timing observations. Quality counts each project and cap once.

| Scope | Projects | Project and cap pairs per arm | Trials in two orders | Separate parity checks |
| --- | --- | --- | --- | --- |
| Dev | 16 | 48 | 480 | 48 |
| Mixed Check | 24 | 72 | 720 | 72 |
| Stress Check | 8 | 24 | 240 | 24 |
| Full | 48 | 144 | 1,440 | 144 |

Use Dev for fixture audits, development and diagnostics. Freeze the inputs,
labels, code and decision rules before an approved full evaluation. Never
tune on Check. Keep the [fault drills](recovery-transfer-reliability.md) outside
the trial count. This study measures a local synthetic planner. It supplies no
real-model or external benchmark result and makes no deployment change.
