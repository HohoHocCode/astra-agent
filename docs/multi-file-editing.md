# A checkout repair across three Python modules

The demo starts with a checkout that always charges for one item. The task is
to charge for the requested quantity while rejecting negative values and
booleans. Three modules must agree. The pricing function gains a parameter,
the invoice forwards it and validation checks it. A free item must stay free.

```powershell
py -3.13 -I -B -S run.py project inspect
py -3.13 -I -B -S run.py coding-multi demo
py -3.13 -I -B -S run.py coding-multi rollback
py -3.13 -I -B -S run.py coding-multi recovery
```

All examples use a new disposable fixture. The Windows process backend
chooses actions by script. The parent runs the tools and verifies the
results. There is no path parameter or general-purpose executor.

## From source to a plan

```mermaid
flowchart LR
    Invoice[invoice.py] -->|calls| Pricing[pricing.py]
    Pricing -->|imports| Validation[validation.py]
    Unit[Unit tests] --> Pricing
    Integration[Integration tests] --> Invoice
    Integration --> Formatting[formatting.py]
    Regression[Regression tests] --> Invoice
    Regression --> Formatting
```

The fixture contains the four modules, three test files, README and project
metadata. The index uses the Python AST to locate top-level definitions,
direct calls, aliases and static import edges. The impact tool walks reverse
imports with a visited set. That walk is conservative. A module importing a
different function from the same file can also be reported. Dynamic calls
and unsupported imports can mark a module unknown. This small fixture index
cannot resolve arbitrary Python scope, reflection or runtime dispatch.

The two-file objective changes pricing and invoicing. The three-file objective
also requires validation, an explicit requirement that cannot be deduced from
the old callers alone. The planner checks the exact ordered targets, known
impact and four required checks. Each proposed edit selects a named template.

| Turn in S40 | Tool action | Evidence |
| --- | --- | --- |
| 1–6 | Tree, symbols, definition, references, dependencies and impact | The invoice calls the price function and three test files are affected |
| 7–9 | Read each target | Original lines for the combined diff |
| 10 | Run baseline | Syntax and old behavior pass, new quantities fail |
| 11–14 | Plan and propose three edits | Objective, ordered files, checks and approved variants |
| 15–17 | Validate, preview and apply | Complete group, matching unified diff and a one-use ID |
| 18 | Run all checks again | Fresh results and exact contents on disk |
| 19 | Return verdict | Independent comparison of calls, tests, writes and final bytes |

## Test and rollback boundaries

The parent checks every manifest entry before staging, around replacements
and before and after grading. The fixed child checks its bounded snapshot
against trusted package literals. It runs those literals and the corresponding
package tests with isolated imports and a five-second timeout. The test files
in the fixture are read-only mirrors. Editing those files cannot change the
grader. The worker cannot supply source code, program arguments or a shell.

| Check | Quantity | Validated quantity |
| --- | ---: | ---: |
| Source modules parsed | 4 | 4 |
| Unit checks | 2 | 4 |
| Integration checks | 3 | 3 |
| Regression checks | 4 | 4 |

The report includes plans, combined diffs, trace, tool elapsed times,
explicitly read paths, unique written paths, verification attempts, rollback
order, request peak and memory observations. `files_read` counts explicit
`read_file` paths. Internal validation reads are separate. The report
excludes approval IDs and transport credentials. Reported rollbacks happen
before teardown. Even a successful demo discards its edits on exit.

Scripted edits record a snapshot and each install intent before replacing
files. If the parent exits abruptly, inspect `run.py recovery status`.
The [recovery guide](offline-recovery.md) covers explicit rollback in a new
process. It cannot continue an interrupted agent turn.

## Limits

The manifest allows at most eight Python files, 32 KiB per file and 256 KiB
total logical content. Staging is temporary. One group can contain up to
three source targets. The agent budget is 20 turns, 18 calls, one call per
turn, 65,536 serialized request bytes and a 60-second loop deadline checked
between operations. A repair is limited to two attempts. Mutable operations
have no cache, checkpoint resume or worker restart. Compatibility with live
model output remains untested.

Read the [design decision](decisions/0003-multi-file-changes.md),
[failure guide](failure-recovery.md) and [verification record](verification.md).
