# ADR 006 · Bounded read-only planning

**Decision** — Use a deterministic planner with an immutable plan schema,
a sequential scheduler and an evidence verifier. Retain the 1.11 pipeline
for a four-call budget. Use Adaptive at twelve calls. Other supported
ceilings default to Adaptive without a separate optimization claim.
A caller can explicitly select Fixed, Static or Adaptive for comparison.

Development runs at four calls favored Fixed by 13 solved tasks to five.
At twelve calls Adaptive solved 14, Fixed 13 and Static 11. The default
selection preceded the ticket-project evaluation. Static remains useful
as a control for isolating the value of bounded recovery.

**Trade-offs** — A DAG makes dependencies and stopping conditions inspectable.
One step per tool increases costs under short budgets. A named-symbol grammar
keeps inference offline but limits task variety. Planner records live for
one invocation. The plan does not grant edit access, transfer evidence
between snapshots or relax the original limits on editable fixtures.

Future model proposals would require a separate input contract and
verification on live responses. Persistent memory, edits and external
repositories require separate approval.

[Plan validation](../plan-validation.md) · [Results](../planning-results.md)
