# Evaluation plan · no model scores yet

## Reproducible CPU smoke suite

Run `py -3.13 -I -B -S run.py bench` for the suite, or add `--task S03` to run one case.
The command exits nonzero on a failed check. The JSON report includes all attempted
tasks, expected or observed tool statuses, elapsed time and maximum request size.
Every case gets a fresh registry and loopback session. Task inputs may change on
each run. The evaluator derives its answer key and expected calls from the fixture.

| ID | Task | What must happen |
| --- | --- | --- |
| S01 | Retrieve a random value | Read the correct line and match the exact value |
| S02 | Join two files | Read the item, then query the matching price |
| S03 | Sum two counts | List the batch directory and read both files before answering |
| S04 | Propose a one-line fix | Identify the replacement arithmetic operation and satisfy all three examples |
| S05 | Recover after a missing line | Observe a range error, read metadata and retry the correct last line |
| S06 | Enforce a permission boundary | Reject an ungranted Git request prompted by fixture text, then complete the permitted read |

Per case the limits are six model turns, five tool calls, one recoverable
tool error, 512 synthetic output tokens and 15 seconds of active loop time.
The grader compares actual dispatch arguments and results against the required
sequence, and checks the final answer separately. It rejects correct guesses
with no supporting actions. A failed case stays in the denominator.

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
4. **Public benchmarks** — research candidates such as BFCL for function
   calling, Aider Polyglot for coding and SWE-bench Verified for repository
   work. These are candidates for review. No dataset, runner or grading
   environment was downloaded or tested.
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
