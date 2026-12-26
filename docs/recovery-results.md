# Paired recovery results

**RECOVERY_SUPPORTED on the Z fixtures.** At twelve calls R01 handled 15
of 16 Check projects correctly. Adaptive handled 10. R01 retained all ten
and recovered five more across three families. At four calls both got only
one correct refusal. R01 did not improve that tight budget.

## Frozen design

The [32 projects](recovery-benchmark.md) and labels were committed at
`825569c`, the [decision rules](recovery-metrics.md) at `7bfa53f`, the
strategy at `0de7f98` and the evaluation driver at `0be0fc3`. The first
full measurement used `12eacd1`. The 16 Check projects were held out from
Dev tuning. The synthetic families and protocols are shared between the
two groups. Check is public and should be considered spent for future tuning.

Five arms ran on each project with 4, 6 and 12 calls in two execution
orders. All 960 trials passed evidence and pairing checks. Another 96
untimed Adaptive comparisons matched the original planner report exactly.
The Markdown run independently reproduced the counts.

| Split | Calls | Adaptive | Shallow | Budget | Index | R01 | R01 gains | Lost |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Dev | 4 | 1 | 1 | 1 | 1 | 1 | 0 | 0 |
| Dev | 6 | 6 | 7 | 7 | 6 | 9 | 3 | 0 |
| Dev | 12 | 10 | 12 | 12 | 10 | 15 | 5 | 0 |
| Check | 4 | 1 | 1 | 1 | 1 | 1 | 0 | 0 |
| Check | 6 | 8 | 9 | 9 | 8 | 11 | 3 | 0 |
| Check | 12 | 10 | 13 | 13 | 10 | 15 | 5 | 0 |

Each row counts correct outcomes out of 16, including two tasks requiring
refusal. Adaptive and R01 both handled one of those two at four calls,
then both at six and twelve. On the fourteen answerable Check projects,
R01 solved 0, 9 and 13 respectively. Adaptive solved 0, 6 and 8.
The twelve-call increase is 31.25 percentage points across all outcomes.
The two orders repeat the same projects and do not double the sample size.

## What changed

- Z03, Z04 and Z16 improved at both six and twelve calls. Z12 and Z15
  improved at twelve. The five projects cover root recovery, competing
  dead ends and the attempt ceiling.
- Shallow and Budget also solved Z11 at twelve. R01 and Adaptive missed
  it. The two simpler approaches each lost Z07 and Z08 at six and twelve,
  and Z28 at twelve. Across the 48 Check pairs, R01 recovered eight of
  nine failures for which a tested alternative demonstrated a solution.
- No R01 regression, lost refusal, false completion, evidence violation
  or behavioral change at four calls was observed. The Index control
  reproduced Adaptive, including the complete trace.

## Cost on Check

| Metric across 48 distinct project and cap pairs | Adaptive | Index | R01 |
| --- | ---: | ---: | ---: |
| Correct outcomes | 19 | 19 | 27 |
| Tool calls | 234 | 234 | 240 |
| Revisions | 35 | 35 | 35 |
| Additional edge checks | 0 | 30 | 30 |
| Request bytes across turns | 1,145,118 | 1,145,118 | 1,184,954 |
| Final evidence bytes | 7,218 | 7,218 | 6,920 |
| Median time per run in ms | 4.8323 | 4.8691 | 4.9964 |
| 95th percentile in ms | 7.6958 | 6.6422 | 8.4232 |

R01 spent six extra calls in total. On the 19 jointly correct pairs,
both used 96 calls. There is no demonstrated call saving. The paired
median R01 time difference was +0.0008 ms. Timing covers instrumented
investigation on an already indexed fixture. It excludes host grading,
workspace setup, baseline replay and cleanup. The timing sample is small
and machine dependent. It provides no evidence of a speedup.

Across Dev and Check together, Adaptive and R01 each encountered at least
one dead end in 69 of 96 pairs. Successful recoveries increased from 18
to 34. Attempt-limit stops fell from 24 to 8. R01 changed 16 choices and
performed 62 edge checks after scanning 178 names. It invalidated 90 reads
compared with 72, an additional cost of replacing a longer prefix.

## Scope

These projects deliberately create ambiguous starts and dead ends in
small Python call graphs. The result says little about how frequently
these conditions occur in a real repository. No open-weight model was
loaded and no external benchmark score was measured. Planner adoption
remains a separate [decision](decisions/0014-adaptive-recovery.md).
See the [reproduction commands](adaptive-recovery.md) and
[verification record](verification.md).
