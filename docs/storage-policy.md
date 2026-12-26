# Selective admission experiment

The [profile](memory-profiling.md) exceeded the 20% write-share trigger.
Run `py -3.13 -I -B -S run.py experience selective` to compare two
admission rules on development traces in temporary disk sessions.

The candidate skips only completed observations with no revisions,
lessons, failure records or applied strategies. It preserves a failed
application even when the underlying question was seen before. Run IDs
still deduplicate independently of evidence origins.

| Event | Count | Candidate action |
| --- | ---: | --- |
| Successful first choice without new evidence for a strategy | 4 | Omit the ordinary episode |
| Verified recovery from the same origin, distinct runs | 2 | Record both, count one independent origin |
| Successful use of the learned route | 1 | Record usage |
| Failed use under a tight cap | 1 | Record failure and dispute the strategy |

The two arms consume the same extracted observations. Each uses five
fresh sessions in alternating order. Times include admission, transactions
and close. They exclude producing the observations and comparing the final
tables. Five samples make p95 the maximum.

| Policy | Episode writes | Median ms | p95 ms |
| --- | ---: | ---: | ---: |
| All | 8 | 53.401 | 159.267 |
| Selective | 4 | 34.547 | 36.232 |

Both retained identical strategies, failure counters, evidence references
and usage rows, including one dispute, three failure occurrences, two
uses and one evidence origin. The episode histories differ by four
ordinary completions. This is a deliberate loss of audit history.
The experiment stays separate from normal learn mode and the primary
four-arm workload. No pruning, migration or automatic promotion occurs.
