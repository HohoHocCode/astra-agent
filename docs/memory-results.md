# Phase 1.13 results

**Keep experience off by default.** On four repeated investigations,
warm general reused a verified recovery and saved five calls. Across
all 24 cases the stateless size check used the fewest calls. Even on the
repeats, fewer calls did not give a wall-clock win over off in this run.

Windows, CPython 3.13.1, SQLite 3.45.3, CPU only. The
[protocol](memory-evaluation.md) fixes Adaptive across all 384 probes.
Every gate passed, with zero false completions, zero invalid applications
and zero regressions versus the paired off outcome. Correct includes
expected stops. The figures describe registered fixtures only.

## Four exact repeats with a warm store and 12 calls

| Policy | Calls | Revisions | Mean ms |
| --- | ---: | ---: | ---: |
| Off | 24 | 4 | 19.357 |
| Stateless | 21 | 1 | 18.390 |
| Exact | 19 | 0 | 20.034 |
| General | 19 | 0 | 21.210 |

Against off, general saved **20.83%** of calls and eliminated all four
revisions here. Across the full warm 12-call set it saved **9.68%** of
calls and **55%** of revisions. The larger repeat gain applies to only
four tasks. A route preference helps where a pure size check has no signal.

## Full comparison

Each row covers 24 cases. Hints show memory suggestions offered / applied.
Times are per investigation. Bytes sum tool responses.

| Start | Cap | Policy | Correct | Calls | Revisions | Hints | Mean ms | Lookup ms | Bytes |
| --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Cold | 4 | Off | 4 | 91 | 18 | 0/0 | 12.030 | 0.036 | 32288 |
| Cold | 4 | Stateless | 13 | 91 | 4 | 0/0 | 11.652 | 0.034 | 37566 |
| Cold | 4 | Exact | 4 | 91 | 18 | 0/0 | 12.199 | 0.583 | 32288 |
| Cold | 4 | General | 4 | 91 | 18 | 0/0 | 11.561 | 0.566 | 32288 |
| Cold | 12 | Off | 24 | 124 | 20 | 0/0 | 14.337 | 0.024 | 50677 |
| Cold | 12 | Stateless | 24 | 108 | 4 | 0/0 | 13.029 | 0.034 | 49845 |
| Cold | 12 | Exact | 24 | 124 | 20 | 0/0 | 14.238 | 0.556 | 50677 |
| Cold | 12 | General | 24 | 124 | 20 | 0/0 | 13.739 | 0.515 | 50677 |
| Warm | 4 | Off | 4 | 91 | 18 | 0/0 | 10.995 | 0.025 | 32288 |
| Warm | 4 | Stateless | 13 | 91 | 4 | 0/0 | 11.189 | 0.034 | 37566 |
| Warm | 4 | Exact | 6 | 91 | 14 | 5/4 | 16.130 | 4.772 | 33921 |
| Warm | 4 | General | 10 | 91 | 8 | 11/10 | 15.209 | 2.901 | 36111 |
| Warm | 12 | Off | 24 | 124 | 20 | 0/0 | 15.223 | 0.025 | 50677 |
| Warm | 12 | Stateless | 24 | 108 | 4 | 0/0 | 13.699 | 0.036 | 49845 |
| Warm | 12 | Exact | 24 | 118 | 15 | 5/5 | 17.725 | 3.064 | 49236 |
| Warm | 12 | General | 24 | 112 | 9 | 11/11 | 17.872 | 3.379 | 48924 |

All 11 warm general suggestions at 12 calls matched their expected action
class and all 11 applications were valid. At four calls the same total
call count masks different outcomes. General moved from 4 to 10 correct
against off, while stateless reached 13. The extra completed work also
increased response volume.

On M17–M24 alone, the warm four-call scores were 0, 8, 1 and 4 out of
eight for off, stateless, exact and general. With 12 calls every policy
scored eight and used 40, 32, 39 and 36 calls respectively. The check
split is small and favors the size test.

## Cost and limits

The measured job peaked at 30.45 MiB committed with 42.37 MiB parent
working set and no remaining children. The largest seed database was
65,536 bytes. The mean seed write took 18.807 ms including extraction.
A repeat saved 1.25 calls on average but added 1.853 ms of elapsed time
before charging for the seed write. No elapsed-time break-even was
observed. Real tool latency and the frequency of repeated investigations
could change this trade-off. No model or external benchmark was run.
