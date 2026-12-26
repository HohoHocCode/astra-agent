# Recovering private experience

The source kit restores code. Experience has a separate lifecycle. Run
these commands on a healthy store with other writers stopped.

```powershell
py -3.13 -I -B -S run.py memory verify
py -3.13 -I -B -S run.py memory backup
py -3.13 -I -B -S run.py memory drill
```

`backup` uses the SQLite backup API, checks the source and copy and stages
a new directory under `local/memory/backups/`. Keep the returned SHA-256
reference separately from the database and manifest. A full backup budget
rejects the next copy and preserves all previous ones.

`drill` creates a fresh disposable copy and restores it to a new file.
It compares every row of all six tables with the source and discards the
temporary directory. It exercises the copy path independently of any
retained backup. The internal `restore_copy` routine requires an external
reference, matching manifest and absent destination. It never overwrites
the owner database.

## If verification fails

1. Stop learning and run the planner with `--memory off`. Keep the
   original directory, side files and independent references together
   for diagnosis, keeping a separate trusted copy of the references.
2. Check available space and lock contention. Retry verification after
   closing writers. Avoid editing a database or deleting a journal.
3. For damaged data, use a clean source checkout without experience.
   Validate a retained backup into a fresh location under separate review
   before any replacement. There is no automatic in-place restore.

A digest mismatch, malformed manifest or invalid evidence chain must stop
recovery. The [source recovery guide](recovery-guide-vi.md) covers the
independent code archive.
