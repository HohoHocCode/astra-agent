# Architecture and evidence boundary

## Implemented path

The original in-process mock and [separate CPU worker](runtime.md) implement
the same inference contract. The latter exercises Windows process lifetime,
per-session authorization and loopback ownership with a scripted responder.
The signal simulation remains separate so thermal and launch rules can be
tested without touching a live backend.

### Proposals for Astra functions

In the [function study](function-repair.md), the live engine gets one
allowlisted definition, a contract and two examples at a time. It can
return a single function or `KEEP`. The controller releases the engine
before the separate grader instantiates CPython in WASI. Only visible
example failures can trigger a retry. Both answer sets are frozen before
the final evaluation. The public report contains aggregate results and
the local report retains the proposed text diffs. There is no apply step.

```text
snapshot + fixed mutation  -> initial request -> released ledger
                         -> grade examples -> freeze retry set
                         -> one revision per visible failure -> release
                         -> recheck examples and undisclosed inputs
                         -> compare starter, initial answer and revision
                         -> local diff for review
```

### Agent scenario

```text
run.py agent
  -> build temporary Git project, capture files/status/diff/log, clean up
  -> grant git_status, search_text, read_file and git_diff
  -> own a loopback MockBackend with a scripted analyst
  -> stream a response and validate the full tool-call batch
  -> enforce permissions and limits, append result by call ID, repeat
  -> compare exact answer and successful trajectory with fixture expectations
```

Tool schemas and dispatch share one registry. The full registry also supports
directory listing, project structure, file metadata and the last Git log entry.
These four operations are deliberately absent from the analyst's grants.
This read-only registry has no path to the host filesystem. It returns bounded JSON
with a status, timing and truncation flag. A recoverable tool error is returned
to the responder. A malformed response, exhausted budget or reused ID stops
the run before another action.

The runner checks its wall-time budget between operations. It cannot preempt
an arbitrary blocking Python callback. The fixture also caps individual Git
commands and HTTP requests. No live service or persistent session is involved.

### Controlled file changes

`run.py coding` starts a fresh temporary calculator and grants exactly
`read_file`, `preview_patch`, `apply_patch`, `run_tests` and `rollback`.
The coding registry accepts one call per turn. It forbids checkpoints and
disables result reuse for every tool, including repeated reads and tests.

1. Read the current line and run the fixed arithmetic suite.
2. Require an exact path and old line. Select an allowed replacement, build
   a unified diff and issue a random ID bound to the current preview.
3. The scripted responder checks every line of the diff. The registry consumes
   the ID, checks the file again and replaces it via a staged sibling.
4. Read the file into a bounded snapshot. The fixed child program starts
   with `-I -B -S`, matches one of three trusted source literals and runs
   four input pairs against that literal. The parent checks the exit code,
   result counts and file contents. The subprocess timeout is five seconds.
5. Roll back a failed change immediately. Verify the trajectory, test history,
   rollback count and exact current bytes before teardown. Restore outstanding
   edits on exit, then remove the directory.

The closed set of replacements lets the harness exercise file changes without
granting arbitrary code execution. See [the trust boundary](../SECURITY.md).

### Multi-file changes

The [checkout workflow](multi-file-editing.md) uses a separate registry.
It indexes Python definitions, references and reverse import edges. The
parent checks the objective, required files, suite list and proposed templates.
A one-use group preview precedes staged replacements and isolated checks.
The parent owns rollback, including when the Windows worker exits mid-task.
See [ADR-003](decisions/0003-multi-file-changes.md). Scripted checkout edits
also record an intended prefix and snapshots in `runtime/recovery/` before
replacement. A new process can undo known changes without replaying a write
or resuming the agent. See [ADR-004](decisions/0004-offline-recovery.md).

### Planning a read-only investigation

A [bounded planner](planning-engine.md) uses a fixed English grammar and
[step dependencies](task-decomposition.md). The same Agent loop hosts
the original pipeline and the static and adaptive controllers. The planner
adds module and definition reads. The [ledger](evidence-verification.md)
binds observations to one request and snapshot. Only active observations
can support an answer. [Replanning](adaptive-replanning.md) replaces invalid
branches while preserving the shared deadline and counters. See
[ADR 006](decisions/0006-agent-planning.md).

### Experience between investigations

