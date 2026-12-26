# Private SQLite format

The format identifier is `astra.experience.v1`. The owner database lives
under the checkout at `local/memory/experience.db`. The ignored `local/`
directory is outside the [offline inventory](offline-recovery.md). Starting
a read against an absent database should leave it absent.

| Table | Purpose |
| --- | --- |
| metadata | Schema identity |
| episodes | Run ID, hashed context, intent, outcome, counters and timestamp |
| strategies | Scoped action, target digest, contract, state and update time |
| failures | Condition and cause, aggregate count and last run |
| evidence_refs | Link between strategy, independent origin, episode and proof digest |
| memory_usage | Recorded application and episode success in learn mode |

The extraction path excludes prompt text, code, result bodies and raw
paths. Hashes can still reveal repetition and small known inputs may be
guessable. Keep the database, its side files, backups and reference values
private. This format provides no encryption.

## Limits

- 1,000 episodes, 250 strategies across all states and 250 failure patterns.
- 16 MiB per main database. Retained backup database files have a separate
  combined 16 MiB budget. Leave room for manifests, journals and temporary
  copies as well.
- Read-only connections use SQLite read mode and query-only enforcement.
  Writes use an immediate transaction, full synchronization and a page cap.
  SQLite lock waits use a half-second busy timeout.

A limit failure rolls back the transaction. There is no automatic eviction.
Use `memory status` for counts and `memory verify` for deeper checks.
See [recovery](memory-recovery.md) before any manual storage maintenance.
