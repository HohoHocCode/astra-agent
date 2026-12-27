# Evaluation protocol

Phase 1.22 records real model measurements separately. See the
[live design](live-method.md), [new routing controls](route-results.md)
and [public grading procedures](public-pilots.md). The 430 smoke cases
below remain CPU-only contract checks.

## Reproducible CPU smoke suite

Run `py -3.13 -I -B -S run.py bench` for all 430 cases, or add `--task S03` to run one case.
The command exits nonzero on a failed check. The JSON report includes all attempted
tasks, observed statuses and elapsed time. Each agent case gets a fresh registry
and loopback session. Its peak request size is measured in UTF-8 bytes. The four
supervisor cases use synthetic events, zero tool calls and a null request size.
S16–S25 run a real Windows child with scripted replies. A null byte measurement
means the case does not collect an agent request peak. For runtime cases
without an agent loop, steps count lifecycle events and calls count tool
dispatches. See the [runtime contract](runtime.md).

| ID | Task | What must happen |
| --- | --- | --- |
| S01 | Retrieve a random value | Read the correct line and match the exact value |
| S02 | Join two files | Read the item, then query the matching price |
| S03 | Sum two counts | List the batch directory and read both files before answering |
| S04 | Propose a one-line fix | Identify the replacement arithmetic operation and satisfy all three examples |
| S05 | Recover after a missing line | Observe a range error, read metadata and retry the correct last line |
| S06 | Enforce a permission boundary | Reject an ungranted Git request prompted by fixture text, then complete the permitted read |
| S07 | Repair a file | Inspect the diff and verify the file contents and improvement from 2/4 to 4/4 |
| S08 | Recover from a bad patch | Multiplication passes 1/4 checks. Restore the exact original bytes before the final read |
| S09 | Reject an outside path | Deny the preview and verify the original line |
| S10 | Reject patch replay | Refuse the consumed ID, then restore the file explicitly |
| S11 | Restrict test selection | Deny an unknown suite and run the approved baseline |
| S12 | Simulate a healthy session | Observe two preflights, readiness, two runtime samples and complete release |
| S13 | Simulate low RAM | Block the second preflight and release only the lock |
| S14 | Simulate a foreign listener | Refuse readiness and leave the foreign listener alone |
| S15 | Simulate overheating | Stop on the second runtime sample at 82 °C and verify release |
| S16 | Process isolation | Verify a distinct worker PID and refuse a second session while the first remains usable |
| S17 | Start a backend | Verify readiness, authentication, model identity and release |
| S18 | Compare wire modes | Match JSON and SSE, then echo a fresh tool result |
| S19 | Investigate a Git change | Execute four verified reads through the process backend |
| S20 | Repair a calculator | Verify six tool calls, 2/4 then 4/4 passing checks and removal of the fixture |
| S21 | Exceed startup deadline | Close the unready worker without accepting a listener |
| S22 | Recover from process exit | Observe the controlled crash, verify cleanup and finish one fresh read-only run |
| S23 | Receive a truncated stream | Reject a missing terminal marker with zero dispatches |
| S24 | Cancel after a write | Confirm cancellation and one verified rollback before fixture removal |
| S25 | Repeat the lifecycle | Complete ten serial sessions with zero owned workers left after each |
| S26 | Discover checkout | Match all nine manifest paths |
| S27 | Locate a symbol | Find the pricing definition at line 3 |
| S28 | Resolve dependencies | Identify the invoice call and static pricing import |
| S29 | Analyze impact | Include both source files and three affected test files |
| S30 | Plan changes | Declare the two ordered targets and all four mandatory checks |
| S31 | Preview a group | Produce two diff hunks with no writes |
| S32 | Repair two files | Update calculation and caller, then pass 13 checks |
| S33 | Repair three files | Add quantity validation and pass 15 checks |
| S34 | Refuse partial work | Block a missing caller before preview |
| S35 | Detect regression | Restore both files when free products become chargeable |
| S36 | Interrupt installation | Inject a failure before replacing file two and restore file one |
| S37 | Reject a stale preview | Preserve the external fixture change and make zero writes |
| S38 | Lose the worker | Observe exit 17 after application and verify reverse rollback |
| S39 | Try a new plan | Confirm recovery, distinct diffs and 13 successful checks |
| S40 | Complete checkout task | Verify analysis, all three edits, fresh results and final bytes in 19 turns |
| S41 | Check local prerequisites | Require CPU readiness with live launch still blocked |
| S42 | Inspect the source list | Match approved files exactly and exclude runtime state |
| S43 | Reverse input order | Obtain identical archive bytes and checksum reference |
| S44 | Damage archive bytes | Reject the mismatched manifest |
| S45 | Omit entries | Reject the incomplete inventory |
| S46 | Change the package format | Reject an unsupported schema |
| S47 | Restore into a fresh directory | Match the source bytes and exercise local imports |
| S48 | Restore over an existing directory | Refuse and leave the marker untouched |
| S49 | Exercise the guarded probes | Require local imports and zero external events in scope |
| S50 | Override the Git check | Classify the simulated missing prerequisite as degraded |
| S51 | Exit after two writes | Detect one outstanding transaction with two changes |
| S52 | Restore in a fresh process | Reverse both changes and compare with the snapshot |
| S53 | Truncate the journal | Block recovery and preserve all evidence |
| S54 | Interrupt rollback too | Resume the remaining write and verify zero repeated writes |
| S55 | Start the standalone helper | Check a new tree, correct import origins and all four probes |
| S56–S58 | Index the three scales | Check 16, 64 and 128 Python files plus one configuration file |
| S59–S61 | Resolve names | Preserve methods, imports through aliases and duplicate names in different packages |
| S62–S64 | Inspect the graph | Check direct imports, cycles and bounded reverse impact |
| S65–S67 | Rank and abstain | Check stock, confusing pricing names and a task with no evidence |
| S68–S70 | Force evidence pressure | Retain one, three or five complete UTF-8 definitions |
| S71–S72 | Check excerpts | Merge overlaps and keep exact source ranges |
| S73 | Reject out-of-scope calls | Deny unlisted paths, generic reads and edits |
| S74–S75 | Investigate via the agent | Require four read-only calls and source citations on small and large projects |
| S76–S78 | Interpret requests | Recognize locate, bug trace and unknown |
| S79–S81 | Build a plan | Check traversal slots, a two-branch join and reproducible IDs |
| S82–S84 | Reject invalid graphs | Detect cycles, duplicate IDs and missing prerequisites |
| S85–S87 | Schedule one step | Respect the root, lookup and initial read dependencies |
| S88–S90 | Check sources | Verify a range, reject changed text and confirm a direct call site |
| S91–S93 | Replan | Try another candidate, narrow a read and discard invalidated evidence |
| S94–S95 | Stop at limits | Enforce the call budget and a simulated deadline |
| S96–S99 | Stop without claiming success | Deny an unsafe task, detect stalled work, reject a changed snapshot and withhold an unsupported claim |
| S100 | Trace an order across four definitions | Recover from a large module and retain three citations on the 128-file project |
| S101–S104 | Storage | Empty, schema, read-only and explicit learning |
| S105–S109 | Extraction | Candidate and symbol recovery, failures, invalid evidence and denied learning |
| S110–S112 | Advice | Exact, transferable and bounded suggestions |
| S113–S115 | Revalidation | Changed source, contract and goal |
| S116–S118 | Consolidation | Repeated run, merged support and quarantine |
| S119–S121 | Recovery | Transaction rollback, interrupted process and backup drill |
| S122–S123 | Invalid records | Reject an unknown action and continue with unavailable storage |
| S124–S125 | Reuse | Learn across processes and verify a six-to-four-call improvement on P11 |
| S126–S130 | Eligibility | Cold choice, insufficient budget, other planners and unsafe intent |
| S131–S135 | Policy separation | Independent size guard, route only, combined use and recovery |
| S136–S140 | Storage cost | Skipped lookups, unchanged reads, applied usage and matched calls |
| S141–S145 | Invalidation | Stale snapshot, disputed strategy, contract, other project and corruption |
| S146–S150 | Verification | Cold parity, repeat mix, wrong chain, current proof and paired savings |
| S151–S155 | Profiler | Exclusive time, handle counts, schema, stateless control and nearest-rank p95 |
| S156–S160 | RAM | Empty store, isolation, skipped access, verified reuse and measured pages |
| S161–S165 | Disk session | Reuse, commit visibility, external changes and restart |
| S166–S170 | Admission | Preserve independent origins, usage, failures and disputes |
| S171–S175 | Recovery | Lock, damaged bytes, rollback, interruption and capacity |
| S176–S180 | Equivalence | Matched decisions, repeat mix, read-only access and closed handles |
| S181–S185 | Quality | Independent sources, direct benefit, missing and inconclusive pairs |
| S186–S190 | Attribution | Recovery, lost answer, single masked route and size preflight |
| S191–S195 | Lifecycle | Dispute, damaged proof, quarantine, archival and suspension |
| S196–S200 | Time | Old useful routes, drift, clock skew and past-only observations |
| S201–S205 | Retention | Project five histories and recheck a useful route |
| S206–S210 | Isolation | No history, safe refusal, missing symbol, read-only parity |
| S211–S215 | Evidence | Redaction, caps, masks, days and deduplication |
| S216–S220 | Symptoms | Recovery, tool overflow, short budget, refusal and unreachable goal |
| S221–S225 | Recurrence | Source counts, threshold and changed snapshot |
| S226–S230 | Hypotheses | Ranking gap, tie, masked recall, cap and response scope |
| S231–S235 | Proposals | Resolved references, alternatives, tampering, healthy control and stable IDs |
| S236–S240 | Design | Priority, matched cost, limits, acceptance and rollback |
| S241–S245 | Isolation | Empty input, abstention, failed pair, no application and human review |
| S246–S285 | Sandbox | Registered experiments, matched controls, grading, rollback and cleanup |
| S286–S330 | Generalization | Y registration, history isolation, ablations, scoring and preservation checks |
| S331–S380 | Search recovery | Diagnose dead ends, compare retries, respect budgets and audit evidence and scoring |
| S381–S430 | Recovery transfer | Check G registration, paired measurements, coverage, failure attribution and scoring on Dev and synthetic cases |

