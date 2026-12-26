# Checkout failure and recovery

The parent owns the files. The worker selects tools over loopback. A third,
short-lived Python process checks the approved source templates. Each component
has a separate failure boundary.

| Trigger | Expected behavior | Evidence |
| --- | --- | --- |
| Missing caller | Reject validation before preview or writes | S34 |
| Free item charged a minimum price | Unit and integration checks pass but regression fails. Restore both files | S35 |
| Second replacement fails | Remove staging artifacts and restore the first file | S36 |
| Invoice changes after review | Consume the stale ID and refuse the first write | S37 |
| Worker exits after two replacements | Verify worker exit and cleanup, then restore both files without replay | S38 |
| Correctable regression | Confirm original bytes and issue a new plan and different diff | S39 |
| Interrupt after the third replace | Restore validation, invoice and pricing in reverse order | Group tests |
| Test timeout or invalid child result | Restore every owned change before propagating the error | Group tests |
| Another writer changes an applied file | Leave those bytes untouched during rollback, restore other owned edits and report `rollback_incomplete` | Group tests |

## Reading a failure

Use `run.py bench --task S36`, `S37` or `S38` to exercise the three different
failure boundaries. A passing negative control means that the expected failure
was observed and its postconditions were checked. For the full recovery trace,
run `run.py coding-multi recovery`. Its first verification must show
`restored=true` and its last verification must pass.

The parent records intended replacements before each install so an interruption
immediately after a replace can still be compensated. An unchanged entry needs
no restore. The direct registry cases discard their temporary fixtures.
The scripted checkout persists intent and snapshots in `runtime/recovery/`.
After an interrupted parent, use `run.py recovery status` and inspect the
transaction identifier. Follow [manual recovery](offline-recovery.md) in
the original source tree. A source kit omits outstanding transactions.

Treat `rollback_incomplete` as a failed run. Do not continue applying edits
to that fixture. Leave any blocked transaction intact and share only the
error code and task identifier. Never target a real working tree.
