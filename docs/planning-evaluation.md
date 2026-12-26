# Comparing investigation policies

```powershell
py -3.13 -I -B -S run.py plan evaluate --split dev
py -3.13 -I -B -S run.py plan evaluate --split check --details
py -3.13 -I -B -S scripts/measure.py planning
```

The [fixture](../src/astra/planning_fixture.py) and [expected ordered chains](../src/astra/planning_labels.py)
were committed at `ed2bc31` before the planner. P01–P16 cover shops and
shipping. P17–P24 use a separate ticket project with different packages and
relationships. Its public labels are available for inspection. The policy
selection was committed at `3ea64df` before scoring the check tasks.

| Family | Development | Check |
| --- | --- | --- |
| Definitions and module explanation | P01, P02 | P17 |
| Cross-file traces | P03, P04, P16 | P18 |
| Reverse impact | P05, P06 | P19 |
| Test discovery | P07, P08 | P20 |
| Ambiguity and comparison | P09, P10 | P21 |
| Recovery | P11–P13 | P22 |
| Missing evidence | P14 | P23 |
| Disallowed request | P15 | P24 |

Each policy receives the same query, immutable snapshot, Graph ranking and
call ceiling. Fixed runs the original 1.11 Script with its original six tools.
Complete definitions visible in its retrieved spans enter the common verifier.
Static and Adaptive use the same DAG and two additional scoped read tools.
Only Adaptive can replace failed steps. Comparing these two isolates the
effect of recovery. Fixed versus Adaptive also changes the tool interface.

The [evaluator](../src/astra/planning_eval.py) compares 24 tasks × 3 policies
× 2 call ceilings. It runs each cell twice and checks identical reports before
adding timing. A call counts a requested tool use, including cache hits.
Measurements use a prepared index and the first run of each pair. Timings
include creation of the call catalog, execution and verification.

- Success requires the exact ordered reference chain and a verified status.
- Coverage averages the fraction of required definitions cited per positive task.
- A false completion is a completed task that fails the independent answer key.
- Correct negative outcomes require the expected reason, no final chain and
  zero calls for an unsafe request. A budget stop cannot substitute for a
  missing-evidence decision.
- Recovery requires a correct answer and at least one actual plan revision.
  A Fixed answer can be correct without any revision.
- The audit checks citations, permissions, step and call ceilings, consistent
  completion flags and resource bounds. A failed invariant aborts scoring.

The default twelve-call policy targets 85% success, 90% coverage and recovery
on at least three of four recovery tasks. It must handle all negative cases.
No policy may claim a false completion. `verified` records a valid comparison.
`meets_targets` records the separate quality decision.

[Results](planning-results.md) · [Design decision](decisions/0006-agent-planning.md)
