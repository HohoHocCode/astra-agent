# What the search can try next

A [frontier snapshot](../src/astra/search_frontier.py) lists the unresolved
choices on the current branch at or above a failed read. It is rebuilt
from the active plan and its ranked alternatives, ordered from shallowest
to deepest. Each point exposes a step ID, its hop and attempt, the next
unused definition, the remaining names and a projection of live evidence.
The planner may replace only the next candidate at a point.

Z01 first reads the definition in `marina.berth`. At the first dead end,
the planner can try a sibling leaf or revisit the start in `marina.pier`.
Adaptive retries the sibling. On the next dead end the earlier point
remains visible but is blocked by the attempt limit.

At each decision the controller records the default and chosen step, the
backtrack depth in hops, whether the choice differed and whether a revision
actually happened. A blocked attempt has no applied revision. The depth
histogram counts applied revisions. Its zero bin is a retry at the current
hop. Evidence retained across multiple revisions contributes once per reuse.

Candidates are hypotheses. Evidence for a completion requires actual tool
reads in the current snapshot and edges between live definitions. The
[host grader](../src/astra/sandbox_grader.py) rebuilds those facts and
checks retired step IDs before comparing a result to its expected chain.
