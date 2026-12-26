# Where experience enters planning

```mermaid
flowchart TD
    A[Registered investigation] --> B[Intent and policy gate]
    B --> C[Optional lookup or size check]
    D[(Local SQLite)] --> C
    C --> E[Recheck against current catalog]
    E --> F[Adaptive planner and bounded reads]
    F --> G[Evidence ledger and final verification]
    G --> H[Report]
    G --> I[Explicit learn only]
    I --> J[Extract closed fields and admit recovery]
    J --> D
```

1. `memory_planner.experience_run` separates permission to read from
   permission to persist. Unknown or unsafe intent and non-Adaptive planners
   receive no advice. The planner retains ownership of every dispatch.
2. `memory_retrieval.Advice` can reorder existing choices or narrow the read.
   Advice carries no search results. The current catalog supplies the
   permitted reference. A suggested read is subject to plan validation,
   budgets and the ordinary evidence checks.
3. `experience_extractor.extract` checks the report against the current
   snapshot. `memory_policy.record` commits the episode, proof references,
   observed failures and any applied usage as one transaction.
4. A failed lookup yields ordinary planning. A failed write leaves the
   investigation result intact. Inspect the memory block independently.

The measurement harness passes disposable roots internally. The CLI offers
no arbitrary source repository, import file, database path or shell.
The test oracle is confined to evaluation. See [validation](memory-validation.md).
