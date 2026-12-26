# Designing a controlled improvement experiment

The experiment in a [proposal](improvement-proposals.md) is a design for
review. This phase does not build a patch, launch a worker or apply a change.
Even a valid proposal needs separate approval before an experiment.

## Reproduce the observation

1. Resolve the evidence references to paired investigations. The baseline
   is the affected policy as recorded for each task at its original cap.
   Check that each comparison uses the same snapshot, goal, starting
   evidence, tool limits and verification rules.
2. Identify one change from the template and a competing explanation.
   Include the observation that could disprove the proposed cause.
3. Plan separate runs on matched reproductions, a previously unseen project
   variant and clean cases, including tasks requiring a refusal. Respect
   the existing development and evaluation split.
4. Retain the baseline unchanged. Candidate state belongs in a disposable
   experiment. Budget one sequential CPU job below 200 MiB, with no model,
   the original four or twelve calls, at most two revisions and a 65,536-byte
   context limit.

## Decide what would count as improvement

| Observation that motivated review | Minimum gain in a future experiment |
| --- | --- |
| A paired correctness loss | Recover at least one correct outcome with no net increase in calls on jointly correct pairs |
| Only excess work | Save at least one call in total on jointly correct pairs |

Both designs allow zero lost correct answers, lost correct refusals, false
completions, suppressed useful hints and lost protected evidence. One gain
cannot offset a regression on another task. Count call savings only when
both runs are correct. Stopping early with an incorrect answer earns no
savings. A missing control or an empty comparison set cannot support a win.

Measure revisions, total elapsed time including setup and all control
replays, and peak committed job memory separately. More tool efficiency
can still cost more time. Record these trade-offs for review before drawing
any conclusion about feasibility.

## Example decision

Suppose a recalled route forces an unnecessary read at the four-call cap.
Compare its current use with an earlier consistency check. If the same task
also fails with the route hidden, investigate the available evidence and
the shortest feasible plan before attributing the failure to recall.
A new check that loses an otherwise useful suggestion fails the preservation
gate even if another task finishes faster.

Reject a design that misses a gate, changes permissions, overruns a limit
or breaks the matching conditions. The rollback requirement is to discard
the isolated candidate and preserve the original baseline and evidence.
Meeting every criterion still leaves the adoption decision with the user.
