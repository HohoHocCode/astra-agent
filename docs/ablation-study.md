# How many edge checks does a route guard need?

Astra can rank files and search for a starting symbol in two calls. At
a four-call cap this leaves two reads to prove an invocation. In the
eligible case, the proposed change would reverse two definitions and
the current catalog has exactly one definition matching the destination.

| Arm | Information and action |
| --- | --- |
| Stateless | Use only the size preflight and ordinary ranking. |
| Adaptive Hybrid | Use a validated route when available. |
| Index Control | Inspect the two direct edges and ignore the signal. |
| X01 | Keep the original choice only if it calls the goal directly and the suggested choice does not. |
| Original-only | Keep the original choice whenever it calls the goal directly. |
| Hint-only | Keep the original choice when the suggested choice has no direct edge. |

Both one-edge controls follow the same eligibility rules as X01. Each
reads only one edge from the existing catalog. The worker reports the
lookup count. The host independently reconstructs the combination using
the first reads from Stateless and Hybrid after execution.

## Where the policies can differ

The first bit describes the original choice and the second the hint.
Counts below are unique eligible project and cap pairs over **both splits**.

| Edges | Controlled | Learned | X01 | Original-only | Hint-only |
| --- | ---: | ---: | --- | --- | --- |
| 10 | 8 | 0 | Original | Original | Original |
| 01 | 4 | 3 | Hint | Hint | Hint |
| 11 | 3 | 0 | Hint | Original | Hint |
| 00 | 2 | 0 | Hint | Hint | Original |

The controlled check split contained four 10 pairs, two 01 pairs, one 11
pair and **no eligible 00 pair**. Some designated routes already ranked
first. Count opportunities only when a validated hint actually reorders
the candidates. A project with two indirect starts does not guarantee an
eligible intervention.

## Observations

On controlled check at four calls, all three guards scored 11/16. X01
performed 14 edge lookups, each one-edge option performed seven.
Original-only changed the first read once compared with X01 on check.
Hint-only agreed with X01 on those first reads. Across both controlled
splits, the first read differed on three projects for Original-only and
two for Hint-only. These decisions did not change accuracy.

With 11 both routes can be valid. With 00 the remaining budget may
prevent either route from completing. A tied score alone cannot prove
the rules equivalent. The data do not establish that X01 needs the
second lookup. No cheaper option was promoted.

See [results and timing](generalization-results.md) and the
[registered test design](generalization-benchmark.md).
