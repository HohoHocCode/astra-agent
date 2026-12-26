# From a request to a plan

The [parser](../src/astra/task_understanding.py) receives the registered
English text. Only the task loader receives the ID. Identifiers in backticks
are anchors. A module can qualify an ambiguous symbol, for example
`shop.pricing:line_price`. Unknown grammar stops without dispatch. The CLI
does not accept arbitrary prompts or externally authored plan files.

| Intent | Required proof |
| --- | --- |
| Locate symbol | One uniquely resolved definition |
| Explain module | A named definition with its imports and resolved call metadata |
| Trace execution | A directed call path connecting the named endpoints |
| Trace bug | A static path with runtime causation explicitly unconfirmed |
| Impact analysis | Reverse call path from the changed definition to a named caller |
| Find tests | A source function and a reachable test function in the fixture test tree |
| Compare implementations | Two distinct definitions and their import and call summaries |

The [decomposer](../src/astra/task_decomposer.py) assigns one ranking step,
one symbol lookup per independent branch, one initial read and up to three
conditional follow-up reads per traversal. A final join verifies the goal.
For a comparison, each anchor gets its own lookup and read. For a trace, the
next definition is selected from the preceding observation. Reaching the
endpoint early skips unused traversal slots. An import alone does not prove
a call relation.

The [scheduler](../src/astra/task_scheduler.py) picks one dependency-ready
step. It favors steps with more consumers, then symbol resolution to reduce
ambiguity, then lower estimated cost and stable ID. All branches run serially.
The ranks of candidates break ties after endpoint matches.

A plan describes dependencies and allowed actions. Slot arguments such as
the next caller become available only at runtime. Inspect `observations` for
the actual arguments and `events` for state transitions.
