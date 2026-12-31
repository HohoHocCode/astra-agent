# Astra

[![CPU checks](https://github.com/HohoHocCode/astra-agent/actions/workflows/cpu.yml/badge.svg)](https://github.com/HohoHocCode/astra-agent/actions/workflows/cpu.yml)

**A local coding agent harness for a 16 GB laptop with 6 GB of VRAM.**
The standard-library CPU runner is reproducible without model weights.
An opt-in Windows bridge connects the same agent loop to a separately
installed Qwen4-35B-A3B via Basalt-Ada Boost. Inference uses an owned
loopback service and needs no commercial model quota.

[Hướng dẫn tiếng Việt](docs/START_VI.md) · [Báo cáo thử nghiệm](docs/live-results-vi.md) · [Architecture](docs/architecture.md) · [Test evidence](docs/verification.md) · [Smoke cases](docs/evaluation.md) · [Roadmap](docs/handoffs/NEXT_STEPS.md)

**Can a local model back up its answers?** [Astra 1.26](docs/context-v3-results.md)
gives each source passage an ID and resolves the model's selections against a
fresh snapshot. On six new questions, Qwen4 Boost returned three fully
supported answers with v3, up from zero with v2 under a strict citation
rule. Factual accuracy fell from five answers to three. V3 stays opt-in.

Preview a question without loading a model or downloading anything.

```powershell
py -3.13 -I -B -S scripts/repo_ask.py fixture "Who calls validate_pear?" --arm bm25 --recover
```

[Check citations offline](docs/context-v3-guide-vi.md) · [Evaluation design](docs/context-v3-design.md)

**Review a repository offline.** [Context Builder v2](docs/context-builder-v2.md)
selects Python statements from the same ranked files within a 12 KiB
prompt. On [24 new questions](docs/context-builder-results.md) from two
public projects, BM25 with v2 delivered all required lines **14 times**,
up from six with v1. It gained ten questions and lost two. The two losses
keep v2 opt-in. This test measures citations before any model sees them.

```powershell
py -3.13 -I -B -S scripts/repo_intel.py brief fixture "Who calls validate_pear?" --arm bm25 --builder v2 --format markdown
```

[Hướng dẫn trích mã](docs/context-builder-guide-vi.md) · [Study design](docs/context-builder-design.md)

**Original workflow.** [Astra 1.24](docs/repowise-integration.md)
prepares a question, source citations, import links and test suggestions for
manual review. Try `py -3.13 -I -B -S scripts/repo_intel.py brief fixture "Who calls validate_pear?" --format markdown`.
Repowise is optional. The [paired study](docs/repowise-benchmarks.md) scores
the exact code excerpts that reach the reviewer. On 11 scorable Check
questions from two public Python projects, BM25 found all required files
in 11 cases but included every required line in three. Graph and fusion
each did so once. Graph remains the default.
[Hướng dẫn đọc mã](docs/repowise-guide-vi.md)

Try the CPU path on Windows with Python 3.13 and Git. No package installation
is required for these commands.

```powershell
py -3.13 -I -B -S run.py agent
py -3.13 -I -B -S run.py routes planning
py -3.13 -I -B -S scripts/route_combo.py dev
```

The first command runs a five-turn scripted investigation. The other two
compare search strategies with independent evidence checks. The
[live study](docs/live-results.md) uses the separately provisioned model.

## What works today

### Can a local model use tools and support its answer?

The [live protocol study](docs/live-method.md) passed **12/12 probes across
21 inference requests**, including forced calls, reversed tool results,
fresh random values and recovery after a tool failure. The read-only agent
answered all five baseline questions correctly. Only **four of five** had
all required source evidence. Adding bounded lookups for imported definitions
supplied the missing evidence on a repeat. That cost five additional
source accesses across the five tasks.

### Does it pass tests beyond the examples?

| First ten tasks in release order | Result | What the grader actually checked |
| --- | ---: | --- |
| BFCL V4 simple Python | 10/10 | Native function names and arguments, upstream AST checker |
| HumanEval+ | 10/10 | Base and additional inputs in isolated CPython WASI guests |
| MBPP+ | 9/10 | All base cases passed, extra inputs exposed a word-boundary bug |

Each row is a small [pilot](docs/public-pilots.md) with one greedy sample
per task. These are not official leaderboard runs. One MBPP solution passed
all three base examples and failed all 36 additional strings with punctuation.
The missing distinction was word boundaries versus whitespace.

### Can a local model recover from a failed implementation?

On five [single-module Python exercises](docs/live-results.md#seeing-tests-and-omitting-a-failed-answer),
the first answers passed 62 of 97 checks but finished **zero of five** modules.
With half of each module's tests in view, retries that kept the previous
answer still finished zero. Replacing it with an omission comment let
the model finish **two of five**. Reversing the test split recovered
the same two modules. Two previously passing unshown checks regressed
on the second split. A [ten-module confirmation](docs/public-pilots.md#running-the-confirmation)
is registered separately.

The [function repair study](docs/function-repair.md) also exercises six
functions from this repository in disposable copies. It checks the decision
to leave working code alone and counts regressions on individual checks.
To inspect the pinned functions without loading a model or a dataset, run
`py -3.13 -I -B -S scripts/self_study.py inspect`. Proposals stay local.

### Can the harness solve more tasks without more inference?

The [CPU routing study](docs/route-results.md) adds a complementary result.
With six source reads per task, preserving a budget for the original path
raised the verified Check count from 37 to 57 of 64 synthetic tasks.
It preserved every original success. Memory based on file paths still lost
six earlier successes when the active provider changed. Defaults stay unchanged.

On [eight new tree shapes](docs/route-composition-results.md), a prior
six-read session helped a later four-read search solve 81/128 repeated tasks
versus 63/128. Changed snapshots got no benefit. A dedicated learning pass
would need 14 repeat sweeps to pay for itself in saved reads.

Start with the [local guide in Vietnamese](docs/local-guide-vi.md),
[public pilot protocol](docs/public-pilots.md) or [CPU study](docs/route-study.md).
The private model installation, data and raw predictions are excluded from Git.

### Does a better retry rule transfer to new code?

R01 helped five projects in the [initial recovery study](docs/recovery-results.md).
We froze the rule and tested it on 48 new synthetic Python projects.
Two groups served different purposes. Mixed included straightforward
tasks and refusals. Stress concentrated on known weaknesses.

| Held-out projects at 12 calls | Adaptive | Shallow | Budget | Index control | R01 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Mixed | 19/24 | 20/24 | 20/24 | 19/24 | **21/24** |
| Stress | 2/8 | 0/8 | 0/8 | 2/8 | **2/8** |

**Limited transfer.** R01 gained two Mixed projects. The predeclared
threshold was three. Across three budgets the rule changed three Mixed
decisions and helped on all three. It never switched on Stress, even
though 14 project and budget pairs met the conditions for a probe.
The default planner stays unchanged.

```powershell
py -3.13 -I -B -S run.py recovery-transfer preview
py -3.13 -I -B -S run.py recovery-transfer compare
```

The comparison uses Dev only. The [full study](docs/recovery-transfer-results.md)
reports 1,440 timed trials and 144 baseline replays. Explore the
[failure analysis](docs/recovery-transfer-failure-analysis.md),
[decision criteria](docs/recovery-transfer-methodology.md) and
[reproduction guide](docs/recovery-generalization.md).

### Can a search fail with seven tool calls left?

Yes. In the example below, the first function has two dead-end children.
Trying both can use up the attempts needed to replace the first function.
R01 projects the cost of that retry and checks two static call edges.
It can then revisit an earlier choice while the budget still permits it.

```mermaid
flowchart LR
    D[First dead end] --> A[Adaptive tries sibling]
    A --> X[Attempt limit after 5 calls]
    D --> B[R01 projects retry cost]
    B --> C[Other start calls target]
    C --> V[Verify both definitions in 6 calls]
```

| Tool budget | Adaptive | Early retry | Index control | R01 |
| --- | ---: | ---: | ---: | ---: |
| 4 | 1/16 | 1/16 | 1/16 | 1/16 |
| 6 | 8/16 | 9/16 | 8/16 | **11/16** |
| 12 | 10/16 | 13/16 | 10/16 | **15/16** |

These are correct outcomes on 16 synthetic Check projects, including
expected refusals. Early retry shows the Shallow strategy. R01 gained
five projects at twelve calls without losing a correct outcome. Across
the three budgets it used six additional tool calls and 30 index edge
checks. The default planner is unchanged.

```powershell
py -3.13 -I -B -S run.py search-recovery diagnose --task Z01
py -3.13 -I -B -S run.py search-recovery compare
```

The second command compares five strategies on Dev. See the
[full results](docs/recovery-results.md), [experiment guide](docs/adaptive-recovery.md)
and [decision record](docs/decisions/0014-adaptive-recovery.md) for the
960-run experiment and the remaining missed recovery.

### Does a fix help when the agent learns its own lessons?

Astra learned to revisit a better starting point after a failed search.
A proposed guard called X01 checks two direct edges before trusting a
remembered route. On 16 new check projects at four tool calls, its value
depended on where the route came from.

| Source of route advice | Stateless | Adaptive Hybrid | Hybrid with X01 |
| --- | ---: | ---: | ---: |
| Deliberately seeded history | 10/16 | 7/16 | **11/16** |
| History learned from a cold run | 10/16 | **12/16** | **12/16** |

**Decision · Keep X01 experimental.** Only two check projects produced
route lessons, and both suggestions helped at both budgets. The guard
never intervened on learned history. Two simpler policies also matched
its accuracy on these synthetic examples.

```mermaid
flowchart LR
    A[32 synthetic projects] --> B[Seeded routes]
    A --> C[Cold planner runs]
    B --> D[Six policies at two budgets]
    C --> D
    D --> E[Verify current evidence]
    E --> F[Compare paired outcomes]
    F --> G[Human review]
```

```powershell
py -3.13 -I -B -S run.py generalization preview
py -3.13 -I -B -S run.py generalization report --format markdown
```

Read the [full results](docs/generalization-results.md), [study design](docs/generalization-benchmark.md),
[one-edge comparison](docs/ablation-study.md) and [reproduction guide](docs/generalization.md).
The report runs 1,536 primary investigations plus separate controls.

### Can Astra test its own suggestion?

With four tool calls, following a misleading hint can leave too little
time to verify the answer. Astra reproduced that failure on three projects,
then tested a small change on disposable copies of its planner. The new
policy asks whether only the original starting point calls the goal directly.

| Check projects | Adaptive Hybrid | Index Control | Candidate |
| --- | ---: | ---: | ---: |
| Four calls | 9/16 | 9/16 | **11/16** |
| Twelve calls | 16/16 | 16/16 | 16/16 |

Both check gains came from direct routes. The planner still had to read
the current definitions. These synthetic results support reviewing one
policy. The live defaults remain unchanged.

```powershell
py -3.13 -I -B -S run.py sandbox preview --experiment X01
py -3.13 -I -B -S run.py sandbox report --experiment X01 --format markdown
```

See the [experiment walkthrough](docs/improvement-sandbox.md),
[costs and limitations](docs/sandbox-results.md), [rollback drills](docs/sandbox-recovery.md)
and [decision record](docs/decisions/0012-improvement-sandbox.md).

### Can the agent identify a recurring problem?

In a four-call investigation, a wrong turn can cost the answer. With
twelve calls the same mistake can look like a success. Astra now tests
both explanations, groups repeated observations by source and writes
an experiment proposal for human review.

```powershell
py -3.13 -I -B -S run.py analysis proposals --dossier A09 --format markdown
py -3.13 -I -B -S run.py analysis overview --dossier A26
py -3.13 -I -B -S run.py analysis evaluate --split check
```

In the [16 check dossiers](docs/self-analysis-results.md), counting
non-completions raised 15 alerts. Matched evidence identified all 12
registered problems, requested more evidence twice and left the healthy
case and the correct refusal alone. The full grid ran 1,536 investigations
plus 400 controls. These are synthetic cases with a shared generator.
The proposed experiments have not been applied.

Explore the [review workflow](docs/self-analysis.md), [reference protocol](docs/self-analysis-benchmark.md)
and [design decision](docs/decisions/0011-self-analysis.md).

### Did a remembered route actually help?

The planner can take a bad suggestion, backtrack and still succeed. Astra
now replays the same task with just that suggestion hidden. It compares
verified outcomes, tool calls and revisions. A separate review tracks
what the policy could have prevented using only earlier observations.

In the [lifecycle study](docs/lifecycle-results.md), Quality moved from
**96 to 105 correct outcomes out of 128** against Hybrid on the check
partition. All nine gains came under a four-call limit. It prevented
21 of 28 harmful uses and added a median 0.39 ms per matched primary
investigation. The replay itself costs extra. These fixtures include
deliberate faults. No live model or personal history was involved.

```powershell
py -3.13 -I -B -S run.py experience timeline
py -3.13 -I -B -S run.py experience quality-evaluate --split check
```

The [decision record](docs/decisions/0010-experience-lifecycle.md)
explains why recommendations remain dry-run. Compare [five retention
policies](docs/retention-policy.md) or follow a [single route](docs/memory-lifecycle.md).

### How much time does memory cost?

The [storage study](docs/storage-results.md) compared four policies
over 5,120 scripted investigations. At 75% repeats, a temporary SQLite
session in RAM reduced median session time by **17.04%** against the
original disk-backed Hybrid and cut 14 connection opens to one.
Reusing a disk connection saved 6.57% at that rate. Both preserved
the planner's outcomes, calls and revisions.

RAM discards history at process exit. It still took a median 10.18 ms
longer than Stateless in matched 16-task sessions at 75% repeats.
Normal memory stays off by default. Try the [isolated demo](docs/session-memory.md)
and [recovery drills](docs/storage-reliability.md) without creating any
owner history.

```powershell
py -3.13 -I -B -S run.py experience session --storage session
py -3.13 -I -B -S run.py experience reliability
```

The [protocol](docs/storage-benchmark.md), [profiler](docs/memory-profiling.md),
[capacity test](docs/memory-performance.md) and [decision record](docs/decisions/0009-memory-optimization.md)
explain how to reproduce the findings.

### When is a remembered decision worth a lookup?

On eight held-out synthetic route tasks, the [Hybrid selector](docs/adaptive-experience.md)
used **39 tool calls versus 51** for a size check alone. Both solved
all eight. At a four-call cap across the full 32-case warm set, Hybrid
raised correct answers from 8 to 14 with the same 120 total calls.

Fewer calls still cost more time here. Even at 75% repeats, the median
paired overhead was 75.3 ms per 16-task session. Memory stays off by
default. The [640-cell comparison](docs/experience-results.md) preserves
the original score flags from a corrected answer key. The
[cost study](docs/experience-cost-analysis.md) charges learning, reads
and writes from an empty database.

```powershell
py -3.13 -I -B -S run.py experience evaluate
py -3.13 -I -B -S run.py experience compare
py -3.13 -I -B -S run.py experience workload
```

### Learn a better route from one verified recovery

In a clean checkout, the first command below investigates the wrong pricing
route, recovers and saves a preference locally. The next Python process
takes **four calls instead of six** and checks the same chain from fresh
evidence. Only the first command opts into writing private experience.

```powershell
py -3.13 -I -B -S run.py plan run --task P11 --memory learn
py -3.13 -I -B -S run.py plan run --task P11 --memory read
py -3.13 -I -B -S run.py memory evaluate --split check
```

**Why keep it off by default?** At 12 calls per task, warm experience
reduced total calls from 124 to 112 across 24 scripted investigations.
A stateless size check used 108 and ran faster on this machine. All
three met the expected outcomes. The [384 comparisons](docs/memory-results.md)
include cold starts, changed code, conflicting records and damaged copies.
Read the [guide](docs/experience-memory.md) for the SQLite boundary and
the [decision](docs/decisions/0007-experience-memory.md) for the trade-off.

### Follow a call path and recover from a wrong turn

Two modules define `line_price`. The original ranking favors parcel pricing.
The planner follows its calls, discovers weight calculation and tries the
store definition instead. The final report links each definition to its
source range and shows which earlier observations were discarded.

```powershell
py -3.13 -I -B -S run.py plan demo --scenario replan
py -3.13 -I -B -S run.py plan graph --task P11 --executed
py -3.13 -I -B -S run.py plan evaluate
```

```mermaid
flowchart LR
    Goal[Named task] --> Plan[Validated DAG]
    Plan --> Read[One read at a time]
    Read --> Verify[Check source and calls]
    Verify -->|Missing link| Change[Replace a branch]
    Change --> Plan
    Verify -->|Proven path| Report[Cited result]
    Verify -->|No safe continuation| Stop[Stop with reason]
```

On 20 answerable synthetic tasks, the four-call pipeline solved 19. Adaptive
planning solved seven under the same ceiling and all 20 at twelve calls.
On the separate ticket project both reached six of six at twelve calls.
These deterministic policies run on the CPU and accept registered tasks only.

[Planning walkthrough](docs/planning-engine.md) ·
[Recovery example](docs/adaptive-replanning.md) ·
[Results and trade-offs](docs/planning-results.md)

### Find the relevant code in a 128-file project

Which price calculation feeds a shop invoice when two packages both export
`line_price`? Astra builds a Python AST index, follows import edges, ranks
files and returns exact source ranges under a byte budget. A scripted agent
can inspect that evidence through six read-only tools.

```powershell
py -3.13 -I -B -S run.py project investigate --task R05
py -3.13 -I -B -S run.py project context --task R03 --budget compact
py -3.13 -I -B -S run.py project evaluate
```

```mermaid
flowchart LR
    Files[In-memory Python files] --> Index[Symbols and imports]
    Task[Task text] --> Rank[File ranking]
    Index --> Rank
    Rank --> Evidence[Budgeted source ranges]
    Evidence --> Agent[Read-only agent]
```

Across 16 answerable synthetic tasks, Graph reached 100% Recall@5 and
43.75% Precision@5. BM25 reached 83.85% and 36.25%. Both abstained on the two
unsupported queries. The comparison covers three sizes of the same generated
project. Live model behavior and transfer to user repositories remain untested.

[Repository intelligence](docs/repository-intelligence.md) ·
[Dependency analysis](docs/dependency-analysis.md) ·
[Context selection](docs/context-selection.md) ·
[Retrieval results](docs/retrieval-results.md)

### Recover the CPU tools after losing a checkout

Astra can build a small offline source kit from a trusted commit. Its standalone
helper restores the files to a new directory, checks import locations and
runs four scripted workflows with Python 3.13 and Git for Windows. The drill
builds twice and checks byte equality. No model download or hosted API is required.

```powershell
py -3.13 -I -B -S run.py doctor offline
py -3.13 -I -B -S run.py offline drill
py -3.13 -I -B -S run.py recovery demo
```

The last command interrupts two child processes, once during a three-file edit
and once during rollback. A fresh process must finish restoring the checkout.
Another restore must write zero files. For a **retained** kit, follow the
[backup and restore guide](docs/offline-recovery.md) or
[hướng dẫn khôi phục](docs/recovery-guide-vi.md). See the
[reproducibility and network limits](docs/reproducibility.md).

### Repair a checkout across three files

The sample checkout charges for one item regardless of quantity. A scripted
agent traces the caller, proposes a coordinated edit to pricing, invoicing
and validation, then checks the complete diff and runs the tests again.
The parent verifies the resulting files before removing the temporary project.

```powershell
py -3.13 -I -B -S run.py project inspect
py -3.13 -I -B -S run.py coding-multi demo
py -3.13 -I -B -S run.py coding-multi recovery
```

| Windows example | Outcome |
| --- | --- |
| Three-file migration | 8/15 checks initially, 15/15 after repair, including four syntax checks |
| Regression and recovery | The first edit charged for a free item. Integration checks passed, a regression check failed, both files were restored and a fresh plan passed 13/13 checks. |
| Worker exit after application | Both changed files restored in reverse order without replaying writes |

The agent selects approved templates. No command accepts a user repository.
[Walk through the 19 turns](docs/multi-file-editing.md) · [Failure handling](docs/failure-recovery.md) · [Design decision](docs/decisions/0003-multi-file-changes.md)

### Supervise a local worker on Windows

The agent now runs a scripted backend in a separate Python process. It verifies
the loopback listener owner and session before making requests. The supervisor
waits for shutdown, checks that the worker job is empty and confirms listener
release. The backend runs on CPU without a cloud account or downloaded weights.

```powershell
py -3.13 -I -B -S run.py runtime check
py -3.13 -I -B -S run.py runtime demo
py -3.13 -I -B -S run.py runtime coding
py -3.13 -I -B -S run.py runtime reliability
```

The four commands check readiness, investigate a change, repair a disposable
file and run ten clean start/stop cycles. Try `run.py bench --task S22` to
induce a real exit in the scripted worker. A verified cleanup permits a
single fresh read-only attempt. The edit path never retries a write.

[Runtime sequence and failure behavior](docs/runtime.md) · [Design decision](docs/decisions/0002-runtime-supervision.md) · [Public benchmark review](docs/benchmark-selection.md)

### Repair a failing calculator

`run.py coding` drives a seven-turn repair on a disposable Python file. The
scripted responder reads the broken line, runs four checks, reviews a unified
diff and applies a single-use patch. It runs the checks again and reads back
the file. An independent verifier checks the steps, test results and final bytes.

```diff
 def combine(a, b):
-    return a - b
+    return a + b
```

| Case | Before | After the edit | What the verifier observes |
| --- | --- | --- | --- |
| S07 · Addition | 2/4 | 4/4 | The change is present until teardown |
| S08 · Multiplication | 2/4 | 1/4 | The failed change has already been rolled back |

Only two predefined edits and one fixed test program are available. The runner
removes the temporary fixture on exit. Try `run.py bench --task S08` to inspect
the failure and recovery. The [evaluation guide](docs/evaluation.md) explains
how intentional failures are graded.

### Investigate a Git change

**Which worker setting changed, where, and by how much?**

The runner creates three small files, commits a baseline, changes the worker
count, captures Git observations and removes the temporary directory. A scripted
HTTP responder then drives a real agent loop through four read-only tools.

| Turn | Requested operation | Evidence returned |
| --- | --- | --- |
| 1 | `git_status` | One tracked file changed |
| 2 | `search_text` | The setting occurs on line 2 of that file |
| 3 | `read_file` | The line contains the current worker count |
| 4 | `git_diff` | The patch shows the previous count and confirms the new one |
| 5 | Final answer | The verifier checks both the answer and the ordered successful calls |

An example from a Windows run was `config/jobs.toml:2 | workers 2 -> 4`.
The new count is sampled from 3 through 9 each run. A correct guess without
supporting calls fails verification.

**Evidence boundary.** The file data and Git commands are real. The responder
chooses tools by script, and token counts are synthetic. Autonomous model
behavior, Qwen4, Hermes and external benchmark scores remain unverified.

## Run the CPU harness

Use Windows, CPython 3.13 and Git on PATH. Run from the repository root in PowerShell.

```powershell
py -3.13 -I -B -S run.py agent
py -3.13 -I -B -S run.py coding
py -3.13 -I -B -S run.py supervisor
py -3.13 -I -B -S run.py bench
py -3.13 -I -B -S run.py demo
py -3.13 -I -B -S run.py test
py -3.13 -I -B -S run.py doctor
```

The flags isolate imports from user packages, suppress bytecode writes and skip
site initialization. The runner imports only the local source tree and the standard
library. `agent`, `test` and the session scenario require Git and a writable
temporary directory. Editing and smoke checks also need writable temporary storage.
The scripted responders use ephemeral loopback sockets. No package
installation, model download, cloud account or GPU is needed.

| Command | What to look for |
| --- | --- |
| `agent` | `"mode": "scripted-agent"`, `"steps": 5`, four successful calls, `"verified": true` |
| `coding` | A diff, two test results, `"verified": true` and `"fixture_removed": true` |
| `supervisor` | Simulated preflights, startup, monitoring and release with live launch disabled |
| `bench` | 430 scripted checks with per-case outcomes and `"model_score": null` |
| `recovery-transfer overview`, `preflight`, `preview` | Inspect the G registry, source pins and planned batches |
| `recovery-transfer coverage`, `compare`, `failures` | Run the Dev grid and inspect interventions, comparisons or missed solutions |
| `recovery-transfer reliability`, `evaluate`, `report` | Exercise 24 failure guards or rerun the full study in JSON or Markdown |
| `search-recovery overview`, `preflight` | Registered budgets and local prerequisites |
| `search-recovery diagnose`, `frontier`, `simulate` | Examine a Dev failure, alternatives and costs with `--task Z01` |
| `search-recovery compare`, `reliability` | Run Dev or twenty separate fault drills |
| `search-recovery evaluate`, `report` | Fresh full grid and paired verdict in JSON or Markdown |
| `generalization overview`, `preflight`, `preview` | Study design, prerequisites and planned schedule |
| `generalization history`, `ablation` | Observe learning and compare all six policies on development projects |
| `generalization evaluate`, `reliability`, `report` | Complete grid, 18 fault drills or a freshly computed report |
| `sandbox list`, `preflight`, `preview` | Registered policies, evidence and source checks, planned run counts |
| `sandbox run`, `evaluate` | Reproduction on three origins and separate comparison on 32 fresh projects |
| `sandbox recovery`, `report` | Controlled failures and a freshly computed JSON or Markdown evaluation |
| `analysis overview` | Review queue, decisions and counts of draft proposals |
| `analysis patterns` | Repeated observations versus independent sources |
| `analysis causes` | Explanations, rivals and counterchecks |
| `analysis proposals` | Drafts with evidence references, cost, risk and priority |
| `analysis experiments` | Controls, acceptance, rejection and rollback requirements |
| `analysis evaluate` | Diagnostic accuracy, uncertainty, transfer and replay cost |
| `experience quality` | Actual applications, independent support and measured benefit |
| `experience lifecycle` | Retrospective and policy-specific recommendations |
| `experience timeline` | Four decisions in order, with applied routes and recovery |
| `experience retention` | Lost history, retained proof, read and write cost on five projections |
| `experience quality-evaluate` | 1,280 investigations plus 176 extra route-masking controls |
| `experience profile` | Exclusive timing breakdown across 320 development probes |
| `experience storage` | SQLite lookup, write and rollback costs at five sizes |
| `experience session --storage persistent-session` | A disk handle scoped to one temporary demo |
| `experience selective` | Compare all records with selective admission on matching observations |
| `experience reliability` | 13 storage fault and cleanup checks |
| `experience storage-workload` | 5,120 paired storage probes with per-arm timing targets |
| `experience evaluate` | Matched 32-case grid, original and corrected oracle counts |
| `experience compare` | Five timed warm passes per policy on the independent split |
| `experience workload` | Learning costs and observed savings across four repeat rates |
| `memory status` | Private experience counts or `EMPTY` without creating a store |
| `memory evaluate` | 384 CPU comparisons on disposable stores, independent of owner data |
| `plan run --task P13` | Inspect a 128-file fixture, narrow an oversized read and preserve three citations |
| `demo` | `"mode": "mock"`, `"model_loaded": false`, `"fixture_round_trip": true`, `"shutdown": "complete"` |
| `test` | A nonempty sequential test run ending in `OK` |
| `doctor` | Windows RAM and disk snapshot, separate blocked and unknown checks, `live_launch_permitted: false` |

## Pause an investigation and resume it

```powershell
$saved = py -3.13 -I -B -S run.py session start | ConvertFrom-Json
py -3.13 -I -B -S run.py session list
py -3.13 -I -B -S run.py session resume $saved.session_id
```

The first process stops after Git status and search. The second investigation
process validates the saved evidence, rebuilds the same synthetic project, and
continues with the file read and Git diff. It should report two restored steps,
three new steps and a verified answer. In a new terminal, use an ID printed by
`session list` in place of `$saved.session_id`.

Checkpoints are local, reusable snapshots under the ignored `sessions/` directory.
Only this synthetic scenario supports session resume. Interrupted checkout edits
have a separate rollback journal. Neither stores HTTP authorization or model reasoning.

## Why validate the whole stream?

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
only allowlisted metadata. The agent scenario uses the same stream decoder.

## Limits and measurements

The default run permits eight model turns, twelve tool calls, two occurrences of
one normalized call, two recoverable tool errors and 8,192 generated tokens.
The 300-second run deadline is checked between operations and while delivering
text. The fixture uses its own per-request timeout. The Git scenario stays
read-only. Edits are limited to the calculator and checkout fixtures. Neither has a shell.

The context budget covers the serialized UTF-8 request including tool schemas
and history. The default ceiling is 65,536 **bytes**. The runner compacts tool
JSON and reuses successful identical reads within a frozen fixture. It keeps
the output token limit separate. The mock cannot measure real model token savings.

The [verification record](docs/verification.md) separates tests under a
200 MiB Windows CPU job from the real model measurements. See the
[evaluation plan](docs/evaluation.md) for the scripted smoke cases.

## Code map

| Component | Responsibility |
| --- | --- |
| [Live backend](src/astra/live.py) · [Bridge](scripts/boost_worker.py) | Guarded launch, session ownership, dual telemetry and verified teardown |
| [Tool probes](src/astra/live_probes.py) · [Agent tasks](src/astra/live_agent.py) | Fresh values, read evidence, template edits and independent tests |
| [Route search](src/astra/route_search.py) · [Memory](src/astra/route_memory.py) | Compare budget reservations and current-source verification after drift |
| [Public pilots](src/astra/public_pilot.py) · [WASI](scripts/wasm_worker.py) | Fixed input selection and grading in separate execution windows |
| [G runner](src/astra/recovery_transfer_runner.py) · [Oracle audit](src/astra/recovery_transfer_grader.py) | Verify paths, frozen inputs and probes for two separate cohorts |
| [Coverage](src/astra/recovery_transfer_coverage.py) · [Failure attribution](src/astra/recovery_transfer_failures.py) | Distinguish observed route properties from demonstrated recoveries |
| [Transfer gates](src/astra/recovery_transfer_decision.py) | Compare paired wins against both simpler rules and enforce preservation |
| [Frontier](src/astra/search_frontier.py) · [Projection](src/astra/recovery_feasibility.py) | Find alternatives and check the cost of changing a branch |
| [Strategies](src/astra/recovery_strategies.py) · [Worker](src/astra/recovery_worker.py) | Isolate the policy and verify Adaptive against the original planner |
| [Recovery evaluation](src/astra/recovery_evaluation.py) · [Decision](src/astra/recovery_decision.py) | Pair five strategies, audit evidence and veto regressions |
| [Transfer evaluation](src/astra/generalization_runner.py) | Run controlled and learned histories in opposite execution orders |
| [Transfer decision](src/astra/generalization_decision.py) | Require learned gains across independent check families |
| [Experiment runner](src/astra/sandbox_runner.py) | Schedule paired trials, check both partitions and require rollback |
| [Host grader](src/astra/sandbox_grader.py) | Cross-check reads, evidence and current call sites before scoring |
| [Agent](src/astra/agent.py) | Turn budget, matching tool results, repetition and error limits |
| [Planner](src/astra/planning_engine.py) · [Verifier](src/astra/plan_verifier.py) | Schedule dependencies, validate source evidence and revise bounded plans |
| [Project analysis](src/astra/project_analysis.py) | Static definitions, calls, imports and transitive impact |
| [Read-only index](src/astra/repository_index.py) · [Ranking](src/astra/relevance.py) · [Builder](src/astra/context_builder.py) | Qualified symbols, four retrieval methods and exact source spans |
| [Group edits](src/astra/change_manager.py) · [Checkout cases](src/astra/multi_coding.py) | Plan validation, staged writes, fresh tests and reverse rollback |
| [Source kit](src/astra/offline_package.py) · [Standalone restore](scripts/restore_astra.py) | Pinned inventory, reproducible ZIP, clean restore and probes |
| [Journal](src/astra/recovery_journal.py) · [Interruption drill](src/astra/recovery_drill.py) | Durable edit intent, snapshot checks and repeatable rollback |
| [Editing](src/astra/editing.py) · [Coding scenario](src/astra/coding.py) | One-file patches, isolated test process, rollback and verification |
| [Supervisor simulation](src/astra/supervisor.py) | Synthetic resource gates, readiness, ownership checks and cleanup |
| [Process backend](src/astra/process_backend.py) · [Windows job](src/astra/winjob.py) | Containment, bounded startup, listener ownership and verified teardown |
| [Runtime scenarios](src/astra/runtime.py) | Cross-process agent, editing, cancellation, recovery and measurement |
| [Checkpoints](src/astra/sessions.py) | Restore validated history and counters across Python processes |
| [Smoke runner](src/astra/bench.py) | Independent answer, argument, outcome and dispatch checks |
| [Windows CI](.github/workflows/cpu.yml) | Sequential tests, demo checks, cross-process resume and smoke cases |
| [Tools](src/astra/tools.py) | Eight operations with explicit grants, argument validation and output limits |
| [Project fixture](src/astra/fixture.py) | Temporary Git repository and immutable observations |
| [Investigation](src/astra/scenario.py) | Scripted tool selection and independent final verification |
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
