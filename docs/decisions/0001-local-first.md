# ADR-001 — Keep a minimal local client independent of Hermes

**Status** — Direction approved on 2026-12-26. Only the CPU protocol foundation
is implemented in this revision.

## Context

When hosted quota or Internet access disappears, the user needs a way to
continue maintaining the assistant. The target laptop has limited free RAM
while the inference runtime is active. The current terminal deliberately rejects
structured tool calls, even though the server implements them.

## Decision

Build the smallest independently runnable client first. Prefer a managed,
Windows-native local backend. Share a Chat Completions contract across a minimal
Astra agent and an optional [Hermes Agent integration](https://hermesagent.com/docs/guides/python-library).
Do not require Hermes for local recovery. Use the original Qwen4 Boost launcher
as a separate fallback.

Keep one inference engine. Design any future live supervisor as an isolated
process with per-session authentication and the existing guards. Use local
fixtures and deterministic checks before spending GPU time. Confirm that the
selected tools, auxiliary tasks and error handling remain local.

## Alternatives and trade-offs

| Option | Benefit | Cost or risk |
| --- | --- | --- |
| Stock Hermes only | Fast path to a capable agent | Shared dependency for normal work and recovery |
| Thin integration only | Easier upstream updates | A broken framework could still block coding |
| Fork Hermes | Deep control | Merge and maintenance cost before a concrete incompatibility |
| Full custom harness | Control of every feature | Large duplication effort |
| Chosen hybrid | Small recovery path plus optional mature tooling | Two clients require shared contract tests |

A common engine remains a single point of failure. A local archive on the same
drive cannot recover a failed drive. Offline package reconstruction, recovery
from a clean environment and rollback need independent tests.

## Revisit when

- Direct API calling fails with a real tool-result round trip.
- Hermes needs more RAM than the verified host margin permits.
- The original guards cannot be preserved across the process boundary.
- The default feature set makes offline operation or repeatable evaluation infeasible.

## Upstream references

The reviewed candidate was [Hermes v1.1.1](https://github.com/NousResearch/hermes-agent/releases/tag/v1.1.1),
[commit 4f19896](https://github.com/NousResearch/hermes-agent/commit/4f19896848cf7d09d934ec99c12f1c2e6c7de6ec).
Recheck the source, [license](https://github.com/NousResearch/hermes-agent/blob/v1.1.1/LICENSE),
[Python runtime](https://hermesagent.com/docs/getting-started/installation) and
[custom provider settings](https://hermesagent.com/docs/integrations/providers)
before preparing a separate runtime. No installation was performed.
