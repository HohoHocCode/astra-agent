# Chạy Astra trên Windows

Gói 1.26 cho phép [đọc mã theo dòng và kiểm tra trích dẫn](context-v3-guide-vi.md).
Lệnh sau chỉ xem trước, không nạp model.

```powershell
py -3.13 -I -B -S scripts/repo_ask.py fixture "Hàm nào gọi validate_pear?" --arm bm25 --recover
```

Trong [sáu câu thử bằng Qwen4 Boost](context-v3-results.md), v3 có ba câu
đúng kèm trích dẫn đạt yêu cầu. V2 có nhiều câu đúng về nội dung hơn.
V3 vẫn là tùy chọn cho người muốn đối chiếu từng khối mã. Kể cả khi vị
trí trích dẫn đã được xác nhận, người đọc cần kiểm tra lập luận.

Gói 1.25 có [hướng dẫn trích mã](context-builder-guide-vi.md) và
[kết quả so sánh](context-builder-results.md). Chạy ngay ví dụ này để
đọc cả lời gọi hàm và phần định nghĩa mà không cần cài thêm gói nào.

```powershell
py -3.13 -I -B -S scripts/repo_intel.py brief fixture "Hàm nào gọi validate_pear?" --arm bm25 --builder v2 --format markdown
```

Với cùng thứ hạng BM25, v2 đưa đủ bằng chứng vào 14/24 câu mới trên
hai thư viện công khai, tăng từ 6/24. Hai câu từng đạt lại thiếu dòng.
Vì vậy v2 chỉ bật khi chỉ định. Bỏ cả `--arm` và `--builder` để dùng
Graph và v1 như cũ. Phép đo này chưa đánh giá khả năng sửa lỗi của model.

Gói 1.24 có [hướng dẫn đọc mã và chuyển bằng chứng](repowise-guide-vi.md)
và [kết quả đo](repowise-benchmarks.md). Dùng thử ngay trên bộ mẫu bằng
`py -3.13 -I -B -S scripts/repo_intel.py brief fixture "Hàm nào gọi validate_pear?" --format markdown`.
Lệnh này không cần Repowise, model hay API key.

Gói 1.22 có [hướng dẫn dùng Qwen cục bộ](local-guide-vi.md) và
[báo cáo trên laptop 6 GB VRAM](live-results-vi.md).
Gói 1.23 có [bài thử sửa sáu hàm của Astra](function-repair.md).
Để kiểm tra phiên bản sáu hàm và số lượng ví dụ khi RAM thấp, chạy
`py -3.13 -I -B -S scripts/self_study.py inspect`. Lệnh này chỉ đọc
mã nguồn và tạo các bản sao trong bộ nhớ.

Đường chạy `scripts/live.py` cần bản cài riêng đã xác minh. Các lệnh `run.py`
vẫn chạy trên CPU và không tự mở model. Có thể kiểm tra ngay nghiên cứu
[chọn lại nhánh và bộ nhớ](route-results.md) bằng ba lệnh sau.

```powershell
py -3.13 -I -B -S run.py routes planning
py -3.13 -I -B -S run.py routes memory
py -3.13 -I -B -S scripts/route_combo.py dev
```

Lệnh cuối đo chi phí [kết hợp kinh nghiệm và lập kế hoạch](route-composition-results.md).
Nếu đã có một phiên sáu lượt đọc thành công và không thay đổi mã nguồn,
có thể dùng lại thứ tự đọc. Mọi kết luận vẫn phải có bằng chứng từ file hiện tại.

Bản 1.21 kiểm tra xem quy tắc chọn lại nhánh R01 có giúp Astra tìm
đường gọi hàm trong 48 dự án Python mẫu mới hay không. Dùng nhóm lệnh
`recovery-transfer` để xem thiết kế bộ G, đo trên tập phát triển và
kiểm tra cách xử lý lỗi. Xem [quy trình bộ G](recovery-generalization.md).

Bản 1.20 thử cách chọn lại nhánh khi Astra lần theo lời gọi hàm và
gặp ngõ cụt. Bộ Z gồm 32 dự án Python mẫu. Bạn có thể xem từng quyết
định trên một ví dụ hoặc so sánh năm chiến lược với cùng giới hạn lượt
gọi công cụ. Các bài thử chạy trên CPU, không cần nạp model. Astra
giữ nguyên cách lập kế hoạch mặc định.

## Bắt đầu

Mở PowerShell ở thư mục chứa `run.py`. Máy cần Python 3.13 và Git trong PATH.
Không cần cài gói Python mới.

```powershell
py -3.13 -I -B -S run.py agent
```

Lệnh tạo một repo Git mẫu trong thư mục tạm, thay đổi số worker và lấy dữ liệu
để kiểm tra. Repo mẫu được dọn trước khi vòng lặp bắt đầu. Agent đọc bản chụp,
không đọc repo làm việc của bạn. Trong kết quả, tìm `verified` bằng `true`,
`steps` bằng 5 và bốn dòng tool có trạng thái `ok`. Số worker mới từ 3 đến 9
được chọn ngẫu nhiên nên kết quả có thể khác giữa các lần chạy.

