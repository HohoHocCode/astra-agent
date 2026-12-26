# Security boundary of Phase 1A

The supported commands operate on a scripted in-process HTTP fixture. Its
listener uses IPv4 loopback and an ephemeral port. A fresh random test key
is held in memory per session. The mock health response is intentionally
readable without a key. The model list and POST routes require authorization.

The fixture accepts no shell commands or filesystem tasks. The demo checks
one expected function and argument object and produces a value in memory.
It does not execute names provided by a model.

- Use `safe_summary` for output. Keep headers, raw responses, prompts, reasoning,
  tool arguments, machine paths and credentials out of logs and Git.
- Text callbacks are provisional. Only a successfully returned completion
  can contain complete structured calls. Validate a tool against its own schema
  and obtain permission before any future dispatch.
- Streaming has bounded input, a request timeout and explicit cancellation.
  A blocked application callback must return before the caller can regain control.
- The library has no redirect or cloud fallback. The supported runner exposes
  no live endpoint configuration. A fixed host alone does not verify process
  ownership and does not impose an operating-system network sandbox.
- The dry run cannot grant launch permission. A live implementation requires
  separate approval and independent verification of the engine, listener,
  memory, temperature, credential lifecycle and process cleanup.

Do not commit live logs, personal paths, model weights, tokens, packaged runtimes
or third-party binaries. Report unexpected behavior with a minimal synthetic
fixture and the failing test name.
