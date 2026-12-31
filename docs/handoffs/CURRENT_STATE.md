# Trạng thái Astra · 31/12/2026

## Gói 1.26 · Kiểm tra trích dẫn của Qwen4 Boost

Nhánh `feature/verified-context` xuất phát từ `cbde15e`. Đăng ký
[tiêu chí và mã kiểm tra của sáu câu mới](../context-v3-design.md)
tại `4fbe097`. Mã chạy thử là `309b5c1`. Xem [hướng dẫn tiếng Việt](../context-v3-guide-vi.md),
[kết quả theo cặp](../context-v3-results.md) và [biên bản kiểm tra](../verification.md).

Đã chạy 12 lượt thật và đối soát ba lần giải phóng model. Cả hai cách
đều đưa vào 18/23 dòng. V3 đạt 3/6 câu đúng có trích dẫn hợp lệ, v2 đạt
0/6. Nếu chỉ xét nội dung, v3 mất B2 và H2, còn 3/6 so với 5/6 ở v2.
Thời gian giảm 44,1% và tổng token giảm 2,5%. Giữ Graph và v1 mặc định,
v2 và v3 tùy chọn. Không mở rộng thử nghiệm hay sửa thuật toán theo
sáu câu này. Các nghiên cứu 1.22B và 1.23 vẫn tạm dừng.

## Gói 1.25 · Chọn đoạn trích trên cùng danh sách file

Nhánh `feature/context-builder-v2` bắt đầu từ `c2ba6cc` của 1.24.
[Thiết kế](../context-builder-design.md) và bộ câu hỏi đã được khóa trước
khi chọn cấu hình. Dev chọn `no-intent` tại `2d2abe9`. Đã chốt cấu hình
ở `be715b9` trước khi đo Check đúng một lần. Xem [kết quả](../context-builder-results.md),
[hướng dẫn sử dụng](../context-builder-guide-vi.md) và [kiểm tra CPU](../verification.md).

BM25 đưa đủ dòng vào 14/24 câu Check với v2, tăng từ 6/24. Graph tăng từ
5/24 lên 10/24. Cả hai mất hai câu cũ nên giữ mặc định Graph và v1.
Đã kiểm tra lại 976 bản bàn giao, gồm cả Dev và bộ mẫu. Gói này không
gọi model hay Repowise, không chạy mã nguồn của hai thư viện. Giữ các
thử nghiệm GPU trước đó ở trạng thái tạm dừng.

## Gói 1.24 · Bàn giao bằng chứng mã nguồn

Nhánh `feature/repowise-integration` xuất phát từ `6e754dd`. Astra tạo
được bản bàn giao bằng Graph hoặc BM25 ngay cả khi không cài công cụ
ngoài. Repowise là tùy chọn trên bản sao riêng. Mặc định của `run.py`,
các bộ thử nghiệm cũ và cấu hình Boost được giữ nguyên.

Đọc [hướng dẫn tiếng Việt](../repowise-guide-vi.md),
[thiết kế đăng ký trước](../repowise-design.md),
[số đo](../repowise-benchmarks.md) và [hồ sơ xác minh](../verification.md).
Tách dữ liệu đo CPU, kết quả do Graph cung cấp khi dự phòng và hiệu quả
model thật. Chưa có phép so sánh bằng GPU cho gói này.

Đã đo 24 câu giả lập và 20 câu của hai dự án công khai. Một câu cần file
ngoài phạm vi. Ở 11 câu Check chấm được trên hai dự án, số bản đủ mọi
dòng cần thiết lần lượt là Graph 1, BM25 3, Repowise 1, kết hợp 1 và
định tuyến 1. BM25 đưa đủ file vào cả 11 bản. Sáu câu phải quay về Graph
ở mỗi phương án dùng Repowise. Không tự động bật Repowise hoặc Distill.
Đây là kết quả thu thập bằng chứng bằng CPU, chưa đo hiệu quả sửa mã.

