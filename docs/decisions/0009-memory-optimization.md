# ADR 0009 — Limit connection reuse to explicit storage experiments

**Status** Accepted for Phase 1.15.

## Context

Hybrid sometimes saves calls on ambiguous repeated investigations. Its
per-operation SQLite connections and durable writes also consume time.
The 1.14 workload did not show a whole-session latency advantage.

## Decision

Keep normal memory off by default. Preserve 1.13 storage and 1.14
learning semantics. Expose private RAM and single-handle disk sessions
only through the disposable experiments. Use one independent transaction
per access, release locks before tool execution and validate current
evidence on every answer. Keep the admission experiment separate.

## Consequences

[RAM reached the optimization targets](../storage-results.md) against
ordinary Hybrid but loses history at process exit. Retained disk missed
the 75% thresholds. No tested variant consistently beat Stateless on
paired time. Dropping ordinary episodes also reduces audit coverage.
Real tool latency and the value of cross-process history need separate
evidence before changing a user default. No migration is needed to
continue using the earlier planner.
