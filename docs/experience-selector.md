# Selector decisions and telemetry

The selector lives for one Adaptive investigation. It has no access
to benchmark identities, answers or future calls.

```mermaid
flowchart TD
  A[Current goal and budget] --> B[Rank files and search symbols]
  B --> C{Traversal with a choice and at least four allowed calls?}
  C -->|Yes| D[Look up a scoped candidate preference]
  C -->|No| E[Keep current order]
  D --> F{Eligible target among current candidates?}
  F -->|Yes| G[Move target to front]
  F -->|No| E
  E --> H[Check current file size before scope reads]
  G --> H
  H --> I[Read, verify, and replan within the original cap]
```

| Field in the memory report | Interpretation |
| --- | --- |
| reason | Why a lookup was considered or skipped |
| candidate_count | Choices at initial symbol resolution |
| memory_checked | Attempted a route lookup, including an absent store |
| memory_applied, candidate_reordered | Recall changed the first choice |
| stateless_size_check, size_applied | Size was inspected, or a read actually narrowed |
| evidence_reverified | The current run completed verification |
| stored | A learning transaction committed |

The state can be SKIPPED, EMPTY, READY, UNAVAILABLE or WRITE_SKIPPED.
A checked store may have no applicable advice. Missing or damaged storage
leaves the size check available. An unavailable Python SQLite driver
allows the Hybrid size fallback in the planner. Full experience benchmarks
require SQLite. They fail if a storage error would hide a fallback.

The selector can reorder the initial search results once. Subsequent
graph traversal still follows the ordinary planner. A revision can replace
a failed choice. A report never estimates counterfactual savings for an
unpaired task.