Để kiểm tra riêng phần giao thức mà không cần Git, dùng lệnh sau.

```powershell
py -3.13 -I -B -S run.py demo
```

Khi thấy `fixture_round_trip` bằng `true`, client đã nhận đúng giá trị mẫu
ở lượt sau. Giá trị này chỉ được tạo sau khi nhận đủ lời gọi công cụ ở lượt đầu.
Mock server biết trước quy tắc trả lời. Kết quả chưa đo trí thông minh của model.

```powershell
py -3.13 -I -B -S run.py test
```

Các test chạy lần lượt. Nếu thấy `FAILED`, ghi lại tên test và mã lỗi, tránh chia sẻ
header, nội dung hội thoại hoặc đường dẫn riêng tư. Nếu có lỗi quyền mở socket,
kiểm tra chính sách loopback hiện hành. Không tắt firewall để chạy demo.

```powershell
py -3.13 -I -B -S run.py doctor
```

- `pass` cho biết số đo đạt ngưỡng của phép kiểm tra đó.
- `blocked` chỉ ra số đo chưa đạt. Với `available_gib`, cần ít nhất 5,85 GiB
  RAM khả dụng trước bước khởi động Boost trong tương lai.
- `unknown` nghĩa là chưa đo. Bản này chủ động bỏ qua GPU, cổng thật và nguồn điện.
- `invalid` nghĩa là giá trị không hợp lệ.
- `live_launch_permitted` luôn bằng `false`, kể cả khi mọi số đo đầu vào đạt.
  Mã thoát 0 của doctor chỉ xác nhận đã tạo được báo cáo.

Nếu thiếu Python Launcher, thay `py -3.13` bằng đường dẫn tới Python 3.13 độc lập.
Không cần mở cửa sổ Boost, chạy Hermes hoặc kết nối Internet.

## Thử bộ nhớ trong một phiên

Các lệnh sau dùng dữ liệu mẫu trong thư mục tạm. Mỗi lệnh khởi tạo
một phiên riêng. Chạy lần lượt, không cần model, API hay GPU.

```powershell
py -3.13 -I -B -S run.py experience session --storage session
py -3.13 -I -B -S run.py experience session --storage persistent-session
py -3.13 -I -B -S run.py experience reliability
```

Hai lệnh đầu chạy cùng 16 nhiệm vụ mẫu có 50% nhiệm vụ lặp lại. Kiểm tra
`correct` bằng 16, `connection_opens` bằng 1 và `cleanup_verified` bằng
`true`. Chế độ `session` dùng RAM và mất dữ liệu khi đóng. Chế độ
`persistent-session` ghi xuống tệp SQLite tạm, dùng lại kết nối trong phiên.
Ngay cả chế độ ổ đĩa của lệnh thử cũng xóa thư mục tạm khi hoàn tất.
Để lưu lâu dài trong bản Astra của bạn, xem mục tiếp theo.

Nếu muốn tự đo chi phí, chạy lần lượt các lệnh sau.

```powershell
py -3.13 -I -B -S run.py experience profile
py -3.13 -I -B -S run.py experience storage
py -3.13 -I -B -S run.py experience selective
py -3.13 -I -B -S scripts/measure.py storage-workload
```

Lệnh cuối chạy 5.120 lượt điều tra trong giới hạn 200 MiB. Dùng
`run.py experience storage-workload --split dev` để chạy 1.024 lượt
phát triển. `meets_targets` cho biết từng phương án có đạt mục tiêu
tốc độ trên máy đang chạy hay không. Xem thêm `parity_verified` và
`cleanup_verified` để kiểm tra kết quả có được bảo toàn và phiên có
đóng sạch hay không. Xem [bảng kết quả](storage-results.md).

## Dùng kinh nghiệm giữa hai lần chạy

### Khi có nhiều hàm trùng tên

Hybrid tra kinh nghiệm khi có nhiều ứng viên phù hợp để bắt đầu lần theo
chuỗi gọi. Nó kiểm tra kích thước file trực tiếp trước khi đọc. Với bản
sao sạch, hai lệnh sau cho phép quan sát một lần học và một lần áp dụng.
Lệnh đầu có thể tạo dữ liệu riêng trong `local/memory/`.

```powershell
py -3.13 -I -B -S run.py plan run --task P11 --memory learn --memory-policy hybrid
py -3.13 -I -B -S run.py plan run --task P11 --memory read --memory-policy hybrid
```

Ở lần thứ hai, tìm `candidate_reordered` và `evidence_reverified`.
Cả hai phải bằng `true`. Với P13 chỉ có một lựa chọn, Hybrid vẫn kiểm tra
kích thước file nhưng bỏ qua SQLite. Nếu muốn chạy thử mà không đụng
tới bộ nhớ cá nhân, dùng ba lệnh sau theo thứ tự.

```powershell
py -3.13 -I -B -S run.py experience evaluate
py -3.13 -I -B -S run.py experience compare
py -3.13 -I -B -S run.py experience workload
```

