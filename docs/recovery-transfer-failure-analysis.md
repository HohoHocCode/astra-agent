# Why R01 still stopped

At twelve calls the nine incorrect Check outcomes all ended at the
**attempt limit**. Each plan step permits two attempts. Replacing an
ancestor can require replacing an already retried descendant, which
would need a third attempt. Increasing the tool call budget alone
does not remove this constraint.

## What the alternative choices showed

| Check cases at 12 calls | What the host could establish |
| --- | --- |
| G19, G43, G47, G48 | Attempt exhaustion. No more specific tagged alternative was established. |
| G20 | A feasible middle retry had a prefix matching an accepted route. R01 compared only the extremes. |
| G29 | Multiple definitions matched the target. The expected refusal required insufficient evidence. A budget stop did not earn credit. |
| G39, G40 | An ambiguous destination blocked the unique-target probe. |
| G44 | An unused earlier route required an intermediate call. Its next definition lacked a direct edge to the target. |

None of the other registered arms produced a verified completion for
those failures under the same budget. The observed route properties
are hypotheses to investigate. They do not prove that selecting a
different branch would have fixed the run.

There were 14 eligible Stress Check pairs across all budgets. Four had
ambiguous targets and ten produced two edge checks each. There were no
two-positive ties or switches. The other ten lacked the positive edge
from the earlier alternative required to switch. R01's decision stayed
the same as Adaptive. Shallow and Budget each lost three correct Stress
pairs by changing the retry rule.

On Stress Dev, by contrast, four R01 misses had a successful alternative
at the same budget. Restricting the analysis to one cohort would hide
this difference. All [examples](../src/astra/recovery_transfer_check.py)
are public after the study and are excluded from future policy tuning.

## Reading the failure codes

The [host classifier](../src/astra/recovery_transfer_failures.py) annotates
each incorrect R01 pair once. Counts below span all caps. Supporting tags
can coexist with a stop reason. Their sum may exceed the number of failures.

| Code | Observation | Mixed Check | Stress Check |
| --- | --- | ---: | ---: |
| F01 | Exhausted tool calls | 21 | 9 |
| F02 | Exhausted attempts | 7 | 12 |
| F03 | Exhausted revisions | 0 | 0 |
| F04 | Matching unselected indirect route | 0 | 1 |
| F05 | Ambiguous target during a scan | 2 | 4 |
| F06 | Different retry by a successful control | 0 | 0 |
| F07 | Matching unselected middle point | 1 | 0 |
| F08 | Adaptive succeeded on the deeper branch R01 abandoned | 0 | 0 |
| F09 | Insufficient evidence on an incorrect outcome | 0 | 0 |
| F10 | Unclassified | 0 | 0 |

For F04 and F07 the host joins the live prefix and next candidate to a
reference path after the worker returns. It checks the lower bound and
remaining calls. No reference path participates in ranking. A preventable
failure additionally needs a completed, preserved, correct control in
the very same cell. See the [results](recovery-transfer-results.md).
