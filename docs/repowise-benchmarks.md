# Repository evidence study · Astra 1.24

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

## Kết quả và cách hiểu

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
