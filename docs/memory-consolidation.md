# Consolidation and disputes

In learn mode a repeated run ID is a no-op. A distinct run can still add
an episode without increasing independent support for the same strategy.
The origin binds project, snapshot and goal. Failure counters aggregate by
condition and cause.

A verified recovery passes through CANDIDATE and VALIDATED to ACTIVE
within its admission transaction. One such observation can guide an exact
repeat. Transfer has a higher [support requirement](memory-retrieval.md).

Conflicting candidate choices become DISPUTED. An unsuccessful learning
episode also disputes an applied direct strategy. Usage reflects the final
outcome of that episode, so a later successful retry counts as success.
Read-only probes never contribute to support.

```powershell
py -3.13 -I -B -S run.py memory verify
py -3.13 -I -B -S run.py memory consolidate
py -3.13 -I -B -S run.py memory status
```

Consolidation is a write. It revisits conflicts, marks incompatible active
contracts STALE and moves disputed or invalid strategies to QUARANTINED.
The transferable rule is computed from eligible support. ARCHIVED is
reserved. This command neither deletes history nor recovers capacity.
A changed runtime snapshot already blocks a direct match without writing
anything to the database.
