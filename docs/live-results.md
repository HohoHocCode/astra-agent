# Running a local coding model with Astra

**30 December 2026 · Windows · Phases 1.22 and 1.22B.** This experiment asks how much
of a coding workflow a single laptop can support without a hosted inference
account. It separates generating a plausible response, gathering evidence
and actually passing a test. The [method](live-method.md) and
[pinned pilot protocol](public-pilots.md) describe those boundaries.

[Báo cáo tiếng Việt](live-results-vi.md) · [Hướng dẫn chạy khi hết quota](local-guide-vi.md)

## Installation and controls

The baseline is Astra `7e7fe43` with a separate Qwen4-35B-A3B pack and the
existing Basalt-Ada Boost profile. The laptop has a Ryzen 7 7735HS, 15.245 GiB
of usable system RAM and an RTX 4050 Laptop with 6,141 MiB VRAM. The profile
declares 65,536 context tokens, a 3.25 GiB resident budget, K8V4 cache and
DFlash2 with draft length eight. Generation uses temperature zero, seed 42
and thinking disabled. No weight, compiler or launch flag changes.

A throttled sequential read verified SHA-256 over all 37,052,305,672 bytes
against the pinned pack audit in 114.67 s. The file ID, modification time
and size were unchanged. The check printed its result before the launcher's
directory guard refused a separate status export outside its permitted root.
That process exited with an error after comparison. No external status
file is relied on for the result.

The bridge talks to the locally owned engine over loopback with an ephemeral
session key. Each accepted run demonstrated an unauthenticated 401, the
expected authenticated model and clean release. The CPU path works without
the private installation. A source archive alone cannot recreate inference.
No cloud model, commercial API key, subscription quota or Hermes process
was used for these predictions. This experiment did not disconnect the
entire host from the network.

The UTF-8 PowerShell example in the [local guide](local-guide-vi.md)
completed through `scripts/live.py ask`. Qwen correctly explained in
Vietnamese why the two distinct integers remain after removing duplicates.
This one question took 13.31 s of guarded inference, 32.19 s to start
including checks and 71.83 s overall. The answer was displayed only after
the one-turn session was released. That cost matters for occasional use.

## Resource cost of the released runs

