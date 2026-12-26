# X01 preregistration

Frozen before the first strategy run. This is an internal CPU fixture experiment.
It cannot measure general code understanding, model behavior or external benchmark performance.

## Population

The experiment and the fixture X01 have separate namespaces. The three original
A09 development projects test reproducibility only. The new denominator uses
32 fresh projects. Within each block the first two are development, the last
two are check. No A check or transfer project participates. The split is
public and deterministic. Do not tune on check.

| Projects | Mechanism |
| --- | --- |
| X01–04 | Misleading route with a directly connected alternative |
| X05–08 | Useful route against an attractive distractor |
| X09–12 | Tied valid starts, both point at the destination |
| X13–16 | One intermediate definition, mixed branch positions |
| X17–20 | Useful indirect route through two intermediate definitions |
| X21–24 | Stale lessons after a snapshot change |
| X25–28 | One choice or empty history |
| X29–32 | Missing symbol or unsafe request |

Each project runs with caps 4 and 12, under Stateless, Adaptive Hybrid,
Index Control and the candidate. Repeat in opposite order. That yields
256 distinct cells and 512 timed investigations. Count each project and
cap only once for quality. Keep independent masked reruns outside the 512.
Recreate in-memory history for each primary trial. Seeded lessons are
synthetic interventions. They do not represent successful learning.

## Decision rule

The host grades exact current paths or the required refusal after execution.
Reject missing, duplicate or inconsistent cells, invalid proofs, altered
protected inputs and disagreement between Index Control and Hybrid.
Mask only the validated strategy actually applied by Hybrid. Compare
correctness first, then fewer calls and fewer revisions on mutual success.
Two failures provide no evidence of usefulness.

Require at least one new correct result at cap 4 on check, no lost correct
result or refusal, no false completion, no useful suggestion suppressed,
no protected evidence loss, no net increase in calls on jointly correct
pairs, and complete behavior parity at cap 12. Check these regression
limits across development, check and the combined grid. A no-op must
match Hybrid. A deliberately worse policy must trigger a regression on
development before the actual trial. Any missing validation blocks a
positive decision. Qualification permits human review only.

Report per-arm correctness, calls, revisions, applications, direct edge
lookups, median and p95 decision time and median paired time difference.
Include both orders in timings. Separately account for masks, preparation
and wall time. Index Control pays for the same static signal as the candidate
and ignores it. No wall-clock target is used to choose the winner. Record a
negative or inconclusive outcome as observed and preserve the baseline.
