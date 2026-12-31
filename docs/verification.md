# Verification record — 2026-12-31

## Phase 1.26 · Numbered evidence and source-checked citations

The [pre-registration](context-v3-design.md) at `4fbe097` precedes the
candidate at `309b5c1`. [Six paired local questions](context-v3-results.md)
gave v3 three fully supported answers and v2 zero under the all-citations
rule. V3 lost two answers on facts. Keep the default Graph and v1.

### Local verification on Windows

- CPython 3.13 ran the complete suite twice at `309b5c1` in the same
  order, with `ResourceWarning` treated as an error. The measured pass
  ran 1,170 tests in 376.370 s, peaked at 149.21 MiB in the 200 MiB job
  and left no children. Direct `run.py test` passed 1,170 in 393.904 s.
  The 19 new tests cover UTF-8 sizes, physical line endings, ambiguity,
  source changes, invalid replies, no implicit dispatch and release errors.
- The [fixture CLI](context-v3-guide-vi.md) resolved `E02` and `E03` to
  `intake.py` 3–4 and `rules.py` 1–2. The preview and request agreed on
  2,013 UTF-8 bytes. Unknown and repeated IDs, oversized input and a
  changed request digest were rejected.
- A second CPU readback checked both rankers with all three methods on 24
  synthetic and 16 public Dev questions. The 12 aggregate rows matched
  and the six previous BM25 v2 inputs were byte-identical. No old Check
  question entered selection or evaluation.
- Three live releases covered 12/12 turns. Rebuilding the 12 requests
  reproduced their wire hashes and 1,452 physical positions. Independent
  scoring and telemetry checks are described in the results. The
  private harness used the same v3 request and verifier as `repo_ask.py`.
  That CLI's actual startup path was tested with a simulated backend.
- The Windows workflow commands for the protocol, agent, doctor, session
  resume, supervised edits, isolated worker, checkout, retrieval, planner,
  memory and storage, self-analysis, sandbox, transfer and routing passed
  on the candidate. The benchmark passed 430 scripted cases. Source-kit
  checks run on the release commit to include the documentation and updated
  file inventory.

The following historical records apply to their own commits.

## Phase 1.25 · Context Builder v2

The [registered study](context-builder-design.md) uses new questions on
two pinned Python projects. `2d2abe9` selected the candidate on Dev and
`be715b9` froze it before a single Check run. The [results](context-builder-results.md)
show a gain in complete BM25 evidence from 6/24 to 14/24. Two paired
losses failed the recommendation rule. Graph and v1 remain the defaults.
The study used no GPU, model invocation, upstream code execution or live
provider query.

### Source and packet checks

* The 101 focused standard-library tests passed at `be715b9`. They cover
  statement boundaries, scoring, stable selection, escaped and multibyte
  budgets, byte-exact reproduction and refusal of altered evidence.
* Independent readback of 976 saved prompts checked packet and evidence
  sizes, digests, rankings, source lines, counts and raw Qwen BPE.
  All 352 optimized public Dev packets matched the earlier implementation.
  The readback peaked at 114.99 MiB in the 200 MiB job. Samples stay private.
* The [CLI examples](context-builder-guide-vi.md) at `8be01f3` verified
  `intake.py` line 4 and `rules.py` line 1 on the Vietnamese fixture,
  `_utilities.py` line 60 in Blinker and `_impl.py` line 126 in
  pyproject-hooks. The prompts used 2,359, 4,685 and 8,510 UTF-8 bytes.
  Markdown, detailed analysis and byte-exact v2 replay all agreed.
  Default and explicit v1 prompt bytes agreed for all three queries.
* `scripts/replay_repo_budgets.py` recovered all 100 archived v1 Dev
  prompts byte for byte before comparing micro, compact and standard
  budgets. These included 60 fixture prompts and 20 for each public
  project. Replay never contacts a provider.

### Local Windows regression checks

At `8be01f3` the two sequential suites ran with CPython 3.13 and
`ResourceWarning` treated as an error.

```powershell
py -3.13 -I -B -S -W error::ResourceWarning scripts/measure.py test
py -3.13 -I -B -S -W error::ResourceWarning run.py test
```

| Entry point | Passed | Seconds | Peak job MiB | Children remaining |
| --- | ---: | ---: | ---: | ---: |
| `scripts/measure.py test` | 1,151/1,151 | 338.912 | 147.53 of 200 | 0 |
| `run.py test` | 1,151/1,151 | 345.930 | unmeasured | unmeasured |

The test names and order agreed. The measured parent working set peaked
at 75.65 MiB. All 430 scripted smoke cases passed separately. Local runs
of the [Windows workflow](../.github/workflows/cpu.yml) also checked
the protocol and agent, cross-process resume, controlled editing, worker,
checkout, planning, storage, analysis, sandbox, generalization, recovery
transfer and route controls. The retrieval command verified 216 comparisons,
selected Graph and met its targets. R05 used four calls and produced
no writes.

A host-level monitor interrupted an earlier measured suite and a separate
experience comparison when available RAM fell below 2 GiB. We excluded
the incomplete runs and restarted each affected step after fresh
admission. None of these checks repeated the 1.25 confirmation.

### Recovery

The source allowlist covers 434 files, including the new guides, study,
scripts and tests. The optional archives, tokenizer tables, model files
and raw runs stay outside Git and the offline package. Use the
[recovery guide](recovery-guide-vi.md) and an independently retained
reference to check the bundle.

## Phase 1.24 · Repository evidence

The [registered comparison](repowise-design.md) starts at `6e754dd`.
At `1e2d145`, `scripts/measure.py retrieval` verified 216 comparisons,
selected Graph, met the targets and left no child processes. Peak job
commit was 19.61 MiB against 200 MiB. The read-only `project investigate`
probe for R05 used four calls, at most 5,798 request bytes and no writes.
These are the existing retrieval controls. See the
[separate pilot](repowise-benchmarks.md) for the new questions.

At `f138dd8` the focused, dependency-free suite passed 82 tests. A separate
PowerShell pipe check recovered the original Vietnamese question from
JSON, Markdown and the bounded prompt while the provider was unavailable.
The prompt took 3,008 UTF-8 bytes including LF. The fallback was labeled
`not_installed`. The structured controls use no external inference.

### Local CPU acceptance

