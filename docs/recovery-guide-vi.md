# Khôi phục Astra khi mất mạng hoặc khi mã nguồn bị hỏng

Bộ này dùng cho Windows có sẵn CPython 3.13. Cần thêm Git cho các tình huống
đọc repo mẫu. Bạn có thể kiểm tra và khôi phục mã nguồn khi thiếu Git.
Bộ này không chứa trình cài đặt, model, lịch sử Git hay phiên cá nhân.

Từ 1.13, bộ mã nguồn cũng loại trừ toàn bộ `local/memory/`. Sau khi khôi
phục sang thư mục mới, `run.py memory status` phải trả về `EMPTY`.
Trên bản có kinh nghiệm, dùng `run.py memory backup` để tạo bản sao riêng
và giữ mã SHA-256 ở nơi độc lập. `run.py memory drill` thử khôi phục một
bản sao tạm mới, giữ nguyên dữ liệu gốc. Xem [quy trình](memory-recovery.md).

Với bản 1.14 đã khôi phục, có thể chạy thêm
`py -3.13 -I -B -S run.py experience evaluate --split check`. Kỳ vọng 320
phép so sánh, `safe` và `meets_targets` đều đúng. Dữ liệu học dùng trong
lệnh này chỉ tồn tại ở thư mục tạm.

Với bộ 1.15, chạy thêm `py -3.13 -I -B -S run.py experience reliability`.
Kiểm tra `passed` bằng 13 và `remaining_handles` bằng 0. Sau đó chạy
`py -3.13 -I -B -S run.py experience session --storage session`.
Phiên RAM phải giải đúng 16 nhiệm vụ và đóng kết nối. Các lệnh này không
khôi phục dữ liệu cá nhân. Bộ nhớ trong RAM không tồn tại sau khi đóng.

Với bộ 1.16, chạy `py -3.13 -I -B -S run.py experience quality-evaluate`
trong bản vừa khôi phục. Kiểm tra `comparisons` bằng 1.280, `masked_runs`
bằng 176 và `dry_run`, `safe`, `cleanup_verified` đều đúng. Lệnh
`py -3.13 -I -B -S run.py experience retention` tái hiện năm cách lưu
lịch sử trên dữ liệu tạm. Có thể chạy cả hai khi không có Git.

Với bộ 1.17, chạy `py -3.13 -I -B -S run.py analysis evaluate` trên bản
khôi phục. Kỳ vọng `comparisons` bằng 1.536, `control_runs` bằng 400,
`automatic_changes` bằng 0 và `meets_targets` đúng. Để xem ví dụ ngắn,
dùng `py -3.13 -I -B -S run.py analysis proposals --dossier A09 --format markdown`.

Với bộ 1.18 đã khôi phục, dùng `py -3.13 -I -B -S run.py sandbox list`
để tìm thí nghiệm `X01`. Chạy `py -3.13 -I -B -S run.py sandbox preflight`
trước khi thử lại. Lệnh `py -3.13 -I -B -S run.py sandbox recovery`
diễn tập 15 tình huống lỗi trên dữ liệu tạm. Lệnh này không tiếp tục
thí nghiệm cũ hay tìm thư mục còn sót lại.

Với bộ 1.19 đã khôi phục, mở PowerShell trong thư mục mới. Xem cấu
hình bộ Y rồi kiểm tra điều kiện chạy. Nếu `preflight` báo lỗi, dừng
để xử lý trước khi diễn tập.

```powershell
py -3.13 -I -B -S run.py generalization overview
py -3.13 -I -B -S run.py generalization preflight
py -3.13 -I -B -S run.py generalization reliability
```

Lệnh `reliability` diễn tập 18 tình huống lỗi. Để kiểm tra lại bước
học trên 16 dự án Dev, dùng `py -3.13 -I -B -S run.py generalization history`.
Mỗi dự án bắt đầu với bộ nhớ trống. Các lệnh này không khôi phục lịch sử
cá nhân hoặc tiếp tục lần đo trước.

