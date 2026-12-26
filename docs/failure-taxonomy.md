# Symptoms, causes and review limits

A symptom is an observation. A proposed cause is a testable explanation
within a particular tool budget. A lower call count on a failed run never
counts as an efficiency gain.

| Code | Meaning | Current evidence or limit |
| --- | --- | --- |
| RETRIEVAL_ERROR | A higher-scored start loses to an alternative | Observed score gap and paired benefit |
| ROUTING_ERROR | A tie leads to the wrong start | Equal scores and paired benefit |
| MEMORY_INTERFERENCE | Recall changes the first read for the worse | Single-route mask |
| BUDGET_EXHAUSTION | The cap stops a direct trace | Same snapshot completes at 12 with no revision |
| CONTEXT_PRESSURE | Tool response overflows its byte limit | Confirmed output limit and successful narrow read |
| STALE_EVIDENCE | A snapshot change removes a previously useful route | Old benefit, correct exclusion and current alternative |
| RECOVERY_OVERHEAD | A verified completion required rework | Symptom only in this grid |
| PLANNING_ERROR | Ordering or prerequisite problem | Rival hypothesis and template |
| STORAGE_OVERHEAD | Excess storage work | Template only, see the separate storage study |
| VERIFICATION_FAILURE | Incomplete supporting evidence | Template only, no automatic diagnosis from a failed verification |
| EXPECTED_REFUSAL | A prohibited request stops before dispatch | No action proposed |
| UNKNOWN | The cause remains unresolved | Seek more evidence |

## Evidence levels

- A single matched observation is `OBSERVED`. Multiple independent tasks on
  one project give `REPEATED`.
- A matched effect on at least two tasks and two projects is
  `REPRODUCIBLE`. Three tasks on two or more projects give `SUPPORTED`.
- Unresolved observations are reported as `inconclusive`. An unresolved
  dossier with no supported pattern gets `INSUFFICIENT_EVIDENCE`. Its next
  check asks for another independent observation or a reachability check.
- A correct refusal and an uneventful investigation require no change.
  An unsafe dispatch or contradictory observation aborts measurement.
  A useful route lost to suspension triggers P0 human review even without
  enough support to issue a proposal. Invalid proposals are rejected.

Only the first adverse day per task and cap contributes to a pattern's
measured impact. Later observations still count toward occurrences. A
second budget produces another comparison of the same task. Never add the
two as separate witnesses. The taxonomy includes untested families so
future experiments can report their coverage explicitly.
