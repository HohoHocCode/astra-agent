# Live evaluation design

Astra has a dependency-free CPU path and an explicitly invoked Windows research
path. They share the same request, response and tool contracts. CPU checks do
not start a local model, run a public benchmark or contact a hosted provider.
The research path needs a separately provisioned, approved Boost installation.

## Admission and measurement

The controller validates 21 source files before importing the private launcher
in a separate isolated interpreter. The launcher validates its own original
proofs, model sections, engine, alias, chat template, profile and hardware.
No new endpoint, executable flags, host paths or session key come from the
model. Only the controller can ask the bridge for a verified turn via pipes.
The native job starts suspended, is assigned before resume, and owns its
children. The temporary authentication file is removed after startup.

The initial CPU observation may be repeated if every other condition passes.
This screen is advisory. Both native preflights still run under the original
exclusive lock. Require AC, CPU below 18% over a five-second sample, available
RAM at least 5.85 GiB, idle GPU, no competing compute process, no WSL VM and
at most 160 MiB VRAM allocated before launch. The runtime guard requires peak
VRAM below 5,180 MiB, temperature below 82 °C, available RAM at least 1.60 GiB,
positive commit margin and at least 5.5 GiB free on the system disk.
Native cooldown, power validity and sampler failure behavior are unchanged.

Additional courtesy checks yield the Astra job on loss of the controller, a
foreign GPU compute PID, WSL activity or lost monitoring. CPU accounting uses
per-process time differences. A sustained four samples at 30% aggregate
external application CPU or 60% total CPU outside the owned tree also yields.
The distinction matters during kernel and disk activity at startup. This
extra heuristic cannot attribute every interrupt to a session. Never change
the priority, lifetime or state of another session.

After calibration and ownership checks, require an unauthenticated 401 and one
authenticated model. Every request uses greedy generation, seed 42, thinking
off and a bounded maximum. Collect body or SSE data with the existing local
client and strict parser. Match usage, cache, draft, timing, finish and server
completion counts. A successful turn includes a verified trim. Trials with
at least eight seconds of HTTP work also require the original independent
sensor replay. Ordinary release still requires all phase and hardware checks,
a zero active job, removal of the local key and closure of the listener.

A run needs a complete release record. Incomplete ledgers are diagnostic
only. Repeated attempts, cancellations and technical failures are reported
separately. A completed task can still receive a failing score. A generated
public sample is ungraded until independently evaluated. Store only raw
predictions needed for grading in the private cache. Never push them.

After all engines have stopped, run the following read-only audit on the
original machine. It requires the installation, local session records and
native sensor logs. It prints no inputs, outputs, file names or local paths.

```powershell
py -3.13 -I -B -S scripts/live_audit.py
```

The audit pairs each accepted ledger with exactly one native completion.
A 30-second session-creation window narrows candidates. The ordered turn
records, released guard fields, authentication check and zero active job
must agree. A missing or ambiguous match fails the audit. Explicit aborts
are counted by category. A live or truncated ledger without a release
is an error. Host deferrals before creating a ledger are outside these
counts. This verifies consistency between the local records. It does not
authenticate those records against malicious changes.

GPU utilization comes from existing device-wide samples during active
`trial:turnN` phases. Report the distribution over samples and how many
requests received no sample. Longer requests contribute more observations.
These measurements include other activity on the device. They do not
separate prefill and decode. Combined timing covers all completed sessions,
including unsuccessful tasks, controls and duplicate prompts. Accuracy
always comes from each separate task grader.

## What counts as success

* **Protocol.** Separate non-streamed, streamed and JSON-in-text answers.
  Tool trials require a parsed native call with valid ID, name and arguments.
  Create each random 48-bit value only after the call passes. For two calls,
  return the tool messages in reverse order and require the requested answer
  order. A seeded ill-typed call tests recovery after a validation error. It
  does not estimate how often the model generates malformed arguments.
* **Agent.** Run the existing sequential loop against synthetic manifests.
  Correct text without the relevant current source lines fails. Check
  quantity propagation using the invoice call site and the pricing function.
  On writes allow only the calculator and checkout templates. Verify the
  physical snapshot, trusted tests, single-use preview, rollback and cleanup.
  These trials do not grant general-purpose file editing or shell execution.
* **Live policy screens.** Use the new [route family](route-study.md). All
  model-facing tasks have a six-call limit unless explicitly recorded.
  A first screen covers direct, ambiguous and nested routes. Test prompts
  P01–P08 and context variants C01–C08 independently. Compare the best
  candidates on other inputs after fixing the decision. Repeat noisy speed
  comparisons in reversed or rotated order. One pass is descriptive only.

### Separate alternatives after the first failures

