# Optional repository intelligence • experiment registration

Baseline: `6e754dd`. The ordinary pipeline remains `graph` on a bounded
Python snapshot. Preserve R13–R18, previous model studies, editable fixtures,
the 200 MiB core job and the offline restore path. Never use a live project
directory as the indexer's working tree. No generated program is run.

## Decision to make

Does an external index help find **verified source lines** at the same byte
budget? Does giving both rankings to the controller justify another process?
A counterexample is a single, unambiguous name. Starting the CLI for that
question may cost more than the lookup. Another is a changed file whose old
path still exists. A high score cannot establish that the source is current.

| Arm | Inputs available at ranking time |
| --- | --- |
| R0 | Native dependency graph and names (default) |
| R1 | Native BM25 |
| R2 | Repowise candidates only |
| R3 | Reciprocal rank fusion of R0 and R2 with k=60 |
| R4 | Keep native for an unambiguous direct lookup, fuse for ambiguous or relational questions |

Use the same source bytes and question, five paths at most, Astra's unmodified
span extraction, and the 8 KiB micro profile for the main comparison. Other
budgets are sensitivity checks. Only paths, not returned prose, enter the
ranker. One external observation per question and source revision can be
replayed across R2–R4. Count that cost for every arm that uses it. Label
replay and report cold indexing separately from requests and steady-state
reuse. Never impute a CLI success from a native fallback.

## Data and score

* Use 24 new synthetic questions in six groups of four: definition, caller,
  dependency, impact, related test and disambiguation. Include stale and
  changed-source drills outside the main quality denominator.
* Use a separate 20-question navigation pilot on two public MIT projects:
  Blinker 1.9.0 and pyproject-hooks 1.2.0. Freeze the exact source digests,
  questions, Dev/Check assignment and required paths and definition lines
  before grading Check. Each project contributes four Dev and six Check
  questions. These are code-reading tasks, not claims of resolving issues.
* Only tracked regular Python files in `src/` or `tests/` are candidates.
  Report excluded or unsupported files. No individual file beyond 64 KiB,
  over 128 Python files, or more than 2 MiB total. Do not substitute tasks.
* Check each anchor against the canonical source. Report hit rate at 1, 3
  and 5, the number of questions whose **entire** required evidence appears
  in the final verified spans, gained and lost tasks versus R0, files,
  evidence bytes, elapsed time and resource measurements. Keep missing
  external results and degraded counts visible. Do not tune on Check.
* Quality first. Keep a candidate for further study only with more complete
  evidence and zero losses, or the same successes and at least 20% fewer
  **measured model input tokens**. Bytes and estimated tokens cannot pass
  that second gate. No default change on these small samples. Reported
  subscription savings require actual account measurements.
* For Distill, independently compare the same registered benign outputs.
  Require the same exit code, all designated failure details, smaller
  output and successful recovery of omitted material before recommending
  a filter. Raw logs and index data stay private.

## Staging and limits

Keep the optional CLI outside `run.py`. Install a version-pinned tool in a
separate environment. Use only an isolated, disposable projection. Disable
editor integration, hooks, telemetry, provider access and network services.
Measure the external Windows job separately with a 1 GiB ceiling. Require
at least 3 GiB available before indexing and stop below 2 GiB. Start heavy
work only below 18% CPU. One parser and one foreground operation at a time.
Do not change other processes. A stop is an operational result.

A later real-model comparison needs a separate user signal that the GPU is
available. Use six paired questions first, same model profile and checks.
Include question and instructions in the 12 KiB input limit. Separate token
usage, elapsed time, cold load and additional searches. Do not automatically
send evidence or proposals to an agent, open an issue or submit a patch.

## Before the first confirmation run

The primary mode is `fast`. Freeze the retrieval and scoring code at
`f4e9705`. The five arms, questions, labels, split and budgets are unchanged.
Development identified three empty external searches on the eight public
questions. Do the additional pages in `standard --no-prose` help with those
queries? Run the same eight Dev questions against the same two projections.
Compare exact per-question rankings, fallbacks, verified completeness,
setup time, peak job memory and stored bytes. Use an additional, separately
labeled public Check comparison only if at least one external arm gains a
complete Dev question with zero losses relative to its own fast result.
Never replace the primary run or select by Check score. The synthetic
combined arms already have every Dev case, so a further indexing mode
cannot improve their complete-case count there.

One packet contains the question, instructions, scope, evidence and follow-up
metadata plus a final LF. Report local raw BPE counts separately. The model
token gate stays closed until an approved inference experiment. In Distill
the v0.66.0 CLI prints an additional line delimiter on both output channels
(`distill` and `expand`). Compare the normalized wire size and remove just
that one delimiter before checking payload recovery. Preserve every original
trailing line feed.