At `6a4753e` the 91 focused tests passed. The measured suite passed
**1,050/1,050** in 339.301 s. Peak job commit was 148.24 MiB against
200 MiB. The parent working set peaked at 72.41 MiB and the job retained
zero children. The direct runner passed the same 1,050 tests in 314.707 s.
Both runs treated `ResourceWarning` as an error.

```powershell
py -3.13 -I -B -S -W error::ResourceWarning scripts/measure.py test
py -3.13 -I -B -S -W error::ResourceWarning run.py test
```

An earlier measured run at `8050a4d` passed 1,040/1,041 tests. Its smoke
assertion reported 395/430 but did not retain the failed IDs. The cause
remains unknown. The assertion now includes the failed IDs and errors,
with the same acceptance criterion. A separate measured smoke run at
`87eddce` passed 430/430 including all 20 retrieval cases S56–S75. Peak
job commit was 130.68 MiB with no remaining children. Both later full
test runs above included the same smoke assertion.

Local checks from the Windows workflow also covered the protocol, agent,
cross-process resume, guarded worker, checkout, rollback and recovery
(`8050a4d`), planning, experience, storage, analysis and the sandbox
(`699104a`), generalization, recovery transfer and routing Dev (`6a4753e`).
These were staged sequentially. The GitHub workflow is a separate check
on the published revision.

### Optional provider checks outside CI

The real Repowise 0.66.0 CLI ran on private projections. Verified operations
were `status`, `search`, `context`, `symbol`, `why`, `risk` and
`impacted-tests`. Early probes exposed schema mismatches and a blocked
Windows event-loop self-pair. The adapter now checks the supported fields
and the offline guard recognizes CPython's private socket pair. Test
suggestions and history describe only the projection. No upstream tests
were executed. The private change drill rejected stale evidence, verified a
fresh revision and cleaned up. No external agent received a brief.

The user-facing Vietnamese question `Hàm nào gọi validate_pear?` produced
a 2,897-byte bounded prompt with `routed`, `used=fusion` and no fallback.
The verified packet included the call inside `accept_pear` and the
definition of `validate_pear`. A direct lookup skipped the CLI. The native
Markdown output also identified the caller. No model was loaded.

When shared resource checks failed, acquisition or setup stopped. One
synthetic Check attempt stopped before it produced an attributable score.
The recorded result comes from the complete rerun. The later change at
`699104a` preserves a fixed operational stop reason without changing
ranking, scoring or the definition of a completed batch.

A fresh offline setup copied just the wheel directory, lock and verified
source archives into a separate clean source tree. It built a new virtual
environment, checked 105 wheel hashes and passed `pip check` in 48.48 s.
The highest setup job peak was 103.25 MiB. Native BM25 then produced
bounded packets for both public sources without rebuilding either index.
The temporary installation was removed. The wheel manifest SHA-256 was
`432e178eaed072fca02fed9171e02fa860c79362afd531761f2d5eec53d157b7`.

### Clean installation and recovery at `6d83ff6`

* A second setup started with an empty private directory and used
  `--download`. All 105 newly downloaded wheels reproduced the offline
  manifest. Setup passed `pip check`, took 55.78 s and peaked at
  103.92 MiB. Both temporary environments were discarded.
* In another empty directory, `fetch blinker` and `fetch hooks` both
  succeeded. Astra verified 6 and 22 Python files plus the licenses and
  reproduced the study snapshots with 6 and 20 eligible Python files.
* The CPU kit passed build, verification, the independent reproduction
  drill with Git and interrupted journal recovery. A separate restore
  without Git on the executable path or Repowise installed matched all
  413 files byte for byte before and after the probes. The three local
  import probes recorded no external requests. The offline doctor
  reported `DEGRADED` for missing Git as expected. Demo and R05 worked.
  Both native briefs worked. Fusion and routed returned Graph evidence
  with the reason `not_installed`. The original `6e754dd` kit matched its
  saved archive, checksum list and restore-script hashes.
* Sizes and modification times at the seven checked configuration
  locations were unchanged. No new Git hook or surviving provider
  process was found. These are local observations with a Python-level
  network guard. They provide no OS-wide network trace.

## Phase 1.22B and 1.23 · Local grading and function proposals

