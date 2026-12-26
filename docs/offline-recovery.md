# Restore Astra from a local CPU source kit

**Prerequisites** — Use a trusted copy of the kit on Windows with CPython
3.13 and writable storage. Git for Windows enables Git fixtures. The bundle
does not install Python, Git, an inference engine, credentials or weights.
A prepared kit works independently of the original Astra checkout.

## When the original checkout is unavailable

1. Copy the whole trusted kit directory to a writable location. Allow at
   least 30 MiB free. Keep the original backup intact.
2. Compare the helper hash and the SHA-256 of `checksums.sha256` with the
   values you retained separately before the incident. Do this before
   executing the helper. The inventory and hashes in a kit alone cannot
   authenticate their publisher.
3. Open PowerShell in the copied directory. Run the following commands in order.

```powershell
Get-FileHash -Algorithm SHA256 -LiteralPath .\restore_astra.py, .\checksums.sha256
py -3.13 -I -B -S .\restore_astra.py check
py -3.13 -I -B -S .\restore_astra.py restore
```

Both commands accept `--reference` followed by the previously saved lowercase
SHA-256 of `checksums.sha256`. Without that option, `reference_checked` is
false. Never execute a helper you do not trust.

The output directory is a new sibling named `restored-astra-<commit prefix>`.
An existing file or directory of that name blocks restore. To try again,
copy the kit to a different empty parent. Do not remove the earlier copy.
If a smoke check fails after publication the new directory is left in place.
Treat the run as unsuccessful until the check passes.

A successful report has `restored=true`, `verified=true`, `local_imports=true`
and `external_requests=0`. Without Git the Git probe is omitted and
`git_probe=false`. Open PowerShell inside the restored directory and run
`py -3.13 -I -B -S run.py doctor offline`. The recovered tree has no Git
history. A fresh official build requires a trusted Git checkout.

## Make a kit while the working tree is healthy

```powershell
py -3.13 -I -B -S run.py doctor offline
py -3.13 -I -B -S run.py offline build
py -3.13 -I -B -S run.py offline verify
py -3.13 -I -B -S run.py offline drill
```

The first two package commands refer to the current commit. The drill builds
twice in separate temporary directories, compares bytes and runs a restored
copy. The long-lived kit is under `artifacts/offline/`. Keep the kit and
reference on separate trusted media if drive failure matters. No files are
uploaded by these commands.

## Interrupted checkout

```powershell
py -3.13 -I -B -S run.py recovery status
py -3.13 -I -B -S run.py recovery demo
```

The demo deliberately exits two disposable child interpreters and checks
that a fresh one can finish rollback. For a real interrupted **synthetic**
checkout, use `run.py recovery restore` followed by the exact
`transaction-...` identifier from status in the same source tree. Active
editing blocks recovery. A corrupt journal, missing snapshot or unknown
contents block all recovery writes. Keep the record intact. A verified
manual restore leaves the record with phase `RESTORED` for inspection.
Running restore again must perform zero file replacements.

Recovery handles only the approved checkout fixtures. It never restores a
user repository, model, arbitrary session or live service. Technical limits
and network scope are described in the repository's reproducibility guide.
