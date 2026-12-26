# Did the recalled route help?

Imagine a successful investigation that reads a dead end before finding the
requested call chain. The original usage counter records the final completion.
The Phase 1.16 analysis asks how that run compares with one where the route
was hidden. It retains the recovery separately from the measured effect.

| Illustrative run | Completion verified | Calls | Revisions |
| --- | --- | ---: | ---: |
| Recalled route, later replaced | Yes | 8 | 1 |
| Same route masked | Yes | 5 | 0 |

Here the event is `RECOVERED` and the verdict is `HARMFUL`. The signed savings
are −3 calls and −1 revision. These numbers illustrate the rule.

## Pair construction

The [lifecycle protocol](lifecycle-benchmark.md) isolates one exact route.
The harness holds task, snapshot, planner, starting history, size preflight
and tool cap constant. It observes whether recall actually changed the route.
Retrieval alone does not count. The masked replay is an extra control outside
the five measured arms. A different policy could change several behaviors at
once and would give a less specific comparison.

The caller supplies an application flag and a recovery flag tied to the route.
The pure comparison accepts a success flag named `correct`, verification,
status, calls and revisions for each run. In the simulated decision history
the flag comes from runtime verification. Only the independent evaluation can
compare against the expected chain. Its labels stay outside policy inputs.

## Verdict rules

1. No application yields `NOT_APPLIED`. Missing measurements, invalid counts
   or mismatched reported budgets yield `UNKNOWN`. The caller must ensure
   budgets match if neither measurement includes a cap.
2. Two unsuccessful runs are inconclusive. Stopping early can save calls.
3. Compare success first, fewer calls second and fewer revisions third.
   A loss yields `HARMFUL` and a tie yields `NEUTRAL`.
4. A win earns `HELPFUL` only for a correct, verified, direct completion.
   A recovered win stays `UNKNOWN`. A verified direct completion without a
   control also stays `UNKNOWN`.

The event records what happened with the hint. The timeline marks recovery
when the initial step was replaced and the final chain verified. The pair can
still show a worse result. Old usage rows lack the intervention trace
required for attribution. The evaluator leaves them untouched. See the
[quality metrics](experience-quality.md) for denominators and limitations.
