# Selecting code under a byte budget

## Ranking

The analyzer splits identifiers, including camel case, removes common task
words and simplifies English plurals. The task IDs and answer spans never
enter the scorer. The vocabulary is English and the sample language is Python.

| Method | Signals |
| --- | --- |
| Keyword | Distinct query terms shared with the file content |
| BM25 | Within-file frequency, inverse document frequency and length normalization with k1 = 1.2 and b = 0.75 |
| Graph | Symbol and path matches, one-hop import neighbors and links to tests |
| Hybrid | The same structural signals plus BM25, including its contribution to graph seeds |

For the structural methods, individual definitions compete by squared term
overlap divided by definition length in terms. Path scores count matches.
Each signal is scaled by its maximum across files. A neighbor seed combines
symbol (0.5), path (0.3) and, in Hybrid, text (0.2). The top three adjacent
seeds are summed with a degree penalty. A test query increases the contribution
of connected tests. The final weights are 30% symbol, 25% neighborhood,
20% text, 15% path and 10% test relation. Graph sets the text contribution
to zero. These are ranking signals, not probabilities. Scores are rounded to
eight decimals for ordering, with the full path breaking ties. Zero scores
are omitted. An empty list returns `no_match`.

## Extracting exact source

The builder considers the top five paths. Each gets a first chance at one
definition before a second and third pass over related definitions. It favors
matching names, then body terms where names do not match. It attempts to
include imports and enclosing class headers. Overlapping and adjacent spans
are merged. When evidence would overflow, the builder retries without the
extra imports. If the definition still cannot fit, it records the omitted
range and returns `partial`. It never slices the middle of a UTF-8 character
or pretends a fragment is a full function. Files without definitions use
at most their first twenty lines.

| Profile | Evidence ceiling in bytes |
| --- | ---: |
| micro | 8,192 |
| compact (default) | 16,384 |
| standard | 32,768 |

Budget accounting uses the compact UTF-8 JSON evidence list including source,
path, lines and reasons. The CLI report includes additional fields. Inside
the agent, the existing 16,384-byte tool response limit still applies, so a
large standalone Standard selection can be refused as `output_limit`. The
agent checks the full serialized request again before every backend call,
including history, tool schemas and instructions. The ceiling is 65,536 bytes.
These measurements do not estimate model tokens.

See [the comparison](retrieval-results.md) and [the builder](../src/astra/context_builder.py).
