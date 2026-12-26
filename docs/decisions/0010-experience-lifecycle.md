# 0010 · Evaluate route quality on disposable histories

**Decision** — Keep the current planner defaults. Add an opt-in experiment
that isolates the effect of a single applied route, records replacement
separately from completion and produces dry-run recommendations.

The original usage table has no step linkage. Its successful flag describes
the final episode, including successful replanning. Do not relabel older
uses with inferred causes. In new fixture trials observe the first read,
verify its target, check the replaced step IDs and run a matched control.
Maintain independent decision histories for each budget and policy.

Elapsed time can lower freshness without disproving a strategy. Filtering
by age alone lost a verified useful route. The smaller candidate histories
retain critical rows on this trace but lose ordinary audit records.
No retention policy is promoted. No evidence is deleted or migrated.

A full counterfactual replay incurs additional work. The measured planner
latency excludes that work. Before considering promotion, test more diverse
tasks, independent route orderings, recoverable false suspensions and the
cost of replay. Keep inferred recommendations distinct from permission to
modify a project or memory.

[Protocol](../lifecycle-benchmark.md) · [Results](../lifecycle-results.md)
