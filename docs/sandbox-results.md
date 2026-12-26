# X01 results on synthetic CPU projects

On the 16 check projects at four calls, Adaptive Hybrid answered or
correctly refused 9. The candidate achieved 11. Both achieved 16 at
twelve calls. The two additional check successes were X03 and X04,
both direct routes. These observations are specific to the public
synthetic generator and the [registered protocol](sandbox-benchmark.md).

The benchmark and oracle were frozen in `22886ca`. The two-edge policy
and proof checks were fixed in `5ea8879`. The first audit exposed a
reporting problem. The three A09 reproductions could show QUALIFIED
without a check partition. The runner now reports reproduction separately
and requires both partitions to qualify. The host also checks each worker
reply against its input, budget and arm, including refusals without citations.
The strategy, split, labels and thresholds stayed fixed.

## Decision

**QUALIFIED for human review.** No default changed. The three original
A09 projects reproduced the problem and all three gained a correct
four-call answer. They are outside the evaluation denominator. Their
standalone verdict is INCONCLUSIVE because they provide no new check data.

| Population | Cap | Stateless | Adaptive Hybrid | Index Control | Candidate |
| --- | ---: | ---: | ---: | ---: | ---: |
| Development | 4 | 9/16 | 9/16 | 9/16 | 11/16 |
| Check | 4 | 9/16 | 9/16 | 9/16 | 11/16 |
| Development | 12 | 16/16 | 16/16 | 16/16 | 16/16 |
| Check | 12 | 16/16 | 16/16 | 16/16 | 16/16 |

On check at four calls this is a change from 56.25% to 68.75%, or
**12.5 percentage points**. The development gains were X01 and X02.
The other seven families produced no gains. Five check projects still
failed at four calls. At twelve calls all four arms solved or correctly
refused every task. The candidate and Hybrid had identical measured behavior
at that cap, including the first read, chain, revisions and hint use.

Across 64 unique project and cap pairs there were zero lost correct
outcomes, lost refusals, false completions, helpful hints suppressed or
lost protected evidence. The 50 jointly correct pairs had zero net calls
saved. Correct refusals count as correct. A change in the number of
correct answers does not imply a reduction in tool calls.

## Controls and measurement cost

Both orders reproduced the outcomes. There were 256 distinct policy cells,
512 primary investigations and 72 additional masked controls. Among the
36 unique Hybrid interventions, 14 helped, 8 harmed, 8 tied and 6 remained
unresolved. Four harmful interventions were prevented. The separate
calibration used 64 primary investigations and 16 masks on development
examples. NO_OP matched Hybrid. CONTROLLED_REGRESSION suppressed a useful
hint and lost one correct answer. All [15 fault drills](sandbox-recovery.md)
passed, including the two simulated resource faults.

| Arm | Correct / 64 | Calls | Revisions | Hints used | p50 ms | p95 ms | Median paired ms vs Hybrid |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Stateless | 50 | 272 | 28 | 0 | 5.473 | 10.679 | −0.398 |
| Adaptive Hybrid | 50 | 260 | 16 | 36 | 6.526 | 10.513 | 0 |
| Index Control | 50 | 260 | 16 | 36 | 5.996 | 10.924 | −0.128 |
| Candidate | 54 | 260 | 12 | 32 | 6.325 | 10.459 | −0.070 |

Times use 128 decision measurements per arm in the final local run on
Windows CPython 3.13.1. The worker times interpretation, selection and
planning, excluding initial project setup, injected history, process startup
and external scoring. Paired differences compare the same trial and order.
An earlier measurement had the candidate **0.523 ms slower** by the same
statistic. The sign changed, so there is no reliable speedup claim.

Index Control and the candidate each inspected 164 symbol entries and
performed 72 edge lookups across both orders. Total measured signal work
was 0.524 ms and 0.560 ms respectively. Masked decision time totaled
559.157 ms. These intervals are included in execution time.

| Stage | Seconds |
| --- | ---: |
| Admission and preparation | 0.732 |
| Execution including masks, setup and workers | 9.696 |
| Host grading | 0.780 |
| Rollback, cleanup and final checks | 0.280 |
| Evaluation excluding calibration | 11.488 |
| Including calibration | 19.066 |

Peak job commitment was 50.25 MiB with zero remaining children. The
registered fixture generator deliberately concentrates branch ambiguity.
The two check gains are closely related examples. This result does not
establish improvement on independent repositories, indirect calls, model
responses or a public benchmark. See the [reproduction commands](improvement-sandbox.md).
