# Runtime contract for the Windows CPU fixture

The supervisor owns a single scripted Python worker in a Windows logon session.
The default in-process mock and the signal-only supervisor remain available.
The CLI accepts four operations and exposes no executable, URL, model, workspace
or command arguments. No live engine can start through this path.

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
| Files | No runtime state directory needed. Existing disposable Git and calculator fixtures retain their scope | Specify paths for pins, logs, telemetry and session state first |
| Output | Allowlisted counters, timings, event names and failure codes | Review sensitive data before retaining real runs |

Recovery may restart a read-only investigation once, from the original
snapshot, after verified teardown of a crashed worker. No mutable replay,
automatic retry of interrupted streams or retry on identity failure is allowed.
An unverified cleanup blocks recovery.

The implementation follows Microsoft's [Job Object limits](https://learn.microsoft.com/en-us/windows/win32/api/winnt/ns-winnt-jobobject_basic_limit_information),
[process assignment rules](https://learn.microsoft.com/en-us/windows/win32/api/jobapi2/nf-jobapi2-assignprocesstojobobject)
and [TCP listener ownership data](https://learn.microsoft.com/en-us/windows/win32/api/tcpmib/ns-tcpmib-mib_tcprow_owner_pid).
