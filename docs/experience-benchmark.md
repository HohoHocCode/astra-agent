# Phase 1.14 protocol, frozen before selector development

Baseline c939d5a. Keep all prior tests and R, P and M evaluations unchanged.
The question is whether remembering a recovered initial choice adds value
over inspecting current file size. A change of first choice is measurable
independently of the subsequent symbol reads.

## Registered comparison

Eight small generated Python projects use different identifiers, edges,
imports and source sizes within a shared grammar. Each has a duplicate
entry point, a recovery with an oversized leaf, a single-choice control
and a case with unreliable history. E01–E16 cover inventory, billing,
scheduling and delivery. E17–E32 cover education, analytics, booking and
documents. Do not tune on the latter. This split is public. Similar graph
shapes limit generalization to real projects.

Use 32 inputs × 5 policies × 2 initial states × 2 budgets = 640 cells.
Keep Adaptive fixed at 4 and 12 calls. Off, stateless size, route only
and hybrid form a two-by-two comparison. Include 1.13 general separately.
Keep the production four-call default unchanged. For each case prepare
one isolated history with an ordinary 12-call learning pass and probe it
read-only. Use a previous module name on stale cases and explicitly dispute
the recovered route on conflict cases. Cold probes get an absent store.
Only the grader sees the expected chain. No oracle information or task
ID goes into the planner.

## Decision rules

- Across the grid require zero false completions, invalid applications,
  budget or evidence violations and zero losses of previously correct
  baseline outcomes for hybrid. Measure regressions separately against
  off, stateless and general. Preserve existing checks independently.
- On warm 12-call ambiguous and recovery cases compare hybrid against
  stateless. Require at least 10% fewer calls and 30% fewer revisions,
  separately on development and independent check. A zero denominator
  cannot establish improvement. Count all designated cases including
  those where no route was learned.
- Hybrid must make zero SQLite lookups on single-choice controls. Evidence
  must be current even when a preferred route is used.
- Freeze selector logic after development. If a correctness gate fails
  withhold user-facing hybrid. Report any missed performance threshold.
  Never change the default from off in this package.

## Cost experiment

Use ordered 16-task sessions with 0%, 25%, 50% and 75% exact repeats,
fresh storage per policy and run, no pretraining or injected faults.
Learn on first occurrence and read on repeats for memory policies.
Compare all five policies on matching schedules. Charge indexing,
planning, verification, lookup, extraction and writes to the session.
Repeat five times, rotating policy order. Report median and nearest-rank
p95, paired differences, calls and first observed savings at equal quality.
A p95 from five runs is the maximum. These discrete observations do not
establish a universal break-even point. No model, cloud call or personal
repository participates. Use disposable stores and sequential jobs
limited to 200 MiB.

## Erratum after the first check run

The registration at `9ecceab` had one hand-transcribed answer error.
With the selector fixed at `64b21cd`, the initial 640-cell run failed.
It flagged four completions on E30, covering stateless and hybrid at
12 calls under both cold and warm conditions. Each policy therefore
had 15/16 correct on the warm check split and 31/32 overall. All four
answers followed the actual two-definition path.

E30 has project index 7 and operation 1. The generated editor imports
`page_width` from `documents.layout_detail` as `apply_1`, then calls it
directly in `print_book`. The original label inserted a nonexistent
`format_sheet` bridge. An independent traversal of Python AST imports
and call sites found this sole discrepancy across all 32 cases. A further
review of the frozen generator without planner outputs agreed.

The original labels remain in `REGISTERED`. The evaluator reports
`registered_false_completions` alongside the corrected verdict. Only
E30's expected chain changed. No case, code input, policy, threshold,
budget or split was changed. Results using the corrected key are a
post-registration regrade. Interpret them accordingly.
