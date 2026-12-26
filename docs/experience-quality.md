# Experience quality

Phase 1.16 keeps evidence, observed effects and age separate. A frequently
used strategy can have one supporting origin and zero measured benefits.
This diagnostic consumes synthetic observations in memory and emits counts
and a recommendation. It cannot write to a store or change planner defaults.

## Reading a report

| Measure | Interpretation |
| --- | --- |
| Valid, compatible | Evidence integrity and applicability supplied by the current checks |
| Independent support | Distinct evidence origins, with repeated runs counted once per origin |
| Applications | Actual uses, including uses without a matched control |
| Not applied | Observations with no use, excluded from coverage |
| Direct, recovered | Verified direct successes and attempts with route recovery |
| Failures | Unsuccessful uses, including any unsuccessful recovery |
| Helpful, neutral, harmful, unknown | Mutually exclusive [attribution verdicts](experience-attribution.md) on applications |
| Paired | Uses with complete, budget-matched measurements |
| Evaluated | Applications with a conclusive verdict |
| Coverage | Evaluated divided by applications, null when there are no uses |
| Calls and revisions saved | Sum of masked minus actual counts over measured pairs |
| Age and clock skew | Whole 86,400-second days since creation, plus a flag for backward time |

Paired observations include inconclusive comparisons such as two failures.
Interpret savings alongside the paired count, outcomes and coverage. Zero
total savings with zero pairs provides no evidence of equivalence. Origins are
counted independently from use frequency. Distinct identifiers alone cannot
establish statistical independence.

## Review rules

The caller supplies only the available history at each simulated time.
Existing inactive states stay outside automatic use. A disputed route stays
suspended, an archived route stays archived and an unknown state defaults to
quarantine. Candidates and validated records require review.

For an active strategy, apply these rules in order.

1. Invalid evidence recommends quarantine. The timeline reports a contract
   mismatch as stale and a project, snapshot or goal mismatch as out of scope.
   A route in the wrong context can still be useful in its original one.
2. With no helpful result, one harmful result recommends suspension and two
   or more recommend archival. Repeated harm here is a count of observations,
   even when they share an origin.
3. A clock before creation clamps age to zero and requests revalidation.
   At 30 days or older, request revalidation even for a useful strategy.
4. Helpful history without measured harm recommends keeping the strategy.
   Monitor all other cases, including empty or mixed histories.

These are experimental review rules. The clock never authorizes deletion.
A recommendation cannot override current evidence checks, reactivate a
record or modify the database. The [benchmark protocol](lifecycle-benchmark.md)
describes how to assess the policy in isolated timelines.