Lệnh đầu kiểm tra 640 tổ hợp. Báo cáo giữ 4 cảnh báo theo đáp án E30
ban đầu và ghi riêng số kết luận sai sau khi đối chiếu lại mã nguồn.
Hai lệnh sau đo 5 lượt trên bộ kiểm tra và chi phí cả phiên khi lặp
0%, 25%, 50% hoặc 75% nhiệm vụ. Xem [đính chính](experience-benchmark.md)
và [kết quả](experience-results.md). Mặc định vẫn tắt bộ nhớ.

### Dùng chính sách General của 1.13

Mặc định Astra tắt bộ nhớ. Để thử mà không ghi dữ liệu cá nhân, dùng
`memory evaluate --split check`. Lệnh này chạy 128 phép so sánh trong
thư mục tạm. Muốn lưu một lần học vào bản Astra đang mở, dùng chuỗi sau.

```powershell
py -3.13 -I -B -S run.py memory status
py -3.13 -I -B -S run.py plan run --task P11 --memory learn
py -3.13 -I -B -S run.py memory search --task P11
py -3.13 -I -B -S run.py plan run --task P11 --memory read
py -3.13 -I -B -S run.py memory verify
```

Khi bắt đầu từ `EMPTY`, lượt học dùng 6 lần gọi công cụ, đổi hướng 1 lần
và trả về `memory.stored` bằng `true`. Lượt đọc chỉ dùng 4 lần gọi và
vẫn kiểm tra lại bằng chứng. Nếu bộ nhớ gặp lỗi, xem `memory.state` và
chạy với `--memory off` để bỏ qua dữ liệu cũ.

Với file lớn, có thể dùng `--memory read --memory-policy stateless`
để kiểm tra kích thước trực tiếp mà không đọc SQLite. Chỉ Adaptive áp dụng
gợi ý. Ở mức 4 lượt, chỉ định thêm `--policy adaptive --calls 4`.
Xem [kết quả so sánh](memory-results.md) và [cách sao lưu](memory-recovery.md).

## Lưu phiên và tiếp tục ở tiến trình khác

```powershell
$saved = py -3.13 -I -B -S run.py session start | ConvertFrom-Json
py -3.13 -I -B -S run.py session list
py -3.13 -I -B -S run.py session resume $saved.session_id
```

Lệnh đầu dừng sau lượt 2 và lưu bằng chứng vào `sessions/`. Bạn có thể đóng
PowerShell rồi mở lại trong thư mục dự án. Khi đó, chạy `session list` và dùng
mã phiên vừa liệt kê thay cho `$saved.session_id`. Kết quả đúng có
`restored_steps = 2`, `new_steps = 3` và `verified = true`.

Chỉ kịch bản Git mẫu hỗ trợ lưu phiên. Runner dựng lại repo tạm với cùng số
worker, khôi phục lịch sử rồi tiếp tục từ lượt 3. Mỗi lần resume đều xuất phát
từ cùng checkpoint. Không có tiến trình nền hoặc dữ liệu phiên gửi lên GitHub.

## Xem Agent sửa file và hoàn tác

```powershell
py -3.13 -I -B -S run.py coding
py -3.13 -I -B -S run.py bench --task S08
```

Lệnh đầu tạo `calc.py` trong thư mục tạm. Hàm `combine` đang trừ hai số
trong khi bài yêu cầu cộng. Agent đọc dòng lỗi, chạy test, kiểm tra bản
so sánh trước và sau sửa trong `diff`, rồi dùng mã bản vá một lần để ghi file.
Sau khi chạy test lần nữa, Agent đọc lại dòng vừa sửa. Xem hai phần tử của
`tests` để thấy kết quả tăng từ 2/4 lên 4/4. Khi `fixture_removed` bằng `true`,
thư mục tạm đã được dọn.

S08 cố ý thử phép nhân. Chỉ 1/4 ca đạt nên Astra phải khôi phục file trước khi
trả kết quả. Kiểm tra `tests[1].restored` bằng `true` và `rollbacks_before_cleanup`
bằng 1 trong `tasks[0]`. Bài này chỉ đạt nếu nội dung gốc được khôi phục đúng.
Không có tùy chọn đưa repo cá nhân, lệnh shell hay mã Python tùy ý vào đây.

## Xem mô phỏng supervisor

```powershell
py -3.13 -I -B -S run.py supervisor
py -3.13 -I -B -S run.py bench --task S15
```

Supervisor quản lý các bước khởi động, theo dõi và dừng backend. Lệnh đầu
dùng số liệu giả lập cho một phiên bình thường. S15 mô phỏng nhiệt độ chạm
82 °C và phải trả về `thermal_limit`. Cả hai chỉ kiểm tra logic xử lý tín hiệu.
Không có thao tác đọc GPU hoặc khởi động engine.

## Chạy backend mẫu ở tiến trình riêng

Mở PowerShell từ thư mục gốc của Astra trên Windows. Chạy tuần tự từng lệnh.

```powershell
py -3.13 -I -B -S run.py runtime check
py -3.13 -I -B -S run.py runtime demo
py -3.13 -I -B -S run.py runtime coding
py -3.13 -I -B -S run.py runtime reliability
```

