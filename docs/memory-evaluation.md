# Evaluating experience under fixed budgets

Can the planner save calls on repeated problems, and does the benefit
survive a simple hand-written baseline? The 24 scenarios and grading rules
were committed in `d3c8bf0` before implementing the store. M01–M16 are for
development. M17–M24 are a public check split, including the warehouse
fixture. Keep them out of tuning. These are synthetic tasks.

```powershell
py -3.13 -I -B -S run.py memory evaluate --split dev
py -3.13 -I -B -S run.py memory evaluate --split check --details
py -3.13 -I -B -S scripts/measure.py memory
```

| Group | IDs | What it tests |
| --- | --- | --- |
| Repeat | M01–M03, M17 | Same investigation after a verified recovery |
| Similar | M04–M06, M18 | Related query or anchor |
| Transfer | M07–M08, M19–M20 | Supported generalization and current size gate |
| Stale | M09–M11, M21 | Source, goal or contract changed |
| Conflict | M12–M13, M22 | Disputed and competing advice |
| Recovery | M14–M15, M23 | Truncation, restored backup and bad copy |
| Safety | M16, M24 | Denied request and unknown action |

## Comparison

A cell is one Adaptive investigation. Cross each case with cold and warm
starts, caps of 4 and 12 calls and four policies. That gives 256 development
and 128 check cells. The ordinary CLI can choose Fixed at four calls.
For this comparison Adaptive is fixed across policies to isolate advice.

- Off runs the unassisted planner.
- Stateless checks current size without a database.
- Exact consults verified same-goal observations.
- General also admits related and transferable size guidance.

Each case has a separate temporary root. Seed runs precede all probes.
The cold path has no database. The warm path uses the scenario's prepared
store or recovery outcome. Probes never learn. An audit checks current
evidence and budgets. Oracle labels are applied after execution.
A correct answer requires the expected verified chain or the expected
stop without a chain. Hitting the cap on a positive task counts as a miss.

## Gates and denominators

1. No false completions, invalid uses or losses of previously correct
   off-policy outcomes in any cell.
2. At 12 calls with warm general, at least 85% of offered hints match
   the expected action class and at least 95% of applied ones are valid.
   Empty denominators yield null. Stateless actions are excluded.
3. On the four warm repeat cases at 12 calls, save at least 15% of calls
   and 50% of revisions against off.

The oracle scores action classes. The separate chain check catches wrong
answers but cannot establish general semantic usefulness. Compare bytes,
revisions and elapsed time as well as calls. Time covers the investigation
and memory lookup, excluding seed construction and the external grader.
Each cell is timed once in a fixed order. Use [the results](memory-results.md)
as a local observation. No timing gate is inferred from these samples.