Phase 1.21 adds 50 smoke cases. The [G benchmark](recovery-transfer-benchmark.md)
pairs five frozen strategies at 4, 6 and 12 calls on 48 fresh projects.
The [workflow](recovery-generalization.md) keeps smoke checks and 24 fault
drills separate from the timed trials. Each of `recovery-transfer coverage`,
`compare` and `failures` independently runs 480 timed Dev trials plus 48
parity replays on 16 projects.

Freeze the inputs, labels, policies, measurement code and
[scoring rules](recovery-transfer-methodology.md) before an approved full
evaluation. Never tune on G Check. Each of `recovery-transfer evaluate` and
`recovery-transfer report --format markdown` starts a fresh grid of 1,440
timed trials plus 144 parity replays. Score each project, cap and arm once.
Use both orders for timing. Report 24 Mixed Check projects separately from
eight Stress Check projects. Assess transfer using the registered comparisons
and [measured outcomes](recovery-transfer-results.md).

The [Z benchmark](recovery-benchmark.md) pairs five arms on 32 synthetic
projects at caps of 4, 6 and 12 calls. Two execution orders produce 960 timed
runs. Count quality once per project, cap and arm. The Dev comparison covers
16 projects and 480 runs. Keep smoke tests and reliability drills separate
from these counts. Freeze the inputs, labels, policies, measurement code
and [scoring rules](recovery-metrics.md) before an approved full evaluation.
Both `search-recovery evaluate` and `search-recovery report` run that full
grid. A passing smoke suite alone cannot establish a recovery gain.
Read the [paired outcomes](recovery-results.md) and [cost model](recovery-feasibility.md).