| Lệnh | Kết quả cần kiểm tra |
| --- | --- |
| `check` | `sessions[0].separate_process` và `cleanup_verified` bằng `true` |
| `demo` | Agent điều tra repo mẫu trong 5 lượt, gọi 4 công cụ |
| `coding` | Kết quả test tăng từ 2/4 lên 4/4 và file tạm đã được dọn |
| `reliability` | `cycles` bằng 10 và `remaining_workers` bằng 0 |

Để xem phục hồi sau sự cố, chạy `py -3.13 -I -B -S run.py bench --task S22`.
Worker mẫu chủ động thoát khi nhận yêu cầu chat. Astra dọn phiên, mở lại
đúng một lần rồi điều tra từ đầu trên cùng bản chụp chỉ đọc. S23 kiểm tra
luồng phản hồi bị ngắt. S24 hủy sau khi sửa và xác minh hoàn tác.

Nếu thấy `runtime_busy`, chờ phiên CPU kia kết thúc. Nếu thấy `foreign_listener`,
`job_assignment_failed` hoặc `cleanup_unverified`, dừng thử nghiệm và ghi lại
mã lỗi. Không tắt tiến trình khác hay nới quyền để bỏ qua kiểm tra.

Muốn giới hạn bộ nhớ cam kết của lệnh kiểm thử và tiến trình con ở 200 MiB,
dùng `py -3.13 -I -B -S scripts/measure.py test`. Có thể thay `test` bằng
`bench` hoặc `reliability`. Kết quả đo được in riêng trên stderr. Lệnh trực tiếp
qua `run.py` không đặt giới hạn tổng này. Xem [cơ chế quản lý](runtime.md).

## Sửa nhiều file trong dự án tính tiền mẫu

```powershell
py -3.13 -I -B -S run.py project inspect
py -3.13 -I -B -S run.py coding-multi demo
py -3.13 -I -B -S run.py coding-multi rollback
py -3.13 -I -B -S run.py coding-multi recovery
py -3.13 -I -B -S run.py bench --task S40
```

Dự án mẫu tính tiền cho một sản phẩm dù khách chọn nhiều sản phẩm.
Lệnh `project inspect` cho biết hàm tính tiền nằm trong `pricing.py`,
`invoice.py` gọi hàm đó và ba file test có liên quan. Lệnh `demo` thêm
xử lý số lượng ở hai file trên và kiểm tra số lượng trong `validation.py`.
Kết quả mong đợi là 19 lượt, 18 lần gọi công cụ và 15/15 kiểm tra đạt
sau khi sửa, trong đó có 4 kiểm tra cú pháp.

Lệnh `rollback` cố ý thử cách tính làm mất ưu đãi cho hàng miễn phí.
Các test tích hợp vẫn đạt nhưng một test hồi quy thất bại. Xem
`rollback_order` để kiểm tra hóa đơn được khôi phục trước bảng giá.
Lệnh `recovery` thử lại bằng kế hoạch mới sau khi hoàn tác. Đối chiếu
`plans`, `diffs` và `tests` để xem vì sao lần thứ hai đạt 13/13.

Mỗi lệnh tạo thư mục tạm riêng và xóa khi kết thúc. Chỉ worker theo kịch bản
được chọn phương án sửa đã duyệt. Không truyền đường dẫn repo cá nhân.
Nếu gặp `rollback_incomplete`, phiên đã thất bại và không được thử ghi tiếp.
Nếu tiến trình cha dừng đột ngột, kiểm tra trạng thái hoàn tác của dự án mẫu
bằng `run.py recovery status`. Giữ nguyên dữ liệu nếu thấy `RECOVERY_BLOCKED`.
Xem [quy trình sửa](multi-file-editing.md) và [xử lý lỗi](failure-recovery.md).

## Chuẩn bị bản khôi phục offline

```powershell
py -3.13 -I -B -S run.py doctor offline
py -3.13 -I -B -S run.py offline build
py -3.13 -I -B -S run.py offline verify
py -3.13 -I -B -S run.py offline drill
py -3.13 -I -B -S run.py recovery demo
```

Lệnh `build` lưu bộ mã nguồn theo commit trong `artifacts/offline/`.
Lưu riêng hai mã đối chiếu theo [hướng dẫn khôi phục](recovery-guide-vi.md).
Lệnh `drill` tạo hai bản tạm để so sánh và thử chạy sau khôi phục. Lệnh
`recovery demo` kiểm tra việc hoàn tác khi tiến trình bị ngắt hai lần.
Máy đích vẫn cần Python 3.13 và cần Git để chạy đủ các luồng.

## Tìm đoạn mã liên quan đến nhiệm vụ

Ví dụ R05 yêu cầu lần theo hóa đơn đến giỏ hàng và hàm tính giá. R03 yêu
cầu xác định cách kiểm tra số lượng khi tính tổng tiền. Chạy từ thư mục Astra.

```powershell
py -3.13 -I -B -S run.py project index --size large
py -3.13 -I -B -S run.py project graph --size small
py -3.13 -I -B -S run.py project search --task R03
py -3.13 -I -B -S run.py project context --task R03 --budget compact
py -3.13 -I -B -S run.py project investigate --task R05
py -3.13 -I -B -S run.py project evaluate --split check
```

