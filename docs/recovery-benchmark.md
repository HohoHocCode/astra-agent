# Recovery benchmark

Can a planner recover from a dead end by revisiting an earlier decision within the
same call budget? Sometimes the next start definition calls the target directly.
In other projects a second child of the current definition is the only way forward.
Both situations matter because restarting can discard valid evidence.

This is a CPU-only experiment on synthetic Python source. The planner indexes
the files as text. It never runs the project functions. The results describe
this trace grammar and these projects, with no claim about model performance
or success on external repositories.

## Registered design

The [registry](../src/astra/recovery_fixture.py) defines 32 projects, Z01 through
Z32. Each consecutive block of four contributes its first two projects to Dev
and its last two to Check. Each project has one request and a distinct source
snapshot. The table describes the purpose of each family using only Dev examples.

| Family | Dev IDs | Decision under test |
| --- | --- | --- |
| Root recovery | Z01, Z02 | Both children of the first start are leaves. A later start calls the target. |
| Deep recovery | Z05, Z06 | A sibling leads to the target. Changing starts loses the route. |
| Competing dead ends | Z09, Z10 | Several leaves compete for reads. The useful alternative can be at the start or below it. |
| Attempt ceiling | Z13, Z14 | Retrying a descendant can exhaust its attempts before a new start can replace it. |
| Multiple routes | Z17, Z18 | Valid routes of different lengths share a target. Either route is acceptable. |
| Cycles and names | Z21, Z22 | Back edges and repeated names require tracking qualified definitions. |
| Retained prefix | Z25, Z26 | A local retry should preserve two previously verified definitions. |
| Abstention | Z29, Z30 | The target is disconnected in one project. The other request asks to run code. |

Each project is paired across call caps of **4, 6 and 12** and the five arms
below. Two execution orders repeat the same comparisons for timing. The full
grid contains **32 × 3 × 5 × 2 = 960 runs**. Dev alone contains 480 runs.
There are 96 project and cap combinations per arm in the full grid. Each
project contributes three correlated observations. Reversing the order adds
no independent project.

| Arm | Behavior at a failed read |
| --- | --- |
| `adaptive` | Keep the ordinary Adaptive planner's deepest available retry. Use Adaptive even at cap 4. |
| `shallow` | Prefer the earliest feasible alternative when several points are available. |
| `budget` | Prefer the earliest eligible alternative if a deeper retry risks losing it. |
| `index` | Inspect the same bounded index information as R01 and keep Adaptive's choice. |
| `r01` | Switch to the earlier point only when its next definition has a direct edge to the unique target and the deeper candidate lacks one. |

The [feasibility calculation](../src/astra/recovery_feasibility.py) uses lower
bounds. A feasible alternative can still fail. The [index probe](../src/astra/recovery_strategies.py)
is limited to an eligible decision, at most once per run. It checks up to two
edges. An edge can guide a choice, but the proposed route still needs a read
for every definition and verification of every call site.

## What the budgets mean

Ranking and symbol lookup use two calls. A direct route then needs two reads.
For example, in Z01 the first four calls rank the files, find the definitions,
read `marina.berth:berth` and read a leaf. At cap 6, two calls remain.
Reading `marina.pier:berth` and `marina.pier:moor` fits. Spending a call on
another leaf first leaves too few reads for that route.

In Z05 the useful second choice lies under the original start. Keeping that
definition lets the planner read `kiln.temper:glaze` and `kiln.finish:coat`
in the last two calls. These examples illustrate the decision before scoring.
They do not establish the measured gain of an arm.

## Evidence and evaluation boundaries

- A sample contains only a package name, source files and a query. The family,
  split, project key and expected outcomes stay outside branch selection.
- [Handwritten labels](../src/astra/recovery_labels.py) specify a status and all
  accepted simple paths of two to four fully qualified references. The same
  label applies at every cap. A cap can prevent completion even when a path exists.
- A correct completion requires a listed path and verified evidence. The two
  refusal statuses are `insufficient_evidence` and `unsafe_task`. Neither permits
  a completed path. A budget stop alone cannot establish a correct refusal.
- [Development tests](../tests/test_recovery_fixture.py) audit the registered
  split, source lines, exhaustive Dev paths and initial ranking. They do not
  load Check source or answers. Check imports are lazy.
- Freeze the inputs, answers, policies and evaluation rules before the approved
  full run. Keep Check out of development and tuning. Use the
  [metrics and decision rules](recovery-metrics.md) to interpret paired changes,
  refusals, regressions and timing. Adoption remains a separate decision.