The [storage experiments](session-memory.md) change connection lifetimes
inside disposable sessions. The planner retains its ordinary evidence
and usage workflow. Profiling counts exclusive spans with a local clock.
See [admission](storage-policy.md) for the separate write-policy ablation.

The [Hybrid selector](experience-selector.md) waits for the initial
symbol search before requesting a remembered route. It can defer
SQLite entirely on simple tasks. The size check uses the current
snapshot independently. The [policy comparison](hybrid-strategy.md)
separates these two effects.

The default planner still uses task-local state. [Optional experience](memory-architecture.md)
stores closed observations in local SQLite after explicit learning runs.
Prior actions can inform Adaptive choice ordering and read granularity.
The current snapshot, plan, tool limits and ledger determine what can run
and what can be claimed. The [stateless control](memory-results.md)
measures the benefit of the size check by itself.

### Read-only investigation

The [larger project path](repository-intelligence.md) runs with an immutable
in-memory snapshot. A [static graph](dependency-analysis.md) records imports,
resolved direct calls and unknowns. [Rankers](context-selection.md) receive
task text and source data. The [agent](../src/astra/investigation.py) uses
the existing request loop with a dedicated set of read-only permissions.
It accepts registered tasks only. A separate [grader](retrieval-evaluation.md)
checks file hits and complete definition spans. No retrieval result grants
access to the editable checkout. See [ADR 005](decisions/0005-repository-context.md).

### Offline recovery

The [packager](../src/astra/offline_package.py) verifies reviewed source
bytes against Git and writes under `artifacts/offline/`. The independent
[restore helper](../scripts/restore_astra.py) checks the inventory and
creates a new tree next to the kit. It invokes fresh interpreters there.
Sessions, interrupted transactions, Git history and installed dependencies
stay outside the [kit](reproducibility.md).

### Supervisor simulation

`run.py supervisor` uses synthetic inputs only. Two simulated preflights use
the same rules as `doctor`. Startup has three virtual polling attempts. The
simulation checks listener ownership, health, rejection of missing credentials
and model identity before it accepts runtime samples. It tracks acquired
resources and checks their release in reverse order. An unresolved release
keeps the simulated lock held. No state grants live launch permission.

### Restoring a session

The loop keeps completed assistant calls and their matching tool outcomes in
turn order. A pause boundary cannot split a tool batch. For the disk demo the
only supported boundary is after step two of the analyst task. The runner
atomically publishes a small versioned JSON file under `sessions/`, with no
server key, hidden reasoning or live workspace content.

Resume validates the fixed synthetic evidence, recreates the disposable
project with the saved worker count, and starts a fresh loopback server.
Replay accounts for old requests, turn and call counts, IDs, errors, generated
tokens, read cache and repetition limits. It skips both backend calls and
tool dispatch for completed turns. Active loop time counts toward the deadline,
while time spent between processes does not. Reusing a checkpoint replays the
same read-only branch. General chat restore and side-effect recovery are pending.

### Context accounting

For each step the loop encodes the exact prospective Chat Completions payload
and stops before contacting the backend if it exceeds the configured byte cap.
There is no silent deletion of older assistant/tool pairs. The peak request
excludes HTTP headers. It includes the prompt, history, tools and generation options.

The tool history removes elapsed time and extra JSON spacing while preserving
string contents, errors and truncation flags. The before/after counts measure
tool-result payloads once per insertion. They do not include subsequent resends
of that history. Duplicate successful calls reuse the immutable snapshot result
under the new call ID. A cache hit still consumes the call and repetition budgets.
Errors are never cached. Do not transfer this strategy to mutable tools without
an invalidation policy.

### Two-turn protocol demo

```text
run.py demo
  -> MockBackend owns one HTTPServer on 127.0.0.1 (OS-selected port)
  -> LocalClient verifies health, 401 without key, expected single model
  -> Request serializes messages, tool declarations and generation settings
  -> JSON or SSE decoder validates one completion
  -> demo checks the declared fixture call and returns a random value
  -> second completion is compared to the exact value
  -> mock trim, client close, server shutdown and thread join
```

The server runs on one short-lived worker thread in the test process. A request
timer can interrupt a stalled socket. Only one HTTP request is admitted at once.
These threads do not run models or parallel test jobs.

### Contract

