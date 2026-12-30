# Repository evidence study · Astra 1.24

**Decision. Keep Graph as the default.** On the two public projects, BM25
put every required file in the packet on all 11 scorable Check questions.
Only three packets contained every required line. Using Repowise alone or
combining it with Graph produced one complete case, the same one as Graph.
Improve snippet selection first. Keep the external tools opt-in.

[Đọc kết quả tiếng Việt](#kết-luận-tiếng-việt) · [Paired results](#paired-comparison)
· [Cost](#cost-of-retrieval) · [Distill](#distill) · [Reproduction](#reproduction)

**Decision at registration.** Keep Graph as the normal route. A candidate must
recover more complete cases without losing any, or match the successful cases
and reduce *measured model input tokens* by at least 20% on confirmation.
Small samples can justify a larger follow-up. They do not establish an
improvement on new projects or savings on a subscription.

[Registration](repowise-design.md) · [Controller and offline setup](repowise-integration.md)
· [Hướng dẫn sử dụng](repowise-guide-vi.md)

## Source coverage

| Project | Version | Python inputs | Indexed scope | Original bytes | Scope bytes |
| --- | --- | ---: | ---: | ---: | ---: |
| [Blinker](https://github.com/pallets-eco/blinker/tree/669f3a027828d19786e708b511277fabcd6b9532) | 1.9.0 | 6 | 6 | 34,754 | 34,754 |
| [pyproject-hooks](https://github.com/pypa/pyproject-hooks/tree/4b7c6d113fb89b755d762a88712c8a6873cddd47) | 1.2.0 | 22 | 20 | 47,718 | 47,374 |

The source register comprises regular Python files under `src/` and `tests/`.
The two MIT license files were checked separately. During acquisition, the
GitHub ZIP endpoint timed out. The local pilot used the exact pinned GitHub
blobs and licenses assembled as private input archives. Their path-to-blob
digests and all line anchors passed the same checks as the archive loader.
A later clean run of `repo_intel.py fetch` downloaded both pinned ZIPs
directly from GitHub. Their complete registered inventories, included file
counts, exclusions and Astra source digests matched the pilot inputs.
No upstream code or tests were executed.

Astra does not admit the two sample paths `tests/samples/path-pollution/setup.py`
and `tests/samples/setup-py/setup.py`. One Check question (`PC3`) needs excluded
evidence and is marked unavailable. Preserve it in the registered total.
The sample diagnoses code navigation, not issue resolution. Six groups in the
24-question synthetic set share four repeated structures. Treat the tasks as
paired examples rather than independent projects.

## Native controls on Dev

Source version `1e2d145`. These are separate, in-memory measurements with no
Repowise, weights, inference, prompt delivery or downstream tests. Micro
profile, at most five files, 8 KiB of evidence. Time includes building the
native ranker per query, ranking, source extraction and evidence checks.
It excludes the shared source snapshot, process startup, serialization,
sample recording and grading. Report single-run latency as descriptive only.

| Dev set | Method | Complete | Recall@1 / 3 / 5 | Hit@1 / 3 / 5 | Files | Evidence B | Brief B | Total ms |
| --- | --- | ---: | --- | --- | ---: | ---: | ---: | ---: |
| Synthetic | Graph | 10/12 | .556 / .889 / .889 | .833 / 1 / 1 | 60 | 15,239 | 36,700 | 23.90 |
| Synthetic | BM25 | 8/12 | .444 / .778 / .778 | .667 / .833 / .833 | 60 | 13,602 | 35,020 | 19.88 |
| Blinker | Graph | 3/4 | .400 / .800 / .800 | .500 / 1 / 1 | 19 | 22,694 | 31,085 | 52.13 |
| Blinker | BM25 | 4/4 | .600 / 1 / 1 | .750 / 1 / 1 | 15 | 23,500 | 31,419 | 58.64 |
| pyproject-hooks | Graph | 1/4 | .167 / .667 / .667 | .250 / 1 / 1 | 20 | 22,053 | 32,114 | 48.86 |
| pyproject-hooks | BM25 | 3/4 | .500 / 1 / 1 | .750 / 1 / 1 | 20 | 27,483 | 38,263 | 54.61 |

* Recall is pooled required paths retrieved divided by required paths across
  all questions. Hit is the fraction with at least one required path. Complete
  requires every registered line inside a verified final snippet. Files count
  context inclusions, not unique disk reads. B means UTF-8 bytes, summed over
  questions. Brief includes instructions, question, metadata and a final LF.
* Synthetic BM25 gained `S14` and `S24` and lost `S13`, `S16`, `S23` and `S26`.
  The net score hides both kinds of change.
* On the eight public Dev questions BM25 gained `BD2`, `PD3` and `PD4` with
  no losses. That cost 6,236 extra evidence bytes (13.9%). The larger byte
  count and the synthetic losses argue against replacing the default.
* Graph found a relevant path in its top three for every public Dev question.
  Only four of eight had all required lines. Ranking alone would overstate
  how much useful work the reviewer could delegate.

### Số đo Dev ban đầu

Trên 12 câu Dev giả lập, Graph lấy đủ dòng cần thiết ở 10 câu, BM25 ở 8.
Trên 8 câu Dev dùng dự án thật, Graph đạt 4, BM25 đạt 7. BM25 tìm thêm
được một câu Blinker và hai câu pyproject-hooks nhưng cần thêm 13,9% số
byte bằng chứng. Đây là số đo văn bản trên hai dự án nhỏ. Chưa thể suy
ra mức tiết kiệm quota hoặc khả năng sửa lỗi của Qwen.

Tập Dev dùng để tìm lỗi trong cách làm và kiểm tra tính hợp lệ của phép
đo. Tập Check có câu hỏi riêng. Các kết quả bị từ chối vì nguồn không
đồng bộ, thiếu câu trả lời hoặc vượt ngân sách cần được báo cáo riêng.
Khi Astra tự quay về Graph, chỉ ghi nhận trải nghiệm người dùng, không
tính đó là thành công của Repowise.

## Paired comparison

Repowise 0.66.0, Windows x64, Python 3.13. The primary comparison uses
`fast` and `--no-prose`. Retrieval and scoring were frozen at `f4e9705`
before Check. See the [mode rule](repowise-design.md#before-the-first-confirmation-run).
R0 and R1 are native. R2 takes external candidates. R3 combines Graph and
external ranks. R4 skips the external search for an unambiguous direct
lookup. Every method gets the same source, question, maximum of five files
and 8 KiB evidence budget. Ranking has no access to the answer key.

Of 44 registered questions, 43 were scorable. The primary comparison has
215 packets. A separate paired mode comparison adds 40 Dev packets. Across
all 255, a second pass checked the sample digests, source identity, question,
selected paths, budgets and every span against the source. All 3,634 spans
matched. Serialized evidence totaled 930,156 bytes. All micro packets fit
the 12 KiB input cap. Matching the source verifies a quotation. A quotation
can still omit the lines needed for the task.

**Credited** counts packets containing every required line without fallback.
**Delivered** includes any complete packets produced by Graph after fallback.
**All paths** requires every required file in the first five, excluding
fallbacks. Recall and Hit are shown as exact numerators at k = 1 / 3 / 5.
Divide each by the denominator in its header. A fallback receives zero
ranking credit and stays in the denominator. The cost includes its packet.

### Check on public projects

| Arm | Credited | Delivered | Fallbacks | All paths | Recall hits / 21 | Hit counts / 11 |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| R0 graph | 1/11 | 1/11 | 0 | 5 | 10 / 12 / 15 | 10 / 10 / 11 |
| R1 bm25 | 3/11 | 3/11 | 0 | 11 | 10 / 20 / 21 | 10 / 11 / 11 |
| R2 repowise | 1/11 | 1/11 | 6 | 2 | 2 / 6 / 6 | 2 / 5 / 5 |
| R3 fusion | 1/11 | 1/11 | 6 | 2 | 4 / 6 / 6 | 4 / 5 / 5 |
| R4 routed | 1/11 | 1/11 | 6 | 2 | 4 / 6 / 6 | 4 / 5 / 5 |

* Only `BC1` was complete with Graph. R1 retained it and added `BC6` and
  `PC2`, with no losses. R2, R3 and R4 retained `BC1` and added nothing.
  For Blinker the counts were 1, 2, 1, 1, 1 out of six. For pyproject-hooks
  they were 0, 1, 0, 0, 0 out of five, with `PC3` outside supported scope.
* On R0 six packets missed a required file and another four had the files
  but omitted required lines. On R1 the eight misses **all included every
  required file**. The shortfall was entirely in which excerpts survived.
* Each of R2–R4 fell back six times. `BC3` lacked an exact symbol. `BC4`,
  `BC5`, `PC4`, `PC5` and `PC6` returned no candidates. Of the remaining
  five, three missed required paths, one missed lines, and one was complete.
  The router found no direct bypass on these questions.

### Check on the synthetic fixture

| Arm | Credited | Delivered | Fallbacks | All paths | Recall hits / 18 | Hit counts / 12 |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| R0 graph | 10/12 | 10/12 | 0 | 10 | 10 / 16 / 16 | 10 / 12 / 12 |
| R1 bm25 | 8/12 | 8/12 | 0 | 8 | 8 / 14 / 14 | 8 / 10 / 10 |
| R2 repowise | 10/12 | 10/12 | 0 | 10 | 6 / 14 / 16 | 6 / 12 / 12 |
| R3 fusion | 12/12 | 12/12 | 0 | 12 | 6 / 16 / 18 | 6 / 12 / 12 |
| R4 routed | 12/12 | 12/12 | 0 | 12 | 6 / 16 / 18 | 6 / 12 / 12 |

R3 and R4 added `S34` and `S44` without losses. R2 added both and lost
`S33` and `S43`. R1 gained the same two and lost `S33`, `S36`, `S43` and
`S46`. R4 bypassed two searches. The fixture rewards relations with a
regular naming pattern. Its gain did not transfer to the public Check set.

### Dev and the secondary mode

| Dev set | R0 | R1 | R2 | R3 | R4 | Fallbacks per external arm |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Synthetic, fast | 10/12 | 8/12 | 10/12 | 12/12 | 12/12 | 0 |
| Public, fast | 4/8 | 7/8 | 4/8 | 4/8 | 4/8 | 3 |
| Public, standard | 4/8 | 7/8 | 1/8 | 1/8 | 1/8 | 6 |

On synthetic Dev, R2–R4 gained `S14` and `S24`. Only R2 lost `S13` and
`S23` among these three arms. On public Dev, all three external arms gained
`BD2` and `PD3` and lost `BD3` and `PD2` versus R0 in fast mode. Counting
successful Graph fallbacks raises their delivered totals to 6/8. The
three empty fast searches were `BD3`, `PD2` and `PD4`.

The alternate index used the same public sources with `standard --no-prose`.
Each external arm lost `BD2`, `BD4` and `PD3` against its fast result and
gained none. Six responses per arm referenced unavailable paths and were
rejected as a whole. With fallback, four packets were complete. No arm met
the predeclared criterion for an extra standard-mode Check run. The primary
results stand. The synthetic combined arms had already reached 12/12 on Dev.

## Cost of retrieval

| Set | Arm | Files | Evidence B | Packet B | Packet BPE | CLI calls | Retrieval with status |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Synthetic | R0 | 60 | 15,315 | 36,928 | 10,868 | 0 | 27.34 ms |
| Synthetic | R1 | 60 | 13,694 | 35,284 | 9,732 | 0 | 17.95 ms |
| Synthetic | R2 | 40 | 8,791 | 27,177 | 7,465 | 20 + 1 | 226.06 s |
| Synthetic | R3 | 60 | 13,880 | 35,162 | 9,737 | 20 + 1 | 226.07 s |
| Synthetic | R4 | 60 | 14,066 | 35,358 | 9,887 | 18 + 1 | 205.81 s |
| OSS | R0 | 55 | 64,272 | 89,973 | 24,958 | 0 | 117.12 ms |
| OSS | R1 | 55 | 79,999 | 107,496 | 28,508 | 0 | 160.53 ms |
| OSS | R2 | 46 | 61,728 | 87,883 | 23,753 | 16 + 2 | 186.89 s |
| OSS | R3 | 55 | 70,137 | 97,493 | 26,347 | 16 + 2 | 186.89 s |
| OSS | R4 | 55 | 70,137 | 97,493 | 26,358 | 16 + 2 | 186.89 s |

Totals cover a full Check set for one arm. Files count context inclusions.
Packet sizes include instructions, metadata, question and final LF. Raw BPE
counts come from the three fingerprinted tokenizer files with
`tokenizers==0.22.2` on CPU. The samples passed byte round trips. Peak
counter job memory was 114.23 MiB. No chat template or model was run.

The last column adds native ranking, evidence building, external observation
time and one readiness check per source. Calls show query operations plus
readiness checks. Within each batch, R2–R4 reuse an observation. Each arm is
charged the full cost of the observations it uses. Do not sum those times
to estimate actual elapsed time. Source loading, the five-second admission
check per batch, final serialization and grading are outside that column.
The actual five-arm Check batches together took 197.81 s on the two public
projects and 231.20 s on the fixture, excluding prior index builds.
The largest reported external query job peak was 166.64 MiB.

| Source | Mode | First build incl. projection | Peak job MiB | Index bytes |
| --- | --- | ---: | ---: | ---: |
| Fixture | fast | 86.194 s | 314.32 | 1,872,529 |
| Blinker | fast | 49.797 s | 368.35 | 2,263,483 |
| pyproject-hooks | fast | 49.880 s | 372.62 | 2,704,874 |
| Blinker | standard | 43.816 s | 363.44 | 2,401,929 |
| pyproject-hooks | standard | 47.198 s | 396.34 | 2,867,465 |

These are single observations with possible cache and order effects. In a
separate disposable change drill, a one-line edit invalidated the old
index. Refresh and verification took 45.332 s with a 363.82 MiB peak. The
new revision was verified and the drill workspace cleaned up.

On public Check, fusion used 5.6% more packet BPE than Graph. BM25 used
14.2% more and completed two more cases. The 99.677 s combined fast index
build cost is additional. Even if the index is already built, observed
external retrieval took longer than native retrieval. There is no positive
time break-even from repeating these lookups at these rates. This excludes
any downstream time saved from better answers or fewer repeat searches.
On synthetic Check R3 used 10.4% fewer packet BPE than Graph and R2 used
31.3% fewer, but R2 lost two cases. None of these text counts constitutes
measured model usage.

## Evidence budgets

This is a sensitivity check after the main comparison. The [replay
tool](../scripts/replay_repo_budgets.py) first reproduces each original
micro packet byte for byte. It then varies only the evidence budget, keeping
the original paths, order and signals. For each column below the budgets
are 8 / 16 / 32 KiB. They are independent of the provider's indexing mode.

| Arm | Credited at 8 / 16 / 32 | Also fits 12 KiB | Over 12 KiB |
| --- | ---: | ---: | ---: |
| R0 graph | 1 / 2 / 2 | 1 / 1 / 1 | 0 / 1 / 2 |
| R1 bm25 | 3 / 4 / 4 | 3 / 2 / 0 | 0 / 4 / 10 |
| R2 repowise | 1 / 1 / 1 | 1 / 1 / 0 | 0 / 3 / 5 |
| R3 fusion | 1 / 1 / 1 | 1 / 1 / 0 | 0 / 2 / 5 |
| R4 routed | 1 / 1 / 1 | 1 / 1 / 0 | 0 / 2 / 5 |

The middle column counts credited packets that also fit the full prompt
cap. The last column counts **all** oversized packets on public Check.
At 16 KiB BM25 recovered one more complete case before the prompt cap,
but one fewer could actually be delivered. A larger budget alone is a poor
next experiment for this interface.

On the synthetic Check set each arm kept its original score across all
three budgets. These short fixture files already fit inside the smallest
profile.

## Distill

| Case | Input | Bytes before → after | Raw BPE before → after |
| --- | --- | ---: | ---: |
| unittest | synthetic | 4291 → 4291 | 1432 → 1432 |
| pytest | synthetic | 4822 → 4822 | 1494 → 1494 |
| build | synthetic | 2860 → 249 | 1241 → 96 |
| lint | synthetic | 3320 → 209 | 761 → 90 |
| benchmark | synthetic | 4344 → 194 | 959 → 82 |
| git-diff | git | 318 → 318 | 115 → 115 |
| git-status | git | 492 → 492 | 153 → 153 |
| git-log | git | 58 → 58 | 19 → 19 |

The five synthetic cases use a fixed local emitter. The Git cases are actual
read-only commands on a disposable repository. All eight preserved the exit
code and required details. Three cases needed `expand` and all recovered
the complete original payload. The other five returned the original text.
Repowise adds one CLI line delimiter. An initial raw wire comparison failed
on all eight. After normalizing line endings, the comparison removes exactly
that delimiter from both commands, preserving all input trailing newlines.
The table measures the payload, with wire length recorded separately.

Total raw BPE fell from 6,174 to 3,481 (43.6%). All reduction came from
three synthetic logs. The real Git outputs showed no reduction. Keep this
as an explicit experiment. These measurements do not justify a default hook.

## Reproduction

Follow the [setup and CLI guide](repowise-integration.md). The
[registered inputs](../src/astra/repo_tasks.py) and [source pins](../src/astra/repo_provider.py)
are public. The actual sources, indexes, packets and diagnostic output stay
local. Run the three Dev batches first. Use the frozen protocol for a
separate confirmation run and retain any unavailable cases in the report.
When comparing another extraction policy, register new confirmation cases.

The next low-cost experiment is to test a different way of selecting lines
within the same files on **fresh Dev questions**. Hold ranking and packet
size fixed. A later, separately authorized model trial can compare the same
six questions across native, external, combined and best CPU configurations,
counting repairs, repeated reads, model tokens, runtime and independent
answer checks. No OSS issue was fixed or submitted in this study.

## Kết luận tiếng Việt

**Nên giữ Graph làm mặc định.** Dùng BM25 khi cần tìm đúng file trong
hai dự án đã thử. Chỉ bật Repowise khi có lý do cụ thể để xem quan hệ
giữa các thành phần. Chưa có bằng chứng cho thấy tích hợp này giảm quota
Codex hoặc Claude, hay giúp Qwen tự sửa được lỗi.

### Tìm file và lấy đủ dòng là hai việc khác nhau

Trong 44 câu hỏi đã đăng ký, 24 câu dùng mã giả lập và 20 câu dùng
Blinker cùng pyproject-hooks. Một câu cần tệp ngoài phạm vi đọc của
Astra. Câu đó vẫn được ghi nhận, không thay bằng câu dễ hơn. Mỗi cách
chọn tối đa năm file và 8 KiB bằng chứng. Phải có đủ mọi dòng yêu cầu
trong đoạn trích đã xác minh thì câu mới đạt.

| Bộ câu hỏi | Graph | BM25 | Repowise | Kết hợp | Định tuyến |
| --- | ---: | ---: | ---: | ---: | ---: |
| Giả lập Dev | 10/12 | 8/12 | 10/12 | 12/12 | 12/12 |
| Giả lập Check | 10/12 | 8/12 | 10/12 | 12/12 | 12/12 |
| Hai dự án Dev | 4/8 | 7/8 | 4/8 | 4/8 | 4/8 |
| Hai dự án Check | 1/11 | 3/11 | 1/11 | 1/11 | 1/11 |

Ở tập Check của hai dự án, cả ba cách dùng Repowise đều phải quay về
Graph ở 6/11 câu. Bảng trên không tính những lần đó cho Repowise.
BM25 lấy đủ file ở 11/11 câu, nhưng tám bản bàn giao thiếu dòng cần đọc.
Nếu tăng ngân sách bằng chứng lên 16 hoặc 32 KiB, số bản BM25 vừa đủ
dòng vừa nằm trong giới hạn **12 KiB cho toàn bộ đầu vào** giảm từ ba
xuống hai rồi về không. Hướng nên thử tiếp là chọn đoạn mã tốt hơn trong
cùng danh sách file và kiểm tra trên câu hỏi mới.

### Chi phí và giới hạn

Hai lần tạo chỉ mục nhanh cho dự án thật mất tổng cộng 99,68 giây.
Sau đó, trên 11 câu Check, thời gian quy cho Graph khoảng 0,12 giây,
BM25 khoảng 0,16 giây, mỗi cách dùng Repowise khoảng 187 giây tính cả
kiểm tra chỉ mục. Đây là số đo một lượt. Ba cách dùng Repowise chia sẻ
kết quả truy vấn khi đo nên không cộng ba con số này lại.

Với BM25, lượng token BPE của văn bản tăng 14,2% so với Graph và có
thêm hai câu đủ bằng chứng. Cách kết hợp tăng 5,6% và không thêm câu nào.
Distill giảm từ 6.174 xuống 3.481 token trên tám đầu ra, toàn bộ mức giảm
đến từ ba log giả lập. Các lệnh Git thật không giảm. Chưa có cơ sở tự
động lọc đầu ra cho công cụ khác.

Đã đối chiếu 3.634 đoạn trích trong 255 bản bàn giao với nguồn. Tất cả
đều khớp, kể cả những bản thiếu bằng chứng. Thử nghiệm chỉ đo phần chuẩn
bị dữ liệu bằng CPU. Cần một đợt dùng model riêng để đo chất lượng câu
trả lời, số lần phải đọc lại, thời gian toàn quy trình và token thực dùng.
[Hướng dẫn thử tại máy](repowise-guide-vi.md).