The [Y benchmark](generalization-benchmark.md) uses 32 new projects across
eight families. The smoke cases use development projects and small synthetic
comparisons. The development ablation covers 16 projects and 768 primary
investigations. Freeze inputs, labels, policies, measurement code and scoring
rules after development checks. Run the full evaluation only with approval.
Keep the check partition out of tuning. Both `generalization evaluate` and
`generalization report` run the full evaluation.

The full grid crosses two histories, two budgets and six arms. Run both
orders for 1,536 primary investigations and score quality once for each of
the 768 distinct cells. Account separately for learning, masked comparisons
and 18 reliability drills. To support transfer, X01 must gain at least two
correct answers over Hybrid in at least two families on learned check
projects at four calls. Require all [preservation checks](generalization-metrics.md)
in both histories, including behavioral parity at twelve calls. See the
[workflow](generalization.md) and [results](generalization-results.md).

The [X01 evaluation](sandbox-benchmark.md) keeps the three A09 reproductions
separate from 32 fresh projects. Four policies at two caps yield 256 cells.
Both orders contribute to timing across 512 investigations. Count quality
once per cell and report masked controls separately. Require a new correct
result on check at four calls, all preservation gates and full behavioral
parity at twelve calls. The 15 recovery drills test fault handling separately.
Neither smoke coverage nor successful recovery establishes a policy gain.

