# Security boundary of the CPU harness

The supported commands operate on a scripted in-process HTTP fixture. Its
listener uses IPv4 loopback and an ephemeral port. A fresh random test key
is held in memory per session. The mock health response is intentionally
readable without a key. The model list and POST routes require authorization.

The protocol demo checks one expected function and argument object in memory.
The agent scenario uses a separate, disposable Git repository. A trusted
builder creates three synthetic files, obtains snapshots with fixed Git
arguments and removes the temporary directory before the HTTP session starts.
It omits inherited repository, hook and user settings. Use a trusted Git on PATH.

Tool dispatch performs exact lookups in the prepared snapshot. No argument
from a tool call reaches a shell, Git command line, host filesystem or network.
The registry checks grants and argument types on each request, including
requests for tools the responder was never shown. The runner does not accept
user-supplied working directories or arbitrary Git repositories.

- Use `safe_summary` for output. Keep headers, raw responses, prompts, reasoning,
  tool arguments, machine paths and credentials out of logs and Git.
- Text callbacks are provisional. Only a successfully returned completion
  can contain complete structured calls. Keep the permission check at dispatch
  even when a schema was advertised to a trusted client.
- Streaming has bounded input, a request timeout and explicit cancellation.
  A blocked application callback must return before the caller can regain control.
- The library has no redirect or cloud fallback. The supported runner exposes
  no live endpoint configuration. A fixed host alone does not verify process
  ownership and does not impose an operating-system network sandbox.
- The dry run cannot grant launch permission. A live implementation requires
  separate approval and independent verification of the engine, listener,
  memory, temperature, credential lifecycle and process cleanup.

### Checkpoint and smoke boundaries

The local runner creates plaintext, synthetic checkpoints under `sessions/`.
The file format is specific to the first two completed analyst turns. Loading
validates expected calls, IDs, results and usage. It rejects invalid names,
oversized input, links and unknown versions. A checkpoint has no authority to
change the allowed tools. Validation checks consistency, not authenticity.
Protect the directory from concurrent edits. Do not use it for private chat.

The repair smoke task compares a proposed line with fixed arithmetic
operations on an in-memory copy. No generated source is executed. The denial
task deliberately requests an ungranted tool to check the dispatch policy.

Do not commit live logs, personal paths, model weights, tokens, packaged runtimes
or third-party binaries. Report unexpected behavior with a minimal synthetic
fixture and the failing test name.
