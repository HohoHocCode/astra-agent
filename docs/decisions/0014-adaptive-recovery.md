# 0014 · Study branch recovery without changing the planner

## Context

The earlier [X01 study](../generalization-results.md) found very few
learned routes. A cold search can still fail with spare tool calls when
a retry would exhaust the attempt budget. The cause occurs before memory
can be useful.

## Decision

Evaluate R01 as a separate candidate in a disposable workspace. Keep the
ordinary planner, its cap-specific selection and proof rules unchanged.
Compare both cheaper branch rules and a neutral index control. Freeze
the inputs, strategy and scoring before measuring Check. Require an exact
baseline replay and a full grid in both execution orders.

## Consequences

The [paired study](../recovery-results.md) supports R01 on the synthetic
trace tasks. It also shows a missed recovery and additional reads. The
sample is small, enriched for branch failures and limited to a narrow
query grammar. No default, persistent preference or source patch follows
from this verdict. Transfer to independently selected projects, including
indirect routes and ambiguous names, needs its own approved study.
