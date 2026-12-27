# Astra execution boundaries

### Optional live research

Only a trusted local installation should supply `private/boost.json`. Its
interpreter is executable code. Public CI cannot validate an owner's private
installation. The live bridge pins the integration sources, invokes the
existing verification chain, uses a single loopback owner and submits one
request at a time. The launcher controls the GPU lock and temporary credential.
The controller never accepts an endpoint URL from a model. The ask command
accepts text only. Treat all generated text as untrusted.

The public runner downloads pinned inputs only on explicit fetch. Model and
reference Python solutions run in separate WASI stores. Only the disposable
guest standard library is mounted read-only. Results remain local until review.
These controls do not replace a host-wide network policy. See the
[live method](docs/live-method.md) and [pilot limits](docs/public-pilots.md).

## CPU harness

### Local experience

The storage experiments create their own temporary roots. They accept
no database path or SQL. Each session belongs to one Python process.
A read transaction ends before further planner work. A write requires
an explicit learning step in the fixture. Session experiments never
copy RAM records into owner history. The diagnostics report sizes,
counts and elapsed times. The interruption drill terminates only its
own fixed test child. See [storage reliability](docs/storage-reliability.md).

Hybrid must use the current symbol search before considering recall.
It has no new tool permissions. Its size check needs no database.
Experience measurements use disposable storage. A failed storage
operation stops the measurement so a fallback cannot inflate a score.

Planning defaults to memory off. Learning is an explicit write to
`local/memory/`. Status, search, verification and read-only planning have
no authority to add experience. Consolidation changes strategy states.
Backup creates private copies. The recovery drill writes to temporary
storage and never replaces the owner database.

Keep this directory and its reference values private. SQLite data is
unencrypted. Hashed context, timestamps and counters can still disclose
activity. The CLI accepts no imported database path. Checksums and schema
checks do not authenticate a writer with local file access. A suggestion
can only reorder permitted reads or narrow one. Only current evidence
can satisfy verification. See [recovery](docs/memory-recovery.md).

The agent commands use a scripted HTTP fixture in-process or in a Windows child. Its
listener uses IPv4 loopback and an ephemeral port. A fresh random test key
is held in memory per session. The mock health response is intentionally
readable without a key. The model list and POST routes require authorization.

The protocol demo checks one expected function and argument object in memory.
The agent scenario uses a separate, disposable Git repository. A trusted
builder creates three synthetic files, obtains snapshots with fixed Git
arguments and removes the temporary directory before the HTTP session starts.
It omits inherited repository, hook and user settings. Use a trusted Git on PATH.

Read-only tool dispatch performs exact lookups in the prepared snapshot. No argument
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

S04 compares a proposed line with fixed arithmetic
operations on an in-memory copy. No generated source is executed. The denial
task deliberately requests an ungranted tool to check the dispatch policy.

### Controlled editing and simulation

S07–S11 own a new temporary directory and use a fixed filename. The only
permitted replacements match package literals. No caller supplies a workspace,
test program, interpreter flags, command line or environment. The parent reads
the current file, checks the expected bytes and passes a bounded snapshot to
a fixed, isolated Python child. The child matches the snapshot again and runs
only the corresponding source literal from the package. It never executes stdin.

Each apply consumes its preview ID. A failed test or timeout triggers rollback.
Teardown restores outstanding edits and removes the fixture. The file checks
detect stale bytes and reject links. They assume a trusted machine and private
temporary directory. They cannot guarantee safety against concurrent filesystem
changes by another process. Forced process termination may leave temporary files.
Keep this fixture separate from user repositories and untrusted source code.

S12–S15 use in-memory signals. No engine starts, no GPU lock is taken and
no claim is made about ownership or release of real resources.

### Separate CPU worker

The parent fixes the interpreter, worker path, flags and environment. It
authorizes startup only after job assignment. The local worker has an exclusive
IPv4 loopback listener and an in-memory per-session key sent through an inherited
pipe. The client checks listener ownership around connection setup, before
headers and after completed operations. It never terminates a process by a PID
reported over the wire. The job and pipe control only the bundled worker.

This assumes a trusted Python installation, local user account and source tree.
The process boundary provides lifecycle management. It does not confine
arbitrary code. Only a crash during the read-only investigation can qualify
for one restart, and only after verified cleanup. See [runtime limits](docs/runtime.md).

### Checkout group edits

The checkout fixture allows named source replacements on at most three
manifest entries. Helpers read the current files and check links, directory
identity, lengths and exact bytes. A preview ID binds the plan and its
selected contents. The fixed child runs matching package literals and
independent tests. The agent cannot replace the grader, create files or
supply Python source. Keep the temporary directory private.

Individual replacements can be observed before the whole group is complete.
The scripted checkout uses a local rollback journal and snapshots. Recovery
checks fixed template bytes and refuses unexpected contents. Preserve a
blocked record. These checks do not guarantee recovery after power loss or
protect against a hostile concurrent writer. See [failure handling](docs/failure-recovery.md).

Trust the source and compare the helper and checksum-list hashes against an
independent reference before running an [offline restore](docs/offline-recovery.md).
Checksums alone cannot authenticate a modified kit. The probe's Python audit
hook covers selected socket events. It provides no operating-system isolation.

The [read-only investigation](docs/repository-intelligence.md) uses registered
synthetic snapshots. The larger file allowance applies only to in-memory
analysis. Treat source strings as data. File ranking, dependency discovery
and retrieved excerpts cannot grant write, shell or arbitrary read access.

The [planner](docs/planning-engine.md) accepts registered requests only.
Validation applies to internally generated plans. No external plan ingestion
or shell is exposed. Source evidence and revisions are scoped to one run.
An unknown request or missing proof cannot grant additional permissions.
Static traces do not establish the safety of executing sample code.

Do not commit live logs, personal paths, model weights, tokens, packaged runtimes
or third-party binaries. Report unexpected behavior with a minimal synthetic
fixture and the failing test name.
