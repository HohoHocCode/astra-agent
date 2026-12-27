# CPU routing results

The [design](route-study.md), source, labels and policy order were frozen at
`10fcb95` before Check. Each row uses all 64 origins at each read budget.
The same origins recur across policies and revisions. Totals are paired
measurements, not independent problem counts. None uses GPU inference.

## Recovery

Dev correctly resolved counts at caps 4, 6 and 12 were 26/36/46 for root,
28/57/64 for prefix, 40/59/64 for early and 31/57/64 for reserved.
Early lost two earlier successes at cap 4. That observation motivated the
reservation rule before the frozen evaluation.

Check cells give **correct out of 64 · gains/losses vs root · total reads**.

| Policy | 4 reads | 6 reads | 12 reads |
| --- | --- | --- | --- |
| root | 29 · 0/0 · 225 | 37 · 0/0 · 287 | 47 · 0/0 · 321 |
| attempt | 29 · 0/0 · 225 | 37 · 0/0 · 295 | 61 · 14/0 · 384 |
| middle | 29 · 0/0 · 225 | 35 · 0/2 · 295 | 60 · 15/2 · 390 |
| prefix | 30 · 1/0 · 220 | 56 · 19/0 · 269 | 64 · 17/0 · 287 |
| indirect | 32 · 10/7 · 210 | 58 · 23/2 · 257 | 64 · 17/0 · 273 |
| rank | 42 · 16/3 · 204 | 59 · 23/1 · 237 | 64 · 17/0 · 253 |
| budget | 43 · 17/3 · 204 | 59 · 23/1 · 237 | 64 · 17/0 · 253 |
| early | 43 · 17/3 · 200 | 59 · 23/1 · 233 | 64 · 17/0 · 253 |
| reserved | 35 · 6/0 · 213 | 57 · 20/0 · 243 | 64 · 17/0 · 253 |

**Decision.** Retain reserved as the conservative research candidate. At six
reads it completes 20 more cases with 44 fewer source reads, a 15.3% reduction.
Early resolves another two overall but regresses on one previously solved
case. At four reads the opportunity cost is larger. Early solves eight more
in total but sacrifices three. Prefix reuse provides most of the gain at
six reads, so crediting all improvement to ranking would be misleading.
At twelve reads several policies tie on success. The original production
planner has not changed. The comparison here uses the new root-restart
control, not the earlier G or Z strategy.

## Experience

Each split uses 64 seeds and 2,048 four-read probe measurements. Check learning
used 287 reads, Dev used 288. Every seed was solved. The following Check cells
show **correct · lost control successes · total reads**. Memory rows use
separate temporary stores. The control is prefix without memory.

| Ordering hint | Identical | Rename | Refreshed codes | Changed route | Stored | Hits / probes |
| --- | --- | --- | --- | --- | ---: | ---: |
| off | 30 · 0 · 220 | 30 · 0 · 220 | 30 · 0 · 220 | 29 · 0 · 220 | 0 | 0/256 |
| ram | 56 · 0 · 183 | 30 · 0 · 220 | 56 · 0 · 183 | 25 · 6 · 228 | 56 | 168/256 |
| sqlite | 56 · 0 · 183 | 30 · 0 · 220 | 56 · 0 · 183 | 25 · 6 · 228 | 56 | 168/256 |
| exact | 56 · 0 · 183 | 30 · 0 · 220 | 30 · 0 · 220 | 29 · 0 · 220 | 56 | 56/256 |
| structural | 56 · 0 · 183 | 56 · 0 · 183 | 56 · 0 · 183 | 25 · 6 · 228 | 56 | 224/256 |
| selective | 56 · 0 · 183 | 56 · 0 · 183 | 56 · 0 · 183 | 25 · 6 · 228 | 32 | 128/256 |
| negative | 48 · 0 · 205 | 48 · 0 · 205 | 48 · 0 · 205 | 24 · 8 · 224 | 40 | 160/256 |
| dynamic | 56 · 0 · 187 | 56 · 0 · 187 | 56 · 0 · 187 | 25 · 6 · 224 | 32 | 112/256 |

**Decision.** Exact identity is the only tested reuse policy without a
lost success on changed routes. It trades away transfer to edited sources.
The SQLite variant matched RAM on all deterministic counters. Its 256
lookups took 253.09 ms and 56 writes took 243.00 ms in this run, excluding
schema creation. RAM took 1.05 ms and 0.55 ms. These one-run totals do not
establish stable latency or long-term durability. Never infer a stale answer
from a stale hint. All scored answers required current evidence. Harm came
from spending scarce reads on the wrong provider.

On identical snapshots exact matching saves 37 reads per 64-task sweep.
If learning were done solely to populate the store, it would take about
eight such repeat sweeps just to recover 287 learning reads. This calculation
ignores indexing, time and the value of extra solved tasks. Keep memory off
by default and evaluate retrieval only where reuse is plausible.

## Verification

All 3,456 counted planning measurements, 4,096 memory probes and 128 separate
seeds passed the evidence and budget checks. The four measured Windows job
peaks were 15.28 MiB (Dev planning), 15.98 MiB (Dev memory) and 15.39 MiB
for each Check job. All four jobs reported zero remaining children.
Results describe small, generated provider trees, not general code repair.