Nếu phép đo bị ngắt, giữ riêng kết quả dở dang. Chỉ chạy lại `evaluate`
hoặc `report` khi dữ liệu, đáp án, chiến lược, mã đo và tiêu chí đã được
chốt sau bước Dev và phạm vi duyệt cho phép đánh giá toàn bộ. Cả hai
lệnh đều chạy lại 1.536 lượt chính, gồm cả Check. Giữ Check ngoài quá
trình tinh chỉnh. Xem [quy trình bộ Y](generalization.md) và
[hướng dẫn chạy](START_VI.md).

Với bộ 1.20 đã khôi phục, mở PowerShell trong thư mục mới. Kiểm tra cấu
hình bộ Z và điều kiện chạy. Nếu `preflight` báo lỗi, dừng tại đó để
kiểm tra gói nguồn. Sau đó mới chạy ví dụ Z01 và diễn tập xử lý lỗi.

```powershell
py -3.13 -I -B -S run.py search-recovery overview
py -3.13 -I -B -S run.py search-recovery preflight
py -3.13 -I -B -S run.py search-recovery diagnose --task Z01
py -3.13 -I -B -S run.py search-recovery reliability
```

Nếu lần đo bị ngắt, giữ riêng kết quả dở dang. Dùng
`py -3.13 -I -B -S run.py search-recovery compare` để đo lại trên Dev.
Chỉ dùng `evaluate` hoặc `report` khi đã chốt đầu vào và tiêu chí, đồng
thời có phê duyệt đánh giá cả 32 dự án. Mỗi lệnh bắt đầu lại 960 lượt đo.
Xem [hướng dẫn chạy](START_VI.md) và [phạm vi đánh giá](recovery-benchmark.md).

Với bộ 1.21 đã khôi phục, mở PowerShell trong thư mục mới và kiểm tra
cấu hình bộ G. Nếu `preflight` báo lỗi, dừng và kiểm tra lại gói nguồn.
Khi đủ điều kiện, xem lịch đo rồi diễn tập xử lý lỗi.

```powershell
py -3.13 -I -B -S run.py recovery-transfer overview
py -3.13 -I -B -S run.py recovery-transfer preflight
py -3.13 -I -B -S run.py recovery-transfer preview
py -3.13 -I -B -S run.py recovery-transfer reliability
```

Kiểm tra `drills` và `passed` cùng bằng 24, cả `rollback_verified` và
`cleanup_verified` đều bằng `true`. Có thể chạy riêng bài smoke đầu
của bộ G bằng `py -3.13 -I -B -S run.py bench --task S381`.

Nếu lần đo bị gián đoạn, giữ riêng phần dở dang. Chọn lệnh cần chạy lại
theo [hướng dẫn](START_VI.md). Mỗi lệnh `coverage`, `compare` và
`failures` bắt đầu lại 480 lượt đo trên Dev và 48 lượt đối chiếu.
Mỗi lệnh `evaluate` và `report --format markdown` bắt đầu lại toàn bộ
1.440 lượt đo và 144 lượt đối chiếu. Chỉ chạy toàn bộ khi đã chốt dữ
liệu, đáp án, chiến lược, mã đo và tiêu chí sau bước Dev, đồng thời
được duyệt dùng Check. Không tinh chỉnh theo Check.

Xem [quy trình bộ G](recovery-generalization.md),
[thiết kế dữ liệu](recovery-transfer-benchmark.md),
[cách chấm](recovery-transfer-methodology.md) và
[kết quả đánh giá](recovery-transfer-results.md).

## Khi không mở được Astra cũ

1. Sao chép **cả thư mục bộ phục hồi** tới vị trí mới có quyền ghi và còn
   trống ít nhất 30 MiB. Giữ nguyên bản sao lưu ban đầu.
2. Mở PowerShell tại thư mục vừa sao chép. Chạy lệnh dưới đây trước khi
   khởi động công cụ phục hồi.