| Route | Fixture check | Real behavior pending |
| --- | --- | --- |
| GET /health | Service, loaded state, authentication flag, context, model | Startup polling and process identity |
| GET /v1/models | Missing key yields 401, valid key yields one expected ID | Match the model artifact and owned listener |
| POST /v1/chat/completions | Single choice, UTF-8 JSON and SSE, usage, calls and replay | Native tool selection, timing and reasoning behavior |
| POST /v1/trim | Structured response with positive before/after counters | Measure actual memory release |

The client asks for usage on streams. It accepts inline final usage or a trailing
empty-choices usage event. It checks the completion ID and expected model for
each event. Cached and reasoning counters remain unknown when absent. Callback
text can arrive before the final result and cannot authorize dispatch.

The parser accepts LF and CRLF, comment heartbeats and multi-line data. Limits
are 4 MiB per request or response, 256 KiB per SSE event and 32 tool indices.
Fast requests allow up to 3,072 generated tokens. Think requests allow up to
12,288. These profile limits do not count prompt tokens. The current context
budget uses bytes. Token-accurate prompt accounting needs the target tokenizer.

### Experience review

The [timeline harness](memory-lifecycle.md) builds two disposable stores
from the same setup events, one full and one selective. During evaluation
both are read-only. The normal Hybrid selector is reused with explicit
virtual time. A replay can mask one validated route while leaving the size
check and planner budget intact. A separate in-memory list tracks each
policy's own prior observations. Final scoring reads the oracle only
after the trajectory finishes. No lifecycle recommendation reaches the
normal planner or mutates an experience record.

### Self-analysis and experiment drafts

The [reviewer](self-analysis.md) consumes bounded observations from the
public Adaptive planner. It separates initiative from execution. An
observation identifies a task, snapshot, cap and day. Masked, alternate
route and symbol-only controls isolate a possible effect. Matched cases
are grouped by task so repeated days cannot multiply the supporting
sources. Templates receive the closed finding and numeric impact.
The validator regenerates a canonical proposal and resolves its evidence
links. There is no application path or persisted job queue.

The evaluator withholds a fourth project until the decision is complete.
Reference classes enter the scoring stage only. See the [limitations](self-analysis-results.md).

### Registered experiment on disposable copies

The [X01 registry](experiment-lifecycle.md) reconstructs the four-call
A09 proposal from three development projects and checks the original
masked controls. Proposal fields remain data. The host selects bundled
strategies by exact name and keeps the ordinary planner unchanged.

The [workspace](sandbox-isolation.md) separates baseline, candidate and
evaluation files. It verifies rollback against the original bytes and
checks cleanup separately. The host runs trusted fixtures only. Directory
separation offers no protection against arbitrary code.

`sandbox run` uses the original projects. The [paired evaluation](sandbox-benchmark.md)
uses 32 fresh projects. The host grades after execution, checks for
regressions and leaves adoption to human review. `sandbox report` runs
the evaluation again to produce a fresh report.

### Testing X01 on new projects

The [Y experiment](generalization.md) keeps the candidate fixed and
separates two sources of route advice. In the controlled condition the
host supplies a designated route, if present, bound to its source snapshot.
For learned history the host starts with an empty session, runs Adaptive
with a twelve-call limit and audits the trace. It binds any eligible
episode to the project, current snapshot and goal. Each comparison gets a
fresh session. A missing lesson stays absent. Stateless receives neither
source of advice.

The registry accepts development projects alone or the full registered
set. Freeze the [benchmark](generalization-benchmark.md), code and scoring
rules after development checks and obtain approval before a full run.
Reserve check projects for evaluation. Workers receive the source, query
and permitted history for their arm. Labels and split metadata stay on
the host. Index Control measures the cost of examining both edges while
retaining Hybrid's decision. Two single-edge variants isolate the effect
of each lookup. The host grades the returned evidence against the current
snapshot and applies the [decision rules](generalization-metrics.md).
The ordinary planner, private memory and adoption workflow stay unchanged.

### Choosing a retry after a dead end

The [Z experiment](recovery-benchmark.md) traces calls through synthetic Python
definitions. It compares the ordinary Adaptive retry with four alternatives on
the same snapshot. The experiment keeps the default planner and its public
status codes intact. A separate diagnosis explains the underlying stop reason,
including call, step, revision and attempt limits.

