# Exact path plus reservation results

The [design and implementation](route-composition.md) were frozen at
`8ef11be`. The development run used 1,536 probes and 64 preparatory
episodes. The separate confirmation used 6,144 probes and 256 preparatory
episodes. These are repeated measurements on 32 and 128 origins, respectively.
The largest Windows job footprints were 15.52 and 15.38 MiB. Both jobs
finished without children.

## Identical snapshot

Each confirmation cell shows **solved out of 128 · total source reads ·
number of repeat sweeps to repay a dedicated learning pass**. All comparisons
use the same budget and the same current source requirements.

| Policy | 4 reads | 6 reads | 12 reads |
| --- | --- | --- | --- |
| reserved | 63 · 429 · — | 91 · 551 · — | 128 · 594 · — |
| prefer6 | 74 · 392 · 15 | 91 · 482 · 8 | 128 · 512 · 7 |
| first6 | **81 · 387 · 14** | 91 · 482 · 8 | 128 · 512 · 7 |
| first12 | **105 · 373 · 11** | **118 · 418 · 5** | 128 · 444 · 4 |

No policy lost a control success. Two four-read first12 probes used more
reads than their controls. All other conditions had zero individual read
increases. The cap-four gain of first6 over reserved was 18 tasks with
42 fewer reads (9.79%). Reordering within the reservation alone yielded
11 extra tasks. Reusing the certified path before the reservation explains
the other seven. Six-read advice at a six-read budget saved 12.52% of reads
without changing any outcomes.

The shorter learning pass solved 91 tasks in 551 reads and admitted 85
positive paths. At the smallest budget, 79 of the 85 were affordable.
The larger pass solved 128 in 594 reads and admitted 112 positive paths.
103 of those fit the four-read budget. Both use the same learning algorithm.
The two learning runs are independent alternatives. Do not charge both to
a single policy. Running a longer episode instead of the six-read episode
in this comparison would cost an extra 43 logical reads in total.

The development results were 16, 16, 20 and 23 correct at four reads in
table order. At six reads they were 24, 24, 24 and 27. At twelve reads all
solved 32. Development and confirmation differ in the prevalence of absent
providers, so changes in these proportions are unsurprising.

## Snapshot changes

Across 4,608 confirmation probes on renames, refreshed codes and routing
drift, including the controls, every lookup missed and every decision
retained the control outcome and read count. This also means no savings on
changed snapshots. A digest covers the whole manifest. Cost of indexing,
the likelihood of a true repeat and context when returning to a project
matter before using this outside a fixture.

The summed timed search for 128 same-snapshot six-read controls was
29.77 ms versus 27.24 ms for first6 and 24.12 ms for first12. Differences
this small on a shared laptop are descriptive only. No end-to-end wall
time recommendation follows from those timings.

**Decision.** Keep first6 as the simpler opt-in candidate for a prior
successful six-read session. Accept first12 only as a research alternative
where a longer verified episode already exists or its extra cost is
justified. The read savings alone do not justify a separate seed pass for
an infrequent task. The planner default and user storage stay unchanged.