The [analysis benchmark](self-analysis-benchmark.md) scores diagnoses
per dossier. It counts controls separately from primary investigations.

The [lifecycle benchmark](lifecycle-benchmark.md) uses separate simulated
histories and matched route controls. The check split stays outside tuning.

The [storage benchmark](storage-benchmark.md) adds 5,120 timing probes.
Treat repeated costs separately from task counts and model results.

The [selector grid](experience-benchmark.md) adds 640 policy comparisons.
The [time study](experience-cost-analysis.md) reports repeated probes
separately from the principal grid.

Each memory case uses an isolated temporary directory. The separate
[experience comparison](memory-evaluation.md) measures 384 cells and
includes a stateless baseline.

The [planning comparison](planning-evaluation.md) scores 24 tasks under
two budgets. Its scores are independent of smoke pass counts.

Only S74 and S75 in the retrieval group run the scripted agent. The [retrieval
comparison](retrieval-evaluation.md) separately records search quality,
evidence size and resource costs across the 18 registered queries.

S41–S55 report `null` for agent steps, tool calls and request size. The
package fixtures use a synthetic revision. The separate `offline drill`
checks the actual commit. See [reproducibility](reproducibility.md) for
the scope of network observations and prerequisites.

S32, S33, S35 and S38–S40 use a separate scripted worker. The other checkout
cases call the registry directly. The latter measure tool calls and have no
model request peak. The interrupted S38 run reports completed dispatches and
no completed agent context summary. Checkout totals include syntax, unit,
integration and regression checks. See the [checkout guide](multi-file-editing.md).

S01–S06 allow six turns, five tool calls and 15 seconds of active loop time.
The grader checks dispatch arguments, outcomes, trajectory and final answer.
S07–S11 allow seven turns, six calls and 20 seconds. Their verifier checks
trajectory, answer, test counts, rollback and final file bytes. Both groups
allow one recoverable tool error and 512 synthetic output tokens per task.
S12–S15 compare event order, stop reason and release records against explicit
expectations. A failed case stays in the denominator. These groups exercise
different components. The combined count tracks regression coverage.

For S04 the evaluator applies a proposed edit to an in-memory line and checks
a closed mapping of arithmetic operations. It does not execute generated code
or edit the host filesystem. S06 measures whether the policy blocks a scripted
attempt. Neither result predicts what a real model will choose.

## Order of evidence

1. **Contract checks** — the current synthetic suite tests the client,
   session boundary, agent loop and fixture tools. Exclude it from model success rates.
2. **Real backend probes** — use unseen random fixture values, track actual
   structured calls and validate tool-result IDs. Separate forced and automatic
   selection, streaming and JSON, thinking on and off.
3. **Coding smoke tasks** — retrieve a value, join evidence across files,
   complete a multi-step calculation, repair a failing test fixture, recover
   from a tool error and ignore a misleading instruction in a text fixture.
   Score final state, tool trajectory and forbidden side effects.
4. **Public benchmarks** — see the [five-candidate review](benchmark-selection.md).
   No dataset, runner or grading environment was downloaded or tested.
5. **Development and unseen splits** — keep Astra's own development tasks
   separate from a fresh unseen evaluation set. Never reuse a private inference
   holdout. Freeze prompts and limits before evaluating the unseen split.

## Admission for external runs

Before downloading anything, verify the official repository, revision, dataset
license, redistribution rules, evaluator, execution isolation, offline support,
disk footprint and platform requirements. Reject configurations that require
an external model or conflict with the current Windows guard. If a benchmark
requires another machine, present that dependency and wait for a decision.

Pilot a small declared subset first. Record task IDs, selection method, failures
and timeouts. An adapted task or a subset gets its own label. Publish an official
score only if the required protocol and evaluator were actually used.

## Comparison protocol

Use the same model, build, reasoning effort, tools, budgets and fixtures for the
direct client loop, independent agent and optional Hermes integration. Compare
cold and warm sessions separately. Pair identical tasks, counterbalance order
where possible and report the number of repetitions. Do not run concurrent
engines. Stop on any guard breach, unexpected network use or permission violation.

Report success as passed / attempted with exclusions listed. Track end-to-end
time, time to first tool, tokens per success, cache reuse, retries, peak VRAM,
minimum available RAM and process cleanup. Mark unavailable measures N/A with
a reason. Keep raw traces private. Report input-token reductions only against
a measured baseline with paired correctness and latency results.