The [frontier](../src/astra/search_frontier.py) lists untried alternatives on
the failed branch, ordered from the earliest step to the deepest. For each
point, [simulation](../src/astra/recovery_feasibility.py) revises an immutable
plan, identifies affected evidence and computes a lower bound on future reads.
It also asks whether one more failed deep read would prevent the earlier
retry. This calculation uses the current plan, choices and budgets without
reading the proposed definitions.

On an eligible decision, Index and R01 can inspect two existing call edges
to a unique target, once per run. Index retains the Adaptive choice. R01
can move to the earlier alternative when only that candidate directly calls
the target. The index provides no new ledger entries. Every accepted chain
still requires verified definitions and links from the surviving evidence.
The [grader](recovery-metrics.md) uses independent labels after execution.

### Transferring the same retry rule to fresh projects

Phase 1.21 keeps the 1.20 worker and strategies fixed. The
[G workflow](recovery-generalization.md) varies the projects and measures
how often R01 has an opportunity to intervene, which decisions change and
which outcomes follow. The [registry](../src/astra/recovery_transfer_registry.py)
checks the pinned implementation before a trial. The worker receives a project
name, source map, query and order. The host retains the project ID, family,
split and answer key. Each run starts with fresh search state.

The host matches the returned packet to its input, arm and call cap. It checks
the surviving evidence and reconstructs the bounded index signal before
attributing an outcome to a retry. A route visible in the source graph may
still exceed the remaining budget. A successful paired control provides
stronger evidence that a failure was avoidable at the same cap.

The [benchmark](recovery-transfer-benchmark.md) separates the mixed workload
from stress cases designed around specific limits of the rule. The
[methodology](recovery-transfer-methodology.md) defines which comparisons
support transfer. The [results](recovery-transfer-results.md) inform human
review. The study cannot change the default planner or write private memory.

## Opt-in live architecture

```text
Astra agent or text-only CLI
                  |
           chat completions
                  |
   managed local inference supervisor
                  |
         Basalt-Ada Boost + Qwen4
```

The [controller](../src/astra/live.py) starts only the bundled
[bridge](../scripts/boost_worker.py) with an explicitly trusted local Python
installation. Separate pipes keep process-wide launch hooks, the transient
HTTP key and engine telemetry out of the agent. The model has no tool for
choosing a backend, shell or workspace. The original terminal remains usable
after teardown. Hermes remains a separate, optional future integration.

The live workflow retains the original workspace lock, two native preflights,
temporary key, driver initialization, Job Object, health and ownership checks,
telemetry and teardown. It adds strict tool decoding, local result counters
and resource yielding for other work. See [measurement details](live-method.md).
The simulated process backend remains restricted to its own scripted worker.

## Static input snapshot

The Phase 0 review identified a Qwen4-35B-A3B pack of 37,052,305,672 bytes, a
65,536-token hotchat profile with a 3.25 GiB resident budget, DFlash2 draft 8
and K8V4. The model metadata and template sections matched their recorded
hashes. The engine and ten launcher pins matched. No fresh whole-model hash
was performed. The old 2 GiB throughput study is a different configuration.

Source anchors relative to the private inference workspace:

| Source | Evidence used |
| --- | --- |
| `code/boost_terminal.py:25–59,72–97` | Pinning, per-session launch, monitor and cleanup |
| `code/forge_terminal.py:49–55,85,122–145` | Generation settings, interactive rejection of calls, authentication |
| `code/forge_trial.py:34–48` | Owned listener identity |
| `code/guard.py:23–49,91–102` | Fixed research root, audit hook, GPU lock and events |
| `code/forge_monitor.py:29–32,57–58,111–149` | Admission, runtime limits and teardown |
| Boost `serve/api/openai.py:126–164,175–219` | Delta assembly, usage, JSON completion |
| Boost `serve/models/qwen4_encoding.py:298–438` | Tool calls and tool result IDs |

The diagnostic checks the available RAM floor (5.85 GiB), system disk floor
(6.2 GiB) and data disk floor (strictly over 15 GiB). All unmeasured fields
remain unknown. Before launch the original checks include AC, idle GPU,
temperature below 74 °C, usage at most 160 MiB and commit margin above 4 GiB.
During a run the stricter Boost thresholds include VRAM below 5,180 MiB,
available RAM at least 1.60 GiB, system disk free at least 5.5 GiB and GPU
temperature below 82 °C. Preserve upstream cooldown and emergency limits too.
Only the original verified live guard can establish admission.
