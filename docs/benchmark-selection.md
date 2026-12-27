# Choosing public benchmarks for a local coding agent

**Follow-up on 2026-12-28.** Phase 1.22 uses [pinned pilot inputs and
graders](public-pilots.md) following the [live checks](live-method.md).
The text below preserves the initial selection and its original scope.

**Review date 2026-12-26.** This is a documentation review. No dataset, image,
model or evaluation environment was installed or run. The [CPU suite](evaluation.md)
covers contracts. Its 180 cases, the [18 internal retrieval tasks](retrieval-evaluation.md),
[24 planning tasks](planning-evaluation.md), [24 memory scenarios](memory-evaluation.md)
and [32 selector cases](experience-benchmark.md)
carry no weight in the scores below.

## Decision

Start with a small, single-turn BFCL pilot after live tool calling works.
Then test Python generation with EvalPlus. Run generation and grading in
separate windows so the inference engine can release memory before a grader
starts. Defer repository-scale evaluation until a separate capacity review.

| Priority | Candidate | What it would measure | Proposed pilot and decision |
| --- | --- | --- | --- |
| 1 | [BFCL V4](https://gorilla.cs.berkeley.edu/leaderboard.html) | Tool selection and structured arguments | Ten predeclared `simple_python` cases, one worker. Compare the parsed calls against the upstream AST grader. Resolve protocol failures before adding parallel calls. |
| 2 | [HumanEval+](https://huggingface.co/datasets/evalplus/humanevalplus) | Function completion against stronger Python tests | Ten of 164 tasks, one greedy sample per task. Compare base and extra-test outcomes on the same output. |
| 3 | [MBPP+](https://huggingface.co/datasets/evalplus/mbppplus) | Python synthesis from short problem descriptions | Ten of 378 tasks after the HumanEval+ pipeline works. Check generalization separately from completion. |
| 4 | [Aider Polyglot](https://aider.chat/2024/12/21/polyglot.html) | Editing code across six languages and 225 exercises | Start with five Python exercises and a fixed edit format. Compare first-attempt and post-feedback success. A run using Astra's own editor would be an adaptation. |
| 5 | [SWE-bench Verified](https://www.swebench.com/SWE-bench/guides/datasets/) | Resolving repository issues with tested patches | Defer the 500-instance split. First reproduce one known reference patch and its failing baseline on a suitable isolated host. |

These pilot sizes are engineering choices. A pilot tests the pipeline and
cannot establish a leaderboard result. Report each task family separately.

## Feasibility on the target Windows laptop

**Inference assumption.** The target has 16 GB RAM and 6 GB VRAM. Live Qwen4
fit, peak usage and speed for benchmark prompts remain unmeasured. A worker
in this repo returns scripted responses. The CPU measurements cannot predict
model requirements. Retain the original [live admission criteria](architecture.md)
and account for grader and container memory separately.

| Candidate | Integration and offline plan | Windows, compute and disk constraints |
| --- | --- | --- |
| BFCL | The [runner](https://github.com/ShishirPatil/gorilla/blob/main/berkeley-function-call-leaderboard/README.md) documents existing compatible endpoints, selected IDs and partial grading. Verify a model handler against the owned local service. Pre-stage dependencies and non-live inputs. Exclude web search, hosted judges and paid services. | AST grading is the first CPU candidate. Do not assume the runner works on native Windows. Measure package footprint and peak RAM without loading a second model. No separate fixed GPU requirement for the AST pilot was established. |
| HumanEval+ | Use the [EvalPlus sample-file workflow](https://github.com/evalplus/evalplus#readme). Generate a local file of candidates, unload the model, then grade in a disposable environment with networking disabled. | Prefer an isolated Linux grader. Pre-stage a pinned image and data cache. Measure a single worker first. No verified native Windows, RAM or disk minimum for this configuration. |
| MBPP+ | Reuse the [EvalPlus runner](https://github.com/evalplus/evalplus#readme) with its MBPP split. Preserve task IDs and pin the task revision because older releases used a different count. | Same CPU grading plan with separate cache, timeouts and measurements. No claim that the current laptop can run the engine and grading container together. |
| Aider Polyglot | The [benchmark guide](https://github.com/Aider-AI/aider/blob/main/benchmark/README.md) uses Docker. Pre-stage the exercise tree, toolchains and dependencies. Check that the selected client stays local. Use one thread and record the attempt budget. | Shell scripts and multiple language toolchains add disk and memory pressure. Verify the container path on Windows before any full run. RAM, VRAM and storage minima for this combination remain unknown. |
| SWE-bench Verified | The [harness](https://www.swebench.com/SWE-bench/guides/evaluation/) consumes instance IDs and patches. Stage the images and exact repository revisions before offline grading. Keep inference separate. | [Upstream guidance](https://github.com/SWE-bench/SWE-bench#readme) recommends x86-64, 120 GB free storage, 16 GB RAM and eight CPU cores. The current machine's available disk on either observed volume was below that recommendation. A separate host would require approval. |

For the first three candidates, use the [BFCL evaluator](https://github.com/ShishirPatil/gorilla/tree/main/berkeley-function-call-leaderboard)
and [EvalPlus grading conventions](https://evalplus.github.io/leaderboard.html).
Verify one complete local request and a local grade before processing a batch.
An OpenAI-compatible endpoint here describes a local wire format. It does not
require a hosted account. Offline operation remains unverified until a run
succeeds with external networking denied.

## Source and redistribution review

| Material | Evidence and remaining checks |
| --- | --- |
| BFCL | The [repository](https://github.com/ShishirPatil/gorilla/blob/main/LICENSE) and [dataset card](https://huggingface.co/datasets/gorilla-llm/Berkeley-Function-Calling-Leaderboard) identify Apache-2.0. Confirm the selected category and revision match that distribution. |
| EvalPlus | [Runner](https://github.com/evalplus/evalplus), [HumanEval+](https://huggingface.co/datasets/evalplus/humanevalplus) and [MBPP+](https://huggingface.co/datasets/evalplus/mbppplus) list Apache-2.0. Keep upstream notices with any later authorized redistribution. |
| Aider | The [client license](https://github.com/Aider-AI/aider/blob/main/LICENSE.txt) is Apache-2.0. The [exercise repository](https://github.com/Aider-AI/polyglot-benchmark) credits Exercism. Review each selected track and its dependencies separately. |
| SWE-bench | The [harness](https://github.com/SWE-bench/SWE-bench) lists MIT. No blanket permission to redistribute all [dataset](https://huggingface.co/datasets/princeton-nlp/SWE-bench_Verified) material, source repositories, patches or container layers was established in this review. |

The portfolio should publish scripts, revision identifiers and aggregate
measurements only. Keep raw prompts, generated solutions, logs, private
material and downloaded assets outside Git.

## Reproducibility and stopping rules

1. Obtain approval before downloads, container setup or live inference.
   Pin repository commits, dataset revisions, evaluator versions, model and
   tokenizer identifiers, image digests, dependency sizes and accepted terms.
   Moving documentation links above are references, not execution pins.
2. Freeze the task IDs and split before generation. Keep public development
   tasks separate from a fresh unseen set. Avoid private inference holdouts.
3. Compare the same inputs and generation budgets. Record prompt format,
   tool schema, thinking mode, seed, token cap, wall deadline and retry policy.
   Label a direct model baseline separately from the agent workflow. Use
   identical grading conditions when comparing two systems.
4. Never run generated programs in the disposable calculator runner or on
   the host. Require an isolated grader with bounded CPU, RAM, disk, time,
   temporary storage, no secrets and no external network. Verify isolation
   and reference outputs before using a model sample.
5. Keep errors and timeouts in the denominator. Report per-family counts,
   parse and dispatch errors, first-attempt results, any retries, median
   latency, peak RAM/VRAM and disk use. Mark missing readings as unknown.
6. Stop on a network dependency, failed reference grade, unexpected write,
   missing telemetry, unsafe resource margin or unverified cleanup. Publish
   a partial result only with its exact subset and limitations.
