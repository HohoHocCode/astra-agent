# Context Builder v2 · registered comparison

Base revision `c2ba6cc` on `feature/repowise-integration`. The question is
whether the agent receives more complete evidence **given the same ranked
files**. A different question is whether the agent can fix a bug. This
CPU study cannot establish repair ability, human usefulness or quota savings.

## Inputs and blinding

* Use the same verified public snapshots and exclusions as
  [1.24](repowise-benchmarks.md#source-coverage). Never run upstream code.
  Prepare fresh questions independently of selection code. In each project
  use eight Dev questions and twelve Check questions. Each Check project
  contributes two definitions, callers, dependencies, bug investigations,
  impacts and tests. A bug question can describe a failure condition in
  existing code. No claim of a confirmed upstream defect follows.
* Register 24 synthetic Dev probes in the same six groups. These are for
  structural checks and diagnostics only. Do not pool them with OSS results.
  Require exact anchor text at the recorded path and 1-based line, inside a
  predeclared relevant range. Reject duplicates, invalid or unscorable
  inputs before comparing systems. No substitution after scoring.
* Register all questions, labels and ranges before Dev selection. A separate
  check may validate their structural integrity without retrieval. Keep
  labels, task IDs and categories out of the builder, ranking and packing.
  No training on previous Check questions. Hold the new Check results back
  until the primary candidate, source digests, configuration and scoring
  are committed. The two projects are familiar. Check tests new questions
  within projects, not transfer to unseen repositories.
* The primary comparison uses **BM25**. Graph is the secondary control,
  with the same extraction methods. Each pair shares one ranked top five,
  including order and reasons. No new index, model or Repowise call.
  Never change retrieval to recover a builder miss.

## Measurement and choice

The baseline C0 is the unmodified 1.24 micro brief. C1 adds bounded AST
windows with lexical matches. C2 adds intent and scoring. C3 tests global
packing. C4 adds local relation cues and overlap handling. Compare P0
round robin, P1 descending score, P2 score per byte and P3 incremental
coverage. On Dev remove one component at a time from the integrated option
to study intent, relations, overlap and packing. Retain the simpler method
on a tie. If a component duplicates an existing arm, reuse that arm.

Score each question against every required source line. A credit requires
all anchors in verified spans, no external fallback and a serialized prompt
of at most **12,288 UTF-8 bytes** including LF. Serialized evidence alone
has at most **8,192 bytes**. An oversized or empty packet never earns
credit. Report overall and file-eligible denominators, paired gains and
losses, pooled required-line recall, covered lines inside annotated ranges
divided by all delivered lines (a precision proxy), exact-span verification,
duplicate positions and repeated nonblank line content, prompt fit, file
and byte totals. Repeated text is descriptive. Identical lines at different
source positions are different evidence.

Compute two feasibility bounds in the scorer only. Count the questions
whose required files are present. Separately try packing just the required
lines with actual JSON overhead. A successful witness demonstrates enough
room. Failure of one constructed witness is inconclusive. A hard lower
bound from the UTF-8 bytes of the unique required lines can rule out a fit.
Report missing files, absent candidates, low rank, budget, missing related
evidence, overlap and packet overflow separately. Never infer a causal
reason from the final score alone.

Time complete builder work from a fixed ranking through verification and
serialization, including AST analysis. Exclude snapshot creation, ranking,
diagnostics, grading and BPE counting. Use a warm-up then three timed
passes per question and method, rotate order, require identical bytes,
report median per question and nearest-rank p95 across questions. Check
the difference between the candidate and C0 p95s. Measure the full packet
with the registered Qwen raw CPU tokenizer, without chat formatting.
Keep these counts separate from actual model or account usage. Keep all
raw packets, traces, caches and source archives local.

**Dev gate.** A candidate must gain at least 2/16 public BM25 Dev cases
without losing any C0 success, with no source or size violations. Prefer
candidates meeting the time and token targets below. Then prefer more
complete cases, more covered required lines, fewer tokens and the simpler
arm, in that order. Stop if none qualify. Inspect failure reasons only on
Dev. Freeze one candidate before scoring Check. Check compares only C0
and this candidate, once per native ranking, with timing repeats as above.
Report the fixed denominator and operational interruptions separately.
Do not iterate on Check.

**Recommendation gate.** On BM25 Check require at least four additional
complete questions out of 24, zero losses, total raw BPE growth at most
10%, p95 growth at most 50 ms and no safety or compatibility regression.
Report the aspirational 65% target (16/24) separately. An alternative with
the identical successful set and at least 20% fewer BPE is an efficiency
candidate only. Publish Graph results separately. No default changes,
including on a pass. Confirm downstream performance with a separate user
signal before any model experiment.

## Operating envelope and rollback

One CPU job at a time. Before heavy work require at least 3 GiB of available
RAM and CPU below 18%. Interrupt the study below 2 GiB. Keep the Windows
job within 200 MiB. Use existing inputs, no new dependencies, WSL, GPU,
daemon, paid inference or external repository edits. Offline CPU tests
need only the standard library. For the optional BPE pass use the existing
fingerprinted tables and separate tokenizer environment. Disable v2 by
omitting the explicit builder option. The reference kit and 1.24 branch
remain independent.
