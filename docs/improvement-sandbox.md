# How to try a proposed improvement

Astra can now test one specific idea from [the A09 diagnosis](self-analysis.md).
The host replays three cited failures, builds disposable copies of the pinned
planner, compares policies and removes the copies. A separate decision is
required to change the product.

## Windows quick start

Use CPython 3.13 with the standard library. The experiment itself needs no
Git, inference server, API key, model download or project path.

```powershell
py -3.13 -I -B -S run.py sandbox list
py -3.13 -I -B -S run.py sandbox preflight
py -3.13 -I -B -S run.py sandbox preview --experiment X01
py -3.13 -I -B -S run.py sandbox recovery
py -3.13 -I -B -S run.py sandbox run --experiment X01
py -3.13 -I -B -S run.py sandbox evaluate
py -3.13 -I -B -S run.py sandbox report --experiment X01 --format markdown
```

Listing reads the registration. Preflight checks available memory, original
source identity and evidence. Preview adds the planned counts. None of
these operations starts an experimental worker. Recovery exercises
[15 controlled failures](sandbox-recovery.md). Run uses only the three
historical projects. Inspect `reproduced` for that result. A reproduction
alone cannot qualify an improvement. Evaluate uses the 32 fresh X projects.
Report repeats evaluation because this runner keeps no result database.
For measured job peaks use `scripts/measure.py sandbox-evaluate`.

## How to read the output

* `verified` and `safe` describe the completed protocol checks.
* `verdict` describes measured behavior. A regression is a valid experiment
  outcome. An exception, incomplete grid or cleanup failure stops reporting.
* `methods` counts unique project and cap pairs. `primary_runs` includes both
  orders. `controls` separates masks and the additional index work.
* `workspace` describes the state after rollback and cleanup. A preview has
  no cleanup outcome. The runner never promotes or installs a candidate.

Read the [registration](experiment-lifecycle.md), [isolation limits](sandbox-isolation.md),
[policy](candidate-strategies.md), [frozen benchmark](sandbox-benchmark.md),
[regression checks](regression-detection.md) and [results](sandbox-results.md).