- `search` hiện tối đa năm file và tín hiệu xếp hạng. Có thể thêm
  `--method bm25` để so sánh với phương pháp `graph` mặc định.
- `context` trả các đoạn mã kèm đường dẫn, dòng đầu và cuối. Ba mức
  `micro`, `compact`, `standard` giới hạn phần trích ở 8, 16 và 32 KiB.
  Xem `omitted` nếu trạng thái là `partial`.
- `investigate` cho biết các tool đã gọi, câu trả lời có dẫn dòng và số
  byte lớn nhất của cả request. `no_match` nghĩa là chưa tìm được bằng chứng.
- `evaluate` so sánh bốn cách xếp hạng. Bỏ `--split check` để chạy cả
  18 nhiệm vụ. Xem [cách chấm](retrieval-evaluation.md) và
  [kết quả](retrieval-results.md).

Các lệnh chỉ nhận nhiệm vụ đăng ký sẵn và xử lý mã Python mẫu trong RAM.
Kết quả không đo khả năng lập trình của model hay dự án cá nhân.

## Xem cách Astra đổi kế hoạch

P11 có hai hàm cùng tên. Astra đọc nhầm hàm tính phí vận chuyển, phát hiện
nhánh đó dẫn tới cân nặng và chuyển sang hàm tính giá sản phẩm.

```powershell
py -3.13 -I -B -S run.py plan create --task P11
py -3.13 -I -B -S run.py plan validate --task P11
py -3.13 -I -B -S run.py plan demo --scenario replan
py -3.13 -I -B -S run.py plan graph --task P11 --executed
py -3.13 -I -B -S run.py plan run --task P13
py -3.13 -I -B -S run.py plan evaluate
py -3.13 -I -B -S scripts/measure.py planning
```

- Xem `changes` để biết bước nào bị thay thế và bằng chứng nào còn hiệu lực.
  `chain` là chuỗi định nghĩa. `links` chỉ dòng gọi hàm. `evidence` cho
  biết file, khoảng dòng và nguồn thu thập. `mermaid` chứa sơ đồ.
- Lệnh `graph` mặc định chỉ dựng kế hoạch. Thêm `--executed` để chạy và
  hiển thị cả nhánh đã thay thế.
- P13 đi qua bốn hàm. Khi module quá dài, Astra đọc riêng hàm cần thiết.
  Thử `plan run --task P13 --policy static` để thấy điểm dừng khi không
  được đổi kế hoạch. Lệnh đơn lẻ trả mã khác 0 nếu thiếu bằng chứng hoặc
  bị chặn. Chỉ kết luận thành công nếu `status=completed` và `verified=true`.
- `--calls 4` chọn Fixed theo kết quả tập phát triển. Mặc định 12 lượt dùng
  Adaptive. Thêm `--policy fixed`, `static` hoặc `adaptive` để đối chiếu.
  Xem [kết quả và giới hạn](planning-results.md).

Chỉ có nhiệm vụ mẫu đăng ký trước, dùng tiếng Anh và tên hàm cụ thể.
Kết quả phân tích tĩnh chưa đủ để kết luận nguyên nhân lỗi khi chạy thật.

## Xem Astra kiểm chứng kinh nghiệm

Chạy lần lượt trong PowerShell. Các lệnh này dùng dữ liệu mẫu tạm, không
đọc lịch sử cá nhân và không cần model hay quota.

```powershell
py -3.13 -I -B -S run.py experience timeline
py -3.13 -I -B -S run.py experience quality
py -3.13 -I -B -S run.py experience lifecycle
py -3.13 -I -B -S run.py experience retention
py -3.13 -I -B -S run.py experience quality-evaluate --split check
```

Ở lệnh đầu, tìm Q05 với `cap` bằng 12. Ngày đầu, Astra làm theo gợi ý,
phải đổi đường rồi mới giải đúng. Vì lượt ẩn gợi ý cần ít bước hơn,
sự kiện là `RECOVERED` và kết luận là `HARMFUL`. Từ ngày thứ 7, bộ lọc
đề nghị tạm dừng. Nó chỉ ghi nhận lần thực sự sử dụng.

Ở lệnh cuối, xem `summary.methods` để so sánh Hybrid và Quality. Trong
`summary.checks`, `harmful_detected` đếm các trường hợp được nhận ra sau
đối chứng, còn `harmful_prevented` đếm các lần tránh được ngay từ đầu.
Bỏ `--split check` để chạy đủ 1.280 lượt và 176 lượt đối chứng bổ sung.
Không có lệnh nào tự xóa kinh nghiệm. Xem [báo cáo](lifecycle-results.md).

## Đọc một đề xuất cải tiến

Trong PowerShell, thử một tình huống rồi đối chiếu với trường hợp thiếu bằng chứng.

```powershell
py -3.13 -I -B -S run.py analysis proposals --dossier A09 --format markdown
py -3.13 -I -B -S run.py analysis causes --dossier A09 --details
py -3.13 -I -B -S run.py analysis overview --dossier A26
```

