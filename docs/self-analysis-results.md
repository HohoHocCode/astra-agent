# Phase 1.17 · Can Astra distinguish a recurring problem from a symptom?

**On the 16 check dossiers the evidence method flagged all 12 recurring
problems, deferred both ambiguous cases and left both controls alone.**
Counting failed investigations flagged three additional dossiers, including
a correct refusal. The single-symptom method flagged one extra dossier.

The [protocol and reference causes](self-analysis-benchmark.md) were
registered at `6d5a310`. A14 exposed a shadowed import on development.
The fixture correction is recorded at `698569b`. Final scoring and review
logic were fixed at `05da606` before scoring check. No model was loaded.

## Primary results

Each method saw the same three historical projects per dossier. The
development and check partitions produced matching counts. This table
reports **check alone**, one decision per dossier.

| Diagnostic | Alerts | Precision | Recall | First cause | Top three | Correct abstentions |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Any non-completion | 15 | 12/15 | 12/12 | No ranking | No ranking | 0/2 |
| Symptom rules | 13 | 12/13 | 12/12 | 6/12 | 6/12 | 1/2 |
| Matched evidence | 12 | 12/12 | 12/12 | 12/12 | 12/12 | 2/2 |

Precision improved by 20 percentage points against counting and 7.69
points against symptom rules on these inputs. The evidence method had
zero false alerts on one healthy dossier and one correct refusal. It
produced one supported cause per positive dossier, so top-three and
first-choice accuracy coincide. On a fourth project withheld until after
each decision, all 12 predicted mechanisms recurred under the same detector
and matched their registered class. No proposed change was executed.

## A concrete review

```powershell
py -3.13 -I -B -S run.py analysis proposals --dossier A09 --format markdown
py -3.13 -I -B -S run.py analysis patterns --dossier A26
py -3.13 -I -B -S scripts/measure.py analysis-evaluate
```

A09 is a development example with a deliberately misleading synthetic hint.
Draft `IMP-2537e92dc005437c` cites three independent four-call failures.
Hiding just the hint recovered all three answers. Its P1 proposal is to
test a consistency check before reordering. A loss even with the hint
hidden would undermine that explanation. At 12 calls the planner already
recovers. The second, P2 draft concerns six excess calls across the three
verified pairs. Neither draft demonstrates a working fix.

A26 repeats an ambiguity across days and caps but has only two affected
history projects. The reviewer requests another independent observation.
Repeating those rows cannot satisfy the three-task minimum.

Across both partitions there were 24 supported dossiers, four deferrals,
two expected refusals and two healthy cases. The 44 budget-specific drafts
comprised 24 P1 and 20 P2. The eight template families cover more than the
six measured causes. No false suspension was seen in 32 beneficial route
opportunities. The small fixtures do not establish a general false-positive rate.

## Cost of verification

The full local run had 1,536 primary investigations and 400 additional
controls. Controls comprised 96 masked replays, 176 alternate routes,
64 symbol-only interventions and 64 scope witnesses.

| Component | Measured time |
| --- | ---: |
| Three primary arms, including per-arm audit | 5,231.879 ms |
| Additional controls | 1,349.356 ms |
| Historical diagnosis, baselines and draft validation | 30.346 ms |
| Full evaluation including setup and scoring | 8,239.648 ms |

Control work accounted for 16.38% of elapsed time on this run. The total
also covers generating inputs, constructing indexes, the temporary stores,
transfer analysis and report preparation before JSON serialization.
The timers do not include Python startup or printing. One timing run on
Windows CPython 3.13.1, peak committed job memory 19.14 MiB. No speed claim.

## Limits

Both splits share a generator. Structured faults are deliberately separable
and the fourth project uses the same family. This is evidence of controlled
diagnosis on synthetic cases. It gives no measured accuracy on personal
repositories, no model benchmark and no estimate of improvement from applying
the drafts. The [review boundary](decisions/0011-self-analysis.md) remains in effect.
