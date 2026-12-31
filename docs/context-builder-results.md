# What reaches the reviewer · Astra 1.25

**Keep v2 opt-in.** With the same BM25 ranking, v2 supplied every required
line in **14/24** public Check questions, up from **6/24**. The net gain
was eight questions, or 33.3 percentage points. Ten questions gained full
evidence and **two lost it**. The [registered rule](context-builder-design.md)
required zero losses. Both methods fit the prompt limit on every question.

**Kết luận.** Trên 24 câu mới của hai thư viện Python, BM25 tìm đủ file
cho cả 24 câu. Cách trích mới đưa đủ dòng vào 14 câu, tăng từ 6 câu.
Trong nhóm điều tra lỗi, chỉ 1/4 câu có đủ bằng chứng. Chưa có thử
nghiệm giao model sửa lỗi. Giữ Graph và v1 làm mặc định. Xem
[hướng dẫn dùng thử](context-builder-guide-vi.md) để bật v2 cho từng câu.

## What the comparison measures

A complete question must include **all** its predeclared source positions
in verified spans, fit the complete UTF-8 prompt including LF, and avoid
external fallback. A file-eligible question has every required path among
the first five hits. A witness fits the required lines and the measured
packet overhead in a scorer-only construction. It need not be a readable
excerpt. Its success shows that at least one packing can work.