Tại `6a4753e`, cả hai cách chạy đều qua 1.050/1.050 test. Đỉnh bộ nhớ của
job kiểm thử là 148,24 MiB. Đã kiểm tra bộ cài riêng trên thư mục trống
với và không có bước tải. Hai bản tải trực tiếp từ GitHub khớp dữ liệu đã
đo. Bộ phục hồi CPU đã được thử cả khi không có Git hay Repowise. Xem
[chi tiết kiểm tra](../verification.md#phase-124--repository-evidence)
trước khi chuẩn bị thí nghiệm dùng model.

## Mốc trước · Gói 1.22B và phần thử nghiệm 1.23 trên `main`

[Kho mã công khai](https://github.com/HohoHocCode/astra-agent).

- `7c71505` bổ sung phép so sánh hai cách sửa lời giải sai trên
  [10 module mới](../public-pilots.md#running-the-confirmation). Bộ chấm
  đã chạy được 197 test tham chiếu. Chưa có điểm model cho tập này.
- `e441071` bổ sung [sáu hàm thử nghiệm](../function-repair.md) của Astra.
  Chỉ thay đổi bản sao trong bộ nhớ. Đối chứng đạt 36/36 với mã gốc,
  20/36 với năm lỗi cài chủ đích và một hàm giữ nguyên. Chưa có kết quả
  model tự sửa. Cần đối chiếu với cả mã khởi đầu và lần trả lời đầu.
- Hai lần viết lại trên cùng năm module trước chỉ giải được cùng hai bài.
  Chưa đủ bằng chứng để đổi cách sửa mặc định.

Gói này xuất phát từ `7e7fe43`. Xem [báo cáo tiếng Việt](../live-results-vi.md),
[cách hỏi model cục bộ](../local-guide-vi.md),
[thiết kế thử nghiệm](../live-method.md), [kết quả CPU](../route-results.md)
và [các pilot công khai](../public-pilots.md). Đường chạy thật nằm trong
`scripts/live.py`. Chỉ dùng với bản Boost riêng đã xác minh và khi được phép.
Lệnh `run.py` vẫn độc lập với model, mạng và thư viện ngoài.

Bridge và 12 kiểm tra giao thức ở `3366824`, chính sách nhường tài nguyên
ở `b87b7a4`, bộ chấm ở `3ef37f0`, quy trình sửa có kiểm soát ở `be10e0a`.
Bộ nguồn cây định tuyến chốt ở `10fcb95` và ma trận model ở `208aa2c`.
Ở mức sáu lượt đọc, `reserved` tăng từ 37 lên 57 trên 64 ca Check mới
và giảm tổng lượt đọc từ 287 xuống 243. Chưa đổi mặc định. Kết quả này
chỉ áp dụng cho các cây Python mẫu, không đo chất lượng model.

## Lịch sử trước gói 1.22

Dùng `git rev-parse HEAD` để tra đúng commit đang mở. Mốc nền là `25e1eb9`,
bộ công cụ là `48d1243`, vòng lặp là `823f5ce`, checkpoint và ngân sách
context là `64337e4`, sáu bài smoke đầu tiên là `d811237`. Phần sửa file mẫu
là `2f69816`, supervisor giả lập và bộ 15 bài là `2ca0795`.
Worker Windows là `fde1d90`, luồng phục hồi và bộ 25 bài là `fc288b8`.
Phân tích AST và quản lý nhóm thay đổi là `b6bc8ea`, luồng sửa nhiều file
và bộ 40 bài là `67bd91b`. Nhật ký hoàn tác là `fa1b5e2`, bộ khôi phục
mã nguồn và 55 bài smoke là `543b9a4`.
Bộ nhiệm vụ truy xuất được cố định tại `5d08468`, thuật toán và lựa chọn
mặc định tại `64297f2`, luồng Agent chỉ đọc và CI tại `106067f`.
Nhiệm vụ lập kế hoạch và đáp án được cố định tại `ed2bc31`. Planner và
lựa chọn theo ngân sách ở `3ea64df`. Bộ 100 bài smoke và báo cáo ở `07ab435`.
Gói 1.13 cố định 24 tình huống tại `d3c8bf0`, thêm SQLite tại `41ab353`,
trích kinh nghiệm tại `a911698`, nối Planner tại `4b68b53`, so sánh chính sách
tại `0cf63cb` và bổ sung kiểm thử cùng báo cáo tại `096eadb`.
Gói 1.14 cố định 32 nhiệm vụ tại `9ecceab`, bổ sung phép đo tại `09f498c`,
chốt Selector và CLI tại `ea7c141` và `64b21cd`. Đính chính duy nhất nhãn
E30 ở `2e17034` sau lần chấm đầu. Giữ cả số cảnh báo gốc lẫn kết quả
chấm lại trong báo cáo. Không điều chỉnh thuật toán theo E17–E32.
Gói 1.15 đăng ký phép đo tại `c0f916f`, thêm profiler ở `47d2e5b` và
kiểm tra sức chứa ở `630c405`. Phiên SQLite ở `7151df1`. Chốt bốn phương
án trước khi đo độc lập tại `98dfe5e`.
Gói 1.16 cố định 32 chuỗi Q và tiêu chí chấm tại `fe77ba3`, quy tắc đánh
giá tại `4146444`, thử nghiệm lưu giữ tại `95edfd5` và hai lịch sử độc lập
tại `139d2fd`. Chốt CLI và 30 bài smoke mới ở `97503eb`.
Gói 1.17 cố định bộ A ở `6d5a310`. Đính chính hàm trung gian bị trùng
tên ở `698569b` sau khi chạy A14 trên nhóm phát triển. Chốt bộ phân tích
và chấm điểm tại `05da606` trước khi chạy nhóm kiểm tra. Bổ sung 35 ca
smoke ở `94a79ae`.
Gói 1.18 lấy `409b5a8` làm mốc đối chiếu. Cố định bộ X và tiêu chí ở
`22886ca`, chiến lược ở `5ea8879`. Sau lần đo đầu, `6f4a161` siết việc
ghép kết quả và tách riêng trạng thái tái hiện. Bổ sung 40 bài smoke và
kiểm tra trên Windows tại `f82904c`.
Gói 1.19 lấy `6e30178` làm mốc. Chốt 32 dự án Y cùng đáp án ở
`27751d8`, tiêu chí đánh giá ở `c62538e` và mã đo ở `c9aa144`
trước khi chạy Check. X01 và 31 module nền vẫn giữ nguyên.
Gói 1.20 lấy `8aa8c47` làm mốc. Bộ Z và đáp án ở `825569c`, tiêu chí
ở `7bfa53f`, R01 ở `0de7f98`, bộ đo ở `0be0fc3`. Lần đầu chạy Check
sau khi cố định mã tại `12eacd1`. Danh sách tệp và CI ở `1aaa15c`.
Gói 1.21 giữ R01 tại `120c866`, đăng ký cấu hình ở `2fee2cd`. Bộ G và
đáp án ở `c3259b3`, tiêu chí ở `e47d4dc`, mã đo chốt ở `99c1d4f`.
Lần đầu chạy Check tại `bfb82aa`. CI và bộ nguồn ở `d61c3d0`.

- Đã có client Chat Completions, SSE, JSON, backend giả lập, chẩn đoán
  một phần, ví dụ hai lượt và kịch bản Agent năm lượt với bốn công cụ.
  Runner CPU không khởi động Boost.
- Đã lưu phiên điều tra Git sau hai lượt và khôi phục ở một tiến trình Python khác.
  Giới hạn context theo byte UTF-8, giữ nguyên cặp lời gọi và kết quả.
- Ở bản 1.21, 834 test CPU đạt trên CPython 3.13.1 với Git cho Windows, không cần pip.
  Nhóm tiến trình chạy `scripts/measure.py test` đạt đỉnh 143,54 MiB.
  Khi chạy `recovery-transfer-evaluate`, đỉnh là 40,18 MiB.
  Cả 430 bài smoke đạt. Chạy lại qua `run.py test` cũng đạt đủ 834 bài.
  Những kết quả này chỉ đo harness CPU.
- Lệnh `coding` dùng file mẫu thật trong thư mục tạm. Sau khi kiểm tra diff,
  Agent đổi phép trừ thành phép cộng, số ca đạt tăng từ 2/4 lên 4/4.
  S08 thử phép nhân và xác minh tự hoàn tác. Không lưu phiên khi đang sửa.
- Lệnh `supervisor` chỉ mô phỏng tín hiệu. S12–S15 kiểm tra phiên bình thường,
  thiếu RAM, sai chủ sở hữu cổng và chạm ngưỡng nhiệt.
- Lệnh `runtime` dùng worker Python riêng. S16–S25 kiểm tra phiên độc lập,
  JSON/SSE, sửa file, crash, hủy và giải phóng tài nguyên. Cả 10 chu kỳ
  đều kết thúc với 0 worker còn lại. Chỉ luồng điều tra chỉ đọc có thể thử
  lại một lần khi worker báo mã crash đã định và đã dọn xong.
- S26–S40 kiểm tra dự án tính tiền mẫu. `project inspect` phân tích mã Python.
  `coding-multi demo` sửa ba file, `rollback` hoàn tác bản gây lỗi hồi quy,
  `recovery` dùng bản khác sau khi khôi phục. Xem [quy trình](../multi-file-editing.md).
- S41–S55 kiểm tra điều kiện CPU, bộ mã nguồn và xử lý gián đoạn.
  Xem [hướng dẫn khôi phục](../recovery-guide-vi.md). Dùng `doctor offline`
  để kiểm tra CPU. Dùng `offline drill` từ checkout Git khớp commit để kiểm
  tra hai lần đóng gói và khôi phục độc lập. Không công bố thư mục
  `artifacts/offline/` hay giá trị đối chiếu riêng của máy.
- S56–S75 kiểm tra ba kích thước dự án chỉ đọc, chọn file, giới hạn byte và
  dẫn dòng. Chạy `project investigate --task R05` để xem luồng 128 file.
  Dùng `project evaluate` để so sánh 4 phương pháp × 18 nhiệm vụ × 3 ngân sách.
  Graph mặc định tìm đủ file trên 16 ca có đáp án, Precision@5 là 43,75%.
  Hai ca chưa đủ thông tin không trả kết quả. [Xem giới hạn](../retrieval-results.md).
  Không dùng R13–R18 để chỉnh thuật toán. Các câu hỏi và đáp án đều công khai.
- S76–S100 kiểm tra [Planner](../planning-engine.md) chỉ đọc, DAG, giới hạn,
  bằng chứng và đổi hướng. Dùng `plan demo --scenario replan` hoặc
  `plan run --task P13`. Mặc định trạng thái chỉ tồn tại trong RAM theo từng lệnh.
  Bộ chấm 24 nhiệm vụ × 3 chế độ × 2 ngân sách chạy hai lần mỗi tổ hợp.
  Với trần 12 lượt, Adaptive đạt 20/20 ca giải được và 4/4 ca cần dừng.
  Ở trần 4 lượt, Fixed đạt 19/20 còn Adaptive đạt 7/20 nên mặc định là
  Fixed ở mức này. Không dùng P17–P24 để chỉnh thuật toán.
  [Xem kết quả](../planning-results.md). Chưa xác minh nhiệm vụ tự do
  hay suy luận lỗi runtime. Chưa cấp quyền sửa cho Planner.
- S101–S125 kiểm tra [bộ nhớ](../experience-memory.md) trên dữ liệu tạm.
  Chỉ `--memory learn` cho phép lưu kinh nghiệm sau điều tra. Mặc định tắt.
  Không đưa `local/memory/` vào Git hoặc bộ mã nguồn offline. Chạy
  `memory evaluate` để tái lập [384 phép so sánh](../memory-results.md).
  Trên bốn tác vụ lặp ở trần 12 lượt, General giảm từ 24 xuống 19 lần gọi.
  Trên cả 24 tác vụ, Stateless cần 108 lần gọi, General cần 112, Off cần 124.
  Giữ M17–M24 ngoài quá trình điều chỉnh. Chưa kiểm chứng trên repo tự do.
- S126–S150 kiểm tra [Hybrid](../adaptive-experience.md). Trong tám ca
  chọn đường độc lập, cả hai đạt 8/8. Stateless cần 51 lần gọi và 8 lần
  đổi kế hoạch, Hybrid cần 39 và 2. Xem [640 phép so sánh](../experience-results.md)
  và [chi phí phiên](../experience-cost-analysis.md). Ở cả bốn mức lặp
  từ 0% đến 75%, chưa quan sát thấy Hybrid tiết kiệm thời gian toàn phiên.
  Giữ mặc định tắt, không tự động ghi vào database cá nhân.
- S151–S180 kiểm tra [lưu trữ theo phiên](../session-memory.md). Trong
  [5.120 lượt đo](../storage-results.md), cả ba cách lưu Hybrid giữ nguyên
  đáp án, số lần gọi và số lần đổi kế hoạch. RAM đạt các ngưỡng đã đăng
  ký so với Hybrid cũ. Kết nối đĩa dùng lại chưa đạt tại mức lặp 75%.
  Giữ tính năng trong các lệnh thử nghiệm, không tự đổi cách lưu dữ liệu
  cá nhân. Lệnh `experience reliability` dùng 13 tình huống cô lập.
- S181–S210 kiểm tra [chất lượng kinh nghiệm](../lifecycle-results.md).
  Trong 128 trường hợp kiểm tra, Quality đạt 105 so với 96 của Hybrid.
  Phát hiện sau đối chứng 28/28 lượt gây hại và ngăn trước 21/28 lượt.
  Có 4 cặp chưa đủ căn cứ. Chi phí trung vị tăng 0,39 ms theo cặp, chưa
  tính lượt đối chứng. Giữ hai lịch sử riêng. Chưa áp dụng bộ lọc vào
  Planner mặc định, chưa xóa dữ liệu. Không dùng nhóm Q kiểm tra để tinh chỉnh.
- S211–S245 kiểm tra [tự phân tích](../self-analysis-results.md). Trong
  16 bộ kiểm tra, Astra nhận diện 12 vấn đề, hoãn kết luận 2 lần và giữ
  nguyên 2 đối chứng. Đã chạy 1.536 lượt chính và 400 lượt đối chứng trên
  dữ liệu mẫu. Có 44 bản đề xuất theo ngân sách, chưa áp dụng thay đổi nào.
  Chạy `analysis proposals --dossier A09 --format markdown` để xem ví dụ.
  Không dùng các bộ A kiểm tra để tinh chỉnh, không đưa biến thể thứ tư
  vào quá trình đề xuất.
- S246–S285 kiểm tra [thử nghiệm X01](../sandbox-results.md). A09 tái hiện
  trên ba dự án gốc. Trên 16 dự án mẫu kiểm tra, ở mức 4 lượt gọi, Hybrid
  đạt 9/16, X01 đạt 11/16. Ở mức 12 lượt cả hai đạt 16/16. Hai ca cải thiện
  đều có đường gọi trực tiếp. Chỉ thử mã đã đăng ký trong thư mục tạm.
  Chưa đổi chính sách mặc định hoặc cấp quyền tự áp dụng thay đổi.
- S286–S330 kiểm tra [khả năng khái quát](../generalization-results.md).
  Ở mức bốn lượt, X01 tăng từ 7/16 lên 11/16 trên Check khi dùng gợi ý
  cài sẵn. Với lịch sử tự học, Hybrid và X01 cùng đạt 12/16. Hai dự án
  tạo được gợi ý đổi nhánh và cả bốn lần sử dụng ở hai mức đều có ích.
  Kết luận `STRESS_ONLY`, giữ X01 trong môi trường thử nghiệm.
  Đã chạy 1.536 lượt chính, 104 lượt che gợi ý và 18 tình huống lỗi.
  Mã smoke và CI ở `c06a8bd`. Báo cáo ở `d332726`. Bộ nguồn ngoại tuyến
  có 265 tệp. Đừng thay đổi tiêu chí theo kết quả của bộ Y kiểm tra.
- S331–S380 kiểm tra [phục hồi khi gặp ngõ cụt](../adaptive-recovery.md).
  Đã chạy 960 lượt trên 32 dự án mẫu, 96 lượt đối chiếu Planner gốc
  và 20 tình huống lỗi. Trên 16 ca Check, R01 giữ nguyên 1/16 ở mức
  bốn lượt, tăng từ 8 lên 11 ở sáu lượt và từ 10 lên 15 ở 12 lượt.
  Tính chung ba mức, R01 tốn thêm sáu lượt gọi và 30 phép kiểm tra cạnh.
  [Kết luận](../recovery-results.md) là `RECOVERY_SUPPORTED` trên bộ Z.
  Giữ nguyên Planner mặc định. Không dùng lại Z Check để tinh chỉnh.
  Bộ nguồn 1.20 có 295 tệp.
- S381–S430 kiểm tra [khả năng khái quát của R01](../recovery-generalization.md).
  Có 48 dự án Python mới, 1.440 lượt đo, 144 lượt đối chiếu và 24 ca thử lỗi.
  Ở mức 12 lượt, Mixed Check tăng từ 19 lên 21/24. Stress Check giữ 2/8.
  Ba lần đổi nhánh trên Mixed Check đều có lợi, thuộc hai dự án.
  Trên cả hai nhóm Check R01 dùng thêm ba lượt gọi và 34 phép kiểm tra cạnh.
  [Kết luận](../recovery-transfer-results.md) là `LIMITED_GENERALIZATION`.
  Giữ nguyên mặc định. Không tinh chỉnh trên G Check. Bộ nguồn 1.21 có 323 tệp.
- Đã [đối chiếu năm benchmark](../benchmark-selection.md) trên tài liệu công khai.
  Chạy [hướng dẫn Windows](../START_VI.md) và đọc [kết quả kiểm tra](../verification.md).

## Giới hạn hiện tại

- Qwen4-35B-A3B chạy với Basalt-Ada Boost qua loopback. Hermes chưa được tích hợp.
- Ưu tiên tuần tự. Đo lại máy trước mỗi lần chạy, nhường tài nguyên cho phiên khác.
  Không ép đóng ứng dụng hoặc thay đổi cấu hình để vượt kiểm tra.
- Giữ nguyên model, launcher, pinned files, guard và dữ liệu nghiên cứu cũ.
  Xem [ràng buộc kiến trúc](../architecture.md) và [AGENTS.md](../../AGENTS.md).

**Giới hạn quyết định** — Bộ smoke dùng kịch bản. Nhánh chạy thật nhận
lời gọi từ model qua giao thức nội bộ. Quyền sửa chỉ áp dụng
cho máy tính một file và dự án tính tiền tạm tối đa ba file được sửa theo mẫu.
Không cấp shell hay đường dẫn repo thật. Nhật ký dự án mẫu trong
`runtime/recovery/` hỗ trợ hoàn tác khi tiến trình cha bị ngắt. Chưa kiểm
chứng mất điện thật hay cài lại máy. Kết quả 12/12 kiểm tra giao thức chỉ xác nhận
những tình huống đã thử. Chưa xác minh tích hợp Hermes hoặc ghi vào dự án cá nhân.
Không báo M1 hoàn thành trước khi có Agent độc lập thực thi và xác minh task thật.

**Bước kế tiếp** — [NEXT_STEPS.md](NEXT_STEPS.md).