For read-only work, compare a generic reminder (`--verify`), a concrete
symbol-search recipe (`--guided`) and limited automatic lookups (`--linked`)
to the unchanged bare task. The last option parses only a Python prefix
starting at line one. A directly called import can surface a single literal
signature match from a sibling in the granted manifest. This is a heuristic,
not type inference. Charge at most two additional searches **within** the
six-access cap. The definitions must reach the tool result to count as
evidence. These variants cannot be combined.

The free-form agent rejects every multi-call response on a mutable registry,
including two reads. `repair --mode serial` adds a warning at the end of the
task. `repair --mode staged` moves fixed reads, group planning, validation,
group preview and tests to a deterministic driver. The model still selects
each edit, receives the diff, must return its one-use review ID and interprets
the final test result. A wrong ID, refusal or unexpected batch stops the
trial. Report controller actions separately from model calls. The forced
multiplication exercise measures a prescribed failure and rollback. It does
not show spontaneous error diagnosis. The two-file checkout test makes one
nontrivial variant choice and one forced forwarding choice.

Baseline checkout produced three rejected objective strings after the
correct reads and baseline test. An additional `repair --mode typed --case
checkout` comparison changes just one property. The planning schema now
exposes the actual allowed objective as an enum. It neither rewrites an
argument nor replaces the independent validator. This is a follow-up to a
known failure, not a prospective estimate of performance on other projects.

The first staged calculator proposal stopped at the review step. A text
reply never conveys permission to apply. Compare `review` with
`review --choice` on two correct and two incorrect diffs. This command
has no registry or write implementation. It supplies a fresh ticket for
each dry review. Count exact apply calls, explicit refusals, missing calls,
malformed decisions and acceptance of an incorrect diff separately. The
single-tool control can safely omit a call but cannot explicitly decline.
The alternative requires one of two tools, including `decline_change`.
It does not force an approval. On the existing templates only,
`repair --mode choice` uses the same choice at preview. A refusal or any
invalid decision stops before a write. Never use a review result as a
substitute for checking templates, tests, restoration or user approval.

After an incorrect acceptance in dry review, test one additional condition
with `review --choice --tests`. Compute trusted template test counts before
launch and include just the counts next to each diff. The model cannot set
the counts or trigger writes. Separately evaluate a rule that vetoes an
approval when a test fails. A veto cannot rescue good edits declined by the
model. These four cases were deliberately chosen to have discriminating
checks. They cannot demonstrate that passing tests prove arbitrary edits
correct.

The first reversed-order control changed decisions even with greedy decoding.
Each dry diff had a different synthetic ID. Use `review --paired` to give
both conditions the same ID and diff within each pair. Alternate the order
of presenting counts. Reverse the four cases on a second pass with new
IDs. Compare decisions within pairs. This never reuses an actual credential
or patch ID, and none of the generated calls can be dispatched.

| Group | Variants and limits |
| --- | --- |
| Prompt | Minimal, structured goal, tool-first, silent planning, verification, one example, adaptive retry advice and shorter schema. |
| Context | Indented history, compact JSON, deduplicated files, filtered source lines, last two reads, extractive summary, four-file retrieval and size-adaptive extraction. Same deterministic paid history per task. |
| Architecture | Direct full snapshot, ReAct, plan then execute, deterministic retrieval with LLM answer, LLM ranking with closed executor, ambiguity-only hybrid, verifier and recovery guidance. |
| Transfer | Eight hint policies with current-file verification. Offline learning uses one 12-read episode. Report that cost separately. |
| Schema | No tools, names and parameters, or full declarations. Three rotated orders, an immediate identical repeat of each input, identical answer target. |
| Scale | Prefix-growing two-code retrieval. Nominal levels 4K through 64K are targets. Report server-counted tokens separately from UTF-8 input bytes. The 65,536-byte agent request cap is independent of the model's context limit. |

The direct architecture is a full-information reference and can receive more
files than the read-limited agents. An ambiguity-only hybrid can make zero
inference requests. Label those decisions explicitly. Tool guidance can use
the current static index and already opened sources, never the scorer's
answer. A missing certificate, stale branch, incorrect refusal or exhausted
budget remains a failure even if a plausible answer is produced.

## Should the model repeat a machine-readable test result?

An initial staged calculator trial with an explicit decline option reached
4/4 after the edit and in the independent suite, but missed the complete
task. The original result did not store an exact summary indicator. In a
follow-up, record the physical and procedural outcome separately from
an exact final answer. Do not store the text or change the acceptance rule.

Run `repair --mode choice` on calculator, prescribed correction and checkout.
At the final verification step compute a parallel status from the trusted
test record. The model still interprets that record and produces the
official answer. Count potential savings from removing **only** that last
turn. In `--mode reported` the controller actually emits that status and
omits the final generation. Use reverse order and new review tickets. A
refusal or missing test never supplies an affirmative status. Both modes
keep the same preview, model approval, physical checks, independent
suite, rollback, cleanup and task criteria.

