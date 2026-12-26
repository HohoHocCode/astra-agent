# Experience memory

Astra can remember two ways a read-only investigation recovered. On P11, a
verified second route can move to the front of the next search. On P13, a
narrow symbol read can replace a scope read that previously exceeded the
response budget. Every run still collects evidence and checks the answer.

## Try it on Windows

Use a disposable, clean checkout with Windows CPython 3.13 and its standard
SQLite module for the following example. No model, service, account or pip
package is required. The first three commands do not create the owner store.

```powershell
py -3.13 -I -B -S run.py memory status
py -3.13 -I -B -S run.py plan run --task P11 --memory read
py -3.13 -I -B -S run.py memory evaluate --split check
py -3.13 -I -B -S run.py plan run --task P11 --memory learn
py -3.13 -I -B -S run.py memory search --task P11
py -3.13 -I -B -S run.py plan run --task P11 --memory read
py -3.13 -I -B -S run.py memory verify
```

Starting empty, look for six calls, one revision and `memory.stored` on
the learning run. The second read uses `prefer_candidate`, takes four
calls and verifies the same chain without a revision. A pre-existing store
can change those counts. Read `memory.state` as the lookup state unless a
write failed. Read `stored` separately to check the write.

| Option | Effect |
| --- | --- |
| `--memory off` (default) | Use ordinary planning without consulting SQLite. |
| `--memory read` | Consult existing experience without recording usage. |
| `--memory learn` | Also attempt a transaction after an eligible investigation. |
| `--memory-policy exact` | Restrict advice to a matching goal and snapshot. |
| `--memory-policy general` | Also consider related and transferable size checks. |
| `--memory-policy stateless` | With read mode, use the current size check without a database. |

Only Adaptive uses advice. For a short-budget comparison request it explicitly.

```powershell
py -3.13 -I -B -S run.py plan run --task P13 --policy adaptive --calls 4 --memory read --memory-policy stateless
```

Use the [measurement](memory-results.md) to choose a policy. On these
fixtures the size check alone often wins. Learning is useful when previous
route selection matters. It changes neither weights nor executable code.

## Design and maintenance

- [Architecture](memory-architecture.md), [format and limits](memory-storage.md)
- [Retrieval](memory-retrieval.md), [validation](memory-validation.md), [consolidation](memory-consolidation.md)
- [Backup and recovery](memory-recovery.md), [experimental protocol](memory-evaluation.md)
- [Decision record](decisions/0007-experience-memory.md)
