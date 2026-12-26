# Retention and the cost of forgetting

Run `py -3.13 -I -B -S run.py experience retention` from the repository root.
This development experiment projects completed observations into new temporary
SQLite files. It accepts no database path and changes no planner settings.
Only aggregate measurements leave the experiment.

## A useful memory can be old

On day 0 the Adaptive planner solves the public E01 investigation twice
under the same 12-call cap. A cold recovery produces one route. A read with
that route must finish with the same verified chain, fewer calls and no
extra revisions. This establishes usefulness before the retention trial.

Four ordinary completions of the E01 preview query fall on days 1, 7,
60 and 90. Four more day-90 events reuse the E02 traces from the
[admission experiment](storage-policy.md). Two independent runs recover
from the same failure, yielding one evidence origin. A successful application
and then a failed application under a tighter cap leave the route disputed.
Days are assigned to copies of extracted observations. No real waiting or
historical production data is involved.

Each policy receives the same ten observations as of day 90. The comparison
is retrospective. In particular, retaining a final example requires the
completed batch. This experiment does not simulate future-aware learning.

| Projection | Admission rule | Episodes kept | Audit gaps | Useful routes lost |
| --- | --- | ---: | ---: | ---: |
| Full | Every observation | 10 | 0 | 0 |
| Selective | All except ordinary successes | 6 | 4 | 0 |
| Age | Only the last 30 days, inclusive | 6 | 4 | 1 |
| Quality | All critical events and the first example of each ordinary outcome pattern | 7 | 3 | 0 |
| Conservative | As above, retaining the last example too | 8 | 2 | 0 |

An ordinary success has no revisions, new lessons, recorded failures or
applied strategies. Its pattern groups observations by origin and tool call
count, so a change in cost preserves a separate example. Quality here
measures the information retained in episode history. Strategy effectiveness
is checked separately by replaying the old E01 question on every store.

## How to read the output

The script rotates the order of five policies over five trials. Each trial
uses a separate directory and one disk session per projection. Every retained
event has its own transaction. The write timer includes projection, setup,
recording, commits and close. The read timer includes the cleanup check, a
fresh read-only connection, validation, a scan of the five application tables
and close. Both exclude generating the original traces and the two later
planner probes. The report shows median and nearest-rank p95 in milliseconds.
With five measurements the p95 is the slowest trial.

- `logical_bytes` sums UTF-8 bytes of field values, including integers as
  decimal text. It excludes schema, metadata, separators, indexes and padding.
  `sqlite_bytes` measures the database file after close. Removing logical
  payload may save no pages.
- `audit_gaps` counts every missing run. Lost ordinary observations still
  prevent a complete audit of run counts and cost history.
- `protected_equal` requires all critical episodes and exactly the same
  strategy, evidence, failure and usage rows as Full. `repeat_recognized`
  checks the recurring failure count and latest run. `dispute_traceable`
  checks the failed use, disputed rule and link back to a source episode.
  These fields support tracing the decision at record level. They cannot
  reconstruct the full planner transcript.
- `useful_lost` reports whether the previously helpful route no longer
  reorders the candidates with a call saving. E02 must still solve correctly
  without applying the disputed strategy. Both probes run with fresh evidence.

Full and Age are controls. Each of Selective, Quality and Conservative
must omit at least 25% of the four ordinary rows, preserve protected history,
retain the useful route and pass both failure checks for the joint
`meets_targets` flag. Full and Age do not count toward that flag. The
age-only control loses a source and its use despite writing as many episodes
as Selective. This small development comparison supports keeping age as
a review signal. No policy here enables deletion or automatic archival.
