# What an Astra citation establishes

Each [ledger](../src/astra/evidence.py) is private to one run. It binds
records to the request text and a fingerprint of the immutable snapshot.
A record includes a definition reference, path, inclusive line range, exact
source, import paths, resolved callers and callees, originating step and
local ID. The public report omits the raw definition body. The same ID
in another run has no shared meaning.

1. The Agent validates the tool call, argument shape, response and call ID.
2. The controller checks that the selected reference and observed data agree.
3. The ledger compares the complete definition against the indexed source.
4. The [objective verifier](../src/astra/plan_verifier.py) walks only cited
   definitions and checks each connecting call site against the caller range.

For a test lookup, a helper in a test file is insufficient. The endpoint must
be a top-level function beginning with `test_` in the fixture test tree.
The verifier can follow intermediate helpers up to the traversal bound.
For an impact request, the proof is listed from callee to caller, while each
link records the actual call direction.

The verifier and search share the static index. The evaluator holds separate
expected chains and checks citation boundaries again. This setup cannot detect
every shared parsing error. Dynamic dispatch and unresolved edges remain
uncertain. A test reference does not show that the test executes or passes.
A static bug trace does not establish runtime causation.