The [same snapshots as 1.24](repowise-benchmarks.md#source-coverage)
cover Blinker 1.9.0 and pyproject-hooks 1.2.0. The new questions were
registered separately. Eight Dev and twelve Check questions per project
use 59 and 93 required positions across the respective splits. The
24 synthetic questions use an independent fixture. These are small,
within-project navigation tasks. They do not estimate performance on
unseen repositories, issue resolution or a model benchmark.

### Paired coverage

All arrows compare v1 with the frozen v2 choice. Gains and losses count
whole questions. BPE counts include the entire compact packet. The
primary comparison is **public BM25 Check**.

| Set | Ranker | Questions | Eligible | Witness | Complete | Gains / losses | Required lines | Raw BPE |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Dev | BM25 | 16 | 13 | 13 | 4 → 10 | 6 / 0 | 19 → 43 of 59 | 41,957 → 39,175 |
| Dev | Graph | 16 | 14 | 14 | 4 → 12 | 8 / 0 | 20 → 46 of 59 | 38,424 → 40,009 |
| Check | BM25 | 24 | 24 | 24 | 6 → 14 | 10 / 2 | 34 → 66 of 93 | 63,696 → 62,474 |
| Check | Graph | 24 | 17 | 17 | 5 → 10 | 7 / 2 | 27 → 51 of 93 | 57,681 → 62,233 |
| Synthetic | BM25 | 24 | 22 | 22 | 18 → 19 | 1 / 0 | 68 → 68 of 80 | 28,772 → 27,473 |
| Synthetic | Graph | 24 | 22 | 22 | 18 → 19 | 1 / 0 | 68 → 68 of 80 | 27,849 → 28,029 |

On Check, BM25 could reach every required file. Graph could reach 17/24.
Each eligible question had a fitting witness. Synthetic BM25 gained one
complete answer with the same pooled count of 68 lines. That illustrates
why the primary unit is a whole question.

### Check timing and recommendation

| Ranker | Method | Raw BPE | p50 ms | p95 ms | Complete / eligible | Required recall |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| BM25 | v1 | 63,696 | 13.5492 | 20.4875 | 6/24 | 36.56% |
| BM25 | v2 | 62,474 | 60.6364 | 70.4445 | 14/24 | 70.97% |
| Graph | v1 | 57,681 | 8.6798 | 17.5322 | 5/17 | 29.03% |
| Graph | v2 | 62,233 | 41.0353 | 55.6397 | 10/17 | 54.84% |

| Registered BM25 criterion | Observation | Result |
| --- | --- | --- |
| At least four additional complete questions | 10 gained, 2 lost, net +8 | Pass on count |
| No v1 successes lost | BC12 and PC02 | **Fail** |
| Raw BPE growth at most 10% | −1,222 total, −1.92% | Pass |
| p95 increase at most 50 ms | +49.9570 ms | Pass in this run, little margin |
| Source fidelity and delivery limits | 24/24 paired prompts per method, no duplicate positions | Pass |
| Aspirational 65% | 14/24, two short of 16 | Miss |
| Same successes and at least 20% fewer BPE | Success sets differ | No efficiency claim |

Graph gained seven questions, lost the same two and used 7.89% more
raw BPE. Its p95 increased by 38.1075 ms. The raw token counts use the
[fingerprinted Qwen tokenizer](repowise-integration.md#optional-text-measurement)
without a chat template. They exclude model responses, follow-up requests
and any service accounting. The small BM25 reduction alone cannot support
a subscription savings estimate.

Timing starts with a fixed ranking and includes AST work, packing,
verification and serialization. It excludes snapshot creation, ranking,
diagnostic traces, grading and token counting. For each method and question
we checked one warm-up against three timed passes in rotated order and
took their median. Percentiles use the nearest rank across those medians.
With 24 questions the p95 is the second largest median. CPU load can move
this value across the threshold. We did not repeat Check to improve it.

### Project and question breakdown

| Set | Ranker | Project | Eligible | Complete | Gains / losses | Required lines | Raw BPE |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: |
| Dev | BM25 | Blinker | 7/8 | 1 → 5 | 4 / 0 | 5 → 20 of 29 | 19,966 → 17,978 |
| Dev | BM25 | pyproject-hooks | 6/8 | 3 → 5 | 2 / 0 | 14 → 23 of 30 | 21,991 → 21,197 |
| Dev | Graph | Blinker | 8/8 | 1 → 6 | 5 / 0 | 6 → 24 of 29 | 18,776 → 18,597 |
| Dev | Graph | pyproject-hooks | 6/8 | 3 → 6 | 3 / 0 | 14 → 22 of 30 | 19,648 → 21,412 |
| Check | BM25 | Blinker | 12/12 | 3 → 7 | 5 / 1 | 17 → 28 of 45 | 30,856 → 29,761 |
| Check | BM25 | pyproject-hooks | 12/12 | 3 → 7 | 5 / 1 | 17 → 38 of 48 | 32,840 → 32,713 |
| Check | Graph | Blinker | 10/12 | 2 → 5 | 4 / 1 | 13 → 24 of 45 | 30,158 → 30,013 |
| Check | Graph | pyproject-hooks | 7/12 | 3 → 5 | 3 / 1 | 14 → 27 of 48 | 27,523 → 32,220 |

Each BM25 Check group has four questions, two per project. A bug question
asks for evidence about a possible failure condition in existing code.
No upstream defect or repair is established by this label.

| Group | Complete of 4 | Gains / losses | Required lines |
| --- | ---: | ---: | ---: |
| definition | 4 → 3 | 0 / 1 | 16 → 15 of 16 |
| caller | 0 → 4 | 4 / 0 | 0 → 15 of 15 |
| dependency | 0 → 1 | 1 / 0 | 5 → 7 of 15 |
| bug | 0 → 1 | 1 / 0 | 5 → 8 of 16 |
| impact | 0 → 2 | 2 / 0 | 0 → 9 of 15 |
| test | 2 → 3 | 2 / 1 | 8 → 12 of 16 |

## Development and freeze

The [protocol](context-builder-design.md) landed at `f1f4993`. All five
[registrations and source pins](../src/astra/context_cases.py) were locked
at `9fa1455` before candidate implementation. `2d2abe9` produced the final
Dev and synthetic measurements. The choice was committed at `be715b9`
before Check. Check used only C0 and `no-intent` in a single run across
both native rankings. No Check question was replaced or used for tuning.

The table reports all Dev candidates. All numeric columns use BM25 except
the last one. Gains and losses are relative to C0. Every row uses the
same 16 questions, 59 positions and limits.

| Arm | Components | Complete | Gains / losses | Lines | Raw BPE | p95 ms | Graph complete |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| C0 | v1 micro | 4 | 0 / 0 | 19 | 41,957 | 11.60 | 4 |
| C1 | lexical · P0 | 6 | 4 / 2 | 30 | 41,689 | 39.09 | 7 |
| C2 | role cues · P0 | 9 | 5 / 0 | 39 | 41,053 | 43.15 | 10 |
| C3-greedy | score · P1 | 10 | 6 / 0 | 41 | 39,606 | 45.74 | 11 |
| C3-density | score per byte · P2 | 8 | 5 / 1 | 36 | 36,520 | 47.83 | 9 |
| C3 | coverage · P3 | 10 | 6 / 0 | 42 | 39,221 | 44.92 | 9 |
| C4 | all · P3 | 10 | 6 / 0 | 42 | 39,501 | 44.14 | 10 |
| no-intent | C4 without intent bonuses | 10 | 6 / 0 | 43 | 39,175 | 43.90 | 12 |
| no-relations | C4 without local edges | 10 | 6 / 0 | 42 | 39,400 | 43.51 | 10 |
| no-diversity | C4 without owner penalty | 10 | 6 / 0 | 42 | 39,249 | 45.95 | 9 |
| no-global | C4 with P0 | 9 | 5 / 0 | 39 | 41,021 | 43.18 | 10 |

P0 rotates across files. P1 uses descending score, P2 divides score by
serialized cost and P3 rewards new coverage while charging for size.
Of the methods that reached ten BM25 successes without regressions, only
`no-intent` supplied 43 required lines. This configuration keeps lexical,
identifier, quoted-text and static call signals, with an owner penalty.
It disables query-intent bonuses. One extra line is a small difference,
so this pilot provides limited evidence for removing intent bonuses
in other settings. See [implementation and replay](context-builder-v2.md).

The initial Dev implementation at `836cd45` took 180.62 ms at the p95
for the selected arm. Direct statement traversal, query-local term
matching, stable lazy priorities, reuse of split lines and byte bounds
reduced repeated work. All 352 Dev packets retained their original SHA-256
digests. Host load varied, so the timing change is descriptive.

## Evidence accounting

Totals count a file again when a new question uses it. The precision proxy
is the share of delivered positions inside annotated relevant ranges.
These ranges can omit useful context. Repeats count redundant stripped,
nonblank line strings within each packet. Two equal strings at different
positions remain distinct citations.

| Set | Ranker | Method | Files | Spans | Lines | In ranges | Proxy | Repeats / nonblank | Evidence bytes | Prompt bytes |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Dev | BM25 | v1 | 76 | 344 | 3,113 | 90 | 2.89% | 560 / 2,674 | 120,907 | 160,950 |
| Dev | BM25 | v2 | 58 | 229 | 2,264 | 167 | 7.38% | 386 / 1,957 | 108,447 | 148,138 |
| Dev | Graph | v1 | 75 | 288 | 2,712 | 99 | 3.65% | 440 / 2,317 | 106,291 | 144,675 |
| Dev | Graph | v2 | 48 | 235 | 2,208 | 181 | 8.20% | 489 / 1,906 | 106,434 | 147,343 |
| Check | BM25 | v1 | 115 | 538 | 4,622 | 139 | 3.01% | 825 / 4,022 | 181,561 | 243,079 |
| Check | BM25 | v2 | 90 | 403 | 3,570 | 278 | 7.79% | 519 / 3,076 | 174,691 | 236,060 |
| Check | Graph | v1 | 118 | 472 | 4,084 | 125 | 3.06% | 687 / 3,477 | 156,225 | 214,023 |
| Check | Graph | v2 | 77 | 385 | 3,407 | 229 | 6.72% | 529 / 2,915 | 164,880 | 228,249 |
| Synthetic | BM25 | v1 | 94 | 233 | 1,462 | 210 | 14.36% | 74 / 1,429 | 64,561 | 106,935 |
| Synthetic | BM25 | v2 | 77 | 173 | 1,139 | 212 | 18.61% | 59 / 1,130 | 59,118 | 101,527 |
| Synthetic | Graph | v1 | 89 | 212 | 1,290 | 210 | 16.28% | 56 / 1,261 | 60,015 | 100,612 |
| Synthetic | Graph | v2 | 70 | 157 | 1,018 | 212 | 20.83% | 46 / 1,011 | 54,780 | 98,475 |

### Failure accounting

F1 through F4 partition missing **positions**. F1 means the file was absent.
F2 means no raw candidate covered the position. F3 means a candidate existed
without a recorded budget rejection, including no signal or insufficient
priority. F4 means a covering offer was rejected for size. A position can
occur in several offers. These trace labels cannot establish a unique cause.
F5 through F7 count **questions**. F5 records partial related evidence on a
non-definition question. F6 records repeated nonblank text on an incomplete
question. F7 records packet overflow. Symptoms may coincide.

| Set | Ranker | Method | F1 | F2 | F3 | F4 | F5 | F6 | F7 |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Dev | BM25 | v1 | 6 | 6 | 13 | 15 | 3 | 12 | 0 |
| Dev | BM25 | v2 | 6 | 0 | 8 | 2 | 3 | 6 | 0 |
| Dev | Graph | v1 | 4 | 6 | 14 | 15 | 4 | 12 | 0 |
| Dev | Graph | v2 | 4 | 0 | 5 | 4 | 1 | 4 | 0 |
| Check | BM25 | v1 | 0 | 3 | 35 | 21 | 5 | 18 | 0 |
| Check | BM25 | v2 | 0 | 0 | 23 | 4 | 4 | 10 | 0 |
| Check | Graph | v1 | 21 | 2 | 23 | 20 | 4 | 19 | 0 |
| Check | Graph | v2 | 21 | 0 | 21 | 0 | 5 | 14 | 0 |

## Verification and boundaries

The independent readback checked **976 saved packets** against the pinned
source, recorded digest, ordered ranking, line labels, byte totals, raw
BPE and timing summaries. It covered 11,158 exact spans and 95,514 source
positions across 352 public Dev, 528 synthetic and 96 Check packets.
No position was duplicated within a packet. Maximum observed evidence
was 8,192 bytes and the largest complete prompt was 11,452 bytes.
V1 can emit files in acceptance order if an earlier file only fits on a
later pass. The explicit `ranked` field stayed identical across builders.
V2 emits the selected files in rank order.

| Final CPU study | Seconds | Peak job MiB | Minimum available GiB | Remaining children |
| --- | ---: | ---: | ---: | ---: |
| Synthetic | 20.023 | 114.76 | 4.572 | 0 |
| Public Dev | 47.250 | 113.22 | 3.498 | 0 |
| Public Check | 16.123 | 112.98 | 3.339 | 0 |

The 200 MiB job included the optional CPU tokenizer. Development included
host-load deferrals before admission and a rejected early optimization
whose timed bytes differed from its trace. The fix retained skipped
statements in the frequency denominator. Neither the deferrals nor the
rejected run contributed scores. All 24 Check questions completed without
interruption. No provider or model requests were made. Raw samples
remain local. [CPU compatibility checks](verification.md) are separate
from evidence quality.
