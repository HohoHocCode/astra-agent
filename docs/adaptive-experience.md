# Choosing when to use experience

Astra investigates small, registered Python projects. When two functions
share a name, following the wrong one can waste several tool calls. A
previous verified recovery can help choose the first definition. For a
large module, checking its current size is enough to avoid an oversized
read. Hybrid combines these decisions.

## Reproduce the comparison

From a Windows checkout with CPython 3.13 and standard SQLite, run the
commands one at a time. They only use disposable stores.

```powershell
py -3.13 -I -B -S run.py experience evaluate
py -3.13 -I -B -S run.py experience compare
py -3.13 -I -B -S run.py experience workload
```

| Command | Default scope | What to check |
| --- | --- | --- |
| evaluate | All 32 cases | 640 cells, correctness, control lookups and savings by split |
| compare | Independent check | 400 probes across five rotating warm passes |
| workload | Independent check | 1,600 probes, including learning costs at four repeat rates |

Add `--split dev` to develop locally. Only evaluate takes `--details`.
The [registered protocol](experience-benchmark.md) includes the E30
answer-key correction. Read [results](experience-results.md) and
[session costs](experience-cost-analysis.md) together.

## Try a route in separate processes

These commands use the checkout's private store. Only the first opts into
writing. Use a disposable clean checkout to reproduce the exact call counts.

```powershell
py -3.13 -I -B -S run.py plan run --task P11 --memory learn --memory-policy hybrid
py -3.13 -I -B -S run.py plan run --task P11 --memory read --memory-policy hybrid
```

Expect six calls to recover, then four to verify the same path with
`memory.candidate_reordered` true. Try P13 in read mode to see
`size_applied` without a route lookup. Use `--memory off` to return to
ordinary planning. Adaptive handles these suggestions. At four calls,
request `--policy adaptive` explicitly since Fixed remains the CLI default.

Experience is optional and off by default. Read the [decision](decisions/0008-adaptive-experience.md),
[selector](experience-selector.md), [policy comparison](hybrid-strategy.md)
and [storage limits](memory-storage.md).
