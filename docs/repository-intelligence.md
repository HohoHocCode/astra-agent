# Investigating a Python project offline

A shop and a parcel service both define `pricing.line_price`. Which one
supplies the invoice, and where are its tests? The read-only investigation
follows qualified imports and returns source ranges for inspection.

Run from the source root on Windows with CPython 3.13.

```powershell
py -3.13 -I -B -S run.py project index --size large
py -3.13 -I -B -S run.py project graph --size small
py -3.13 -I -B -S run.py project search --task R03
py -3.13 -I -B -S run.py project context --task R03 --budget compact
py -3.13 -I -B -S run.py project investigate --task R05
```

`index` reports file kinds, symbol counts, unresolved calls and a digest of
the input. `graph` lists each module and the paths involved in cycles.
Both default to the large project. The other commands accept a registered
task ID and use the size specified by that task. The task text alone reaches
the ranking function. Use `--method keyword`, `bm25`, `graph` (default) or
`hybrid` to compare retrieval. See [all tasks](../src/astra/retrieval_fixture.py).

| Snapshot | Python files | Tests included | Configuration | Source and config bytes |
| --- | ---: | ---: | ---: | ---: |
| small | 16 | 6 | 1 | 2,466 |
| medium | 64 | 6 | 1 | 131,190 |
| large | 128 | 6 | 1 | 275,718 |

## Access boundary

The generator constructs a private in-memory dictionary. The index validates
the names, freezes a copy and checks its digest after use. Inputs are limited
to 128 Python files in `src/` or `tests/` plus an optional `pyproject.toml`,
64 KiB per file and 2 MiB total. A configuration file is counted and searchable
by literal text. It has no Python definitions. No disk traversal, imports of
the sample, arbitrary user paths or sample execution are available.

The scripted agent uses the existing request loop with six allowed operations.

| Operation | Result |
| --- | --- |
| `search_symbols` | Up to ten matching definitions and their source ranges |
| `search_code` | Up to ten literal matches with line numbers and a 200-character prefix |
| `get_dependencies` | Imports, two-hop reverse impact and uncertainty flag |
| `get_callers` | Direct callers of resolved symbols in a given module |
| `rank_files` | Up to five scored files and the signals behind them |
| `build_context` | Budgeted evidence for the registered task |

The scripted investigation ranks files, queries dependencies and callers of
the leading hit, then requests context and cites the returned ranges. The two
graph lookups document the first hit. They do not change the fixed ranking.
No matches end the session after one tool call. Verification checks tool
order, successful results, cited ranges and snapshot consistency. Relevance
is assessed separately by [the grader](retrieval-evaluation.md). Neither path
performs a repair. The [editable checkout](multi-file-editing.md) keeps its
own smaller limits.

See [dependency analysis](dependency-analysis.md), [context selection](context-selection.md)
and [results](retrieval-results.md).
