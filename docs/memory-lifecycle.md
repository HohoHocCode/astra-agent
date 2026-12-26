# Reviewing a strategy without changing the store

The timeline runs only public fixtures. Each cap gets a separate in-memory
SQLite history. One control observation and any day-zero lessons are replayed
into full and selective stores. Repeated recoveries can leave several episodes
with a single supporting origin. The stores are read-only during evaluation.
The production schema, usage counters and default memory mode stay unchanged.

```powershell
py -3.13 -I -B -S run.py experience quality
py -3.13 -I -B -S run.py experience lifecycle
py -3.13 -I -B -S run.py experience timeline
py -3.13 -I -B -S run.py experience retention
py -3.13 -I -B -S run.py experience quality-evaluate
```

The first three commands default to development. Use `--split check` or
`--split all` to select the other groups. The last command defaults to all
and accepts `--details` for per-cell evidence. Retention has its own trace.
Each command creates only disposable state. No path or custom input is accepted.

## Two questions for the same history

For Q05 with 12 calls, inspect the four steps in the timeline. On day 1 the
wrong route is applied, then replaced. Verification succeeds after a retry.
Masking the route reveals the shorter direct path. Quality suspends the
suggestion on day 7. The two histories then diverge.

| Review | Observed uses through day 90 | Result |
| --- | ---: | --- |
| Hybrid baseline | 4 harmful | Suggest archive |
| Quality policy | 1 harmful, 3 abstentions | Continue suspension |

`recommendations` and the baseline metrics describe the retrospective Hybrid
review. `policy_recommendations` and policy metrics describe the policy's own
observations. Rejected suggestions do not count as new failures. The check
for a matching snapshot, goal, contract, project and live target still runs
on every eligible recall. The selector still requires a real choice.

## Interpreting the review

| Recommendation | Effect inside the experiment |
| --- | --- |
| KEEP, MONITOR | Allow normal validation |
| REVALIDATE | Require the same live checks, including for evidence aged 30 days or more |
| OUT_OF_SCOPE | Skip this request and preserve the original scope |
| SUSPEND, ARCHIVE | Mask the suggestion without changing any row |
| STALE, QUARANTINE | Ignore incompatible contracts or invalid evidence |
| NO_HISTORY | No route available |

A candidate or validated row cannot bypass the active-state check. An inactive,
disputed or archived row cannot be promoted here. There is no repair or purge
command. The simulated clock is passed explicitly to retrieval. Querying the
normal planner still uses wall time. No clock or process-wide function is patched.

[Scoring rules](experience-quality.md) · [Attribution](experience-attribution.md) ·
[Retention](retention-policy.md) · [Results](lifecycle-results.md)
