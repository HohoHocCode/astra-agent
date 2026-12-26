# Offline recovery reliability drills

`astra.recovery_reliability.reliability()` runs 20 sequential fault drills on
synthetic Python sources and disposable workspaces. The sources and reference
path are local to the drills. No benchmark partition, stored history, model,
network connection or worker subprocess is needed. Run the repository test
suite with `py -3.13 -I -B -S run.py test`.

| Group | Cases | Required observation |
| --- | ---: | --- |
| Limits | 4 | A four-call run stops with `CALL_LIMIT`. Separate planner states block revision on the attempt, revision and step limits. |
| Loops | 3 | Direct and mutual recursion exhaust the available evidence without rereading a definition. Replaying a pending dispatch on the same route raises `no_progress` before another call. |
| Evidence | 4 | The host rejects a stale snapshot, a discarded step, a missing live read and an incorrect call-site line. |
| Simulation | 3 | The controller raises `simulation_mismatch` for an omitted replacement, a lost prefix or an invalidated read reported as retained. |
| Pairing | 3 | The transport rejects a changed cap or order. A wrong reference path scores as incorrect even when the reported source proof is valid. |
| Workspace | 3 | Interruptions during ordinary use, rollback and cleanup all end with verified rollback, verified cleanup, an empty inventory and an absent root directory. |

## How to interpret a result

The in-process Adaptive worker first establishes a successful six-call control
with one revision. Its report must match the ordinary planner and pass the host
grader before any evidence is altered. The four evidence faults each use a
separate copy of that report. The three simulation faults temporarily change
only the predicted replacement or retention list. The real replanner still
performs the revision. Run the drills sequentially because the prediction
hook is module-scoped.

The attempt, revision and step drills supply boundary states directly to
`simulate`, which calls the same `revise` function as the planner. The other
limit drill reaches the call cap during an actual in-process run. The workspace
drills inject a local exception on exit or immediately after a removal, before
the sandbox forgets the entry. The same live owner reconciles the inventory.
These cases do not measure recovery after process termination or power loss.

Success requires exactly 20 unique case names with the group counts above.
The result includes `drills`, `passed`, `cases`, `rollback_verified`,
`cleanup_verified` and `verified`. Each case records its group, name, observed
outcome and pass flag. An accepted fault, an unrelated exception, a missing
case or an unverified workspace prevents a success report. Drill counts are
independent of benchmark accuracy and timing.
