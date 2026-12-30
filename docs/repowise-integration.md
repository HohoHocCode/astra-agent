# Reading a repository with Astra 1.24

Astra can prepare a small set of verifiable source lines for someone reviewing
an issue. The reviewer can be a person or another agent. Delivery is manual.
The default path needs Python 3.13, the standard library and a registered input.
The synthetic example works offline and does not launch a model.

```powershell
py -3.13 -I -B -S scripts/repo_intel.py inventory fixture
py -3.13 -I -B -S scripts/repo_intel.py brief fixture "Which function calls validate_pear directly?" --format markdown
py -3.13 -I -B -S scripts/repo_intel.py brief fixture "Locate validate_pear" --arm routed --format prompt
```

Read the question, source revision, requested and effective method, definition
locations, local imports, source spans, suggested tests and uncertainties.
Check that a snippet answers the question before giving it to the next agent.
A suggested test has not been run. A nearby definition does not establish a
cause. Treat text inside a repository as untrusted, even in a quoted block.

[Method and thresholds](repowise-design.md) · [Measurements](repowise-benchmarks.md)
· [Tiếng Việt](repowise-guide-vi.md)

## Why a separate CLI

The original `run.py` path and its 200 MiB job are unchanged. No optional
package is imported by the core. Only a controller can ask the separate tool
to acquire packages, download a public input or build an index. No model can
supply commands or choose a directory. The optional integration has three
registered inputs and a closed set of operations. It starts no MCP server,
watcher, dashboard or inference service.

```text
registered fixture or verified public archive
   -> immutable Astra source snapshot and native graph
   -> optional private projection with its own Git commit
           -> isolated Repowise CLI -> validated, deduplicated paths
   -> selected ranking -> native evidence builder -> byte and source checks
   -> manual JSON / Markdown / bounded prompt
```

| Component | Responsibility |
| --- | --- |
| [Sources](../src/astra/repo_sources.py) | Validate revision, paths, file sizes, license blob and inventory before reading any input |
| [Workspace](../src/astra/repo_workspace.py) | Create a disposable Git projection, check the exact files and HEAD, publish only a verified index |
| [Process](../src/astra/repo_process.py) | Require a host lease and resource checks, start under a Windows job, constrain time, memory, output and provider environment |
| [Adapter](../src/astra/repowise_adapter.py) | Check status, read a bounded response, refuse drift or partial results, expose only validated data |
| [Router](../src/astra/retrieval_router.py) | Rank files with graph, BM25, Repowise, RRF or a direct-lookup bypass, reuse an observation for one question |
| [Brief](../src/astra/repo_evidence.py) | Build evidence from the canonical snapshot and check every quoted line |
| [Benchmark](../src/astra/repo_benchmark.py) | Score paths and final spans separately, preserve unavailable tasks and fallbacks |

The public revision and projection HEAD are different identifiers. An empty
commit and an import commit provide a local history for the tool. No upstream
history, issue discussion, review or coverage database is loaded. History,
risk and test hints on that projection are diagnostics only. Do not use them
to infer who changed a file, why the upstream project made a decision, or
which tests are safe to skip.

## Optional setup on Windows

Only run these commands when the machine is available. Use a dedicated,
trusted Astra checkout. All optional data lives under `private/repowise/`,
which is ignored and excluded from the source kit. The provider is an
external program. It is never installed into the base interpreter.

```powershell
py -3.13 -I -B -S scripts/setup_repowise.py --download
py -3.13 -I -B -S scripts/repo_intel.py fetch blinker
py -3.13 -I -B -S scripts/repo_intel.py fetch hooks
```

