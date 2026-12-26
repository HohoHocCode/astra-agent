# Chạy Astra trên Windows

Bản 1A giúp kiểm tra luồng gửi yêu cầu, nhận phản hồi và ghép lời gọi công cụ
khi chưa đủ RAM để nạp model. Toàn bộ thao tác diễn ra trong tiến trình Python
và một server giả lập trên địa chỉ loopback.

## Bắt đầu

Mở PowerShell ở thư mục chứa `run.py`. Máy cần Python 3.13, không cần cài gói mới.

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

## Dừng và khôi phục

Demo tự đóng kết nối và server khi kết thúc. Có thể dùng Ctrl+C để ngắt.
Phiên bản này không cài dịch vụ, không thay đổi cấu hình hệ thống và không cần
lưu khóa. Nếu source bị lỗi, giữ nguyên file đang sửa và đối chiếu với commit
đã kiểm thử trong một bản làm việc riêng. Phục hồi cả runtime khi mất mạng
là mục tiêu của giai đoạn sau.

Xem [bằng chứng kiểm tra](verification.md) và [việc tiếp theo](handoffs/NEXT_STEPS.md).
