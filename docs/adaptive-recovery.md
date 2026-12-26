# Can a search recover before it runs out of attempts?

In [Z01](recovery-benchmark.md) two Python modules define `berth`. The first
one calls two leaf functions. The second calls the target `moor`. Trying
both leaves can make the earlier choice impossible to revise, even with
seven of twelve tool calls left. R01 looks for this specific failure.

```mermaid
flowchart TD
    D[First child reaches a dead end] --> A[Adaptive tries its sibling]
    A --> X[Attempt limit at five calls]
    D --> F[Simulate revising the ancestor]
    F --> R[Two edge checks favor the other start]
    R --> V[Read the new start and target]
    V --> W[Verify the chain at six calls]
```

## Reproduce a decision

Run these from a Windows checkout with CPython 3.13. Use one command at
a time. The examples run with the standard library and no inference.

```powershell
py -3.13 -I -B -S run.py search-recovery overview
py -3.13 -I -B -S run.py search-recovery preflight
py -3.13 -I -B -S run.py search-recovery diagnose --task Z01
py -3.13 -I -B -S run.py search-recovery frontier --task Z01
py -3.13 -I -B -S run.py search-recovery simulate --task Z01 --calls 6
py -3.13 -I -B -S run.py search-recovery compare
py -3.13 -I -B -S run.py search-recovery reliability
```

The three single-project views run Adaptive on Dev only. Use 4, 6 or 12
calls. Compare runs all five strategies in both orders on Dev. Reliability
runs [twenty fault drills](recovery-reliability.md) on separate inputs.

## Reproduce the published study

Each command runs a fresh full comparison including Check. Neither reads
a cached score. Keep Check out of policy development.

```powershell
py -3.13 -I -B -S scripts/measure.py search-recovery-evaluate
py -3.13 -I -B -S run.py search-recovery report --format markdown
```

The [host](../src/astra/recovery_evaluation.py) checks available RAM, holds
the runtime lease, copies pinned dependencies and separates worker code
from labels. Each worker runs under Windows Job limits. The worker receives
only a fixture, request, ordering marker, arm and call cap. Every run starts
with a fresh index and no history. The host rechecks evidence, source
integrity, rollback and cleanup. The sandbox assumes trusted local code
and registered synthetic inputs. It provides no isolation for arbitrary code.

Read the [diagnosis](failure-diagnosis.md), [frontier](search-frontier.md),
[feasibility model](recovery-feasibility.md), [strategies](recovery-strategies.md),
[registered gates](recovery-metrics.md) and [results](recovery-results.md).
The [decision record](decisions/0014-adaptive-recovery.md) explains the deployment boundary.
