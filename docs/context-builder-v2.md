# Building a bounded, inspectable brief

Astra 1.25 introduces an opt-in Python statement selector behind
`scripts/repo_intel.py brief --builder v2`. The 1.24 CLI, old samples,
`run.py`, native file ranking and graph default remain available. Use the
[consumer guide](context-builder-guide-vi.md) or the
[paired study](context-builder-results.md).

## Frozen choice for 1.25

The [registered rule](context-builder-design.md) selected `no-intent` on
public Dev at `2d2abe9`. BM25 C0 covered all required lines in 4/16 questions
and 19/59 individual lines. The chosen arm covered 10/16 and 43/59 with
six gains and no losses. Its raw BPE total fell from 41,957 to 39,175.
The measured p95 went from 11.60 to 43.90 ms. All 352 final Dev packets
matched the bytes at `836cd45`. Source and case digests are locked in
[the registry](../src/astra/context_cases.py).

`--builder v2` uses global incremental coverage (P3), local static
relations and an overlap penalty. It retains identifiers, quoted text and
lexical terms. The analyzer can still show the detected intents. This
choice disables the role and test-file bonuses based on those intents.
The ordinary `brief` command still uses Graph and v1.

## From question to verified excerpt

```text
registered snapshot + question
        │
existing router ──────────────── top five paths and original rank signals
        │
        ├─ v1 ────────────────── whole definitions and imports
        └─ v2
           ├─ English and Vietnamese intent cues
           ├─ Python AST statements, enclosing scopes and guards
           ├─ lexical matches and optional static relation signals
           └─ ordered windows, merging and exact byte accounting
        │
canonical source check ───────── revision, allowed paths, lines and text
        │
review brief ─────────────────── manual Markdown, JSON or bounded prompt
```

The production builder receives a snapshot, a question and the selected
ranking. No case ID, difficulty, labels or expected line numbers enter the
selection step. A single question reuses one router observation even if
the outer byte limit forces repacking. Reducing the evidence allowance
never requests more files.

| Component | Contract |
| --- | --- |
| [Intent](../src/astra/context_intent.py) | Retain code identifiers and quoted text, detect multiple cues, allow a generic question |
| [Candidates](../src/astra/context_candidates.py) | Parse Python without importing it, address statements by physical lines and disclose scan limits |
| [Scoring](../src/astra/context_scoring.py) | Combine lexical overlap, identifier matches and optional role or static call hints using fixed weights |
| [Packing](../src/astra/context_packing.py) | Offer readable windows, keep a smaller alternative, merge overlapping or adjacent lines and charge actual JSON |
| [Builder](../src/astra/context_builder_v2.py) | Reuse the existing evidence verifier, preserve all rank signals and bound the serialized prompt |
| [Analysis](../scripts/analyze_context.py) | Explain one native query without reference answers or raw code in its output |
| [Study](../src/astra/context_benchmark.py) | Time on fixed rankings, grade separately and compare paired outcomes |

## What the annotations mean

Each selected file keeps its original ranking reasons. A snippet is a
contiguous, inclusive range, quoted from the immutable snapshot. `focus`
is the line of an important statement in that range. `symbol` describes its
enclosing scope if available. A merged window may cover other statements,
and a header included to interpret a body may have no independent focus.
`role` describes a syntactic cue. These hints do not certify runtime dispatch,
a test outcome or causality. The packet carries a partial-source warning.
Call aliases and shadowing are limited by the existing static graph.
Unresolved edges stay visible.

The micro evidence limit is 8,192 bytes after serializing all evidence
objects. The full consumer input is compact JSON in UTF-8 followed by LF,
capped at 12,288 bytes. It includes the prompt instructions, revision,
question, citations, rank metadata and uncertainty. A long request can
therefore force a smaller evidence set. Oversized lines are omitted in
their entirety. If even the envelope cannot fit, the caller receives
`handoff_limit`. An empty selection is explicitly marked `no_match`.

## Reproduction without the optional provider

From a trusted source copy on Windows with Python 3.13, run a local
example using only the standard library.

```powershell
py -3.13 -I -B -S scripts/repo_intel.py brief fixture "Who calls validate_pear?" --arm bm25 --builder v2 --format prompt
py -3.13 -I -B -S scripts/analyze_context.py fixture "Who calls validate_pear?" --arm bm25 --detail
py -3.13 -I -B -S scripts/benchmark_context.py synthetic --controls
```

For the two public archives see the [1.24 instructions](repowise-integration.md).
Use the existing `fetch` commands only when those inputs are missing and
the user has authorized acquisition. A local Repowise installation is
unnecessary for these studies.

```powershell
py -3.13 -I -B -S scripts/benchmark_context.py register
py -3.13 -I -B -S scripts/benchmark_context.py dev --controls
py -3.13 -I -B -S scripts/benchmark_context.py dev --detail
```

The register checks the two source digests, synthetic input and all five
labeled partitions without ranking or grading. `--controls` evaluates C0.
The third command measures all Dev candidates and deliberately leaves BPE
and selection unavailable. For a decision run, use the separate compatible
Python 3.13 environment and [fingerprinted CPU tokenizer](repowise-integration.md#optional-text-measurement).
Pass `--tokens` and omit `-S` in that environment. No language model or
network request is needed. Use `--save-text` only for an explicit private
audit. It writes local samples via the existing 1.24 private cache.
The returned sample IDs and digests refer to packets, excluding grading
labels. `--detail` includes task scores and should remain local.

With those tables, the fixed Check command compares only C0 with the
frozen arm on each native ranking. It cannot run without `--tokens`.
For an independent reproduction on the same revision use the following
command. Reproduction after seeing Check is not a new blind evaluation.

```powershell
python -I -B scripts/benchmark_context.py check --tokens
```

Each v2 packet has the full ordered rank signals, even when a path was
dropped from evidence. The `replay` function takes the project, complete
prompt text including its final LF, and an independently recorded SHA-256
of this individual UTF-8 string. It checks the supplied digest and source
identity, rebuilds the packet without provider access and requires an exact
byte match. Use the same code revision. A digest supplied by the same
untrusted party as the text cannot authenticate the original ranking.
The existing v1 replay tool and its micro, compact and standard modes are
unchanged.

## Limits and rollback

The optional study uses one Windows CPU job capped at 200 MiB. Check host
availability before starting. There is no automatic refresh, installation,
watcher, editor integration or handoff to an agent. Never infer that a
passing source check solves an issue. For the old path omit `--builder v2`.
No local index or cache needs to be removed. Keep the recovery kit and
its checksum reference separate from the private archives and tokenizer.