A09 có một gợi ý sai được chủ động đưa vào dữ liệu mẫu. Khi giới hạn
ở 4 lượt gọi, gợi ý này làm mất 3 đáp án. Khi có 12 lượt gọi, Astra tự
phục hồi được nhưng tốn thêm tổng cộng 6 lượt trên 3 nhiệm vụ. Dùng
`evidence` để tìm các dòng có `ref` tương ứng trong `history`. Đọc
`alternative` và `counter_evidence` trước khi đánh giá đề xuất.

Ở A26, chỉ có hai nhiệm vụ độc lập gặp cùng vấn đề. Dù lỗi xuất hiện
nhiều lần, kết quả vẫn là `INSUFFICIENT_EVIDENCE`. Xem `next_check` để
biết cần thu thập thêm gì.

```powershell
py -3.13 -I -B -S run.py analysis patterns
py -3.13 -I -B -S run.py analysis experiments
py -3.13 -I -B -S run.py analysis evaluate
```

Ở lệnh cuối, xem `partitions.check` để so sánh ba phương pháp và
`time_ms.controls` để biết chi phí đối chứng. Lệnh đánh giá không áp
dụng bất kỳ đề xuất nào. Xem [hướng dẫn](self-analysis.md) và
[báo cáo](self-analysis-results.md).

## Thử đề xuất A09 trên bản sao tạm

Thí nghiệm `X01` kiểm tra xem việc đối chiếu gợi ý đã lưu với mã hiện tại
có giúp Astra chọn đúng nhánh trong 4 lượt gọi hay không. Chạy lần lượt
để xem danh sách, kiểm tra điều kiện chạy và xem trước thí nghiệm.

```powershell
py -3.13 -I -B -S run.py sandbox list
py -3.13 -I -B -S run.py sandbox preflight
py -3.13 -I -B -S run.py sandbox preview --experiment X01
```

Nếu đủ điều kiện, dùng `run` để tái hiện trên ba dự án gốc của A09.
Lệnh `evaluate` so sánh trên 32 dự án mẫu mới. Lệnh `recovery` diễn tập
15 tình huống lỗi trong môi trường tạm.
Nếu `run` trả về `reproduced=true` và `INCONCLUSIVE`, Astra đã tái hiện
được ba ca gốc. Cần xem kết quả `evaluate` để kết luận về bộ kiểm tra.
Mã `QUALIFIED` chỉ cho phép đưa ra xem xét. Astra không tự đổi mặc định.

```powershell
py -3.13 -I -B -S run.py sandbox run --experiment X01
py -3.13 -I -B -S run.py sandbox evaluate
py -3.13 -I -B -S run.py sandbox recovery
```

Để đọc kết quả dưới dạng Markdown, có thể dùng lệnh dưới đây thay cho
`evaluate`. Lệnh này chạy lại phép đánh giá mỗi lần gọi.

```powershell
py -3.13 -I -B -S run.py sandbox report --experiment X01 --format markdown
```

Xem riêng nhóm kiểm tra ở mức 4 lượt. Cần thêm ít nhất một đáp án đúng
và vượt qua mọi điều kiện bảo toàn. Ở mức 12 lượt, hành vi phải giữ nguyên.
Xem [kết quả và chi phí đã đo](sandbox-results.md),
[tiêu chí đánh giá](sandbox-benchmark.md) và
[cách kiểm tra hoàn tác](sandbox-isolation.md).

## Kiểm tra X01 trên các dự án mới

Bộ Y có tám nhóm tình huống. Mỗi nhóm dành hai dự án cho phát triển
(`Dev`) và hai dự án cho kiểm tra độc lập (`Check`). Chạy từng lệnh
trong PowerShell. Xem cấu hình, kiểm tra điều kiện chạy và xem trước
phép so sánh. Nếu `preflight` báo lỗi, dừng để xử lý lỗi trước khi đo.

```powershell
py -3.13 -I -B -S run.py generalization overview
py -3.13 -I -B -S run.py generalization preflight
py -3.13 -I -B -S run.py generalization preview
```

Trên 16 dự án Dev, `history` cho Astra bắt đầu với bộ nhớ trống và
thử rút kinh nghiệm sau một lượt điều tra tối đa 12 lần gọi công cụ.
Một dự án có thể không tạo ra gợi ý nào. Lệnh `ablation` chạy 768 lượt
so sánh chính trên Dev, gồm sáu phương án, hai kiểu lịch sử, hai hạn mức
và hai thứ tự chạy. Hai phương án chỉ xét một nhánh giúp kiểm tra liệu
X01 có cần đối chiếu cả hai nhánh hay không.

```powershell
py -3.13 -I -B -S run.py generalization history
py -3.13 -I -B -S run.py generalization ablation
```

Chỉ chuyển sang Check khi đã kiểm tra Dev, chốt dữ liệu, đáp án,
chiến lược, mã đo và tiêu chí chấm, đồng thời đã được duyệt đánh giá
toàn bộ. Giữ Check ngoài quá trình tinh chỉnh. Lệnh `evaluate` chạy
1.536 lượt chính trên cả 32 dự án. Lệnh `reliability` diễn tập riêng
18 tình huống lỗi.

```powershell
py -3.13 -I -B -S run.py generalization evaluate
py -3.13 -I -B -S run.py generalization reliability
```

