# Chạy Astra trên Windows

Bản 1.6 chạy vòng lặp Agent với phản hồi theo kịch bản trên địa chỉ loopback.
Bạn có thể kiểm tra việc gọi công cụ và xử lý kết quả khi chưa đủ RAM nạp model.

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

## Chạy sáu bài smoke trên CPU

```powershell
py -3.13 -I -B -S run.py bench
py -3.13 -I -B -S run.py bench --task S05
```

Kiểm tra `passed`, `attempted` và `statuses` của từng bài. S05 cố ý yêu cầu dòng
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
