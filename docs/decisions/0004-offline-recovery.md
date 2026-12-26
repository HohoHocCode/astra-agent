# ADR-004 — Separate source recovery from checkout rollback

**Status** — Adopted for the Windows CPU harness in Phase 1.10.

## Context

A broken working tree may be unable to import the application's own tools.
A worker exit and a parent exit have different failure boundaries. The parent
can already restore the checkout when its worker exits. The parent's own
in-memory journal cannot survive the loss of that parent.

## Decision

Ship a standard-library Python script beside a reproducible source archive.
The verifier has its own reviewed path inventory. It rebuilds the canonical
archive and manifest from bounded, individually checked entries before
publishing a fresh sibling tree. Run smoke checks from the restored files in
new isolated interpreters. A separately saved fingerprint can detect a changed
bundle. There is no signature or claim of publisher authentication.

Independently, persist a small write-ahead record for the disposable checkout.
A single Windows lease coordinates the editor and recovery. Store snapshots,
intent count and the selected template variant. Recovery derives every path
and allowed byte sequence from the installed fixture definitions. It never
executes journal content. Refuse incomplete or contradictory evidence and
keep it for diagnosis. Repeated recovery reconciles disk contents before
writing. Completed changes are never replayed.

## Consequences

- Git is needed for official builds. An existing kit can be checked and
  extracted without the original Git checkout.
- Keep the standalone helper and kit reference in trusted storage. A source
  bundle on the same drive cannot recover a failed drive.
- A binary runtime archive needs separate provenance, redistribution, storage
  and installation decisions. This kit carries no installers or weights.
- Flushing and replacing bounded records supports process-interruption drills.
  No claim is made for power loss, media failure or hostile concurrent writers.
- The original calculator and non-agent unit fixtures keep their transient
  lifecycle. Only the scripted multi-file checkout uses the disk journal.

See [the recovery guide](../offline-recovery.md) and [build details](../reproducibility.md).