Nếu cần Markdown, có thể dùng lệnh dưới đây thay cho `evaluate`.
**Mỗi lần gọi `report` đều chạy lại toàn bộ phép đánh giá, gồm cả Check.**

```powershell
py -3.13 -I -B -S run.py generalization report --format markdown
```

Khi đọc kết quả, xem riêng `learned` trên Check ở hạn mức bốn lượt.
Cần thêm ít nhất hai đáp án đúng so với Hybrid ở ít nhất hai nhóm tình
huống và vượt qua mọi điều kiện bảo toàn. Kết quả với gợi ý đặt trước
(`controlled`) chỉ cho biết cách xử lý các tình huống được dựng sẵn.
Xem [cách chạy](generalization.md), [tiêu chí chấm](generalization-metrics.md)
và [kết quả](generalization-results.md). Astra không tự đổi chính sách.

## Xem Astra chọn lại nhánh khi gặp ngõ cụt

Giả sử hai hàm cùng tên nằm ở hai file. Hàm đầu dẫn đến hai ngõ cụt,
hàm sau gọi thẳng tới đích. Nếu chỉ còn hai lượt đọc, thử nốt nhánh
cụt sẽ khiến Astra thiếu một lượt để kiểm chứng đường đúng. Ở dự án
khác, chính nhánh chưa thử bên dưới lại dẫn tới đích.

Mở PowerShell ở thư mục chứa `run.py`. Chạy từng lệnh theo thứ tự.
Xem cấu hình, rồi kiểm tra điều kiện chạy. Nếu `preflight` báo lỗi,
dừng để xử lý trước khi tiếp tục.

```powershell
py -3.13 -I -B -S run.py search-recovery overview
py -3.13 -I -B -S run.py search-recovery preflight
```

Dùng Z01 trong tập Dev để xem vì sao Astra dừng, còn những điểm nào
có thể rẽ lại và điều gì xảy ra với ngân sách khi chọn từng điểm.

```powershell
py -3.13 -I -B -S run.py search-recovery diagnose --task Z01
py -3.13 -I -B -S run.py search-recovery frontier --task Z01
py -3.13 -I -B -S run.py search-recovery simulate --task Z01
```

`diagnose` tách nguyên nhân bên trong khỏi trạng thái trả cho người
dùng. `frontier` liệt kê các lựa chọn còn lại trên nhánh đang xét.
`simulate` ước tính số lượt đọc tối thiểu, các bước phải làm lại và
bằng chứng còn giữ được. Một lựa chọn đủ ngân sách vẫn có thể đi vào
ngõ cụt. Thử lại với Z05 để xem trường hợp nên giữ hàm ban đầu.

So sánh trên 16 dự án Dev và kiểm tra riêng cách xử lý lỗi.

```powershell
py -3.13 -I -B -S run.py search-recovery compare
py -3.13 -I -B -S run.py search-recovery reliability
```

Chỉ đánh giá toàn bộ khi đã chốt dữ liệu, đáp án, chiến lược, mã đo
và tiêu chí sau bước Dev, đồng thời được duyệt dùng tập Check.

```powershell
py -3.13 -I -B -S run.py search-recovery evaluate
py -3.13 -I -B -S run.py search-recovery report --format markdown
```

Mỗi lệnh trên chạy lại toàn bộ 960 lượt đo. Cả hai thứ tự chạy đều
được dùng để đo thời gian. Khi chấm độ đúng, mỗi dự án chỉ được tính
một lần cho từng chiến lược ở mỗi mức 4, 6 hoặc 12 lượt gọi. Không
dùng Check để tinh chỉnh. Xem [thiết kế bộ Z](recovery-benchmark.md)
và [cách đọc kết quả](recovery-metrics.md).

Trên 16 ca Check, ở mức 12 lượt, R01 đúng 15 ca, Adaptive đúng 10.
Trong 15 ca đúng có 13 đường gọi đã xác minh và hai lần từ chối đúng.
Ở mức bốn lượt, cả hai chỉ từ chối đúng một ca. Xem [kết quả và chi phí](recovery-results.md).
Đây là dữ liệu mẫu chạy trên CPU. R01 vẫn là chính sách thử nghiệm.

## Kiểm tra R01 trên bộ G của bản 1.21

Mở PowerShell ở thư mục chứa `run.py` và chạy lần lượt. Xem cấu hình
bằng `overview`, kiểm tra điều kiện chạy bằng `preflight`, rồi dùng
`preview` để xem lịch đo. Nếu kiểm tra điều kiện chạy thất bại, dừng
và xử lý lỗi trước khi đo.

```powershell
py -3.13 -I -B -S run.py recovery-transfer overview
py -3.13 -I -B -S run.py recovery-transfer preflight
py -3.13 -I -B -S run.py recovery-transfer preview
```

Trên 16 dự án Dev, dùng `coverage` để xem khi nào R01 có thể can thiệp,
`compare` để so sánh năm chiến lược và `failures` để tìm hiểu các ca
chưa giải được. **Mỗi lệnh đo lại 480 lượt trên Dev** và chạy thêm 48
lượt đối chiếu với Adaptive gốc. Lệnh `reliability` kiểm tra riêng 24
tình huống lỗi. Kiểm tra cả `rollback_verified` và `cleanup_verified`.

