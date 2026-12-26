# Storage reliability drills

Run `py -3.13 -I -B -S run.py experience reliability` on Windows.
Thirteen isolated checks use real SQLite connections. Each test closes
its handles and discards its own directory. No personal database is used.

| Cases | Evidence |
| --- | --- |
| Empty, damaged database | Read does not create storage. Damaged bytes are preserved. |
| Locked writer | A competing writer reaches SQLite busy handling with a 500 ms configured timeout. A later transaction succeeds. |
| Exception, interrupted child | Rollback and process exit leave the committed strategy available. |
| Commit visibility, restarts | A fresh handle can see committed history. Repeated close is safe. |
| RAM isolation | Two simultaneous private databases and a new session have separate contents. |
| External dispute, schema change | A live reader sees the next committed state and refuses an incompatible schema. |
| Page and row caps | Check the 16 MiB page setting, lower it on a disposable handle to provoke SQLITE_FULL cheaply, then check the 1,001st row fails atomically in a separate case. |
| Remaining handles | A query on a closed SQLite handle fails. |

## Failure policy

A disk session checks the path and file identity before reuse. Data version
is local to a handle. On first access to existing data, after an upgrade
to a writable handle or after another connection commits, verify the
database before using it. Schema checks apply at each transaction.
A failed configuration releases the partial connection.

A user investigation can continue with the size guard if storage is
unavailable. A benchmark must fail instead of counting fallback as
memory performance. The drills measure managed handle lifetimes and
observable recovery. They do not simulate every filesystem or power
failure. Keep the [private backup workflow](memory-recovery.md) separate
from the source archive.
