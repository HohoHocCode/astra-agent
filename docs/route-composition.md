# Can exact route memory help an already stronger planner?

In the [first study](route-results.md), reserving a path protected against
regressions. Exact snapshot identity was the only learning policy that did
not lose an earlier success when a provider changed. Those experiments used
different controls. The new question is whether memory adds anything after
moving to the stronger planner, and how many repeats justify paying to seed it.

## Scope and registration

This follow-up keeps the original generator, scores and Check split intact.
The same restricted language and evidence rule apply. The new experiment
has eight different ordered tree shapes, a new seed namespace, an unreachable
lookalike, mixed hints and variable branch width. Exactly one eighth of the
128 confirmation cases have no matching provider. The 32 development cases
deliberately include a full block of absent providers. Do not pool them.

For each origin issue two independent learning queries to the frozen
`reserved` planner, permitting six and twelve reads respectively. Admission
needs a reached provider. The RAM record contains the exact snapshot digest,
zone and child positions. No output text is cached. Do not learn during
evaluation. Compare each policy on the same task with four, six and twelve
reads. Evaluate an identical repeat, module rename, refreshed codes and
provider drift separately. No old Check input is a source of examples.
Different probes of one origin do not increase the number of independent
origins.

| Comparator | What changes |
| --- | --- |
| reserved | Always protect the routes available to the original root control. No store. |
| prefer6 | Rank a prior six-read path first within the existing reservation rule. |
| first6 | On a verified affordable path, use prefix reuse to inspect that path first. Otherwise use reserved. |
| first12 | Same rule, but learn from the twelve-read session instead. |

Every policy checks the current manifest. A path costs one read per source,
including the root. Use the original independent scorer. The route must be
complete and current. Record the count of helpful and harmful decisions,
read savings, more expensive cases, exact hits, actual advice use and
elapsed search time excluding shared indexing. Rotate execution order.
Report prior learning reads separately. The conservative break-even in
whole repeat sweeps is the ceiling of learning reads divided by net reads
saved per sweep. Also consider an existing six-read session with no extra
learning pass. This is a logical read comparison, not a wall-time forecast.

## Decision rule

Only retain a candidate for future evaluation if it loses no case, accepts
no changed-snapshot hint, leaves every miss on the original policy and
either solves more tasks or saves at least 10% of reads at equal quality.
Prefer the six-read option where an earlier session is already available.
A new seed pass needs a separate accounting of its cost. No default change.
Use development for testing. Freeze before a single confirmation run.

Run sequentially on Windows with Python 3.13. Both commands apply a
200 MiB job limit, require no remaining children, and use no engine. The
second command is for the approved frozen confirmation only.

```powershell
py -3.13 -I -B -S scripts/route_combo.py dev
py -3.13 -I -B -S scripts/route_combo.py confirm
```
