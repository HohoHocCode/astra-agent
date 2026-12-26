# ADR 005 · Read-only context selection

**Decision** — Use an independent immutable source snapshot for the larger
Python project. Keep the existing editable checkout and its three-target
rollback boundary unchanged. No user paths, arbitrary execution or network
access are needed for retrieval.

Compare two lexical and two structural rankings using separate labels and
a common evidence builder. Select the default using the development split
and prioritize recall, complete definition coverage and reciprocal rank.
Use lower complexity to break ties. Graph matched Hybrid recall and achieved
better development MRR. The selected configuration was recorded in
`64297f2` before scoring R13–R18. The task definitions were frozen in
`5d08468`.

**Consequences** — Static imports can overstate impact. Dynamic dispatch can
hide dependencies. English identifier cues favor transparent code over
opaque or multilingual projects. Graph can miss queries that appear only in
comments or literals. Keep BM25 and Hybrid available for comparison.
Defer embedding models, vector services, arbitrary repository access and
live model judgments until separately authorized.

[Measured results](../retrieval-results.md) · [Access boundary](../repository-intelligence.md)