At `b641438`, both Windows commands in the next section passed **959 tests**
with resource warnings promoted to errors. The 200 MiB job took 322.30 s
in the test runner, peaked at 147.16 MiB of committed memory with a 71.12 MiB
parent working set, and left zero child processes. The direct run took
306.39 s in the runner. These counts overlap the focused checks. The
[native record review](live-results.md#resource-cost-of-the-released-runs)
independently matched 74 released sessions and excluded 37 interruptions.

At `dfce74a` the local workflow completed all 19 steps. A separate
restore with Git absent from PATH recovered 383 files byte for byte and
ran the demos, project investigation, replanning and function inventory.
The doctor reported the expected `DEGRADED` status for the missing Git
workflow. The restore probes reported zero external requests.

The [first hosted Windows run](https://github.com/HohoHocCode/astra-agent/actions/runs/52665395684)
failed one test. A local reproduction with an 8.3 alias for TEMP produced
the same premature `missing_asset` result. The fixture now resolves the
temporary root like the actual cache. Both long and short TEMP names
passed the focused check. A separate negative case still rejects an
unresolved path to the very same file. Production checks are unchanged.

The ten additional Aider Python modules have 197 registered test methods.
All upstream examples passed the expected counts in CPython WASI. All ten
starters missed at least one check. The six older revision groups remained
readable after adding the independent confirmation bundle. Regrading 31
released BFCL follow-up predictions reproduced every recorded decision.

The [function study](function-repair.md) exercised six pinned definitions.
The original inputs passed 36/36 checks and the starter copies passed
20/36. The three negative controls cover a function that matches only its
two examples, an extra definition and a changed signature.

An explicit CLI rehearsal with fixed replies and real WASI checks completed
in 178.24 seconds including resource waits. It exercised controls, a first
batch, visible-only feedback, two retry batches, grading and the creation
of five private diffs. The sixth function stayed unchanged. The temporary
root was removed and the six source definitions were unchanged. This was
a controller integration check. It provides no model accuracy measurement.
An earlier attempt reached the feedback command and stopped with an
unspecified CLI error. The rehearsal now reports the error code and waits
for capacity before each grading stage.

```powershell
py -3.13 -I -B -S -X utf8 scripts/self_study.py inspect
py -3.13 -I -B -S -X utf8 tests/test_self_flow.py --with-wasi
```

## Phase 1.22 · Local inference and paired routing

The CPU investigations have two separately frozen designs. The
[original routing comparison](route-results.md) covers 3,456 planning
measurements and 4,096 transfers. The [composition follow-up](route-composition-results.md)
adds 1,536 development and 6,144 confirmation measurements. No live
backend is required. Neither study changes the planner or storage default.

The [live results](live-results.md) concern a specific separate model
installation. The bridge requires ownership and an authenticated
response. It verifies counts, trim and release before admitting a session
for scoring. Incomplete runs are still reported as operational failures.
The [public pilot](public-pilots.md) uses a pinned BFCL evaluator and an
adapted CPython WASI comparison. Host tests use no generated programs.
The model, guest artifacts, raw predictions and telemetry remain outside
the source package.

Two sequential local runs on Windows with CPython 3.13 passed the same
930 tests after the action checklist and native telemetry audit were
added. The first ran in a 200 MiB Windows job, with 70.07 MiB peak parent
working set, 145.04 MiB peak job commit and zero remaining processes.
The second used the direct runner. Both promoted resource warnings to
errors and disabled site packages and bytecode writes.

```powershell
py -3.13 -I -B -S -W error::ResourceWarning scripts/measure.py test
py -3.13 -I -B -S -W error::ResourceWarning run.py test
```

These unit and integration tests exercise the controller with synthetic
backends. Live correctness is evaluated separately. The public asset check
verified all seven input bundles and passed 6 simple, 12 selection and
8 dotted-name grader controls. The live audit joins released requests
to the original native sensor files and does not run the model.

### CPU cross-check on WSL2

Ubuntu 24.04 with its existing CPython 3.12.3 ran `run.py demo`,
`run.py agent` and the two Dev routing commands from the same checkout.
The protocol round trip and JSON/SSE agreement passed. The scripted
investigation finished in five steps, with no model loaded. Compared to
native Windows CPython 3.13, all returned fields agreed across the 1,728
planning and 2,048 memory probes after removing only `ns`, `store_ns`
and `write_ns`. These are aggregates over common inputs. They provide a
portability check, not extra independent test cases or a speed comparison.

In Ubuntu, 43 focused tests passed from the following modules.

```bash
python3 -I -B -S -W error::ResourceWarning -c '
import sys, unittest
sys.path.insert(0, "src")
modules = ("live_study", "route_binding", "feedback", "public_pilot",
           "public_pair", "live_audit", "live_cli")
suite = unittest.TestSuite(
    unittest.defaultTestLoader.discover("tests", pattern="test_" + k + ".py")
    for k in modules
)
sys.exit(not unittest.TextTestRunner().run(suite).wasSuccessful())
'
```

Windows jobs, the complete CPU suite, recovery and native GPU supervision
were outside this Linux check. WSL and Boost ran at different times.

## Phase 1.21 · Independent R01 transfer

Sequential measurements on Windows with CPython 3.13.1 and a 200 MiB
job cap. The 90 new tests exercise Dev structure, the independent grader,
failure classification, intervention accounting, integrity checks,
reliability drills and smoke integration. The [study](recovery-transfer-results.md)
returned LIMITED_GENERALIZATION. The ordinary planner remains unchanged.

| Command | Result | Parent peak working set | Peak job commit | Remaining children |
| --- | --- | ---: | ---: | ---: |
| `scripts/measure.py test` | 834 passed in 299.715 s | 63.24 MiB | 143.54 MiB | 0 |
| `run.py test` under a supervising job | 834 passed in 246.803 s | Unmeasured | 155.39 MiB | 0 |
| `scripts/measure.py bench` | 430/430 scripted checks | 51.62 MiB | 128.42 MiB | 0 |
| `scripts/measure.py recovery-transfer-overview` | 48 projects and five arms | 28.14 MiB | 18.24 MiB | 0 |
| `scripts/measure.py recovery-transfer-preflight` | Pinned inputs verified | 28.06 MiB | 18.19 MiB | 0 |
| `scripts/measure.py recovery-transfer-preview` | 30 registered batches | 28.21 MiB | 18.58 MiB | 0 |
| `scripts/measure.py recovery-transfer-coverage` | 480 Dev trials and 48 replays | 31.84 MiB | 38.36 MiB | 0 |
| `scripts/measure.py recovery-transfer-compare` | 480 Dev trials and 48 replays | 31.67 MiB | 37.82 MiB | 0 |
| `scripts/measure.py recovery-transfer-failures` | 480 Dev trials and 48 replays | 31.56 MiB | 37.40 MiB | 0 |
| `scripts/measure.py recovery-transfer-reliability` | 24/24 separate fault drills | 33.05 MiB | 21.25 MiB | 0 |
| `scripts/measure.py recovery-transfer-evaluate` | 1,440 trials and 144 baseline replays | 33.52 MiB | 40.18 MiB | 0 |

The full Markdown report reproduced all twelve score rows and the same
verdict. An output-only change kept the head-to-head summary readable in
the Windows console. The RAM guard paused a rerun until headroom returned.
All 48 source snapshots had distinct structural signatures. The host
verified all 53 accepted paths, matched both execution orders, compared
each Adaptive trial in the first order with the original public report,
and checked rollback and cleanup.

Retrieval, planning, memory, storage, lifecycle, analysis and the X, Y
and Z experiments ran again. The frozen Z result retained five Check
gains at twelve calls. The agent, protocol demo, resume across processes,
repair and rollback checks used disposable data. Ten runtime cycles left
no workers. No owner memory directory was created. No model or external
benchmark ran.

## Phase 1.20 · Adaptive recovery and branch selection

Windows, CPython 3.13.1 and a 200 MiB Windows Job limit. All local
workloads ran sequentially. The 90 additional tests cover instrumentation,
recovery choices, evidence invalidation, experiment boundaries, pairing,
fault drills and the extended smoke suite. The [result](recovery-results.md)
is limited to synthetic projects. R01 remains experimental.

| Command | Result | Parent peak working set | Peak job commit | Remaining children |
| --- | --- | ---: | ---: | ---: |
| `scripts/measure.py test` | 744 passed in 217.871 s | 63.66 MiB | 142.08 MiB | 0 |
| `run.py test` under a supervising job | 744 passed in 223.087 s | Unmeasured | 153.51 MiB | 0 |
| `scripts/measure.py bench` | 380/380 scripted checks | 49.80 MiB | 129.36 MiB | 0 |
| `scripts/measure.py search-recovery-overview` | 32 projects and five arms | 27.90 MiB | 18.39 MiB | 0 |
| `scripts/measure.py search-recovery-preflight` | Pinned inputs available | 28.14 MiB | 18.07 MiB | 0 |
| `scripts/measure.py search-recovery-diagnose` | Z01 attempt limit with seven calls left | 28.96 MiB | 33.79 MiB | 0 |
| `scripts/measure.py search-recovery-frontier` | Z01 two competing choices | 29.00 MiB | 32.89 MiB | 0 |
| `scripts/measure.py search-recovery-simulate` | Z01 projected attempt limit | 29.02 MiB | 33.13 MiB | 0 |
| `scripts/measure.py search-recovery-compare` | 480 Dev trials and 48 replays | 31.72 MiB | 38.29 MiB | 0 |
| `scripts/measure.py search-recovery-reliability` | 20/20 separate fault drills | 32.50 MiB | 20.63 MiB | 0 |
| `scripts/measure.py search-recovery-evaluate` | 960 timed trials and 96 replays | 34.20 MiB | 43.44 MiB | 0 |

The second full run through `report --format markdown` reproduced all
six rows and the RECOVERY_SUPPORTED verdict. Attempting single-case
diagnosis of a Check key returned INVALID_EXPERIMENT with a nonzero exit.
The post-run audit found 32 unique snapshots and verified the Check
labels against all simple paths up to four definitions in the index.
The two refusal cases were evaluated separately from valid paths.

The earlier retrieval, planning, experience, storage, lifecycle, analysis,
sandbox and transfer checks ran again. The frozen Y comparison retained
STRESS_ONLY, with four gains on seeded history and zero on learned history.
The agent, protocol demo, cross-process resume, repair, rollback and
runtime checks used disposable inputs. No private memory directory was
created. No live model or external benchmark ran.

## Phase 1.19 · Independent evaluation of X01

Local runs on Windows with CPython 3.13.1, sequential measurements and a
200 MiB job limit. The [full results](generalization-results.md) distinguish
fault handling from benefit on naturally learned routes.

| Command | Result | Parent peak working set | Peak job commit | Remaining children |
| --- | --- | ---: | ---: | ---: |
| `scripts/measure.py test` | 654 passed in 226.569 s | 61.33 MiB | 141.99 MiB | 0 |
| `run.py test` under a supervising job | 654 passed in 193.613 s | Unmeasured | 154.17 MiB | 0 |
| `scripts/measure.py bench` | 330/330 scripted checks | 49.55 MiB | 129.40 MiB | 0 |
| `scripts/measure.py generalization-overview` | 32 projects and six policies | 27.80 MiB | 18.23 MiB | 0 |
| `scripts/measure.py generalization-preflight` | Registered sources checked | 27.68 MiB | 17.94 MiB | 0 |
| `scripts/measure.py generalization-preview` | 1,536 scheduled | 27.80 MiB | 17.87 MiB | 0 |
| `scripts/measure.py generalization-history` | 16 cold tasks, three route lessons | 30.07 MiB | 18.88 MiB | 0 |
| `scripts/measure.py generalization-reliability` | 18/18 fault drills | 33.52 MiB | 21.19 MiB | 0 |
| `scripts/measure.py generalization-ablation` | 768 primary and 64 masked | 35.37 MiB | 45.04 MiB | 0 |
| `scripts/measure.py generalization-evaluate` | 1,536 primary and 104 masked | 36.62 MiB | 46.64 MiB | 0 |

The 83 added tests cover the split, learning provenance, single-edge
policies, independent grading, decision thresholds and failure handling.
The Markdown report independently reran the full grid and returned
STRESS_ONLY. The candidate remained experimental.

The first X regression run stopped when a shared grader file changed
during execution. That run was discarded. Repeating with stable sources
and then with the strengthened read audit reproduced the earlier 512
primary investigations, 72 masks, four gains and zero losses. The Y
audit rejects mismatched hint targets, incomplete live evidence and
invalid masked timings.

The remaining checks included retrieval, planning, experience, storage,
lifecycle, self-analysis, agent and protocol demos, session resume across
processes, checkout repair and rollback. Ten runtime cycles left zero
workers. Live launch remained blocked on available RAM. The check suite
did not require a live backend or an external dataset.

## Phase 1.18 · Testing a proposed improvement

Sequential Windows runs with CPython 3.13.1 and a 200 MiB committed-memory
job limit. The [experiment report](sandbox-results.md) separates A09
reproduction, X check results, controls and resource costs.

| Command | Result | Parent peak working set | Peak job commit | Remaining children |
| --- | --- | ---: | ---: | ---: |
| `scripts/measure.py test` | 571 passed in 240.546 s | 58.58 MiB | 138.39 MiB | 0 |
| `run.py test` under a supervising job | 571 passed in 247.353 s | Unmeasured | 152.81 MiB | 0 |
| `scripts/measure.py bench` | 285/285 scripted checks | 48.01 MiB | 127.64 MiB | 0 |
| `scripts/measure.py sandbox-list` | One registration | 27.79 MiB | 18.13 MiB | 0 |
| `scripts/measure.py sandbox-preflight` | Three origins, 31 pinned modules | 29.33 MiB | 18.00 MiB | 0 |
| `scripts/measure.py sandbox-preview` | 512 planned primary runs | 29.12 MiB | 17.73 MiB | 0 |
| `scripts/measure.py sandbox-recovery` | 15/15 fault drills | 34.88 MiB | 40.45 MiB | 0 |
| `scripts/measure.py sandbox-run` | 3/3 reproduced | 31.53 MiB | 37.69 MiB | 0 |
| `scripts/measure.py sandbox-evaluate` | 512 primary runs and 72 masks | 43.53 MiB | 50.25 MiB | 0 |

The Markdown report recomputed the check result. Agent and protocol
demos, independent session resume, supervisor, runtime, coding and
multi-file recovery passed. Ten runtime cycles left zero workers.
The local dry-run doctor kept live launch blocked on available RAM.

The suite added 84 tests. Its first full run exposed one pre-existing
loopback fixture race. Delaying the request body by 45 ms produced a
transport error in 9/9 attempts when the test handler responded immediately.
Routing the same invalid content type through the normal request reader
produced the expected `content_type` error in 9/9. The test now overrides
only reply generation. The client and original assertion are unchanged.
All 13 session tests passed in isolation.

The previous CPU comparisons ran sequentially, covering retrieval (216),
planning (144), memory (384), experience (640), paired comparison (400),
workload (1,600), storage workload (5,120), lifecycle (1,280 plus 176 masks)
and self-analysis (1,536 plus 400 controls). Storage parity held. The
in-memory session met its time target and the persistent session missed
its target. No model, external task set or personal experience was used.

## Phase 1.17 · Self-analysis and experiment drafts

Windows CPython 3.13.1. Local checks ran sequentially. See the
[diagnosis results](self-analysis-results.md) for the registered gate
counts, baselines, transfer evidence and the A14 development correction.

| Command | Result | Peak parent working set | Peak job commit | Remaining children |
| --- | --- | ---: | ---: | ---: |
| `scripts/measure.py test` | 487 passed in 262.056 s | 56.72 MiB | 137.54 MiB | 0 |
| `run.py test` under a supervising job | 487 passed in 307.044 s | Unmeasured | 151.00 MiB | 0 |
| `scripts/measure.py bench` | 245/245 scripted checks | 47.46 MiB | 127.96 MiB | 0 |
| `scripts/measure.py analysis-overview` | 16 development dossiers | 30.46 MiB | 19.25 MiB | 0 |
| `scripts/measure.py analysis-patterns` | 576 primary investigations | 30.32 MiB | 19.07 MiB | 0 |
| `scripts/measure.py analysis-causes` | 576 primary investigations | 30.58 MiB | 19.41 MiB | 0 |
| `scripts/measure.py analysis-proposals` | 22 drafts on development | 30.40 MiB | 19.35 MiB | 0 |
| `scripts/measure.py analysis-experiments` | Review-only designs | 30.42 MiB | 19.14 MiB | 0 |
| `scripts/measure.py analysis-evaluate` | 1,536 primary and 400 control runs | 30.73 MiB | 19.14 MiB | 0 |

The 62 new tests include independent source counting, mismatched controls,
proposal validation, withheld evidence and refusal handling. The CLI also
rendered the A09 Markdown example. No draft was executed.

Regression checks covered retrieval (216), planning (144), memory (384),
selector (640), paired comparison (400), workload (1,600), profiling (320),
storage scaling, session, selective admission and 13 reliability drills.
In 5,120 storage probes, parity and cleanup passed. The RAM session met
the timing targets and retained disk missed the joint target. The lifecycle
grid reproduced 1,280 primary and 176 masked investigations and the
five retention projections passed the candidate gates.

The protocol, agent, cross-process resume, supervisor, runtime and editing
demos passed, including rollback and recovery. Ten runtime cycles left
zero workers. Live launch stayed blocked. These measurements cover the
scripted CPU workflow only.

## Phase 1.16 · Experience quality and retention

Local Windows CPython 3.13.1. All checks ran sequentially with no engine,
new dependency, model score or use of owner memory. The [registered study](lifecycle-benchmark.md)
and [results](lifecycle-results.md) separate the 1,280 primary investigations
from the 176 matched control runs.

| Command | Result | Peak parent working set | Peak job commit | Remaining children |
| --- | --- | ---: | ---: | ---: |
| `scripts/measure.py test` | 425 passed in 243.699 s | 56.20 MiB | 136.39 MiB | 0 |
| `run.py test` under a supervising job | 425 passed in 214.368 s | Unmeasured | 149.23 MiB | 0 |
| `scripts/measure.py bench` | 210/210 scripted checks | 47.75 MiB | 128.20 MiB | 0 |
| `scripts/measure.py quality` | 32 development histories | 31.36 MiB | 19.62 MiB | 0 |
| `scripts/measure.py lifecycle` | 32 paired reviews | 31.03 MiB | 19.28 MiB | 0 |
| `scripts/measure.py timeline` | Four observations per history | 31.07 MiB | 19.44 MiB | 0 |
| `scripts/measure.py retention` | Five projections, five rotations | 30.89 MiB | 19.56 MiB | 0 |
| `scripts/measure.py quality-evaluate` | Both partitions met the gates | 31.60 MiB | 20.09 MiB | 0 |

The 51 new tests cover attribution, retention and lifecycle. The old
comparison grids ran again with 216 retrieval, 144 planning, 384 memory
and 640 selector investigations. The 400 comparisons, 1,600 workload
probes, 320 development profiles, storage scaling, session, selective
admission and 13 storage reliability checks passed. Across 5,120 storage
probes the RAM arm still met its timing targets. Retained disk missed the
joint timing gate. Parity and cleanup passed for both.

The agent and protocol demos passed. A second process restored two calls
and made three more. The calculator repair, supervisor, multi-file demo,
rollback, recovery and ten runtime cycles passed with zero workers left.
The doctor kept live launch disabled. No external model benchmark ran.

## Phase 1.15 · Experience storage

Windows CPython 3.13.1. All local checks ran sequentially. Instrumented
rows use a Windows job capped at 200 MiB. No real model or external
benchmark participated.

| Command | Result | Peak parent working set | Peak job commit | Remaining children |
| --- | --- | ---: | ---: | ---: |
| `run.py test` under a supervising job after path fix | 374 passed in 216.215 s | Unmeasured | 150.14 MiB | 0 |
| `scripts/measure.py test` before path fix | 372 passed in 186.142 s | 59.57 MiB | 138.34 MiB | 0 |
| `scripts/measure.py bench` | 180/180 scripted checks | 47.10 MiB | 126.18 MiB | 0 |
| `scripts/measure.py profile` | 320 development investigations | 31.52 MiB | 34.59 MiB | 0 |
| `scripts/measure.py storage` | 5 levels, 5 reads and 5 writes per level | 30.50 MiB | 18.94 MiB | 0 |
| `scripts/measure.py storage-reliability` | 13/13 drills, zero managed handles left | 30.09 MiB | 30.12 MiB | 0 |
| `scripts/measure.py selective` | 8 vs 4 writes, same strategy effects | 28.75 MiB | 17.30 MiB | 0 |
| `scripts/measure.py storage-workload` | 5,120 check probes with parity and cleanup | 33.43 MiB | 21.40 MiB | 0 |

- The first Windows CI run at `7c89f4e` failed during temporary session
  validation. Different spellings of one directory reproduced the
  failure locally. Normalize temporary roots before timing and compare
  resolved directories when their spellings differ. Two regressions
  verify both a valid alias and rejection of another existing directory.
  The storage timing tables retain the original local measurements.
  The final local job above also includes its supervising process.
- All 57 new tests passed. The [scaling run](memory-performance.md)
  rejected the 1,001st episode on each independent copy. Fault drills
  include interruption during a write and external changes between tasks.
- In the [four-arm comparison](storage-results.md), RAM met all three
  optimization targets at 50% and 75% repeats against ordinary Hybrid.
  Retained disk missed the memory-cost and total-time targets at 75%.
  The paired median never beat Stateless. Timings can vary by host.
- Rechecked 216 retrieval, 144 planning, 384 memory and 640 selector
  combinations. The 400 warm timing probes and 1,600 original session
  probes also ran. On eight independent warm routes Hybrid still used
  39 calls and two revisions for eight correct results.
- Direct checks covered the agent, protocol demo, checkpoint resume,
  supervisor, controlled repair, rollback, project and planning CLI,
  recovery and ten worker cycles with no workers left. Live launch
  stayed disabled. Owner experience storage remained absent.

## Phase 1.14 · Adaptive experience selection

Local Windows CPython 3.13.1, sequential CPU jobs. Each instrumented
command ran under a 200 MiB job limit. No model or external dataset
participated. These results cover only the registered workflows.

| Command | Result | Peak parent working set | Peak job commit | Remaining children |
| --- | --- | ---: | ---: | ---: |
| `run.py test` | 317 passed in 213.193 s | Unmeasured | Unmeasured | Unmeasured |
| `scripts/measure.py test` | 317 passed in 241.581 s | 55.31 MiB | 134.86 MiB | 0 |
| `scripts/measure.py bench` | 150/150 scripted checks | 46.23 MiB | 125.83 MiB | 0 |
| `scripts/measure.py experience` | 640 cells after E30 regrade | 32.29 MiB | 20.04 MiB | 0 |
| `scripts/measure.py compare` | 400 warm timing probes | 31.62 MiB | 19.64 MiB | 0 |
| `scripts/measure.py workload` | 1,600 session probes | 31.70 MiB | 19.70 MiB | 0 |

- All 46 focused tests passed. The first grid exposed one incorrect E30
  answer label. An independent AST test now checks all 32 unique paths.
  The [erratum](experience-benchmark.md#erratum-after-the-first-check-run)
  and evaluator preserve the four original flags. The corrected run
  recorded zero false completions, invalid uses or paired Hybrid losses.
- On eight warm check routes Hybrid reduced calls from 51 to 39 and
  revisions from eight to two. No unnecessary control lookups. Read
  [the results](experience-results.md) alongside [the cost study](experience-cost-analysis.md).
  We did not observe a whole-session elapsed-time advantage.
- Reran 216 retrieval, 144 planning and 384 memory comparisons. Graph
  retained 100% Recall@5 and 43.75% Precision@5. At 12 calls Adaptive
  recovered four cases. Warm general used 112 calls for 24 correct
  outcomes. The four principal grids total 1,384 combinations. Timing
  repetitions and smoke checks are separate.
- Protocol and agent demos, checkpoint resume across processes, editing,
  supervisor, project and planner CLI checks, rollback and recovery passed.
  Ten worker cycles left zero workers. Live launch stayed disabled.
  The owner memory directory remained absent through the experiments.

## Phase 1.13 · Experience memory

Windows CPython 3.13.1 with SQLite 3.45.3. All local jobs ran sequentially.
Instrumented jobs used a 200 MiB commit limit. No model was loaded.

| Command | Result | Peak parent working set | Peak job commit | Remaining children |
| --- | --- | ---: | ---: | ---: |
| `run.py test` | 271 passed in 158.886 s | Unmeasured | Unmeasured | Unmeasured |
| `scripts/measure.py test` | 271 passed in 166.553 s | 53.38 MiB | 134.54 MiB | 0 |
| `scripts/measure.py bench` | 125/125 scripted checks | 46.75 MiB | 125.91 MiB | 0 |
| `scripts/measure.py memory` | 384 comparisons | 42.37 MiB | 30.45 MiB | 0 |

- The [experience comparison](memory-results.md) met its registered gates.
  In the warm 12-call condition, all 11 general suggestions matched their
  expected action class. All 11 were applied. The stateless control used
  fewer calls across the whole workload.
- All 48 focused tests passed. S120 interrupted a real child in a write
  transaction. S121 checked a temporary backup round trip. S124 reused a
  learned preference across processes. S125 kept the same verified chain
  and reduced calls from six to four with zero revisions.
- Rechecked 216 retrieval and 144 planning combinations. Graph retained
  100% Recall@5 and 43.75% Precision@5 on answerable retrieval tasks.
  At 12 calls Adaptive recovered four cases with zero false completions.
- Direct checks covered the agent and protocol demos, session resume,
  supervisor, worker repair and ten cycles with zero remaining workers.
  The checkout demo, rollback, recovery, project inspection, plan diagrams,
  budget stop and unsafe-task refusal passed. Live launch stayed disabled.
- The local evaluation and smoke runs left the owner memory path absent.
  This evidence covers only the scripted CPU workflows.

## Phase 1.12 · Sequential planning and verification

Local Windows measurements on CPython 3.13.1. Instrumented rows used
separate jobs with a 200 MiB commit limit.

| Command | Result | Peak parent working set | Peak job commit | Remaining children |
| --- | --- | ---: | ---: | ---: |
| `run.py test` | 223 passed in 161.218 s | Unmeasured | Unmeasured | Unmeasured |
| `scripts/measure.py test` | 223 passed in 133.840 s | 51.66 MiB | 132.06 MiB | 0 |
| `scripts/measure.py bench` | 100/100 scripted checks | 44.71 MiB | 124.58 MiB | 0 |
| `scripts/measure.py planning` | 144 combinations, each run twice | 33.56 MiB | 23.98 MiB | 0 |

- Rechecked all 216 retrieval combinations. The selected Graph configuration
  retained 100% Recall@5 and 43.75% Precision@5 over the answerable tasks.
- Verified CLI creation, validation, initial and executed diagrams and the
  four-call default. Static P13 and unsafe P24 both returned exit code 1
  with the expected reason. Adaptive P13 completed. The prior agent,
  checkpoint, editing, supervisor and runtime checks passed, including
  ten cycles with zero remaining workers.
- S96 refused a write request before dispatch. S98 caught changed snapshot
  identity. S100 made seven calls and preserved three source records through
  one revision. Its peak serialized request was 7,671 bytes.
- The [planning evaluation](planning-evaluation.md) recorded zero false
  completions. Adaptive solved 20 of 20 answerable tasks at twelve calls,
  including four recoveries. Fixed did better at four calls. Both solved
  six of six answerable tasks on the separate ticket project at twelve calls.
  See [timings and limitations](planning-results.md).

All results concern registered synthetic inputs, deterministic control flow
and static source relationships. No live inference or external grading ran.

## Phase 1.11 · Read-only repository investigation

Separate sequential runs on Windows with CPython 3.13.1. Each measured job
had a 200 MiB commit limit. The first two columns describe command output.

| Command | Result | Peak parent working set | Peak job commit | Remaining children |
| --- | --- | ---: | ---: | ---: |
| `run.py test` | 179 passed in 159.778 s | Unmeasured | Unmeasured | Unmeasured |
| `scripts/measure.py test` | 179 passed in 134.644 s | 49.80 MiB | 131.05 MiB | 0 |
| `scripts/measure.py bench` | 75/75 scripted checks | 43.73 MiB | 124.45 MiB | 0 |
| `scripts/measure.py retrieval` | 216 comparisons | 28.79 MiB | 19.12 MiB | 0 |

- S68–S70 retained 5,118, 15,352 and 25,586 bytes of evidence under
  three ceilings. A request at exactly 65,536 bytes reached a test backend.
  One extra byte stopped dispatch. A separate control verified that a file
  hit with an incomplete definition scores zero for that span.
- S75 investigated R05 on a 128-file Python snapshot, taking five turns
  and four read-only calls. The peak serialized request was 5,798 bytes.
  Source citations occupied part of the 1,635-byte evidence list. The input
  digest remained unchanged.
- Graph reached 100% Recall@5 and 43.75% Precision@5 across 16 answerable
  tasks. Both unsupported tasks produced no hits. See [measurements and
  limitations](retrieval-results.md) and [the evaluation protocol](retrieval-evaluation.md).
  These are scripted CPU checks on generated projects. No live model,
  personal repository or external benchmark was evaluated.

## Phase 1.10 · Source recovery and interrupted rollback

Local measurements on Windows with CPython 3.13.1 and Git for Windows.
Each row is a separate run. The two measured jobs had a 200 MiB commit limit.

| Command | Result | Peak parent working set | Peak job commit | Remaining children |
| --- | --- | ---: | ---: | ---: |
| `run.py test` | 149 passed in 97.693 s | Unmeasured | Unmeasured | Unmeasured |
| `scripts/measure.py test` | 149 passed in 101.510 s | 47.14 MiB | 128.48 MiB | 0 |
| `scripts/measure.py bench` | 55/55 scripted checks | 42.73 MiB | 124.37 MiB | 0 |

- `doctor offline` reported `READY`. The separate inference diagnostic
  still blocked live launch. The scripted agent, JSON/SSE demo, session
  resume (two restored steps and three new ones), calculator, supervisor,
  project inspection and all three multi-file paths passed. Ten runtime
  cycles left zero workers.
- S55 restored 74 files and checked four workflows with local imports in
  the standalone process. Negative controls included a damaged archive,
  missing entries, a future schema, an occupied destination and a damaged
  journal. The package cases use a test revision. A separate manual
  `offline drill` with edited documentation stopped at `uncommitted_source`.
- `recovery demo` observed process exits 61 after two changes and 62 after
  one undo. A new process wrote the remaining file. Another invocation
  wrote zero files. The final status check was `CLEAN`.

The [Windows workflow](../.github/workflows/cpu.yml) also builds and verifies
the checked-out commit and compares two fresh builds before restoring one.
See [the workflow runs](https://github.com/HohoHocCode/astra-agent/actions/workflows/cpu.yml)
for per-commit results. [Network observations](reproducibility.md) are limited
to the instrumented Python probes. No physical power interruption, clean OS
installation, model quality or external benchmark was measured.

## Phase 1.9 · Checkout group edits

Measured locally on Windows with CPython 3.13.1. Each row is a separate
sequential invocation. The wrapper sets a 200 MiB job limit.

| Command | Result | Peak parent working set | Peak job commit | Remaining children |
| --- | --- | ---: | ---: | ---: |
| `run.py test` | 129 tests passed in 85.594 s | Unmeasured | Unmeasured | Unmeasured |
| `scripts/measure.py test` | 129 passed in 73.003 s | 36.40 MiB | 95.21 MiB | 0 |
| `scripts/measure.py bench` | 40/40 scripted checks | 31.18 MiB | 90.79 MiB | 0 |

The previous instrumented suite recorded 93.99 MiB of job commit. The
1.22 MiB difference is a comparison of single observations with different
test counts. It cannot establish a stable memory cost per feature.

| Check | Evidence |
| --- | --- |
| Dependency analysis | Pricing definition at line 3, invoice call at line 4, three affected test files |
| Omission controls | All five cases omitting a required file across the two objectives failed grading |
| S40 | 19 turns, 18 dispatches, 13,313-byte peak request. The baseline passed 8/15 checks. The repair passed 15/15 including four syntax checks. |
| S35 and S39 | Incorrect minimum price passed all integration checks but failed the free-item regression. Restored invoice then pricing. A new patch passed 13/13 after 8/13 and 12/13. |
| S36–S38 | Injected second-file failure, stale original and actual worker exit 17 all handled with the required disk checks |
| Negative controls | Refused modified proposal, replay, unapproved targets, hard links, malformed results, incomplete evidence and unconfirmed rollback. A deliberately wrong smoke grade produced 39/40. |
| Regression paths | Previous demos, launch-disabled doctor, session resume and all four process commands passed. Ten serial worker cycles left zero workers. |

The 40 cases mix direct registry checks, simulations and scripted agent
workflows. No LLM, GPU inference or public benchmark was involved.
See [case definitions](evaluation.md) and [Windows commands](START_VI.md).

## Phase 1.8 · Independent CPU worker on Windows

CPython 3.13.1 and Git for Windows 2.51.0. Each row reports a separate
sequential local command. The instrumented commands used a 200 MiB job limit.

| Command | Result | Peak parent working set | Peak job commit | Remaining children |
| --- | --- | ---: | ---: | ---: |
| `run.py test` | 107 passed in 44.002 s | Unmeasured | Unmeasured | Unmeasured |
| `scripts/measure.py test` | 107 passed in 53.615 s | 34.85 MiB | 93.99 MiB | 0 |
| `scripts/measure.py bench` | 25/25 scripted cases | 30.50 MiB | 90.32 MiB | 0 |
| `scripts/measure.py reliability` | Ten normal exits with verified cleanup | 29.92 MiB | 35.23 MiB | 0 |

In the reliability run, spawning and delivering the startup packet took
5.53–18.11 ms. Readiness took 363.66–443.22 ms including spawn. Shutdown
took 41.24–66.30 ms. All ten exit codes were zero. The worker job alone
peaked at 17.51 MiB across those cycles. Timings include a scripted Python
server and local HTTP checks. They cannot predict model startup or throughput.

| Scenario | Evidence |
| --- | --- |
| CLI integration | Checked runtime identity, four Git calls, a 2/4 to 4/4 repair, session resume across processes, the original demos and launch-disabled doctor |
| Negative controls | Rejected concurrent sessions, an unowned listener, failed job assignment, wrong model and absent auth enforcement. The ownership, model and missing-auth faults were injected. |
| Recovery | Controlled worker exit 17 triggered a single read-only restart. A second crash stopped the run. Truncated SSE dispatched nothing. Cancellation after a real edit rolled back once. |
| Cleanup | Timed out a stalled process, exercised a Python interrupt and abrupt parent exit, then verified release. Missing cleanup evidence prevented recovery. |
| Regression found | A hidden console added a Windows console host. The detached worker with explicit pipes passed the one-active-process assertion. |

See [measurement details](runtime.md), the [case definitions](evaluation.md)
and the [external benchmark review](benchmark-selection.md). No public
benchmark ran and no real model was loaded.

## Phase 1.7 · Controlled editing and supervisor simulation

Windows, CPython 3.13.1 and Git for Windows 2.51.0. Tests ran sequentially.

| Check | Observed result |
| --- | --- |
| Standard CLI test run | 91 passed in 16.540 s |
| Separate instrumented run | 91 passed in 12.301 s with resource warnings treated as errors |
| Python peak working set | 34.04 MiB for the instrumented parent process |
| Windows Job Object peak commit | 93.39 MiB for the job including child processes |
| Coding demo | Seven turns, six dispatches, 2/4 then 4/4 passing checks, verified bytes and removed fixture |
| Recovery | A multiplication edit passed 1/4 checks and triggered one rollback before teardown. A simulated timeout, inconsistent child exit and interruption also exercised recovery. |
| Smoke cases | 15/15 across six read-only, five coding and four simulated lifecycle cases. Injecting one grader failure produced 14/15. |
| Existing workflows | Verified agent, demo, launch-disabled doctor and separate-process session start, list and resume with two restored and three new steps |

The memory observations come from the same instrumented test run. Process
working set and job commit measure different things and should not be added.
The job covered the test harness and its descendants. It excluded the invoking
shell and unrelated applications. There was no model inference or GPU benchmark.
Use the [Windows guide](START_VI.md) to reproduce the functional checks.

## Phase 1.6 · Checkpoint, context and smoke tests

| Check | Observation |
| --- | --- |
| Windows, Python 3.13.1 | 71 sequential tests passed in 15.533 s during one instrumented run |
| Python process | 33.73 MiB peak working set |
| Windows Job Object | 93.31 MiB peak committed memory including Git children |
| Cross-process restore | Two completed turns restored and three new turns verified. Test instrumentation observed only the remaining two dispatches. |
| Context example | 665 bytes before compaction and 542 after for tool outputs in one resumed fixture. The largest serialized request was 2,959 bytes. |
| Scripted CPU smoke | Six of six fixture contracts passed. No model was loaded. |
| Negative controls | Rejected missing evidence, incorrect answers, wrong permission outcomes, bad edit proposals, corrupted checkpoints and oversized context. An injected failure produced 5 passes out of 6 attempts. |

Use the [session guide](START_VI.md) and [evaluation protocol](evaluation.md)
for reproduction. The [Windows workflow](https://github.com/HohoHocCode/astra-agent/actions/workflows/cpu.yml)
runs tests, CLI checks, separate-process resume and smoke checks sequentially.
The memory measurements above were taken locally. The byte example is a single
measurement of serialized data, with no inference speed or token claim.

## Phase 1.5 · Agent, tools and fixture

Windows 11, CPython 3.13.1, Git for Windows 2.51.0. No third-party Python
packages or model runtimes were loaded by the harness.

| Check | Observation |
| --- | --- |
| Sequential suite | 55 passed in 5.989 s on one instrumented run |
| Python peak working set | 33.40 MiB from Windows process memory counters |
| Peak committed memory for the job | 92.05 MiB from a temporary Windows Job Object containing the test process and its Git children |
| Agent scenario | Five scripted HTTP completions, four successful real read operations, exact match on worker count and source line |
| Denied request | A scripted request for an ungranted Git tool received an error and recovered using an allowed read |
| Unsupported answers | Wrong answer rejected. Correct answer without the required tool trajectory also rejected. |
| Limits | Tested duplicate IDs, equivalent arguments in a different key order, call and step caps, generated tokens, deadline and tool error budget |
| Isolation | Missing Git and setup failure were exercised. The fixture honors its own temporary directory and leaves adjacent files alone. |

Working set measures resident pages for Python. Job commit measures committed
memory across the job. The two numbers overlap and should not be added. These
are local development observations. They say nothing about the memory needed
to run the model. The normal test command does not install instrumentation.

## Phase 1A · Original protocol baseline

Windows 11, CPython 3.13.1, standard library only.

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

Run the commands in the [quickstart](../README.md#run-the-cpu-harness).
The tests do not require an inference installation or personal files.

## Untested

No Qwen4 inference, model tool selection, Hermes, GPU launch, system-wide
offline isolation, arbitrary command execution, self-repair, external benchmark
or production deployment was tested. The token counters in the demo are synthetic.
No performance comparison with a hosted model can be drawn from these checks.