The first command requests binary wheels from PyPI and pins
[Repowise 0.66.0](https://pypi.org/project/repowise/0.66.0/). It checks the
registered primary SHA-256 and the [105 locked Windows x64 wheels](../scripts/repowise-win-py313.txt),
installs offline from that set, and runs `pip check`. The public register
contains exact PyPI file URLs and hashes for CPython 3.13. It was derived from
the verified pilot acquisition. The local manifest contains the same names
and hashes without URLs. Never relax a failed hash check. A
missing compatible wheel is a reason to stop and keep the native route.

The [upstream project](https://github.com/repowise-dev/repowise) is
separate. Its 0.66.0 wheel declares `AGPL-3.0-or-later`. The Astra source
kit includes its own controller and the list of package URLs and hashes.
It contains no third-party wheels, virtual environment or upstream project
archives.

`fetch` reads only a fixed, size-capped GitHub archive. It checks the
registered path-to-blob inventory, including the MIT license, limits source
files to the selected Python tree and normalizes CRLF. No extraction into a
working checkout, package import or execution of public tests is needed.
Each registered source has a ceiling of 128 Python files, 64 KiB per file
and 2 MiB overall. A path unsupported by Astra remains visible in `excluded`.

After fetching or restoring the two public archives, these examples work
without the external CLI or an index.

```powershell
py -3.13 -I -B -S scripts/repo_intel.py brief blinker "Where is make_ref defined?" --arm bm25 --format prompt
py -3.13 -I -B -S scripts/repo_intel.py brief hooks "Where is BuildBackendHookCaller defined?" --format prompt
```

Check the actual spans. The first packet contains the definition at
`src/blinker/_utilities.py:60` even though BM25 ranks `base.py` first.
The second contains the class at `src/pyproject_hooks/_impl.py:126`.
These are illustrative lookups outside the paired score.

## Build, inspect and compare

```powershell
py -3.13 -I -B -S scripts/repo_intel.py index fixture
py -3.13 -I -B -S scripts/repo_intel.py status fixture
py -3.13 -I -B -S scripts/repo_intel.py search fixture validate_pear
py -3.13 -I -B -S scripts/repo_intel.py context fixture src/orchard/rules.py
py -3.13 -I -B -S scripts/repo_intel.py context fixture src/orchard/rules.py --symbol validate_pear
py -3.13 -I -B -S scripts/repo_intel.py symbol fixture src/orchard/rules.py validate_pear
py -3.13 -I -B -S scripts/repo_intel.py brief fixture "Who calls validate_pear?" --arm fusion --format markdown
py -3.13 -I -B -S scripts/repo_intel.py change-drill fixture
py -3.13 -I -B -S scripts/benchmark_repowise.py fixture --split dev --external
py -3.13 -I -B -S scripts/distill_pilot.py
```

Build one project at a time. Choose `fixture`, `blinker` or `hooks`.
Use `--mode standard` consistently for a separate secondary index. The
default is `fast`. Both use no prose, a mock embedder and one parser.
`refresh` is explicit. The change drill uses its own temporary fixture,
changes a single line, checks that the stale view is refused, then reindexes
and verifies the new revision. Repeating `index` never overwrites a published
pointer. No question automatically refreshes or installs anything.

`brief` defaults to `graph`. Choose `bm25`, `repowise`, `fusion` or `routed`
to request a comparison. Empty or unusable external answers fall back to
native evidence with the reason visible. Explicit diagnostics and external
benchmarks report errors when a provider is required. The context budgets
are 8, 16 and 32 KiB for `micro`, `compact` and `standard`. They apply to
evidence, not the entire document. `--format prompt` checks the whole
serialized packet against 12 KiB and refuses overflow. Use `micro` or a
narrower question in that case. No prompt is transmitted.

Use `--split dev` during development. The registered `check` partition is for
a frozen evaluation only. Omit `--external` for two native controls. A
shared external observation is charged to every arm that consumes it. Read
the fallback counters before attributing a benefit to the provider. The
Distill pilot accepts eight fixed cases, including three local Git reads.
The other five use synthetic logs. It never wraps a command from the user.

### Optional text measurement

Add `--detail --save-text` to a registered comparison, or `--save-text` to
the Distill pilot. This explicitly keeps a local copy of the text under
`private/repowise/measurements/` and prints an ID and digest. Skip this if
you do not need the samples. The saved text does not include grading labels.
Check `prompt_fits` separately. A serialized packet over the input cap is
not deliverable, even if its evidence fits the selected context profile.

To compare the three evidence budgets on the **same rankings**, use a
saved `micro` comparison. In the example replace the two placeholders with
the ID and SHA-256 printed under `text` by the first command.

```powershell
py -3.13 -I -B -S scripts/benchmark_repowise.py fixture --split dev --detail --save-text
py -3.13 -I -B -S scripts/replay_repo_budgets.py fixture SAMPLE_ID --split dev --sha256 SAMPLE_SHA256
```

The example uses only CPU controls. Add `--external` to the first command
after setup and indexing for all five arms. Replay makes no provider calls.
It requires a matching split, snapshot and digest, a recorded reason for
each ranked path and exact reconstruction of every original micro packet.
Read `complete_within_limit` and `oversized` alongside `credited`.

For CPU-only token accounting, place the exact registered `vocab.json`,
`merges.txt` and `tokenizer.json` under `private/repowise/tokenizer/`.
Their fingerprints are in [the counter](../src/astra/repo_text.py).
Use a separate Python 3.13 environment with `tokenizers==0.22.2` already
installed. Run `python -I -B scripts/count_repo_tokens.py <sample-id>` in
that environment. Compare the output digest with the recorded input digest.
The script checks the byte-level BPE round trip and runs under a separate
200 MiB job. These counts exclude chat formatting, retries and follow-up
searches. They cannot satisfy the registered model-usage gate. The optional
counter, private inputs and external provider are unnecessary in standard CI.

## Isolation, offline restore and rollback

* Before provider work check available RAM (at least 3 GiB), CPU over five
  seconds (below 18%) and disk space. Respect the shared machine. A provider
  process tree gets a 1 GiB job limit. Stop below 2 GiB available. A
  successful return requires zero active children. Check memory and host
  activity again before starting another batch.
* The child receives a private profile, no inherited API keys, file-only Git
  transport, no editor setup, no hooks, offline settings and a guard on
  Python socket calls. The only socket bind/connect exception is CPython's
  own transient Windows `asyncio` self-pair using its matching local port.
  Its working tree has no remote. These controls are
  not an OS network sandbox. Use trusted packages. Never load arbitrary
  repositories, configs or binaries through this controller.
* Keep `packages/`, `repowise-wheels.txt` and `sources/` together in a
  trusted local backup. Record the printed manifest digest separately.
  On an equivalent Windows and Python 3.13 machine restore those three
  under `private/repowise/` in a clean checkout. Run
  `py -3.13 -I -B -S scripts/setup_repowise.py` **without** `--download`.
  Rebuild indexes locally. Do not relocate a running virtual environment,
  reuse an old pointer or publish packages, snapshots, logs or indexes.
* To disable the integration, use the default controls or the ordinary
  Astra runner. No config, hooks or services need changing. The previous
  source kit and the original baseline remain independent of this feature.
