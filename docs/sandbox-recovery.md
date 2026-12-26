# Recovery drills for the X01 runner

Run `py -3.13 -I -B -S scripts/measure.py sandbox-recovery` on Windows.
Each drill requires its expected rejection or restoration. A positive
calibration requires exact no-op equivalence and detection of an intentionally
harmful policy. No fault is injected into a personal project.

| ID | Condition | Required evidence |
| --- | --- | --- |
| F01 | Unknown policy | Reject before launch |
| F02 | Wrong revision | Refuse admission |
| F03 | Missing source | Fail material preparation |
| F04 | Controlled regression | Lose a correct answer and a useful hint |
| F05 | Over-budget report | Independent bounds audit fails |
| F06 | Simulated timeout | Map the timeout to a closed error code |
| F07 | Simulated memory exhaustion | Stop on a synthetic MemoryError |
| F08 | Empty worker input | A real child exits with an error and is reaped |
| F09 | Empty result grid | Refuse comparison |
| F10 | Modified oracle copy | Detect changed bytes, restore the test copy |
| F11 | Error between arms | Restore and clean after a real baseline batch |
| F12 | Interrupted rollback | Resume removal of the candidate addition |
| F13 | Failed cleanup unlink | Retry with the same owner |
| F14 | Repeated rollback | Verify the restored inventory again |
| F15 | Interruption just after unlink | Reconcile the pending entry before resuming |

F06 and F07 test error handling without hanging the laptop or exhausting
memory. F12, F13 and F15 use injected filesystem errors. Resume needs the
original live owner object. The runner cannot reclaim arbitrary directories
after a reboot or a hard kill. A changed file, unexpected entry or ownership
mismatch stops automatic removal. Preserve the directory for manual review.
The ordinary checkout recovery journal and offline source kit are separate.
