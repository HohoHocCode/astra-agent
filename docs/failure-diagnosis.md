# Why the planner stopped

A public `budget_exhausted` status can cover several different limits.
The [instrumented controller](../src/astra/recovery_controller.py) retains
the cause before normalizing the status. For example, Z01 stops after
five calls with one revision left and seven calls in reserve. A consumed
descendant would need a third attempt. More calls cannot fix this stop.

| Internal reason | Interpretation |
| --- | --- |
| CALL_LIMIT | No tool calls remain. |
| ATTEMPT_LIMIT | A step in the replacement would exceed two attempts. |
| REVISION_LIMIT | Both plan revisions are spent. |
| STEP_LIMIT | The cumulative plan would exceed twelve steps. |
| OUTPUT_LIMIT, CONTEXT_LIMIT, TIME_LIMIT | The read, request or time limit stopped work. |
| NO_PROGRESS | An identical read with the same live prefix was rejected. |
| INSUFFICIENT_EVIDENCE | The planner could not prove the requested path. |
| UNSAFE_TASK | The request was refused before dispatch. |

The [diagnostic summary](../src/astra/recovery_diagnosis.py) counts a dead
end when a successful read leads to an insufficient-evidence replacement.
It counts a viable opportunity when at least one known alternative passes
the lower bounds. Two viable points count as competition. A failed search
can have no encountered dead ends, for example if the budget expires first.
A refusal can be the correct answer. Consult the host grade to distinguish
the two.

`recovered` counts correctly completed runs after at least one dead end.
`failed_remaining` sums unused calls for wrong outcomes. `repeated` counts
stops for no progress. `unused_options` counts alternatives seen but not
selected by a revision at each decision. A repeated option can appear in
multiple snapshots. `no_feasible_route` concerns the last observed frontier
on an insufficient-evidence stop. Unseen graph paths may still exist.

The runner replays the uninstrumented Adaptive implementation once per
project and cap. It requires equality of the entire public report including
events, observations, changes, proof, byte counters and step state.
