# ADR-002 — Supervise the Windows CPU worker separately

**Status** — Implemented in Phase 1.8. This decision applies only to the scripted
worker. [ADR-001](0001-local-first.md) retains the independent local client.

## Context

The in-process server exercises the protocol quickly. A signal simulation can
test admission thresholds but cannot demonstrate how a client handles a real
child exit, port ownership or a stuck process. Loading a large model to answer
those questions would confound process behavior with memory pressure.

## Decision

Keep the existing lightweight paths and add a Windows process implementation
of `InferenceBackend`. The parent launches only the bundled Python worker with
isolated imports, explicit pipes and a minimal environment. The worker waits
for the parent's initial packet. Before sending it, Astra places the process
in a private job with a one-process limit and kill-on-close behavior.

The worker binds its own exclusive ephemeral socket. The parent compares the
worker's reported PID with its process handle information and checks the
loopback listener owner before connection and before sending headers. Requests
are authenticated with a per-session value sent through the pipe. The parent
requires health, HTTP 401 without a key and the expected model listing.

A session has one owner and one generation of client state. Normal teardown
closes the control pipe, waits for exit and checks the job and listener.
A timeout permits terminating only the child through its original handle.
A second read-only investigation can start after a specific worker crash
and verified release. Edits are never automatically replayed.

## Alternatives and consequences

- Signals alone cannot measure cleanup after process failure.
- An external service at a user-selected endpoint would require an independent
  ownership and authentication contract, outside this fixture.
- The Windows APIs and CPython process handle tie the new runtime to the tested
  platform. The existing in-process demos keep their simpler dependencies.
- Windows can start a console host for a hidden console. On the development
  machine the job then reported two active processes. A detached worker with
  explicit pipes produced one active process. Startup checks this count.
- Cleanup is observable for the child and its job. A killed parent cannot
  report its own cleanup result. A separate test checks that the old listener
  disappears and that the next supervisor can acquire the lease.

See [runtime details](../runtime.md) and [measurement boundaries](../verification.md).
