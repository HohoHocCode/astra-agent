# Does R01 transfer to unfamiliar code?

In the [first recovery study](recovery-results.md) R01 solved five more
Check projects than Adaptive at twelve calls. Those projects deliberately
created dead ends. This study keeps R01 fixed and changes the projects.
The [new result](recovery-transfer-results.md) is LIMITED_GENERALIZATION.

## What ran

```mermaid
flowchart TD
    G[48 new projects] --> M[32 Mixed]
    G --> S[16 Stress]
    M --> D[16 Dev in total]
    S --> D
    D --> F[Freeze inputs, scorer and experiment driver]
    F --> P[Five strategies at three call caps in both orders]
    M --> C[24 Mixed Check]
    S --> T[8 Stress Check]
    C --> P
    T --> P
    P --> V[Verify evidence and compare Adaptive replays]
    V --> R[Separate Mixed and Stress outcomes]
```

The [registry](../src/astra/recovery_transfer_registry.py) pins the
instrumentation, strategies and runner dependencies to the 1.20 source.
The existing sandbox validates its original baseline. A second
[seal](../src/astra/recovery_transfer_seal.py) covers the G inputs, order
schedule, evaluation and scoring code. Editing a sealed file blocks a
full evaluation. Use the original checkout to reproduce this study.

## Reproduce on Windows

Run sequentially from the repository root with CPython 3.13. Use a clean
checkout or the corresponding [offline kit](recovery-guide-vi.md).

```powershell
py -3.13 -I -B -S run.py recovery-transfer overview
py -3.13 -I -B -S run.py recovery-transfer preflight
py -3.13 -I -B -S run.py recovery-transfer preview
py -3.13 -I -B -S run.py recovery-transfer coverage
py -3.13 -I -B -S run.py recovery-transfer compare
py -3.13 -I -B -S run.py recovery-transfer failures
py -3.13 -I -B -S run.py recovery-transfer reliability
```

The first three commands inspect registration and prerequisites without
launching a trial. Coverage, compare and failures each recompute 480 Dev
trials and 48 Adaptive replays. The [24 reliability drills](recovery-transfer-reliability.md)
use isolated or synthetic inputs. Smoke cases S381–S430 reuse one Dev
run per suite invocation. All commands keep the ordinary planner unchanged.

For full replication each command below includes the held-out projects
and independently recomputes 1,440 trials and 144 replays. The first emits
JSON with job measurements on stderr. The second prints the tables.

```powershell
py -3.13 -I -B -S scripts/measure.py recovery-transfer-evaluate
py -3.13 -I -B -S run.py recovery-transfer report --format markdown
```

The [runner](../src/astra/recovery_transfer_runner.py) checks headroom
before each of 30 batches, holds the runtime lease and starts a single
worker at a time. A batch contains up to 48 trials. Each trial constructs
a fresh repository index. The worker receives source, package, query,
order, cap and strategy. Only the host handles project IDs, group
assignments and oracles. Each process uses a disposable copy of the
trusted source. These controls assume trusted local code.

For interpretation, see the [benchmark](recovery-transfer-benchmark.md),
[decision gates](recovery-transfer-methodology.md), [measurements](recovery-transfer-metrics.md),
[failure analysis](recovery-transfer-failure-analysis.md) and
[decision record](decisions/0015-recovery-generalization.md).
