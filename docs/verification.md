# Verification record — 2026-12-26

Scope: Phase 1A on Windows 11, CPython 3.13.1, standard library only.

| Check | Observation |
| --- | --- |
| Scripted round trip | The first JSON and SSE completions matched. The second turn echoed a fresh value generated after the first response. |
| Authentication | The fixture rejected a missing or incorrect key. Startup rejected a fixture that returned success without a key. |
| Stream handling | One-byte Unicode chunks, interleaved calls, invalid arguments, mismatched IDs, incomplete calls and missing usage were covered. |
| Lifecycle | Tests checked timeout, cancellation, connection loss, failed startup, teardown, refusal on the released port and session reuse after cancellation. |
| Diagnostics | The partial dry run distinguishes failed, invalid, missing and passing input. It never authorizes a live launch. |
| Sequential suite | 33 tests passed. One instrumented run took 3.221 seconds for the suite. |
| Memory observation | 31.41 MiB peak working set for the instrumented Python process, using the Windows process memory counters at exit. |

The peak includes the Python interpreter, in-process mock server, test runner
and measurement code. It excludes the shell, other applications and any real
inference engine. It is a single observation, not a performance guarantee.

## Two regression cases

1. A callback cancelled a stream after its first text fragment. The rest of
   the same network buffer was still delivered. The client now checks session
   interruption around the callback. The regression test expects only the first
   fragment and then reuses the client for a new request.
2. Python's default HTTP server bind routine called a reverse hostname lookup.
   The fixture now binds the numeric loopback socket directly. A test replaces
   the resolver with a failing stub to confirm this path is not taken.

## Reproduce

Run the three commands in the [quickstart](../README.md#run-it).
The tests do not require an inference installation or personal files.

## Untested

No Qwen4 inference, model tool selection, Hermes, GPU launch, system-wide
offline isolation, arbitrary command execution, self-repair, external benchmark
or production deployment was tested. The token counters in the demo are synthetic.
No performance comparison with a hosted model can be drawn from these checks.
