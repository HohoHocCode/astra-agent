# Evaluation plan · no model scores yet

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