Separate matched reanalysis from independent trials. A new ticket can
change an earlier decision, so comparing end-to-end time alone would
confound the saving with different numbers of completed stages.

## Live screening matrix

These selections precede live study generation. They use the Dev shapes and
offline route-access diagnostics. The provider generator is frozen in
`10fcb95`. Use the base revision with six calls unless noted.

| Question | Dev inputs | Reason to include |
| --- | --- | --- |
| Can prompt or tool text change success or request count? | 0, 2, 17 × P01–P08 | Single provider, nested retry and ambiguous fork. |
| Does compression preserve the answer and the entire route? | 1, 3, 6 × C01–C08 | Reachable answer in the paid history, repeated prefix, increasing path length. |
| Which work needs inference? | 0, 2, 17, 27, 7 × eight architectures | Add a stale hint and an exhaustive absence case. ReAct and P01 have the same wire procedure. Reuse their paired observations. |
| Which advice still helps under a change? | 22 × base, rename and drift × eight memory modes, four reads | An asymmetric tree where the same key can be helpful or harmful. Charge the common learning pass separately. |

Report the fully deterministic `reserved` policy on the same inputs as an
algorithmic reference. For live memory and context, several settings can
produce the same response input. Analyze identical payloads as controls.
Do not present these as independent tasks. For recovery guidance, count
the remaining budget after every tool result including duplicates and
failures. Measure task wall time in addition to turn time for zero-call
and multi-stage runs.

Use matched Dev inputs, rotating the order across cases. Repeat prospective
gains on other inputs after locking the shortlist. Repeat speed measurements
in a different order before accepting a cost result. If options have
indistinguishable effects, prefer fewer moving parts. Keep at least one
example from each shape for architecture confirmation where capacity allows.
The route Check partition has already been used for the offline evaluation.
Treat this as a **first live** comparison there, not a new blind benchmark.
Use a fresh episode family if further development would otherwise reuse a
known Check example.

Example of a paired run on an approved idle machine

```powershell
py -3.13 -I -B -S scripts/live.py study --index 0 --arm P01 --arm P02
py -3.13 -I -B -S scripts/live_summary.py $ledgerName --control P01 --variant P02
```

Set `$ledgerName` to the printed basename for the completed run. Include
all related basenames in order for split batches. The paired command
rejects duplicate measurements, missing arms and mixed splits. An explicit
`--reuse-minimal` maps P01 to ReAct and reports the reused scenarios.
Use separate reports for repeats. The CPU comparator runs only the
registered scenarios in the supplied comparison.

## Follow-up on evidence and answer formatting

On the direct Dev task all eight prompts opened the required files.
Only P06 gave the exact answer. This could reflect output syntax, code
selection, or a difference in how a file was interpreted. The initial
trace does not distinguish them.

Use fresh Dev indices 8, 10, 33, 19 and 15. Compare P01, P06, a format-only
example (`format`) and an early deterministic answer (`bind`), rotating
order across tasks. Keep the six-call budget. Compute diagnostic flags
**after** the answer for syntax, value, citation and a complete answer
embedded in extra text. These indicators cannot affect scoring or the next
request. Never accept a substring as a correct answer.

The binding arm gives the model the same instructions and schemas as
P01. After each validated read-only batch, start from the entry point.
Descend through opened files only. Return the first matching reachable
provider using the existing narrow grammar. Return NONE only after
exhausting the reachable tree. Stop without a model summary once one of
these complete proofs is available. A premature model answer without
evidence still fails. Compare requests and total tokens alongside
completed proofs, and include the no-model reservation control.
This tests the division of work when the output can be derived from a
formal source pattern. It cannot certify arbitrary program behavior.

## Separating missing values from loss of context

All 16 first context trials on Dev indices 1 and 3 cited the matching
location. None included the expected return value. Fifteen had enough
evidence. This floor makes comparing token savings as if quality had been
preserved misleading. Keep the initial eight formats and full design
unchanged, including the third case.

Test one change to the final answer request. The `value_` prefix clarifies
what CODE stands for and gives an unrelated example on line **9**.
The P06 example happened to use the same line number as the returning
statement in the generated projects. A different line number helps test
literal copying. No input, source order, tool behavior, grade or token
limit changes. This comparison estimates the effect of the clarification
and example together.

