# Recovery transfer fault drills

The [drill suite](../src/astra/recovery_transfer_reliability.py) checks whether
the transfer harness detects corrupted inputs, evidence and measurements.
It runs locally on the G01 Dev project and disposable files. A successful run
requires exactly 24 distinct cases in seven groups.

| Group | Cases | Injected change | Required observation |
| --- | --- | --- | --- |
| Leakage | 4 | Add a project ID, split, family or answer to the worker request | The worker rejects each extra field before planning. |
| Baseline | 3 | Change one byte stream for the controller, worker or strategy module | The frozen fingerprint check rejects each change. |
| Pairing | 4 | Change project identity, source bytes, call cap or arm | The returned packet fails the host identity check. |
| Evidence | 4 | Replace a snapshot, claim an unread step, omit a live definition or move a call site | The grader rejects each altered proof for the expected reason. |
| Metrics | 3 | Drop one cell, duplicate another or report a numerator above its denominator | The complete grid or bounded ratio check fails. |
| Order | 3 | Change only the second pass signature, call count or index checks | The paired behavior check reports an order mismatch. |
| Workspace | 3 | Interrupt an active copy, rollback or cleanup | Recovery verifies rollback and cleanup with zero files and directories remaining. |

First the harness verifies the actual frozen sources. A temporary loader
substitution then changes one in-memory module at a time. The original files
stay untouched. A preexisting baseline mismatch stops the suite before any
injected change can earn credit.

The positive control is a fresh Adaptive trial with a six-call cap and its
ordinary parity comparison. The host matches the packet and checks its proof
before introducing faults. The grid checks reuse copies of this row with
synthetic cell identities. These copies exercise validation only. They supply
no benchmark scores, timing measurements or additional project observations.
Timing may vary between orders. Behavior and index work must agree.

The final three drills reuse the
[1.20 interruption harness](../src/astra/recovery_reliability.py). It interrupts
a disposable sandbox at a specific phase and checks the recovered inventory
and root removal. These are controlled interruptions in local code. They do
not establish resilience to power loss or arbitrary operating system failure.

An accepted fault, an unrelated error, a missing group or incomplete recovery
prevents a verified report. The result lists every case, its group and observed
outcome, plus separate rollback and cleanup flags. Keep this result separate
from the [paired transfer measurements](recovery-transfer-benchmark.md).