```powershell
Get-FileHash -Algorithm SHA256 -LiteralPath .\restore_astra.py, .\checksums.sha256
```

3. Đối chiếu cả hai mã với giá trị đáng tin cậy đã cất riêng từ trước.
   Nếu không khớp, dừng lại. Chỉ chạy công cụ khi tin cậy nguồn của nó.
4. Kiểm tra gói rồi khôi phục.

```powershell
py -3.13 -I -B -S .\restore_astra.py check
py -3.13 -I -B -S .\restore_astra.py restore
```

Có thể thêm `--reference` và mã SHA-256 viết thường đã lưu riêng của
`checksums.sha256` vào cuối mỗi lệnh. Khi không dùng tùy chọn này, trường
`reference_checked` bằng `false`. Kiểm tra nội bộ chỉ xác nhận sự nhất quán.

5. Xem `directory` trong kết quả. Thư mục `restored-astra-...` nằm cạnh
   thư mục bộ phục hồi. Phải có `verified`, `restored`, `local_imports`
   bằng `true` và `external_requests` bằng 0. Nếu thiếu Git, `git_probe`
   bằng `false`.
6. Mở PowerShell trong thư mục mới rồi chạy lần lượt.

```powershell
py -3.13 -I -B -S run.py doctor offline
py -3.13 -I -B -S run.py demo
py -3.13 -I -B -S run.py project investigate --task R05
py -3.13 -I -B -S run.py plan demo --scenario replan
py -3.13 -I -B -S run.py coding-multi demo
```

Nếu có `destination_exists`, giữ nguyên dữ liệu và chuyển bản sao của bộ
phục hồi sang thư mục cha trống khác. Nếu có `restored_probe_failed`,
thư mục mới có thể đã được tạo nhưng chưa xác minh xong. Chưa sử dụng nó
thay cho bản đang hoạt động. Khi thiếu Python, cần cài lại riêng từ nguồn
tin cậy trước khi chạy công cụ.

## Khi còn bản Git hoạt động

```powershell
py -3.13 -I -B -S run.py offline build
py -3.13 -I -B -S run.py offline verify
py -3.13 -I -B -S run.py offline drill
```

Gói nằm trong `artifacts/offline/`. Ghi lại mã tham chiếu và mã của script
ở nơi khác. Bản sao cùng ổ đĩa vẫn có thể mất nếu ổ đĩa hỏng.

## Khi thí nghiệm X01 bị ngắt

`rollback_verified` xác nhận hai bản mã nguồn đã khớp lại. Chỉ
`cleanup_verified` mới xác nhận thư mục tạm đã được dọn. Việc tiếp tục
dọn dẹp cần đúng phiên đang giữ trạng thái trong bộ nhớ. Nếu tiến trình
đã kết thúc hoặc kiểm tra tệp thất bại, giữ nguyên phần còn lại để xem xét.
Không dùng `recovery restore` của phiên sửa nhiều file cho X01.
Xem [cơ chế cô lập và hoàn tác](sandbox-isolation.md).

## Khi phiên sửa nhiều file mẫu bị ngắt

Trong đúng thư mục Astra có phiên bị ngắt, chạy
`py -3.13 -I -B -S run.py recovery status`. Nếu có `RECOVERY_REQUIRED`,
dùng `py -3.13 -I -B -S run.py recovery restore` kèm mã `transaction-...`
được liệt kê. Lần phục hồi tiếp theo sau khi thành công phải ghi 0 file.
Nếu gặp `RECOVERY_BLOCKED`, giữ nguyên dữ liệu trong `runtime/recovery/`.
Không sửa nhật ký bằng tay hay ép ghi đè.

Lệnh `py -3.13 -I -B -S run.py recovery demo` chỉ diễn tập trong thư mục
tạm. Công cụ này chưa được kiểm chứng với mất điện vật lý. Nó không phục
hồi model hoặc dự án riêng của người dùng. Hướng dẫn chi tiết nằm trong
`docs/offline-recovery.md` của bản đã khôi phục.