```powershell
py -3.13 -I -B -S run.py recovery-transfer coverage
py -3.13 -I -B -S run.py recovery-transfer compare
py -3.13 -I -B -S run.py recovery-transfer failures
py -3.13 -I -B -S run.py recovery-transfer reliability
```

Chỉ dùng hai lệnh sau khi đã chốt dữ liệu, đáp án, chiến lược, mã đo và
tiêu chí sau bước Dev, đồng thời được duyệt đánh giá cả tập Check.
**Mỗi lệnh chạy lại toàn bộ 1.440 lượt đo và 144 lượt đối chiếu.**
Nếu chỉ cần báo cáo Markdown, dùng riêng lệnh `report`.

```powershell
py -3.13 -I -B -S run.py recovery-transfer evaluate
py -3.13 -I -B -S run.py recovery-transfer report --format markdown
```

Đọc riêng 24 dự án Mixed Check và 8 dự án Stress Check. Mỗi dự án
được chấm một lần cho từng chiến lược ở từng mức 4, 6 và 12 lượt gọi.
Cả hai thứ tự chạy đều dùng để đo thời gian. Không dùng Check để tinh
chỉnh. Xem [thiết kế bộ G](recovery-transfer-benchmark.md),
[cách chấm](recovery-transfer-methodology.md) và
[kết quả đánh giá](recovery-transfer-results.md).

Ở mức 12 lượt, R01 đạt 21/24 trên Mixed Check. Adaptive đạt 19/24.
Hai ca tăng thêm vẫn thấp hơn ngưỡng ba ca đã chốt. Trên Stress Check,
cả hai đạt 2/8. Kết luận `LIMITED_GENERALIZATION`. Xem thêm
[phân tích nguyên nhân](recovery-transfer-failure-analysis.md).

## Chạy 430 bài smoke trên CPU

```powershell
py -3.13 -I -B -S run.py bench
py -3.13 -I -B -S run.py bench --task S05
```

Kiểm tra `passed` và `attempted` cùng bằng 430 khi chạy cả bộ. S01–S06 dùng dữ liệu
chỉ đọc, S07–S11 dùng file mẫu, S12–S15 mô phỏng supervisor và S16–S25 dùng
tiến trình Windows thật với câu trả lời được lập sẵn. S26–S40 kiểm tra
phân tích dự án, sửa nhiều file và hoàn tác. S41–S55 kiểm tra môi trường,
đóng gói, khôi phục và xử lý gián đoạn. S56–S75 kiểm tra lập chỉ mục,
chọn file, trích mã và điều tra chỉ đọc. S76–S100 kiểm tra lập kế hoạch,
xác minh bằng chứng, đổi hướng và dừng khi thiếu căn cứ. S101–S125 kiểm tra
bộ nhớ, phục hồi và tái sử dụng qua hai tiến trình. S126–S150 kiểm tra
chọn ứng viên, đọc file lớn và chi phí tra cứu. S151–S180 kiểm tra đo thời
gian, kết nối, phiên RAM, phục hồi và chi phí ghi. S181–S210 kiểm tra
việc ghi công, vòng đời, lưu lịch sử và cô lập dữ liệu. S211–S245
kiểm tra chẩn đoán, bằng chứng và đề xuất cải tiến. S246–S285 kiểm tra
thí nghiệm trên bản sao tạm, đối chứng và hoàn tác. S286–S330 kiểm tra
hai kiểu lịch sử, các phương án so sánh và cách chấm trên dữ liệu Dev
cùng các trường hợp mô phỏng. S331–S380 kiểm tra lý do dừng, lựa chọn
khi gặp ngõ cụt, giới hạn thử lại, bằng chứng và cách chấm bộ Z.
S381–S430 gồm 50 bài mới kiểm tra bộ G trên dữ liệu Dev và các tình
huống mô phỏng. Để chạy riêng bài đầu, dùng
`py -3.13 -I -B -S run.py bench --task S381`.
Xem `statuses` của từng bài. S05 cố ý yêu cầu dòng
không tồn tại và S06 cố ý thử một quyền chưa cấp. Hai lỗi này phải xuất hiện
đúng thứ tự trước khi tác vụ tiếp tục thành công. Trường `model_score` để trống
vì chưa gọi Qwen4. Xem [quy tắc chấm](evaluation.md).

Các số `max_request_bytes`, `tool_bytes_before` và `tool_bytes_after` là byte UTF-8.
Không dùng chúng làm số token của model.

## Dừng và khôi phục

Demo tự đóng kết nối và server khi kết thúc. Có thể dùng Ctrl+C để ngắt.
Phiên bản này không cài dịch vụ, không thay đổi cấu hình hệ thống và không cần
lưu khóa. Nếu source bị lỗi, giữ nguyên file đang sửa và đối chiếu với commit
đã kiểm thử trong một bản làm việc riêng. Phục hồi cả runtime khi mất mạng
là mục tiêu của giai đoạn sau.

Xem [bằng chứng kiểm tra](verification.md) và [việc tiếp theo](handoffs/NEXT_STEPS.md).
