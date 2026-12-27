# Provider routing experiment

Phase 1.22 studies a new, synthetic Python task family. None of the G, Z or older
Check partitions supplies a prompt, reward, example or hint. The shipping planner
and experience store are unchanged. The CPU command needs no model or dependency.

## Questions fixed before Check

1. Can a planner preserve earlier source evidence and cover more valid routes
   under a four-read or six-read cap? Twelve reads serve as a parity check.
2. Can a model rank genuinely ambiguous next reads more effectively than fixed
   ordering after accounting for the cost of the extra inference call?
3. Can a previous route save reads without turning a change of provider into
   a new failure? Does persistence preserve the decisions of the RAM version?

A candidate must preserve **each** control success, not only its aggregate
score. A speed or token saving of 10% merits repetition only at equal quality.
Treat extra successes, regressions, skipped inference and time separately.
There is no automatic promotion.

## Corpus and evidence

`src/astra/route_cases.py` registers 64 Dev and 64 Check snapshots with separate
deterministic names, zones and codes. Each set balances eight templates and
varies the selected provider and hint reliability. Both sets share their
generator. Check tests transfer within this family, not to unrelated repositories.

A call starts at `src/dispatch.py`. The resolver follows fallback imports to the
first provider that recognizes the zone. Exactly zero or one reachable leaf
matches. An archived decoy is deliberately unreachable. The response needs the
current code, path and line number. The scorer also requires evidence for
every source on the matching path. An absence answer requires coverage of
the entire reachable tree. Returning an empty answer is a miss. None of the
sources is executed. The registered generator supplies the answer and proof
to the scorer separately from the problem passed to the search algorithms.

The Astra repository index processes the entire synthetic snapshot. Algorithms
may use static paths and import topology before reading content. Only an
explicit source read discloses the hint or return value to a policy. A repeated
read still costs one. Never equate a logical read with disk I/O or a model
request. The tiny provider grammar and explicit hint comments make these
experiments substantially narrower than general program analysis.

## Protocol

Run one job at a time with CPython 3.13 on Windows.

```powershell
py -3.13 -I -B -S scripts/measure.py routes-planning-dev
py -3.13 -I -B -S scripts/measure.py routes-memory-dev
```

Once the source, scoring, policies and comparison are frozen for the approved
evaluation, replace the suffix `-dev` with `-check`. Each planning command
scores 9 × 64 × 3 = 1,728 paired measurements. Each memory command learns
from 64 seed episodes with 12 reads each and scores 8 × 64 × 4 = 2,048 transfers
at four reads each. Extra control computations are excluded from those counts.

| Policy | Decision under test |
| --- | --- |
| root | Restart from the root with a different top-level provider after a miss. |
| attempt | Keep alternatives, prefer less attempted root branches on restart. |
| middle | Resume near the failed provider, replaying the path from the root. |
| prefix | Reuse the inspected prefix when trying a sibling. |
| indirect | Start from prefix and prefer the shortest reachable leaf by static imports. |
| rank | Start from prefix and rank explicit, possibly stale hints first. |
| budget | Apply rank and skip unaffordable routes when a feasible route exists. |
| early | Stop if no remaining path can yield another complete proof. |
| reserved | Add a reservation to early for every leaf the root policy could inspect if preceding attempts missed. |

The reservation was motivated by Dev losses at four reads. It is computed from
topology alone. Traversal may try another branch only if enough reads remain
for every still-unseen source needed by the control. The primary comparison is
against `root` at each cap. Report gains and losses for `early` even if
`reserved` is preferable for reliability. The timings rotate policy order and
exclude shared indexing. Interpret sub-millisecond differences cautiously.

## Transfer and memory

For each origin learn one route with `prefix`, then evaluate the same revision,
a module rename, refreshed codes, and changed routing independently. No learning
occurs during probes. All candidates still inspect current sources. An answer
from an old file never counts as evidence. Structure and file-path matches
are fallible. The negative policy stores missed branch positions. Others
store only a successful branch position and a lookup key.

| Mode | Lookup and admission |
| --- | --- |
| off | No lookup. |
| ram / sqlite | Same zone and ordered module paths. SQLite reopens after writes, uses FULL synchronization and reads in query-only mode. |
| exact | Same zone and entire snapshot digest. |
| structural | Same zone and ordered tree shape. |
| selective | Structural matching, retain only successes after a miss and at least three reads. |
| negative | Deprioritize positions that missed on the seed. |
| dynamic | Selective storage with lookup only for a fork larger than the current budget. |

Compare each transfer against the paired memory-off run. Report changed answers,
extra reads, database parity, learning costs and harmful transfers separately.
Rebuilding the static index is included in transfer timing. The database lives
in a new temporary directory for each origin and is removed after all probes.
Timing of a lookup or write excludes initial schema creation. Do not infer
long-term memory quality from this experiment.
