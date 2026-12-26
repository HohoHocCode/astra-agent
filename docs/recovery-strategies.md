# Five ways to respond to a dead end

| Arm | Action |
| --- | --- |
| Adaptive | Retry the deepest available choice, as in the original planner. |
| Shallow | Prefer the earliest feasible alternative when multiple choices exist. |
| Budget | Prefer the earliest feasible origin when the deeper retry risks locking it out. |
| Index | Perform the R01 probe and ignore its result. Preserve Adaptive behavior. |
| R01 | Act on the probe only when the earlier candidate alone has a direct edge to the target. |

The [experimental code](../src/astra/recovery_strategies.py) exists only
in the candidate copy. For Budget, Index and R01, require a forward trace
with two anchors, at least two alternatives at different steps, a feasible
earliest point, a projected lockout and at least two calls remaining. Keep
the default if the next deepest candidate already matches the endpoint.

Index and R01 may scan the symbol names once to resolve a unique target.
Ambiguity consumes this opportunity. For a unique target, test exactly two
static directed edges from the next shallow and deep candidates. Neither
a tie nor a negative signal changes R01's choice. The host pairs probe cost
and results across orders and the two arms. Index has to reproduce the
entire Adaptive behavior. Extra index work is reported separately from
tool calls. No arm receives a label, project key or saved route.

Switching to an earlier point can destroy a good prefix. For example,
Z05 needs a sibling rather than an earlier start. The [results](recovery-results.md)
show the cost of unconditional switching and the remaining limitations
of the direct-edge heuristic. The static signal never certifies a path.
