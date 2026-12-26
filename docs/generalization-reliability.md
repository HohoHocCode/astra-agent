# Reliability checks for the Y evaluation

Run the following command from the Astra source directory on Windows.

```powershell
py -3.13 -I -B -S run.py generalization reliability
```

The [drills](../src/astra/generalization_reliability.py) use public
development fixtures, one cold Y01 investigation and four disposable
workspaces. They require no check projects, worker launches, local
experience database or model. They contribute no observations to the
[transfer verdict](generalization-metrics.md).

A successful report has `passed` equal to 18, ordered entries G01–G18
and separate `rollback_verified` and `cleanup_verified` flags. Each entry
records the expected rejection code. Accepting a broken input or raising a
different error stops the run. No partial result counts as a pass.

## Fault matrix

| ID | Injected fault | Expected rejection |
| --- | --- | --- |
| G01 | Omit the last development key | `invalid_generalization_keys` |
| G02 | Temporarily substitute development keys for both split lists | `invalid_generalization_split` |
| G03 | Reuse a project under a second development key | `duplicate_fixture_origin` |
| G04 | Bind a learned episode to another project | `learning_origin_mismatch` |
| G05 | Bind the same episode after a source edit | `learning_origin_mismatch` |
| G06 | Change a recorded call count after binding | `altered_learning_episode` |
| G07 | Add an expected outcome to a source fixture | `unexpected_fixture_field` |
| G08 | Include the fixture key in a Stateless request | `invalid_worker_fields` |
| G09 | Include an answer path in a learned request | `invalid_worker_fields` |
| G10 | Substitute an Index Control response for a Hybrid job | `trial_identity_mismatch` |
| G11 | Attribute a masked result from the opposite run order | `unmatched_control` |
| G12 | Claim a Hybrid intervention without a mask | `missing_matched_control` |
| G13 | Supply an empty development grid | `incomplete_trial` |
| G14 | Register the same observation twice | `duplicate_trial_cell` |
| G15 | Claim a different retrieval outcome for one method | `inconsistent_signal` |
| G16 | Raise an interruption while the workspace is active | `injected_interruption` |
| G17 | Deny removal of the experimental addition | `sandbox_rollback` |
| G18 | Interrupt cleanup just after one owned entry was removed | `sandbox_cleanup` |

## What the checks establish

The cold investigation uses the existing planner and in-memory recording
path. The measurement drills reuse its trace as synthetic paired input.
Only one method's retrieval flag is changed in G15. The test verifies
that the independent audit notices the inconsistency. It cannot estimate
how frequently a real comparison would encounter the fault.

G16 requires exception unwinding to restore the original copy and delete
the temporary root. G17 and G18 inject filesystem errors on one workspace
instance. After the fault is lifted, the same owner must resume, verify
both phases and establish that the root is absent. These checks cover
interruptions inside a live process. They provide no crash or power-loss
guarantee. See [workspace ownership](sandbox-isolation.md) for the
boundary on automatic recovery.
