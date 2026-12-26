# What changes as history grows?

Run `py -3.13 -I -B -S run.py experience storage`. Scaling uses temporary
SQLite files. The empty level already contains the schema. Subsequent
levels include one verified E01 route and increasing numbers of unrelated
verified recoveries. Above the 250-strategy cap, distinct observations
increase the episode count without adding more strategies.

Five route lookups and five writes per level use fresh handles. Each
write receives a separate copy of the same closed seed. Generating the
seed, copying files and checking the live answer are outside the timed
operations. A write includes extraction. The last level measures a rejected
write at capacity, so its timing is not a successful-write latency.

| Episodes | Active | File bytes | Read median / p95 ms | Write median / p95 ms | Peak parent MiB |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 0 | 0 | 65,536 | 1.756 / 1.891 | 7.982 / 8.774 | 28.56 |
| 10 | 10 | 73,728 | 2.516 / 2.626 | 7.665 / 8.245 | 28.96 |
| 100 | 100 | 258,048 | 2.617 / 2.687 | 9.198 / 10.770 | 29.34 |
| 500 | 250 | 643,072 | 3.025 / 3.849 | 9.540 / 11.684 | 30.50 |
| 1,000 | 250 | 798,720 | 3.104 / 3.784 | 7.434 / 8.287 rejected | 30.50 |

The peak working set is cumulative within one process. The reported
file size excludes temporary copies and side files. The 1,001st episode
was rejected on all five copies and the original bytes were preserved.
All five nonempty-level lookup samples at each size recovered the current
route. The measurements do not justify changing indexes or the schema.
They describe this bounded synthetic mix and a small sample of timings.
