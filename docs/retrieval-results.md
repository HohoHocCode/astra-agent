# Retrieval results on the synthetic store

**Graph was selected on development queries before running the check split.**
Both Graph and Hybrid achieved full Recall@5 on the eleven answerable development
queries. Graph had an MRR of 1.000 versus 0.955 for Hybrid. On R10 the words
excluding parcel transport still increased the text score of the parcel module.
Hybrid ranked it ahead of the required shop module.

## Compact profile

The table covers 16 answerable tasks. All four methods also abstained on
both unsupported tasks. Each score averages per-task results.

| Method | Recall@5 | Precision@5 | MRR | Coverage | Mean evidence bytes | Mean ranking time |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Keyword | 83.85% | 36.25% | 0.875 | 83.85% | 1,645 | 0.303 ms |
| BM25 | 83.85% | 36.25% | 0.906 | 83.85% | 1,566 | 0.970 ms |
| Graph | 100% | 43.75% | 1.000 | 100% | 1,635 | 1.962 ms |
| Hybrid | 100% | 43.75% | 0.969 | 100% | 1,775 | 2.707 ms |

Graph gained **16.15 percentage points** of Recall@5 over BM25, with about
one extra millisecond per ranking in this run. Its precision means many
returned paths still fell outside the required set. Each task had only one
to four required paths.

On the five answerable fixed check tasks, Graph and Hybrid both reached
100% recall and coverage, 40% precision and 1.000 MRR. Both text baselines
reached 86.67% recall and coverage, 32% precision and 0.900 MRR.
All methods abstained on R18. This small split cannot distinguish the two
structural rankings.

## Resource observations

One sequential Windows run on CPython 3.13.1 measured 10, 281 and 444 ms to
prepare the three sizes, including data structures for all four methods.
The 216 combinations peaked at 19.12 MiB of job commit and left zero children.
Mean Graph evidence was 99.08% smaller than raw Medium and Large snapshots.
The generator repeats many unrelated definitions, so this ratio should not
be extrapolated to production repositories or model token savings.

All three profiles fit the same evidence for these short tasks. Separate
pressure tests S68–S70 used five definitions with multibyte literals. The
profiles retained one, three and five complete definitions respectively.
These tests exercise limits without changing the frozen retrieval tasks.

See [methodology](retrieval-evaluation.md) and [the decision](decisions/0005-repository-context.md).
