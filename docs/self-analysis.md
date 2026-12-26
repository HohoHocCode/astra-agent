# How Astra reviews its own runs

A remembered route can cost the last tool call needed to prove an answer.
Astra can test that suspicion on public fixtures, identify repeated effects
and assemble a proposed experiment. This is a deterministic CPU workflow.
It runs without a language model, cloud quota, personal storage or a shell
tool. Its recommendations cannot make changes.

## Try a worked case

```powershell
py -3.13 -I -B -S run.py analysis proposals --dossier A09 --format markdown
py -3.13 -I -B -S run.py analysis causes --dossier A09 --details
py -3.13 -I -B -S run.py analysis overview --dossier A26
```

The first command prints two drafts. At four calls, the wrong hint cost
three answers. At twelve calls all three tasks recovered, using six extra
calls in total. A26 has only two independent witnesses. It defers the
decision and requests another project. See [measured results](self-analysis-results.md).

## Data flow

```text
3 isolated histories per dossier
        |
        v
Adaptive investigations and controlled replays
        |
        v
Bounded observations --> symptom counts and matched effects
        |                             |
        |                     group by cause and cap
        |                             |
        +--------> resolve cited evidence
                                      |
                        review or abstain
                                      |
                 validate a non-executable draft
                                      |
                    human review boundary

Evaluation only: freeze the review, observe the fourth project,
then compare with the separately registered cause.
```

| Command after `run.py analysis` | View |
| --- | --- |
| `overview` | Per-dossier decisions and review queue |
| `patterns` | Raw symptom counts and independent witnesses |
| `causes` | Competing explanations and discriminating tests |
| `proposals` | JSON drafts or `--format markdown` |
| `experiments` | Baseline, controls, limits, acceptance and rejection rules |
| `evaluate` | Three diagnostic methods, unseen transfer and costs |

The five review commands default to 16 development dossiers and accept
`--dossier` for a single development ID. Evaluation defaults to both
partitions and accepts `--split dev`, `--split check` or `--split all`.
Add `--details` to a JSON command to resolve a proposal's evidence IDs
against its history. Use the comparison links for cross-day and cross-cap
evidence. A review does not create a file, persist a proposal or automatically
queue a future experiment. Times can vary. For stable comparisons use the
evidence and proposal IDs for this fixture version.

[Evidence](analysis-probes.md) · [Taxonomy](failure-taxonomy.md) ·
[Reasoning](root-cause-analysis.md) · [Drafts](improvement-proposals.md) ·
[Experiment design](experiment-design.md) · [Protocol](self-analysis-benchmark.md)
