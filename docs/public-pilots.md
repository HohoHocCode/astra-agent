# Small public pilots on a local model

These are measured separately from Astra's scripted tasks and provider routing
experiments. No leaderboard submission, hosted model or remote evaluation job.
The request format is OpenAI-compatible over loopback. Network access in
these scripts is limited to explicit acquisition with `fetch` or `fetch-projects`.

| Input | Frozen sample | Grading boundary |
| --- | --- | --- |
| [Berkeley Function Calling Leaderboard V4](https://gorilla.cs.berkeley.edu/leaderboard.html) | First ten of the 400 `simple_python` records in [bfcl-eval 2025.12.17](https://pypi.org/project/bfcl-eval/2025.12.17/), IDs 0–9 | Upstream Python AST checker and its tool conversion functions. |
| BFCL V4 follow-up | IDs 10–19 separately in `multiple`, `parallel`, `parallel_multiple` and `irrelevance` | Upstream checker for the first three, a separate local abstention check for the last. |
| [HumanEval+](https://huggingface.co/datasets/evalplus/humanevalplus) | Release v0.1.10, IDs 0–9 of 164 | Base then additional inputs against the same greedy sample. |
| [MBPP+](https://huggingface.co/datasets/evalplus/mbppplus) | Release v0.2.0, first ten of 378, IDs 2, 3, 4, 6, 7, 8, 9, 11, 12 and 14 | Same protocol, including tuple inputs on task 2 and set comparisons on 2 and 7. |
| EvalPlus follow-up | 20 tasks per collection across the remaining release order | Same generation settings. Verify reference cases separately before grading new outputs. |
| [Aider Polyglot Python](https://github.com/Aider-AI/polyglot-benchmark/tree/7e0611e77b54e2dea774cdc0aa00cf9f7ed6144f/python/exercises/practice) | grade-school, list-ops, phone-number, simple-linked-list, transpose | One proposed replacement per starter module against 97 upstream unit tests. |
| Aider Python confirmation | [Ten other modules](#confirming-redrafting-on-ten-different-python-exercises) from the same revision | 197 tests, paired revisions only on the fixed first-pass failures. |
| [SWE-bench Verified](https://huggingface.co/datasets/princeton-nlp/SWE-bench_Verified) | Capacity assessment only | The [official harness](https://github.com/SWE-bench/SWE-bench#readme) recommends at least 120 GB free, 16 GB RAM and eight cores on x86-64. Local free space was below the storage recommendation. |

The original BFCL, HumanEval+ and MBPP+ pilots use a fixed release-order prefix. The five Python
exercises were selected for API variety and lack of external services. These
are convenience samples, not random samples or estimates of benchmark-wide
pass rates. No task can be replaced after seeing model behavior.

### Follow-up after the prefix pilot

Split the remaining release positions into 20 equal-width intervals and
take the floor of each midpoint. For a release of size N the zero-based
position is `10 + (2*i+1)*(N-10)//40` for i from 0 to 19. Alternate
even and odd i into the two batches to distribute positions. Check the IDs
against the fixed release. Do not substitute another if a guest is unable
to compute a reference. Disclose such cases separately.

| Batch | Public task numbers |
| --- | --- |
| human_a | 13, 29, 44, 60, 75, 90, 106, 121, 137, 152 |
| human_b | 21, 36, 52, 67, 83, 98, 113, 129, 144, 160 |
| mbpp_a | 61, 103, 167, 267, 389, 445, 564, 608, 732, 777 |
| mbpp_b | 84, 129, 242, 287, 419, 470, 588, 633, 754, 799 |

One paired alternative follows the MBPP prefix error. `--review` adds a
short reminder to check an example, a boundary case, tie rules, word
boundaries and the return type internally. This is a prompt intervention,
not a second generation or access to test feedback. The user message,
output cap, greedy settings and grader are unchanged. The model gets no
previous answer or grade. Apply the flag to both generation and grading.
Only the four extension batches accept this option. Compare both orders,
baseline first on A and review first on B. Preserve all losses in the
comparison. Require no regressions and a net gain or 10% equal-quality
cost saving before considering it a candidate.

Once both sets are generated and released, grade the registered pairs.
Use the two lists of ledger basenames in their original task order.

```powershell
py -3.13 -I -B -S scripts/public_pilot.py pair human_a --greedy $greedyFiles --review $reviewFiles
```

This runs the two graders sequentially. It rejects a missing, reordered,
duplicated or mixed batch before grading either arm. The paired metrics
include only fully comparable tasks. `all_generated_cost` also includes
inference on the partial references. A generation completion marker
cannot contribute a correct task. Inspect both helpful and harmful IDs.

### Reference capacity checks before extended generation

Four reference programs exhausted a guest's fuel allowance on their extra
inputs. Separate runs of the largest single input and a small control
distinguished total work from a single expensive computation. HumanEval/36
ran individually, so partition the original ordered inputs by cumulative
loop size (at most 560,000 per guest). Use the same partition for both
programs. Preserve all inputs, fuel, wall limit and memory per guest.

The largest single input still exhausted the allowance on three tasks.
They remain in the registered sample. Report all base tests and a bounded
diagnostic subset of extra inputs for each. The full score is null
regardless of outcome. Use `reference DATASET --full` to reproduce the
unrestricted-input diagnostic with the same resource limits.

| Partial task | Maximum absolute first argument | Retained extra inputs | Excluded |
| --- | ---: | ---: | ---: |
| HumanEval/83 | 1,024 | 68/104 | 36 |
| Mbpp/389 | 20 | 23/36 | 13 |
| Mbpp/84 | 16,384 | 54/108 | 54 |

These limits apply identically to generation arms. Neither model sees
these values, test cases, grades or reference code. In the score JSON,
`tasks` includes all predictions, `fully_graded` is the full-score
denominator and `partial_exclusions` counts unavailable extra inputs.

## Do count reminders improve multi-call requests?

On the first ten `parallel` tasks, the two observed call-count errors
each returned one call where three were expected. Four synthetic pairs
also established that dotted function names with existing underscores
are mapped correctly by the Python checker. Compare a short, generic
checklist with the recorded baselines on all four BFCL follow-up groups
before considering a new sample. This is a paired retry on known tasks.

The checklist addresses independent actions, argument association and
abstention. It does not tell the model the task category, expected count,
test results or previous response. Keep the same user question, tool
definitions, automatic tool choice, budgets and grading boundary. Use
separate engine sessions. Preserve all first-attempt scores. Check
the count-error change in the two multi-call groups alongside per-task
gains and losses. Include the multiple-choice group and no-call group
to catch unwanted extra calls.

Only consider a new evaluation if there is a positive net gain without
losing any previously correct item, including the abstention controls.
Count one response per task in each condition. Tool calls are never
dispatched, including operations that would have side effects.

Use the same `first` and `rest` stages as the initial sample. Add
`--checklist` to both the live and grade commands.

```powershell
py -3.13 -I -B -S scripts/live.py public parallel first --checklist
py -3.13 -I -B -S scripts/public_pilot.py grade parallel $firstLedger --checklist
py -3.13 -I -B -S scripts/live.py public parallel rest --checklist
py -3.13 -I -B -S scripts/public_pilot.py grade parallel $firstLedger $remainingLedger --checklist
```

## Confirming redrafting on ten different Python exercises

The two exploratory splits independently recovered the same two modules
after omitting earlier code. Select these additional folders from the same
pinned Aider Python release before generating any answer or looking at
their grades. They represent state, ordering, parsing, collections and
structured data in a single source module. This is a convenience sample.

| Order | Module | Visible test positions | Retry generated first |
| ---: | --- | --- | --- |
| 1 | bowling | Even | With prior code |
| 2 | dominoes | Odd | Redraft |
| 3 | hangman | Even | Redraft |
| 4 | pig-latin | Odd | With prior code |
| 5 | poker | Even | With prior code |
| 6 | tree-building | Odd | Redraft |
| 7 | two-bucket | Even | Redraft |
| 8 | variable-length-quantity | Odd | With prior code |
| 9 | wordy | Even | With prior code |
| 10 | zipper | Odd | Redraft |

Generate a single initial answer using exactly the previous module
instructions and limits. Freeze the failed set with the original tests.
Each failed module gets two independent retries. Use the same visible
half for both according to the table, with positions counted from zero
after sorting method names. No retry sees the other half, test counts,
failure names, the other retry, or reference code. The sole difference
between the two requests is the previous assistant file versus the
omission comment. Preserve all initial successes without a second attempt.
The two waves follow the table and its opposite, respectively. A smaller
batch may split a wave but cannot resample an accepted response.

**Primary comparison.** Count complete modules, gains and losses when
replacing the with-code retry by a redraft. Report total attempts, token
cost and changes on undisclosed tests including regressions. Confirmation
requires a net whole-module gain, no whole-module loss and a positive net
change on unshown tests. Keep initial pass rates separate from policies
that used a retry. A failure without a complete inventory of test outcomes
cannot support a passing test or a split conclusion. An exercise whose
pinned reference cannot run in the same guest remains unavailable, with
no replacement. No changes to the original five exercises, defaults,
engine profile or guest limits.

#### Running the confirmation

The ten exercises have a separate pinned 46-file bundle and 197 test
methods. Keep the old five-project cache and its ledgers. Provision the
runtime as described below. Fetching projects is explicit and reuses an
existing file only after validating its size and SHA-256 digest.

```powershell
py -3.13 -I -B -S scripts/public_pilot.py fetch-projects
py -3.13 -I -B -S scripts/public_pilot.py reference projects
```

The reference step requires the upstream example to pass the exact
number of tests for every module before evaluating its starter. Expect ten
rejected starters. Stop on reference failure. Use the printed basename
from each released session below. Only continue if generation, cleanup
and independent grading of the first item all worked.

```powershell
py -3.13 -I -B -S scripts/live.py public projects first
py -3.13 -I -B -S scripts/public_pilot.py grade projects $firstLedger
py -3.13 -I -B -S scripts/live.py public projects rest
$initial = @($firstLedger, $restLedger)
py -3.13 -I -B -S scripts/public_pilot.py project-notes @initial
```

If needed, replace `rest` with consecutive `chunk --range START STOP`
batches covering [1, 10). Record every released basename in order.
The notes command checks all initial predictions in an isolated guest
and records immutable, private feedback. It prints only the initial
success count, the failed module keys and the retry budget. If there
are no failures, stop and report the ceiling without a retry comparison.

```powershell
py -3.13 -I -B -S scripts/live.py revise wave1 @initial
py -3.13 -I -B -S scripts/live.py revise wave2 @initial
py -3.13 -I -B -S scripts/public_pilot.py confirm --first $waveOne --second $waveTwo
```

Use repeated `--case` flags for ordered subsets of the failed modules
when necessary. Pass every recorded basename after its wave flag in
chronological order. Both waves must originate from the same initial
ledgers, with identical coverage. The report reassembles policies using
the fixed order above. It rechecks initial successes in both arms, counts
whole-module changes, and withholds the net unshown result if either
retry lacks a complete test inventory. Report the common initial cost
once and add it to each retry policy for end-to-end comparisons.

## Fidelity and limitations

The BFCL adapter uses the actual upstream checker bodies from the verified
wheel. It loads the Python mappings and supplies local OpenAI-style name
normalization, without importing commercial clients or JavaScript and Java
converters. It requires native tool calls. Six control outcomes cover a
valid result, incorrect number of calls, function selection, required fields
and argument values. The single-function pilot precedes a distinct follow-up
on function selection, multiple calls and avoiding irrelevant tools. The
follow-up uses the same release and a fixed second block of ten records in
each category, selected before generation after reviewing tool names and
input sizes. It uses twelve further controls, including reversed, missing
and incorrect calls. Keep each category separate. Give multi-call prompts
512 output tokens and the other categories 256. The local irrelevance check
requires a complete nonempty text response and zero calls. It does not
judge the veracity of that response. No function from the dataset is ever
executed. This procedure does not run the full BFCL CLI.

The two Python generation pilots use the test inputs and reference functions
from the releases selected by [EvalPlus 0.3.1](https://github.com/evalplus/evalplus/releases/tag/v0.3.1).
The Windows host never executes a generated solution or dataset code.
It runs a separate, sequential host worker with the pinned
[Wasmtime Python binding](https://github.com/bytecodealliance/wasmtime-py).
The [WASI interpreter](https://github.com/brettcannon/cpython-wasi-build/releases/tag/v3.13.17)
is an unofficial CPython 3.13.17 build. It is a separate dependency from the
host interpreter. Each reference and candidate split runs in a new guest
store with bounded fuel, 96 MiB linear memory, a 10-second epoch deadline
and output cap. Only the disposable guest standard library is preopened
read-only. No inherited network, home, environment or repository handle.
See [WASI defaults](https://docs.wasmtime.dev/api/wasmtime_wasi/struct.WasiCtxBuilder.html)
and [fuel metering](https://docs.wasmtime.dev/api/wasmtime/struct.Config.html#method.consume_fuel).

Use exact comparison except the listed set cases and floating point
tolerance. The extension adds vector tolerance for HumanEval/21 and
restores nested tuples for Mbpp/445 and tuples for Mbpp/470. The fallback
absolute tolerance for floats is 1e-6 and relative tolerance is 1e-7.
An exception or resource trap fails the affected split. This
method adapts EvalPlus comparison to the selected cases. It does not use
the official native timeout calibration, multiprocessing driver, automatic
code sanitizer or NumPy for comparison. One Markdown fence may be removed.
Do not extrapolate this restricted checker to other IDs. Aider exercises
also use a different one-shot generation and execution protocol from the
[Aider leaderboard](https://aider.chat/docs/leaderboards/). No patch-format
or second-attempt score is claimed.

### Separate feedback experiment on small project tasks

Freeze the following rule before generating starter replacements. If every
first attempt passes, there is no second task. Otherwise retain every failed
exercise for a paired second attempt. The control sees the initial task,
its first submitted answer and a failure notice. The feedback arm sees the
same information plus counts and the names of failing upstream unit tests
when available. No test bodies, reference, expected values or traceback text
are supplied. Use one new generation for each arm, identical decoding limits,
and independent execution after release. Grade each variant starting with
the same original prediction. Keep first-pass scores and second-pass scores
separate. Include the full cost of verification in any adoption decision.

After the first five predictions have been graded, use their original
basenames (in order) in `$sourceLedgers`. Build the test summary once after
GPU release. It is tied to the exact source submissions, run names and pinned
exercise revision. Known test method names are checked against the registered
suite. Test counts, names and outputs stay out of the public repository.

```powershell
py -3.13 -I -B -S scripts/public_pilot.py notes $sourceLedgers
py -3.13 -I -B -S scripts/live.py revise notice $sourceLedgers
py -3.13 -I -B -S scripts/public_pilot.py revision $noticeLedger
py -3.13 -I -B -S scripts/live.py revise feedback $sourceLedgers
py -3.13 -I -B -S scripts/public_pilot.py revision $feedbackLedger
```

Use `--case NAME` repeatedly to divide a generation into shorter sessions.
Supply the complete collection of released retry ledgers for that arm to
`revision`. Missing tasks, duplicate IDs, mixed modes and attempts to retry
an originally passing task are rejected. A feedback hint can reveal part
of a project requirement, so report each retry independently from the
first-attempt score.

### Can reading project tests help with the missing contract?

After the first attempt, the failure notice and the named-failure retry
each solved zero of five exercises. Exposing test names may be insufficient
to show a required exception, call signature or ordering. Try two further
revisions independently from the same original code. Fix the split before
generation. Sort each upstream module's unique test methods by name and
use even positions for A and odd positions for B, starting at zero.

For each arm append just the selected methods to the **notice** prompt.
Neither arm receives failure names, the other half's source, previous
retry results or any reference solution. Keep the complete original
tests as the grader. Run the A arm in exercise order and B in reverse.
Report solved modules, visible passes, undisclosed passes and the costs
of each separate attempt. A missing or unverifiable test report cannot
count as a pass. Use the same positions for the notice control.

The main question is whether any additional complete module is solved
without losing one and whether improvement extends to the unshown half.
Count gains **and** regressions there. A change confined to exposed tests
does not support generalization. These are exploratory paired observations
on five known exercises. Their two halves are correlated. A positive
finding requires separate tasks before any deployment recommendation.

```powershell
py -3.13 -I -B -S scripts/live.py revise tests_a $sourceLedgers
py -3.13 -I -B -S scripts/live.py revise tests_b $sourceLedgers --case transpose --case simple-linked-list --case phone-number --case list-ops --case grade-school
py -3.13 -I -B -S scripts/public_pilot.py contrast --notice $noticeLedger --tests-a $splitA --tests-b $splitB
```

The example assumes all five original modules failed. Omit any originally
correct ones from explicit selections. The contrast command regrades three
complete programs per failed task in separate runs of the WASI worker.

### Does the first answer keep the model stuck?

The two partial-test attempts improved test counts without solving a
single module. List-ops returned the exact first answer on all four
retries, including both partial-test conditions. Compare the two existing
partial-test prompts to `fresh_a` and `fresh_b`. Change **only** the
assistant's previous file to a fixed one-line comment saying it has
been omitted. Retain the starter file, system message, user follow-up,
selected tests, generation limits and the independent full test suite.
This changes the available history and token cost together. It does
not isolate the effects of speculative decoding.

Run fresh B first in exercise order and fresh A second in reverse order.
Grade every original failure. Compare exposed and unshown test gains
and regressions relative to each matching partial-test retry. Report
whole modules first and never count the same module twice as an independent
task. Require a whole-module gain with no whole-module losses and a
positive change on unshown tests to warrant confirmation elsewhere.

```powershell
py -3.13 -I -B -S scripts/live.py revise fresh_b $sourceLedgers
py -3.13 -I -B -S scripts/live.py revise fresh_a $sourceLedgers --case transpose --case simple-linked-list --case phone-number --case list-ops --case grade-school
py -3.13 -I -B -S scripts/public_pilot.py redraft --tests-a $splitA --tests-b $splitB --fresh-a $freshA --fresh-b $freshB
```

## Reproduce

From a trusted checkout on the approved Windows installation, first obtain
the external inputs and verify the grading controls. Use a separate CPU
window after GPU teardown for all execution checks.

```powershell
py -3.13 -I -B -S scripts/public_pilot.py fetch
py -3.13 -I -B -S scripts/public_pilot.py verify
py -3.13 -I -B -S scripts/public_pilot.py controls
py -3.13 -I -B -S scripts/public_pilot.py reference human
py -3.13 -I -B -S scripts/public_pilot.py reference mbpp
py -3.13 -I -B -S scripts/public_pilot.py reference exercises
```

For each dataset run the first case, close the engine and grade it. Verify
the plumbing before processing the remainder. Use `bfcl`, `human`, `mbpp`,
`exercises` or any follow-up name from the tables. Run `reference` with
each additional EvalPlus batch first. The arguments after
`grade DATASET` are basenames printed by
the live command. A shortened session can use `chunk --range 1 4` for records
at positions 1, 2 and 3. The final grade requires the exact original sequence
without gaps, repeated IDs or incomplete ledgers.

```powershell
py -3.13 -I -B -S scripts/live.py public bfcl first
py -3.13 -I -B -S scripts/public_pilot.py grade bfcl $firstLedger
py -3.13 -I -B -S scripts/live.py public bfcl rest
py -3.13 -I -B -S scripts/public_pilot.py grade bfcl $firstLedger $remainingLedger
```

Only aggregate measurements and checksummed download instructions belong in
the repository. The dataset cards for [BFCL](https://huggingface.co/datasets/gorilla-llm/Berkeley-Function-Calling-Leaderboard)
and EvalPlus list Apache-2.0. The Aider repository credits Exercism and links
to its language tracks. [Exercism Python](https://github.com/exercism/python/blob/main/LICENSE)
uses MIT. Keep upstream notices with any separately redistributed material.
Model weights, runtime packages, task data, local paths, predictions, reference
solutions and private telemetry are excluded from source control and source kits.
