# X01 experiment lifecycle

X01 asks whether checking a recalled route against the current investigation
can recover a correct answer within four calls while preserving useful hints.
The [1.17 proposal](improvement-proposals.md) records the reason to try this.
The [registry](../src/astra/experiment_registry.py) fixes the experiment
independently of any supplied proposal. A completed run ends in a report
for human review. It cannot install a policy or change memory defaults.

## Registration

| Field | Registered value |
| --- | --- |
| Experiment | `X01` |
| Proposal | `IMP-2537e92dc005437c` |
| Baseline revision | `409b5a85c5f3d18e9c0601a15bab90f2e15991f5` |
| Baseline policy | Adaptive Hybrid |
| Candidate under review | `ROUTE_CONSISTENCY_V1` |
| Harness controls | `NO_OP` for parity and `CONTROLLED_REGRESSION` for detecting harm |
| Primary budget | Four calls |
| Regression check | Twelve calls |

`catalog()` returns a fresh JSON-compatible description. Listing the
experiment leaves the evidence collector idle. `require_candidate(name)`
accepts only the three exact names above. The candidate implementation
belongs to the host. Proposal text supplies no commands, files or code.

## Reproduce the reason for the experiment

1. `admit()` checks the experiment ID and the full baseline revision. The
   caller handles the independent verification of source files and resources.
2. Rebuild development dossier A09 from variants 0, 1 and 2. Each contributes
   two days at each of two budgets for a total of twelve observations.
   Variant 3 and the A check partition stay outside admission.
3. Resolve the three day-one references at the four-call limit. Each must
   reproduce an applied route, a Hybrid budget stop after four calls and
   a verified completion in four calls with that route masked. Masking
   preserves the original size checks. A changed outcome can have the
   same reference because references identify inputs.

   - `668bf3c4513ae5f8`
   - `6e52a3c979c8270e`
   - `bf074b2a6785cb22`

4. Run the [existing review](../src/astra/self_analysis.py) over all twelve
   observations. Count each independent task once across days. Require
   one matching proposal for memory interference under the masked control.
   If a proposal was supplied, compare every field and type to the one
   rebuilt from the finding. Extra fields, changed limits and booleans
   standing in for numbers all fail admission.

The report's `replayed` count of three refers to independent references.
It measures reproduction of the original losses. Candidate performance
requires a separate paired run.

## Run order and failure handling

```text
REGISTERED -> VALIDATED -> PREFLIGHT -> PREPARED
    -> BASELINE_RUNNING -> CANDIDATE_RUNNING -> EVALUATING
    -> ROLLBACK -> CLEANUP -> REPORTED
```

The runner performs the work and records transitions with `Lifecycle.step`.
The history is a copy of the state names. It records ordering only. The
workspace must independently verify the baseline and confirm disposal.

* Before preparation, a rejected request can end through `REJECTED` and
  `REPORTED`.
* From preparation through evaluation, a failure can enter `ROLLBACK`
  early. An explicit `INTERRUPTED` event before rollback also requires
  rollback and cleanup, even if there is little state to discard.
* Rollback preserves the baseline and discards candidate state. Cleanup
  must follow before a run can reach `REPORTED`. That state is terminal.

## Read the paired results

Apply the [experiment gates](experiment-design.md) at four calls. Require
at least one paired correctness gain and nonnegative total calls saved
on jointly correct pairs. Allow zero lost correct answers, lost correct
refusals, false completions, suppressed useful hints or lost protected
evidence. An unmatched pair or a changed limit invalidates a comparison.
The twelve-call run checks for regressions separately. Its savings cannot
compensate for a missed four-call gate.

Keep elapsed time, control overhead and peak job memory visible alongside
quality. These CPU fixtures exercise the local experiment workflow. They
provide no estimate of model quality or external benchmark performance.
