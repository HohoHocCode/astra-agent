# ADR-003 — Bounded group edits with reverse-order rollback

**Status** — Adopted for the Phase 1.9 synthetic checkout only.

## Context

Changing the signature of a price calculation also changes its callers. A
one-file repair can break invoicing even if the calculation passes its own tests.
The existing calculator has two line replacements and cannot exhibit that failure.
The Windows worker can exit while the parent still owns modified files.

## Decision

The parent owns the temporary project, the original snapshot, the ordered
write journal and the fixed tests. A separate scripted worker proposes edits.
Every plan declares a known objective, its exact ordered targets and the four
mandatory checks. Source and test templates live in the trusted package.
Only the source alternatives for the selected objective can be proposed.
The worker receives no file handles, shell or configurable program path.

Compute direct calls and reverse import dependencies over a small Python fixture.
An unknown dependency blocks planning. Keep explicit objective-specific targets,
since a newly introduced validation helper cannot be inferred from old imports.

Use staged replacements and a memory journal. A consumed preview ID binds
one plan and its proposed contents. If the group fails, restore previously
changed files in reverse order. Check all original bytes after compensation.
A new attempt requires a new plan, distinct diff, fresh ID and a clean restore.
A worker crash terminates the coding run. Only the explicitly scripted regression
scenario can continue to a second repair after the failed tests.

## Alternatives and consequences

- A Git reset is too broad for the fixture and would introduce repository state.
- Independent per-file commits would expose a split interface until the caller
  is repaired. Staging all candidates first reduces the failure surface.
- A durable journal would need a separate storage protocol and restart policy.
  The current journal is lost on abrupt parent termination or power loss.
- Each replacement is local to one filesystem. Another reader could observe a
  partial group. The project must remain private and disposable.
- The verifier checks tool order, fresh reads, test vectors and exact final
  contents. Passing this suite establishes no level of model autonomy.

See [the workflow](../multi-file-editing.md) and [failure handling](../failure-recovery.md).
