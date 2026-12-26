# From a finding to a reviewable proposal

An investigation can take the wrong branch and still succeed. If matched
replays show that a recalled route repeatedly causes this detour, Astra can
suggest an experiment on candidate ordering. The suggestion describes what
to compare, why it might help and what evidence would challenge the idea.
The operator decides whether to test it.

## Admission

The [builder](../src/astra/improvement_proposal.py) takes a finding from
the internal analyzer. A proposal requires all of these conditions.

- The status is `SUPPORTED` and a matched control exists.
- The issue has a known template, at least three independent tasks and at
  least two projects. Each task needs an evidence reference. A finding can
  cite 3 to 256 distinct references, each 16 lowercase hexadecimal characters.
- The observation applies to one specific budget of four or twelve calls.
- The comparison records a correctness loss or excess tool calls on verified
  successful pairs.

Missing evidence, duplicate references, unknown causes and expected refusals
produce no proposal. Serious isolated observations can still warrant human
review. The builder relies on the collector for actual independence, trace
resolution and control matching. Three different identifiers alone cannot
establish those properties.

## Candidate families

| Family | Example change to test | Competing explanation |
| --- | --- | --- |
| Retrieval | Reduce path weight when starting symbols are ambiguous | Equal scores may leave the choice to a tie breaker |
| Planning | Check prerequisites earlier or compare direct chain planning | Even a minimal plan may exceed the cap |
| Candidate selection | Use known edges to break ties | Every route may be blocked |
| Memory | Check compatibility before recall or candidate reordering | The problem may persist without advice |
| Context | Read a symbol before a broad scope | The symbol itself may exceed the byte limit |
| Recovery | Identify dead ends earlier | Additional reads may be necessary |
| Verification | Check link completeness before final review | The task may have no verifiable path |
| Storage | Compare admission policies on temporary copies | The delay may originate in planning |

The catalog describes possible comparisons. A template's presence does not
mean its cause has been observed or its suggested change has been evaluated.
The `counter_evidence` field describes what to check for. The cited
measurements are the observed evidence.

## Priority and scope

| Priority | Measured input |
| --- | --- |
| P1 | At least one paired correctness loss |
| P2 | No correctness loss and at least one wasted call per independent task on average |
| P3 | A smaller positive total of excess calls |

These categories order qualified proposals for review. Each includes a
qualitative cost, risk and reversible test design. There is no estimate
of future score gain. Preserve the evidence references when comparing the
same cause across different budgets.

## Data boundary

The `astra.proposal.v1` record uses a fixed set of fields. Text comes from
the catalog. Only supported cause codes, numeric observations and sorted
references pass through from the finding. The ID is a reproducible label
derived from the full proposal. It grants no authority.

Validation reconstructs the entire object from the original finding and
compares every field and type, including nested limits and review flags.
Missing fields, added commands, rewritten criteria and numeric substitutes
for booleans fail validation. The ID alone is insufficient. Every accepted
record remains `PROPOSED`, `review_required=true` and `executable=false`.

See the [experiment design](experiment-design.md) and
[focused validation tests](../tests/test_improvement_proposal.py).
