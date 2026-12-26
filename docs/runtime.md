# Runtime contract for the Windows CPU fixture

The supervisor owns a single scripted Python worker in a Windows logon session.
The default in-process mock and the signal-only supervisor remain available.
The runtime subcommand accepts four operations and exposes no executable, URL, model, workspace
or command arguments. No live engine can start through this path.

The [offline diagnostic](offline-recovery.md) can start a short-lived worker
to check loopback operation. Agent checkout writes use a separate recovery
lease and local journal. Worker cleanup never grants permission to replay
an interrupted write. See [recovery limits](reproducibility.md).

| State | Required evidence | Failure handling |
| --- | --- | --- |
| idle → preflight | Windows, supported Python, one local runtime lease | Refuse a second worker |
| starting | Fixed isolated Python child waiting on a pipe, private Job Object with a one-process limit | Close pipes and stop only the child that was launched |
| verifying | Bounded startup record, matching PID, loopback listener owner, health, missing-key 401 and expected model | Refuse an unverified peer |
| ready → running | Verified session and complete structured response before tool dispatch | Abort incomplete streams, timeouts and cancellations |
| stopping | Client closed, parent pipe closed, child exit observed | Bound the wait and terminate only the owned worker if necessary |
| closed | Empty job, no listener owned by the worker and local handles released | Report unverified cleanup as a failure |

## Write and ownership boundaries

| Resource | CPU runtime | Later live work requiring separate approval |
| --- | --- | --- |
| Process and lock | Local named lease and private Windows job | GPU lock, launch plan and containment review |
| Transport | Ephemeral IPv4 loopback port and inherited private pipes | Live listener verification and continuous monitoring |
| Authentication | Per-session key in memory and pipe only | Review any actual key file and its cleanup |
| Files | No runtime state directory needed. Disposable Git, calculator and checkout fixtures retain separate grants | Specify paths for pins, logs, telemetry and session state first |
| Output | Allowlisted counters, timings, event names and failure codes | Review sensitive data before retaining real runs |

Recovery may restart a read-only investigation once, from the original
snapshot, after verified teardown of a crashed worker. No mutable replay,
automatic retry of interrupted streams or retry on identity failure is allowed.
An unverified cleanup blocks recovery.

The implementation follows Microsoft's [Job Object limits](https://learn.microsoft.com/en-us/windows/win32/api/winnt/ns-winnt-jobobject_basic_limit_information),
[process assignment rules](https://learn.microsoft.com/en-us/windows/win32/api/jobapi2/nf-jobapi2-assignprocesstojobobject)
and [TCP listener ownership data](https://learn.microsoft.com/en-us/windows/win32/api/tcpmib/ns-tcpmib-mib_tcprow_owner_pid).

## Process and protocol

```mermaid
sequenceDiagram
    participant A as Agent and supervisor
    participant W as Windows job
    participant B as Scripted Python worker
    A->>W: Acquire lease and create job
    A->>B: Start detached worker waiting on stdin
    A->>W: Assign worker before enabling server
    A->>B: Send profile and one-session key by pipe
    B-->>A: Return PID and ephemeral port
    A->>W: Check active count and listener owner
    A->>B: Verify health, rejected unkeyed request and model
    A->>B: Send bounded Chat Completions request
    B-->>A: Return JSON or streamed tool call
    A->>A: Verify response, dispatch and check result
    A->>B: Close control pipe
    A->>W: Confirm exit, empty job and released listener
```

The lease is a named Windows object local to the logon session. It covers this
CPU runtime only. The worker job is private and unnamed. The PID and port
appear only in the startup channel. Windows checks are point-in-time checks
around connections and completed operations. They do not monitor a GPU, attest
the executable or continuously monitor a real service.

## Deadlines and recovery

The default startup budget is five seconds. The parent polls a bounded pipe
record and checks elapsed time again after the HTTP probes. A probe in progress
has its own request timeout, so the startup deadline is not a hard wall-clock
cap. After closing the pipe, the parent waits 1.5 seconds before terminating
its own stuck child. A two-second exit wait and a one-second release check
are separate bounds. Cancellation of an in-flight request invalidates that
session. Ctrl+C unwinds the owner context in normal Python exception handling.

| Case | Recovery behavior |
| --- | --- |
| Controlled chat crash | Exit 17 plus a transport/exit error during a read-only investigation permits one fresh attempt after cleanup |
| Invalid owner, model or authentication | Stop before dispatch and release owned resources |
| Incomplete stream | Reject the call even if its arguments look complete |
| Cancellation after applying an edit | Roll back and remove the disposable file, with no second attempt |
| Stalled response | Bound the wait and report forced termination |
| Unconfirmed cleanup | Return an error and forbid recovery of this run |

## Reading the measurements

`spawn_ms` ends when the child has been assigned and the startup packet sent.
`ready_ms` includes spawning, the child's imports, binding and verification.
`shutdown_ms` covers client closure, worker exit and release checks. The worker
job peak excludes the supervisor and any sibling test child. Use the outer job
for the whole command.

```powershell
py -3.13 -I -B -S scripts/measure.py test
py -3.13 -I -B -S scripts/measure.py bench
py -3.13 -I -B -S scripts/measure.py reliability
```

The wrapper limits committed memory for the measuring process and descendants
to 200 MiB. It emits one resource summary on stderr and fails on remaining
children, unavailable accounting or a measured peak at the cap. Direct CLI
commands report worker measurements without imposing this outer job limit.
See the [design decision](decisions/0002-runtime-supervision.md) for trade-offs.
