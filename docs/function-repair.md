# A local repair study on six Astra functions

Can a local coding model correct a faulty function while leaving a working
function alone? The unit of success is a complete function. A cheaper or
shorter response only matters if it still satisfies the checks.

## What the controller changes

The controller reads six fixed Python definitions and checks each source
digest. Five receive one deliberate change in memory. One stays correct.
The model sees a single function, its contract and two input/output examples.
The request has no tools. Its answer can be `KEEP` or one replacement
definition with the same signature. Only the controller can decide when to
request a second answer. Nothing here writes to the original module.

| Unit | Original definition | Change in the disposable copy | Starter checks passed |
| --- | --- | --- | ---: |
| T01 | `context_builder.byte_count` | Count characters in place of UTF-8 bytes | 2/6 |
| T02 | `context_builder._merge` | Stop merging adjacent source spans | 3/6 |
| T03 | `memory_retrieval.Advice.narrow` | Leave the implementation alone | 6/6 |
| T04 | `context_builder._spans` | Apply the enclosing-class rule to the wrong kind of symbol | 3/6 |
| T05 | `memory_retrieval.Advice.reorder` | Reverse the priority of hints | 3/6 |
| T06 | `task_analyzer.tokens` | Remove the last character of an `ies` ending | 3/6 |

All six originals passed all **36 checks** on the Windows WASI installation.
The five changes above left **20/36 checks and 1/6 whole functions** passing.
These measurements validate the test setup. They provide no model score.
The [task definitions](../src/astra/self_tasks.py) include fixed answers.
The four extra inputs per function are withheld from the model requests.
They are public to readers of this repository. None of the injected faults
is evidence of a defect in an installed copy of Astra.

## How the comparison works

1. Read the input definitions from a closed list and check their hashes.
   The controls also check that a solution specific to the two examples
   fails all four extra checks. Extra definitions and changed signatures
   must be rejected. Changing the controller or fixtures invalidates
   the matching control record.
2. Request one greedy answer per function using the pinned local profile
   and 1,024 output tokens. A released generation is only a sample.
   Missing output is an unsuccessful attempt.
3. Grade the two visible examples. Freeze those results locally. Retry only
   functions with a visible failure, at most once. The second request
   includes the first answer and the numbers of the missed examples.
   A function that passes the examples keeps its answer.
4. After both sets of answers are fixed, score the visible and extra inputs
   in separate guest instances. Match the complete result and type via
   compact JSON outside the guest. Reject a changed visible result,
   mixed inputs, missing releases, duplicated cases or a retry from
   another set of initial answers.
5. Report first-attempt and final success separately. Count lost checks
   against both the starter and the model's first answer. Include the
   requests, prompt, cache, generated tokens and time for failed attempts.
   The output includes the basename of a private report containing
   the proposed diffs. A stored diff is a review artifact only.

**Expansion decision.** Require at least four complete functions out of
six, all six checks for the unchanged control with an explicit `KEEP`,
no passing starter check lost and no check lost on retry. For example,
a revision might retain every starter success while breaking a new edge
case solved only on the first attempt. That regression blocks expansion.
An eligible report still has `applied=false`. A separate optimization of
the context builder would need its own measurements on fresh inputs.

## Reproduce on Windows

The first command only checks the six pinned snapshots. It requires
Python 3.13, the repository and no private assets.

```powershell
py -3.13 -I -B -S -X utf8 scripts/self_study.py inspect
```

The commands below use the two pinned WASI runtime assets provisioned
by the [public pilot workflow](public-pilots.md#reproduce). Allow at least
3 GiB of available RAM and more than 15 GiB free on the data drive.
Stop inference before grading. `--with-wasi` exercises the command-line
workflow with scripted answers and the actual guest. It uses a temporary
directory. It waits up to three minutes for memory before each grading
command and discards its synthetic ledgers on exit. The standard CPU test
suite uses a simulated guest instead.

```powershell
py -3.13 -I -B -S -X utf8 tests/test_self_flow.py --with-wasi
py -3.13 -I -B -S -X utf8 scripts/self_study.py controls
```

Only proceed with the installed engine after the [live checks](live-method.md).
Assign the released ledger basenames to the PowerShell variables below,
in order. For shorter batches repeat `--case` for a subset in task order,
then pass the complete ordered array of basenames. Use only the listed
revision keys. If the list is empty, omit the second inference and the
`--retry` flag when scoring.

```powershell
py -3.13 -I -B -S -X utf8 scripts/live.py improve
py -3.13 -I -B -S -X utf8 scripts/self_study.py prepare @first
py -3.13 -I -B -S -X utf8 scripts/live.py improve --retry @first
py -3.13 -I -B -S -X utf8 scripts/self_study.py score @first --retry @second
```

For example, to select just the first two tasks in the first generation,
append `--case T01 --case T02`. Create `$first` and `$second` as arrays
of the basenames printed by successful sessions, excluding directory
names. Keep the same study version throughout. An interruption disqualifies
the whole interrupted session. Repeat only that session once the cause
has been resolved.

## Boundary of the evidence

The [adapter](../src/astra/self_guest.py) checks one function inside CPython
WASI. The [worker](../scripts/wasm_worker.py) restricts each guest to a
read-only standard library, a fresh store, 96 MiB, four billion fuel units
and a ten-second deadline. The guest receives inputs for its own split.
The worker keeps the expected output outside the guest. If execution fails,
the corresponding split receives no passing checks. No generated function
is imported into host Python.

The two memory methods use a small stand-in for the catalog and hint recorder.
The span tests supply simple tokens and a synthetic symbol index. These tests
evaluate local behavior. Full repository integration remains untested.
Six units cannot establish a general repair rate. The source version,
model profile, task set and number of retries must travel with any result.
Keep private predictions, cached feedback, diffs and telemetry out of Git.