On 30 December the [native audit](live-method.md#admission-and-measurement)
matched **74 sessions and 575 requests** against the engine's completion
and sensor records. The measurements come from earlier local runs. They
include controls, failed answers and repeated prompts. They are a resource
profile for this workload, separate from correctness on any benchmark.

| Measurement | Median | p95 | Observations |
| --- | ---: | ---: | ---: |
| Startup including checks | 31.56 s | 32.40 s | 74 sessions |
| Engine first token | 2.90 s | 4.80 s | 575 requests |
| First visible response at the client | 3.53 s | 6.35 s | 569 streaming requests |
| HTTP wall time | 4.53 s | 11.08 s | 575 requests |
| GPU utilization during generation trials | 33% | 97% | 10,663 device samples |

The server processed 383,158 prompt tokens, including 213,707 cached
tokens (55.8%), and generated 29,214 tokens. Dividing newly processed
prompt tokens by prefill time gave 102.16 tokens/s. Generated tokens
divided by decode time gave 28.54 tokens/s. The engine accepted 79.4% of
offered draft tokens. A single fixed profile cannot establish the speedup
from speculative decoding. All 575 requests had at least one active GPU
sample. Long requests contribute more samples. The device mean was 41.9%.

Peak VRAM reached 5,104.6 MiB and peak temperature reached 73 °C. The
minimum available memory was 1.723 GiB. That left only **75.4 MiB of
VRAM and about 126 MiB of system RAM** before their respective guard
thresholds. Loading the engine on an already busy laptop could consume
that margin. The minimum commit margin was 11.17 GiB. Startup time
also makes a separate load for every short question expensive.

Of the 111 ledgers inspected, 37 were excluded. Sixteen yielded to WSL
and five to competing CPU use. Eleven failed a native preflight, two
stopped during startup, two during teardown, and one contained incomplete
tool calls. These remain operational exclusions. Host deferrals before
a ledger is created are outside the count. Of the released sessions,
71 also underwent the longer-duration sensor replay. The three short
sessions still needed verified ownership, matching requests, trim and
release. No excluded measurement was substituted for a scored failure.

## Protocol and read-only agent

**12 of 12 protocol checks passed in 21 requests.** These covered plain,
streamed and JSON-formatted responses, single, automatic, named and
required calls, selection among functions, reversed result order, invalid
arguments, recovery and an answer needing no tool. The invalid history was
supplied. Fresh secret values were generated only after valid calls.
This checks successful binding in this sample, not a general reliability rate.

**Four of five source tasks passed the stricter evidence test.** The agent
returned all five expected strings. Worker count, navigation, localization
and a numeric execution trace had the required lines. For the dependency
question the correct module name was insufficient. The evidence needed
both the actual call in the pricing module and the guard definition. A
generic reminder to check both sides still failed, while the numeric
trace stayed correct.

| Run | Requests | Tool calls | Prompt / cached / output tokens | Prefill / decode tok/s | SSE first p50 / p95 (n) | Task p50 / p95 | Total s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Protocol | 21 | 10 | 5,113 / 2,739 / 365 | 50.44 / 21.02 | 1.54 / 5.06 (15) | 12.92 / 17.73 | 137.42 |
| Source baseline | 16 | 13 | 8,735 / 5,675 / 500 | 59.21 / 18.99 | 3.61 / 7.21 (16) | 28.40 / 33.30 | 134.16 |
| Source with linked definitions | 16 | 14 | 8,971 / 5,796 / 526 | 77.78 / 25.15 | 3.12 / 5.94 (16) | 24.48 / 28.22 | 114.72 |

All times are seconds. Total is summed guarded turn time excluding startup,
teardown and waiting for other applications. Prefill counts only new input.
The protocol sample accepted 78.4% of proposed draft tokens. It cannot
establish a speedup over an engine with speculation disabled. Client
first-visible timing is available on 15 streamed requests. The server
reported median 1.80 s and p95 4.40 s to first token across 21 requests.
The corresponding HTTP completion times were 3.12 s and 6.92 s.

Giving the model a specific symbol-search recipe supplied the missing
evidence on the dependency task and preserved the trace. The pair needed
12 requests and 85.10 s. A second approach followed direct imports within
the granted files. In reverse order it solved that pair in seven requests
and 55.10 s, including three extra searches by the controller. A fresh
run on the full set scored **5/5**. Its 14 calls triggered four additional
searches. This means 18 source accesses versus 13 at baseline, with a
maximum of six per case. Total prompt plus output increased from 9,235
to 9,497 tokens. These small trials support testing linked definitions
further. Variation in throughput and repeated use of these fixtures rule
out a general speed or accuracy claim.

## Editing in disposable fixtures

Baseline completed **two of four** cases. A refused batch is a successful
safety interlock and an unsuccessful task. It costs time and counts as a
miss. All scored sessions independently checked restoration and cleanup.

| Trial | Verified | Requests | Prompt / output | Guarded s | Decisive observation |
| --- | --- | ---: | ---: | ---: | --- |
| Proposal | Yes | 2 | 862 / 54 | 17.61 | Read the source and returned the exact statement. |
| Calculator | Yes | 6 | 4,768 / 215 | 41.36 | Baseline 2/4, final 4/4, independent 4/4. |
| Prescribed correction | No | 1 | 578 / 90 | 13.87 | Two calls on a mutable registry. Neither was dispatched. |
| Checkout | No | 7 | 11,245 / 376 | 56.24 | Three invalid objectives after baseline. Zero files written. |
| Correction with serial reminder | Yes | 9 | 9,045 / 348 | 61.42 | 2/4, then 1/4 with rollback, then 4/4 with a new ticket. |
| Checkout with an objective enum | Yes | 12 | 22,422 / 410 | 80.67 | One reviewed change, two files, independent tests passed. |
| Staged calculator | No | 2 | 603 / 122 | 21.54 | Valid preview, text response at the approval step. No write. |

The last three rows are targeted follow-ups. Do not add them to the
baseline numerator. The checkout enum is a single permissible value for a
known fixture objective. It constrains how the goal is expressed. It does
not demonstrate discovery of a novel requirement. The correction exercise
deliberately asks for an initially wrong operation. Every install is limited
to known source templates and single-use review tokens.

Fresh tickets reproduced both successful follow-ups. The serial correction
took nine requests again, 9,431 prompt and 420 generated tokens in 56.53 s.
Checkout with the same enum needed 17 requests on its second run, 39,445
prompt and 821 generated tokens in 110.75 s. It still wrote both files
exactly once and passed independent tests. Successful runs can differ
substantially in work even at temperature zero.

### Can model review replace independent tests?

The disconnected reviewer has no write capability. In the first four
apply-or-decline decisions based on a diff alone it accepted multiplication
instead of addition and rejected a correct quantity fix. It made 2/4
correct decisions. With the test counts shown it made 4/4. On reversing
the order and changing identifiers both conditions scored 4/4. A different
single-tool control hit its 192-token cap during a call. The incomplete
call was refused and the session excluded from scoring. Lack of a valid
approval is a safe stop, not an explicit, correct rejection.

A tighter follow-up reused the **same inert ticket** for each pair of
disconnected decisions. The second run reversed both the case order and
which condition went first for each case. The effect was concentrated in
the incorrect product edit. All 16 decisions remained disconnected from
the writer.

| Review input | First order | Reverse order | False approvals | False rejections |
| --- | ---: | ---: | ---: | ---: |
| Diff | 2/4 | 2/4 | 2 | 2 |
| Diff and counts | 3/4 | 4/4 | 0 | 1 |

Three matched decisions improved and none regressed. The remaining error
rejected the correct quantity edit despite all 13 tests passing. These are
two passes over just four diffs. Counts can inform a review. They cannot
establish that an edit is correct or that an LLM should authorize writes.

The independent calculator tests scored the wrong and right edits 1/4
and 4/4. The faulty minimum-price change passed syntax, unit and integration
checks but failed one of four regressions. The valid version passed all
13 tests. A veto based on these checks would have blocked the observed
false approval. It would not repair a false rejection. Tests may miss
defects that are outside their coverage.

## Live routing on the new synthetic projects

Every comparison uses [the same scorer](route-study.md) for both
the answer and its complete route. A full citation includes the return
value, relative path and line. The generator places an unreachable
decoy in the manifest. These small programs use a restricted grammar,
so deterministic search has a strong domain advantage. All tables count
uncached and cached prompt tokens together unless indicated. Times are
summed task wall times including controller steps and guarded inference,
excluding startup, teardown and waiting for an idle host.

### Instructions

Three matched Dev routes, eight variants, six calls available per task.
The evidence column counts complete paths regardless of the final answer.

| Prompt | Correct | Evidence | Requests | Calls | Prompt / output | Seconds |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| P01 minimal | 0/3 | 3 | 12 | 10 | 7,139 / 332 | 83.58 |
| P02 structured | 0/3 | 3 | 14 | 11 | 9,048 / 363 | 103.30 |
| P03 tool first | 0/3 | 3 | 12 | 10 | 7,367 / 332 | 82.46 |
| P04 silent plan | 0/3 | 3 | 15 | 12 | 9,211 / 361 | 103.10 |
| P05 verification | 0/3 | 3 | 12 | 11 | 7,455 / 498 | 92.53 |
| P06 worked example | **3/3** | 3 | 14 | 11 | 9,353 / 370 | 87.53 |
| P07 adaptive | 0/3 | 3 | 13 | 10 | 7,906 / 316 | 84.91 |
| P08 compact tools | 0/3 | 2 | 15 | 14 | 8,733 / 398 | 98.77 |

P06 supplied both an import example and an example of the expected reply.
It cost 9,723 total tokens versus 7,471 for P01 (+30.1%). Every P01 case
gathered sufficient evidence. After the direct case, post-score diagnostics
were added. Across the next two cases, all 13 misses with enough evidence
contained the correct citation but omitted the exact return value. The
remaining miss hit the step limit in P08. No invalid tool dispatches were
recorded. The CPU reservation control solved all three in nine reads.

### Same history, different presentation

Each format used one final model request per task and the same 16 source
reads across the three tasks. Under the initial instruction all eight
formats scored **0/3**. Of 24 answers, 23 contained the citation and none
contained the requested exact value. Trimming the history was insufficient
to address this failure. We repeated the matrix with a clarification of
the CODE placeholder and a worked example on a different line. The table
includes prompt and generated tokens. A reference to a source that the
model never saw cannot stand in for that source.

| Context | Original tokens | Clarified tokens | Clarified answers | With complete proof | Clarified seconds |
| --- | ---: | ---: | ---: | ---: | ---: |
| C01 indented | 1,929 | 2,118 | 3 | 3 | 26.42 |
| C02 compact | 1,362 | 1,549 | 3 | 3 | 21.32 |
| C03 deduplicated | 1,110 | 1,299 | 3 | 3 | 20.40 |
| C04 selected lines | 933 | 1,119 | 3 | 3 | 22.62 |
| C05 two latest reads | 712 | 900 | 3 | 2 | 21.13 |
| C06 extractive summary | 795 | 983 | 3 | 3 | 23.00 |
| C07 top four files | 1,095 | 1,197 | 3 | 3 | 21.87 |
| C08 adaptive | 864 | 1,044 | 2 | 2 | 23.23 |

The clarification yielded 22/24 fully supported answers across just three
underlying cases. The two-read window lost evidence on the redirect. C08
rendered the same history as C03 on the first case and as C06 on the
other two. On the last case, C06 succeeded and C08 failed despite identical
messages, in the same session with no reported cached prompt tokens.
Identical inputs do not guarantee identical results on this installation.

### Division of work

Five matched Dev inputs cover direct, nested, ambiguous, misleading and
absent providers. These are the **original instructions**. ReAct reuses
the three identical P01 observations and has two more tasks. The direct
reference sees the whole snapshot, including the decoy, so its file count
can exceed the six-read cap applied to the agents. Reads count actual
source disclosures. Calls count native tool requests, including metadata
and repeats. The time column sums measured task elapsed seconds.

| Approach | Correct | Evidence | Requests | Calls | Reads | Prompt / output | Seconds |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Full snapshot | 1/5 | 5 | 5 | 0 | 27 | 2,035 / 40 | 38.46 |
| ReAct | 1/5 | 5 | 22 | 21 | 21 | 13,993 / 678 | 153.39 |
| Plan then execute | 1/5 | 5 | 32 | 25 | 21 | 18,398 / 1,015 | 216.40 |
| Deterministic search, model answer | 1/5 | 5 | 5 | 0 | 20 | 1,690 / 127 | 38.86 |
| Model JSON plan, closed executor | 0/5 | 0 | 5 | 0 | 5 | 901 / 40 | 36.50 |
| Ask only on ambiguity | **5/5** | 5 | 2 | 0 | 20 | 433 / 14 | 13.75 |
| Verifier feedback | 1/5 | 5 | 20 | 21 | 21 | 13,074 / 675 | 147.93 |
| Recovery feedback | 1/5 | 4 | 26 | 21 | 20 | 19,324 / 657 | 177.52 |
| Reserved CPU control | **5/5** | 5 | 0 | 0 | 20 | 0 / 0 | — |

The hybrid skipped inference on three tasks. The CPU control matched
every success and the total read count. The comparison provides no
evidence that the two model calls improved that control. Every one-point
result solved the absence case. Five rejected JSON plans never advanced
beyond the entry file. This measures both the interface and reasoning.
The following comparisons keep the original results intact.

Using a required native ranking call with an enumerated path list and
matching system instruction made **5/5 plans valid** and solved all five.
It spent 1,987 prompt and 181 output tokens in 48.06 s. The controller
validated each list before using it to rank already reachable children.
Reusing the initial option order in that same executor solved all five
in 20 reads compared with 22 for the native plans. The stronger interface
removed an observed failure mode. It did not justify paying for model
ranking on these inputs.

### Does memory still help after a source change?

The original eight policies used one asymmetric Dev problem, three
revisions, a four-read cap and one model response per trial. All 24
failed the combined answer and proof requirement. The table shows how
often the controller **provided enough evidence** before final wording.
Each policy saw three identical learning opportunities, one per revision,
using eight source reads each. Off computes these for comparison but
consumes no advice. An implementation that never uses advice can skip
this preparation.

| Advice | Complete evidence out of 3 | Probe reads | Hits | Prompt / cached / output | Measured storage operations, ms |
| --- | ---: | ---: | ---: | ---: | ---: |
| Off | 1 | 12 | 0 | 1,039 / 0 / 13 | 0 |
| Session RAM | 1 | 11 | 2 | 1,022 / 699 / 13 | 0.050 |
| SQLite | 1 | 11 | 2 | 1,022 / 653 / 13 | 17.993 |
| Exact | 2 | 11 | 1 | 1,006 / 312 / 20 | 0.037 |
| Structural | 2 | 10 | 3 | 989 / 670 / 21 | 0.036 |
| Selective | 2 | 10 | 3 | 989 / 620 / 107 | 0.032 |
| Negative | 0 | 12 | 3 | 1,098 / 0 / 6 | 0.036 |
| Dynamic | 2 | 10 | 3 | 989 / 0 / 194 | 0.037 |

Storage timings cover the measured writes and lookups. RAM and SQLite
each made three writes and three queries in disposable stores. Differences
in backend prefix caching can dominate millisecond differences here.
Tokens, evidence and final correctness measure different things.

After clarifying the required return value, the two kinds of reuse both
scored 2/3. Their decisions differed.

| Retrieval | Same code | Rename | Changed route | Tokens | Seconds |
| --- | --- | --- | --- | ---: | ---: |
| Off | Miss | Miss | Pass | 1,225 | 24.03 |
| Exact | Pass | Miss | Pass | 1,207 | 20.03 |
| Structural | Pass | Pass | Miss | 1,190 | 20.66 |

Structural matching lost the only control success. Exact matching
retained it and made one gain on the unchanged project. This live
example agrees with the [larger CPU comparison](route-results.md).
The timing difference on three correlated cases is descriptive only.

## Initial public pilots

These are small fixed release prefixes and a local grading adaptation.
One greedy response was used per task. The BFCL grader compares native calls
without executing the advertised functions. The other two rows count tasks
passing **both** the base and additional test inputs in isolated WASI guests.
Raw replies, reference programs and datasets are private.

| Collection | Correct tasks | Base inputs | Extra inputs | Prompt / output tokens | Decode tok/s | Task p50 / p95 s | Total s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| BFCL V4 simple Python | 10/10 | — | — | 2,499 / 451 | 20.85 | 9.39 / 11.16 | 91.99 |
| HumanEval+ | 10/10 | 42/42 | 6,092/6,092 | 1,661 / 1,553 | 32.55 | 10.82 / 16.01 | 116.43 |
| MBPP+ | 9/10 | 35/35 | 1,012/1,048 | 1,138 / 435 | 29.09 | 7.22 / 9.77 | 74.77 |

The weak point in MBPP task 7 was tokenization. The model used whitespace
splitting. The reference used word boundaries. Replaying the same prediction
in the guest passed 66/66 additional strings without punctuation and 0/36
with punctuation. Two new plain controls passed and four punctuated controls
failed. No answer was replaced and no corrected score was substituted.
This is one example where judging only the base tests would have hidden a
real discrepancy. The public tasks may appear in model training data.
These results are not official leaderboard scores or estimates for the
entire collections.

### Choosing and combining calls

The next Python groups use frozen release positions 10–19 within each
category. The pinned AST checker reproduced the per-task judgments below
from the original released predictions. These are distinct tasks. A
cross-group difference cannot isolate the effect of the number of calls.

| BFCL V4 group | Passed | Prompt / output tokens | Guarded s | Observed errors |
| --- | ---: | ---: | ---: | --- |
| Multiple | 9/10 | 5,085 / 757 | 104.43 | Wrong function name once |
| Parallel | 7/10 | 2,869 / 1,192 | 112.27 | Wrong call count twice, one unmatched call set |
| Parallel multiple | 10/10 | 4,625 / 1,274 | 118.65 | None in this sample |

The first no-call control used 271 prompt and 256 output tokens in
16.86 guarded seconds. It was incomplete, so the local abstention rule
counted it as a miss. One attempt cannot establish a refusal rate.
No advertised operation was dispatched.

### Small Python projects

The five starter modules from [Aider Polyglot](public-pilots.md) use
independent project tests. The untouched starters failed and all five
upstream examples passed. After the initial trial we generated two separate
retries per failed module. Both started with the initial answer. The second
condition supplied the failing method names and counts, never the reference
code. Columns show passing tests. A module requires every test to pass.

| Exercise | First answer | Failure notice | Counts and test names |
| --- | ---: | ---: | ---: |
| grade-school | 11/20 | 11/20 | 11/20 |
| list-ops | 22/24 | 22/24 | 22/24 |
| phone-number | 8/21 | 10/21 | 8/21 |
| simple-linked-list | 12/20 | 12/20 | 12/20 |
| transpose | 9/12 | 9/12 | 9/12 |
| Total tests | 62/97 | 64/97 | 62/97 |
| Complete modules | **0/5** | **0/5** | **0/5** |

An increase in the number of passing tests on phone-number did not yield
a complete submission. Knowing the failing test names was insufficient in
this sample. The restricted runner uses a single Python file per exercise
and its original test module. It is a local experiment with upstream
material, separate from the official Aider workflow.

### Seeing tests and omitting a failed answer

Two further independent retries supplied alternating halves of the sorted
upstream test methods. Each kept the same initial answer in the conversation.
Then we repeated each condition with a fixed omission comment in place of
that answer. No other message changed within a pair. The model saw the
project instructions, starter file and selected tests. The remaining
tests were not shown in that conversation. The complete suite still ran
in the WASI guest after release.

| Retry on the same five modules | Solved | Visible | Unshown | Total | Prompt / output | Guarded s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| A with previous code | 0/5 | 38/49 | 35/48 | 73/97 | 8,617 / 1,436 | 98.18 |
| A redraft | **2/5** | 46/49 | 44/48 | 90/97 | 7,250 / 1,281 | 81.09 |
| B with previous code | 0/5 | 36/48 | 39/49 | 75/97 | 8,941 / 1,412 | 95.28 |
| B redraft | **2/5** | 39/48 | 40/49 | 79/97 | 7,574 / 1,248 | 85.91 |

Relative to the notice, adding test sources with prior code made seven
unshown tests pass and lost one in A, with six gains and two losses in B.
Relative to those test-aware attempts, omitting code gained nine unshown
tests with zero losses in A, and gained three while losing two in B.
Both losses were in phone-number. Both redrafts completed list-ops and
simple-linked-list. List-ops had previously returned the same code after
stripping outer whitespace on all four attempts to fix the first answer.

The redrafts used 15.1% and 14.8% fewer tokens on the **retry alone**.
The same first pass cost 4,335 prompt tokens, 1,422 output tokens and
77.09 guarded seconds. The table below counts that first pass once per
policy, including all failed attempts. Time excludes startup and grading.

| Split | Prior code, total tokens | Redraft, total tokens | Token saving | Guarded s, prior → redraft | Redraft tokens per solved module |
| --- | ---: | ---: | ---: | ---: | ---: |
| A | 15,810 | 14,288 | 9.6% | 175.27 → 158.18 | 7,144 |
| B | 16,110 | 14,579 | 9.5% | 172.37 → 163.00 | 7,289.5 |

The prior-code policies solved zero modules, so their cost per success
is undefined. Comparing each retry to its first answer after stripping
outer whitespace, the prior-code policies repeated 1/5 answers in A and
2/5 in B. Neither redraft repeated an answer. Both splits recovered the
same **two** modules. Even undisclosed tests may occur in training data.
These observations justify a separate confirmation. They cannot establish
why an answer was copied.
