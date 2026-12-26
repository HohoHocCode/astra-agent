# Reproducing the retrieval comparison

```powershell
py -3.13 -I -B -S run.py project evaluate --split dev
py -3.13 -I -B -S run.py project evaluate --split check --details
py -3.13 -I -B -S scripts/measure.py retrieval
```

The evaluation uses [18 synthetic tasks](../src/astra/retrieval_fixture.py)
and separate [file and symbol labels](../src/astra/retrieval_labels.py).
The first twelve were used for development. The final six were first scored
after the default method was selected. Both groups use the same underlying
shop and shipping code. The check queries and labels are public. Generalization
to unseen projects remains unmeasured.

| Task family | Development | Fixed check |
| --- | --- | --- |
| Definitions | R01–R02 | R13 |
| Cross-file traces | R03–R05 | R14 |
| Change impact | R06–R07 | R15 |
| Tests and implementations | R08–R09 | R16 |
| Distractors | R10–R11 | R17 |
| Insufficient evidence | R12 | R18 |

All four methods get the same query, snapshot and three budget profiles.
An independent parse converts the expected symbols to required line ranges.
For each answerable task, the grader measures the following.

- Recall@5 divides the number of required files in the first five by the
  number of required files.
- Precision@5 divides the same count by five even for a shorter result.
- Reciprocal rank is one divided by the first relevant rank, or zero on a miss.
- Coverage counts a definition only if one cited span contains its entire
  required range and the source text matches the snapshot.
- Reduction is one minus evidence bytes divided by raw source and config
  bytes. This is averaged over answerable Medium and Large tasks only.

Scores are macro averages over answerable tasks. R12 and R18 are scored
separately by requiring both no hits and no evidence. Repeated rankings and
context must match exactly. Index time includes preparation of all methods.
Mean query time measures the first ranking call with a warm index and excludes
context construction. Timing, model tokens and operating-system memory are
separate from the scores.

For Compact the proposed thresholds are Recall@5 ≥ 0.85, MRR ≥ 0.75,
coverage ≥ 0.80 and reduction ≥ 0.70. A valid comparison must also respect
every byte limit, preserve inputs and abstain on both unsupported queries.
`verified` indicates a completed comparison with consistent evidence.
`meets_targets` separately reports the selected method's thresholds.

See [measured results](retrieval-results.md) and [the grader](../src/astra/retrieval_eval.py).
