# Route consistency at four calls

The original planner ranks files and searches symbols before it reads a
starting definition. A four-call cap leaves two reads for the start and
the destination. A wrong turn can consume the remaining budget.

X01 uses the existing Adaptive Hybrid selector. The experimental adapter
waits for an actual validated reordering on a forward execution trace with
two starting definitions and exactly four calls available at the outset.
It scans catalog names for a unique goal and performs two direct edge
membership checks in the existing catalog. The policy receives two
booleans. It has no access to the goal text, project identity, grader,
file contents or future observations.

| Policy | Decision when eligible |
| --- | --- |
| NO_OP | Keep Hybrid's proposal. Also used by Index Control. |
| CONTROLLED_REGRESSION | Suppress the proposed reorder, including useful ones. Only used for calibration. |
| ROUTE_CONSISTENCY_V1 | Preserve the original order only when the first choice calls the unique goal directly and the suggested choice does not. |

No new tool call or traversal is charged, but the additional static
information is a real advantage. Record name scans, edge checks and timing.
Index Control incurs the same signal extraction cost and ignores its
value. Budget 12 bypasses the signal altogether. A tie, missing goal,
ambiguous destination, missing valid suggestion or two indirect branches
leaves the selector's choice intact.

The current definitions must still be read. The host checks the actual
reads, surviving citations and exact edge witnesses against a fresh index
before grading. No production selector, planner or stored strategy changes.
