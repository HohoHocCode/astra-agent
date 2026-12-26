# ADR 0008 — Lazy route recall and size preflight

**Status** Accepted as an opt-in experiment in Phase 1.14.

## Context

Only one 1.13 scenario expected recall of an initial candidate. Ten
others expected a symbol read. We needed to isolate the value of
remembering a choice and charge the first learning pass to the session.

## Decision

Add Hybrid to explicit Adaptive memory runs. Defer recall until a
traversal has alternatives, use the current size for narrow reads and
collect evidence again. Keep memory off by default. Preserve the original
general, exact and stateless policies and the existing SQLite format.

## Evidence and limits

On the corrected [check split](../experience-results.md) Hybrid saved
12 calls over eight warm route tasks. [Whole sessions](../experience-cost-analysis.md)
still favored Stateless for elapsed time up to 75% repeats. A failed
original E30 label was corrected using the source graph. Both verdicts
remain reproducible.

Revisit the default only with separate approval and independently
measured costs on representative workloads. Returning to ordinary
planning requires only `--memory off`. Private history stays local.
