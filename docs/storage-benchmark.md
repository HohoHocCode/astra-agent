# Storage experiment for Phase 1.15

## Registration

Baseline commit `1c94854`. Preserve the E30 erratum, all prior splits,
the four 1.14 grids (1,384 combinations) and the Adaptive call cap of 12.
The storage layer never sees a task ID, oracle or upcoming request.
Develop on E01–E16. Reserve E17–E32 for the registered comparison after
the implementation is fixed. The repeated check set is public and synthetic.

First profile 1.14 Hybrid on disposable development sessions. Separate
path checks, connect, setup, schema, retrieval, eligibility, extraction,
record, transaction and close costs. Report exclusive time, counts and
unattributed work. Measure fresh Python process overhead separately.
Check files with 0, 10, 100, 500 and 1,000 episodes, including the next
write at capacity. Keep generation outside the measured operations.

## Four matched arms

1. Stateless uses current file size only.
2. Persistent uses Hybrid with ordinary 1.14 connections per operation.
3. Persistent-session keeps a disk connection within one bounded session.
4. Session uses private SQLite in RAM for that session only.

Use the 1.14 schedules at 0, 25, 50 and 75% repeats. Each arm starts
empty in its own temporary directory. Request learning on first occurrence
and read on repeats, except for Stateless. Single-choice controls skip
SQLite. Each trial contains 16 tasks. Rotate all four policies through
all four positions five times. The full check run is 4 rates × 4 arms
× 20 trials × 16 tasks = 5,120 investigations. End-to-end session timings
include opening, indexing, planning, validation, learning and closing.
Exclude temporary directory setup, cleanup of test files and interpreter
launch. Report medians, nearest-rank p95, paired differences and first
observed savings at equal quality. Compare each rate within its own
schedule. Never combine the medians of different phases to claim a win.

## Decision rules

- Refuse a measurement with hidden storage fallback, invalid use, false
  completion, control lookup or leaked handle. Require unchanged results,
  tool calls and revisions for Hybrid storage variants, fresh evidence,
  separate commits, rollback, bounded space and no cross-session RAM data.
- For each new arm at both 50% and 75% repeats, compare with ordinary
  Hybrid. Target at least 70% fewer opens, 30% lower median measured
  memory cost and 15% lower median total session time. Report all misses.
  A speed advantage over Stateless is a separate research question.
- If writes account for at least 20% of profiled memory time, measure
  selective admission separately on development cases. Do not silently
  drop usage, failures, disputes, origins or verified recovery history.
  Exclude that ablation from the four-arm comparison.
- Use sequential CPU jobs with a 200 MiB commit ceiling. Keep SQLite
  database pages within 16 MiB, check actual process peaks independently
  and leave disk durability unchanged. New modes are isolated experiments.
  Keep user planning off by default, with no migrations or automatic
  transfers. Real models, personal repositories and benchmarks are out
  of scope.