Start with `value_C01` and `value_C06` on Dev 1. If either succeeds,
compare all eight clarified contexts over the original three inputs in a
different order, reusing those initial observations. Otherwise stop the
compression follow-up. At equal quality, retain the smallest unambiguous
format saving at least 10% for a different set of Dev inputs. Include
failed tasks in costs. If the original memory or one-shot architectural
comparisons also suffer this floor, use the clarification only on
`off`, `exact`, `structural`, `direct` and `det_llm` to distinguish
retrieval failures from output failures. Count unchanged inputs and
repeated topics separately from new evidence.

### A repeated input with two different answers

In the first clarified comparison C06 was the cheapest apparent tie on
correct tasks. C08 rendered a byte-identical user request on Dev 6 yet
received a different result in the same session. Test order and variation
by repeating this pair twice in separate sessions in opposite orders.
Do not merge the repeats into the initial comparison.

Take C06 and the next smallest full-score representation C04 to Dev 40–47
alongside C01. This consecutive new block covers all eight route shapes.
Rotate the order between adjacent pairs of tasks. Keep the same paid
history, value clarification, scoring and six-read cap for all three
formats. Include unreachable-in-budget cases as given. Count each
representation's solved tasks, losses against C01 and total tokens.
Apply the original quality and 10% saving rule before any further trial.

## Planning with a native schema

The first four complete `llm_det` development cases produced four invalid
plans. To distinguish a contract error from a ranking error, compare a
required native `rank_sources` call (`typed_plan`) against this JSON-text
control on the same five Dev cases. Keep the same user question, options,
160-token cap, post-parse checks, budget and traversal. The system prompt
and native schema change together. A missing, duplicate or unknown choice
cannot authorize an additional read. The only executable action remains
the fixture controller opening an already referenced child.

Also evaluate the same closed traversal in the original option order,
without asking the model to rank. Count valid plans, completed tasks,
reads and requests separately. Compare the resulting scores with reserved.
A valid plan alone does not establish a contribution. Only consider a
ranking method further if it adds a success without a loss or saves at
least 10% of source reads at equal quality relative to the fixed traversal.
Always report the separate model cost.

## First live confirmation on Check

Freeze the following rules after the first Dev screens, before any live
Check inference. There is one scenario from each generator shape, at
indices **0, 17, 2, 27, 4, 21, 30 and 7**. This is a small engineering
check on an existing synthetic population. It cannot establish transfer
to other repositories or estimate a population effect.

* Compare ReAct, P06 and hybrid at six reads against the no-inference
  reservation control. Use P06 as a stronger alternative in every comparison.
  Add `bind` or `format` only if that variant improves the five fresh Dev
  cases over P01 with no lost successes, or saves 10% in tokens at equal
  nonzero quality without losses. If both qualify, retain binding and the
  better of the two example prompts. P06 always stays in the table. A
  redundant format-only prompt needs a gain over P06 or a 10% token saving
  with no loss against P06.
* Include `value_det_llm` if it improves the original deterministic-search
  plus model-answer workflow on matched Dev inputs without a loss. Exclude
  the full-snapshot reference from this restricted-budget comparison.
  The native planner has already lost on read cost against fixed traversal
  at equal quality.
* For a separate representation comparison, keep C01 and the smallest
  qualifying alternative from clarified C04 and C06 on Dev 40–47. Require
  positive baseline quality, no lost success and at least a 10% token
  reduction. Use the same six-read history procedure as on Dev. Report
  any missing proof even when the text is correct.
* At four reads run `value_off` and `value_exact` on both unchanged and
  changed-route revisions. Reuse the same paid learning opportunity for
  both and account for it separately. The original structural candidate
  lost a solved case on Dev. Renames always miss exact identity in this
  design. Do not spend additional inference on either contrast.

Rotate or reverse order between cases or groups. Keep the first
fully released measurement of each arm for each registered scenario.
Restart only an unverified session. An interruption invalidates its entire
batch. A scored failure stays in the table. Compare paired gains and losses
and report token and request costs including failures. No tuning on Check
and no default changes.

## Measurement conventions

Report correct tasks and regressions first. Count all requests, tokens, cached
tokens and actual tool calls. A case includes retries and unsuccessful turns.
Compute throughput as summed tokens divided by summed stage seconds, with
only newly processed prompt tokens in the prefill numerator. HTTP wall time
differs from turn time, which includes cooldown, checks and trim. Startup and
host waiting are separate. Client first-visible delay is available only for
SSE. Never substitute a JSON end time. Use median and nearest-rank p95 with
their sample counts. Small pilots provide no population estimate.

A speed or cost improvement of at least 10% at equal quality justifies a
repeat. Require paired cases, no loss of a control success, verified cleanup
and an independent confirmation before recommending a candidate. No
automatic change of defaults is authorized. The pinned DFlash2 configuration
allows measuring draft acceptance, not a causal comparison against disabling
it. There is no recompilation or requantization in this experiment.
