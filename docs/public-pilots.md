# Small public pilots on a local model

These are measured separately from Astra's scripted tasks and provider routing
experiments. No leaderboard submission, hosted model or remote evaluation job.
The request format is OpenAI-compatible over loopback. The only network stage
in these scripts is explicit data acquisition with `fetch`.

| Input | Frozen sample | Grading boundary |
| --- | --- | --- |
| [Berkeley Function Calling Leaderboard V4](https://gorilla.cs.berkeley.edu/leaderboard.html) | First ten of the 400 `simple_python` records in [bfcl-eval 2025.12.17](https://pypi.org/project/bfcl-eval/2025.12.17/), IDs 0–9 | Upstream Python AST checker and its tool conversion functions. |
| BFCL V4 follow-up | IDs 10–19 separately in `multiple`, `parallel`, `parallel_multiple` and `irrelevance` | Upstream checker for the first three, a separate local abstention check for the last. |
| [HumanEval+](https://huggingface.co/datasets/evalplus/humanevalplus) | Release v0.1.10, IDs 0–9 of 164 | Base then additional inputs against the same greedy sample. |
| [MBPP+](https://huggingface.co/datasets/evalplus/mbppplus) | Release v0.2.0, first ten of 378, IDs 2, 3, 4, 6, 7, 8, 9, 11, 12 and 14 | Same protocol, including tuple inputs on task 2 and set comparisons on 2 and 7. |
| [Aider Polyglot Python](https://github.com/Aider-AI/polyglot-benchmark/tree/7e0611e77b54e2dea774cdc0aa00cf9f7ed6144f/python/exercises/practice) | grade-school, list-ops, phone-number, simple-linked-list, transpose | One proposed replacement per starter module against 97 upstream unit tests. |
| [SWE-bench Verified](https://huggingface.co/datasets/princeton-nlp/SWE-bench_Verified) | Capacity assessment only | The [official harness](https://github.com/SWE-bench/SWE-bench#readme) recommends at least 120 GB free, 16 GB RAM and eight cores on x86-64. Local free space was below the storage recommendation. |

The original BFCL, HumanEval+ and MBPP+ pilots use a fixed release-order prefix. The five Python
exercises were selected for API variety and lack of external services. These
are convenience samples, not random samples or estimates of benchmark-wide
pass rates. No task can be replaced after seeing model behavior.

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

Use exact comparison except the listed set cases and scalar floating point
tolerance. An exception or resource trap fails the affected split. This
method adapts EvalPlus comparison to the selected cases. It does not use
the official native timeout calibration, multiprocessing driver, automatic
code sanitizer or NumPy for comparison. One Markdown fence may be removed.
Do not extrapolate this restricted checker to other IDs. Aider exercises
also use a different one-shot generation and execution protocol from the
[Aider leaderboard](https://aider.chat/docs/leaderboards/). No patch-format
or second-attempt score is claimed.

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
`exercises` or the four follow-up names in the table. The arguments after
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
