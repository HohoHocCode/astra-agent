# Experience sessions

Use the same small development schedule to compare storage lifetimes.
The CLI always runs the registered examples in a fresh temporary directory.
It takes no project or database path and never transfers user history.

```powershell
py -3.13 -I -B -S run.py experience session --storage session
py -3.13 -I -B -S run.py experience session --storage persistent-session
py -3.13 -I -B -S run.py experience session --storage persistent
py -3.13 -I -B -S run.py experience session --storage off
```

| Setting | During the demo | When the demo ends |
| --- | --- | --- |
| off | Ordinary Adaptive planning, no memory | Nothing to release |
| session | A private SQLite database in RAM | Closing the handle discards history |
| persistent | Hybrid with disk connections per operation | The test directory is removed |
| persistent-session | Hybrid with a retained disk connection | The handle closes and the test directory is removed |

The two disk modes preserve committed history across handle restarts
inside the experiment. Ordinary `plan run` still defaults to off and
the existing [explicit learning](experience-memory.md) path still uses
the checkout's private store. Session mode requires a single process.
Separate CLI invocations never share its RAM.

## Lifecycle

1. Start without a handle. Single choices use current information.
2. Open lazily on a needed write or a lookup against existing history.
   A read of absent history creates no database.
3. Run a query-only read transaction and release it before continuing
   the investigation. Verify the answer with current evidence.
4. For an eligible learning request start a separate immediate transaction.
   Commit independently or roll back. Persistent writes keep FULL
   synchronization. Enforce row and page limits.
5. On scope exit close the handle and check that open and close counts
   match. The CLI additionally reads final counts for diagnostics.

`database_bytes` measures SQLite pages or file bytes, not the entire
process. The 16 MiB database cap is separate from the 200 MiB Windows
job budget. The extra diagnostic read on the per-operation disk demo is
excluded from the [matched workload](storage-results.md).
