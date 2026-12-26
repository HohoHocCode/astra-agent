# Isolation and rollback for registered experiments

The experiment host gives [Sandbox](../src/astra/sandbox_workspace.py) three
in-memory file maps. The host selects the registered source files, the
candidate additions and the evaluation files. The workspace accepts bytes
and never imports, evaluates or runs them. Its API has no destination path,
repository selector, shell command or recovery path argument.

## What a run can change

Each run creates a fresh private temporary directory. The host makes
independent copies, so a write to one copy cannot update the other through
a shared file link.

| Directory | Initial contents | Contents after rollback |
| --- | --- | --- |
| `baseline/` | Registered sources | Identical sources |
| `candidate/` | Same sources plus new candidate files | Identical sources |
| `evaluation/` | Separate evaluator inputs | Identical inputs |
| `state/` and `results/` | Empty | Empty |

The last two directories are reserved. An unexpected file there stops
cleanup, just as it would in a source tree. The host must keep any report
it intends to retain outside the disposable file inventory.

Inputs use relative POSIX names. The accepted forms are a top-level
`.py` or `.json` file, or a Python file directly under `src/astra/`.
Stems contain ASCII letters, digits, underscores and hyphens. Device names,
case aliases, drive prefixes, parent references, alternate streams and
overwrites of a source file are rejected before workspace creation.

## What counts as verified

1. The host checks every ancestor of the temporary root and records the
   owning process and filesystem identities. It creates each file exclusively
   and records its expected length and SHA-256 digest from the supplied bytes.
2. `verify()` checks the entire inventory, including exact entry names.
   It checks directories before descending into them. A missing or extra
   entry, a replaced object, a reparse point, a link or changed content
   blocks verification. Files must be regular and have exactly one link.
3. `rollback()` verifies the tree before it removes anything. It removes
   only the registered additions and directories created solely for them,
   in reverse creation order. It rechecks each target and its ancestors
   before removal. A second inventory and content check establishes that
   both source trees match the original bytes. Repeating rollback is safe.
4. Leaving the context attempts rollback and cleanup even when the body
   raises an exception. Cleanup removes the remaining known files and empty
   directories individually, then verifies that the root is absent. There is
   no recursive deletion or search for abandoned workspaces.

The two checks have separate outcomes. For example, an open file can block
cleanup after a successful rollback. Only `cleanup_verified` confirms that
the workspace was removed. A partial setup can also be cleaned up before
there was a complete candidate to roll back.

## Interruption and recovery

The live instance remembers the operation in progress. If removal was
interrupted, the host can release a temporary lock and call `resume()`
on that instance. It reconciles the single pending removal, rechecks all
surviving files, and continues through cleanup. If an unexpected item,
changed file or ownership mismatch remains, it stops again. A missing file
is accepted only when it was the pending removal.

| Error code | Host action |
| --- | --- |
| `sandbox_input`, `sandbox_collision` | Correct the host registration. |
| `sandbox_owner`, `sandbox_inventory`, `sandbox_fingerprint` | Stop the run and preserve the remaining tree for review. |
| `sandbox_create`, `sandbox_rollback`, `sandbox_cleanup` | Check the failed phase. Resume interrupted removal only with the original owner. |
| `sandbox_inactive` | Check the lifecycle. A completed instance cannot start another run. |

`record()` exposes the phase, remaining file and directory counts and
verification flags. It omits paths, contents, digests and process IDs.
The record grants no permission to delete files. If the process dies, the
ownership information disappears. A fresh process cannot adopt the tree.

## Scope of the guarantee

This mechanism is intended for a single host running trusted, registered
CPU fixtures. It detects drift at explicit checks. A process with the same
operating-system permissions could read the evaluation directory or race
a filesystem check. Directory separation provides no kernel access control,
network policy, process isolation or protection against malicious Python.
Use a separate security boundary before considering untrusted code.

[Workspace tests](../tests/test_sandbox_workspace.py) exercise the layout,
copy independence, refused inputs, changed identities and contents,
interruption before and after removal, and cleanup on an exception.
