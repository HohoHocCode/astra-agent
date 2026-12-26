# Astra

**A local coding assistant for a laptop with 16 GB of RAM and 6 GB of VRAM.**
The long-term goal is to keep working on the codebase when hosted model quotas run out.

[Hướng dẫn tiếng Việt](docs/START_VI.md) · [Architecture](docs/architecture.md) · [Test evidence](docs/verification.md) · [Roadmap](docs/handoffs/NEXT_STEPS.md)

## What works today

Phase 1A is a CPU-only **protocol harness**. It runs an in-process HTTP fixture and
checks the data exchange a coding agent needs before it can safely dispatch a tool.
You can reproduce the demo without a model, GPU, account, package install or API key.

The fixture scripts both turns. A passing run demonstrates a client and a test
contract. Qwen4 inference, autonomous tool selection, Hermes compatibility and
coding benchmark scores remain unverified.

## Run it

From the repository root in PowerShell with Python 3.13 installed:

```powershell
py -3.13 -I -B -S run.py demo
py -3.13 -I -B -S run.py test
py -3.13 -I -B -S run.py doctor
```

The flags isolate imports from user packages, suppress bytecode writes and skip
site initialization. The runner imports only the local source tree and the standard
library. `demo` and the integration tests need permission to open a temporary
loopback socket. `doctor` opens no socket and never launches an engine.

| Command | What to look for |
| --- | --- |
| `demo` | `"mode": "mock"`, `"model_loaded": false`, `"fixture_round_trip": true`, `"shutdown": "complete"` |
| `test` | A nonempty sequential test run ending in `OK` |
| `doctor` | Windows RAM and disk snapshot, separate blocked and unknown checks, `live_launch_permitted: false` |

## The engineering problem

A tool call can span multiple server-sent events. The name may arrive before
the arguments. Two calls can interleave. A stream can end with syntactically
valid JSON and still be incomplete. Acting on fragments can turn a truncated
response into a real operation.

Astra buffers each call by index, checks its ID, parses its arguments, and
requires a matching finish reason, consistent usage and the terminal SSE marker.
Only then does the caller receive structured calls. The only streaming callback
is for provisional visible text.

```mermaid
sequenceDiagram
    participant D as Demo
    participant C as Astra client
    participant F as Loopback fixture
    D->>C: Request sample
    C->>F: POST chat completions
    F-->>C: SSE with fragmented tool arguments
    C-->>D: Validated call and ID
    D->>D: Create fresh in-memory value
    D->>C: Assistant call + matching tool result
    C->>F: Second request
    F-->>C: Echo supplied value in Vietnamese
    C-->>D: Verify exact answer, then close session
```

The demo also checks JSON/SSE parity on the **scripted** first turn. It records
only allowlisted metadata. Reported token counts come from the fixture.

## Code map

| Component | Responsibility |
| --- | --- |
| [Protocol](src/astra/protocol.py) | Typed requests, messages, call IDs, usage and backend interface |
| [Response assembly](src/astra/responses.py) | Bounded SSE decoding and shared JSON validation |
| [HTTP client](src/astra/client.py) | Fixed loopback host, per-session authorization, timeout and cancellation |
| [Mock backend](src/astra/mock.py) | Owned server, synthetic transcript and teardown |
| [Diagnostics](src/astra/diagnostics.py) | Partial preflight, explicit unknowns and privacy-preserving summaries |
| [Tests](tests/) | Wire format, malformed responses, lifecycle and regression cases |

## Scope and attribution

The target protocol is the local Basalt-Ada Boost Chat Completions interface.
[Hermes Agent](https://github.com/NousResearch/hermes-agent/tree/v1.1.1) is a
candidate optional integration. This tree contains no upstream checkout,
weights, engine binaries, real session logs or cloud credentials.

Astra is being developed with AI-assisted implementation and testing. The
[decision record](docs/decisions/0001-local-first.md) explains the design choices
and the limits of the evidence. See [SECURITY.md](SECURITY.md) before extending
the fixture or connecting a real service.
