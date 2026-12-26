# Estimating whether another branch fits

The [simulator](../src/astra/recovery_feasibility.py) calls the same pure
`revise` function as the planner using immutable steps. It projects the
replacement of the selected origin and all consumed descendants. It charges
the newly assigned steps to the cumulative budget and partitions live
evidence by the affected IDs. It does not issue another read.

1. Check two revisions, two attempts per step and twelve cumulative steps.
2. Reject an identical action, argument and retained prefix already visited.
3. Require one remaining read for an endpoint below the start. Otherwise
   require at least two reads. Reject a lower bound beyond four read hops.
4. When multiple points compete, project a deeper replacement, a failed
   read and a later attempt to replace the earliest origin. Report the
   first blocking limit, including a possible call shortfall.
5. On an actual revision compare projected IDs and retained live steps
   with the planner output. A mismatch invalidates the trial.

The simulator predicts feasibility under known structural limits. It
cannot predict the content of a future read, its byte size or proof of
success. An endpoint name may be ambiguous. Ordinary output narrowing,
the 65,536-byte request limit, 16,384-byte evidence limit, 60-second
deadline and verifier still apply at execution time. An unsuccessful
attempt consumes its real budget. Nothing resets when replacing a branch.

See the [fault drills](recovery-reliability.md) for mismatched projections
and [frontier](search-frontier.md) for the recorded fields.
