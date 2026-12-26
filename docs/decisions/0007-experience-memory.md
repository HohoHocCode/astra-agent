# ADR 0007 — Opt-in experience for read-only planning

**Status** Accepted for Phase 1.13

## Context

Some repeated investigations spend calls rediscovering an alternate
route or recovering from a response limit. Replaying old answers could
make stale evidence look current. The CPU fallback also needs to work
without a model service or additional packages.

## Decision

Persist bounded typed observations locally through standard-library
SQLite only on explicit learning runs. Permit two action preferences.
Revalidate them against current inputs and require full evidence on each
run. Keep the default off and offer a stateless size check for comparison.
Use separate recovery paths for source and private data.

## Consequences

The [registered comparison](../memory-results.md) shows fewer calls on
repeated investigations. The stateless policy has a stronger aggregate
result on these fixtures and lower overhead. A new database, changed
snapshot or unavailable store may yield no benefit. No observed result
justifies enabling persistence by default.

Revisit this choice after independent workloads demonstrate a repeatable
advantage over the stateless policy including lookup and write costs.
