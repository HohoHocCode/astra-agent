# Trạng thái Astra · 26/12/2026

**Mốc hiện tại** — Gói 1.6, nhánh `main`. [Kho mã công khai](https://github.com/HohoHocCode/astra-agent).
Dùng `git rev-parse HEAD` để tra đúng commit đang mở. Mốc nền là `25e1eb9`,
bộ công cụ là `48d1243`, vòng lặp là `823f5ce`, checkpoint và ngân sách
context là `64337e4`, bộ smoke là `d811237`.

- Đã có client Chat Completions, SSE, JSON, backend giả lập, chẩn đoán
  một phần, ví dụ hai lượt và kịch bản Agent năm lượt với bốn công cụ.
  Không có đường khởi động Boost trong runner.
- Đã lưu phiên điều tra Git sau hai lượt và khôi phục ở một tiến trình Python khác.
  Giới hạn context theo byte UTF-8, giữ nguyên cặp lời gọi và kết quả.
- 71 test CPU đạt trên CPython 3.13.1 với Git cho Windows, không cần pip.
  Sáu bài smoke theo kịch bản đạt. S04 chỉ chấm đề xuất sửa trong bộ nhớ.
  S06 đo việc chặn một tool ngoài quyền. Chưa có điểm benchmark model.
  Chạy [hướng dẫn Windows](../START_VI.md)
  và đọc [kết quả kiểm tra](../verification.md).
- Tham chiếu cho giai đoạn tiếp theo là Qwen4-35B-A3B, Basalt-Ada Boost
  và ứng viên Hermes v1.1.1. Hermes chưa được tích hợp.
- Giữ mô hình hoạt động độc lập với quota và ưu tiên tuần tự. Tránh sử dụng
  tài nguyên GPU cho đến khi người dùng sẵn sàng.
- RAM trống trong các lần quan sát của phiên này thấp hơn ngưỡng 5,85 GiB.
  Đo lại trước khi xem xét chạy thật. Không đóng ứng dụng của người dùng.
- Giữ nguyên model, launcher, pinned files, guard và dữ liệu nghiên cứu cũ.
  Xem [ràng buộc kiến trúc](../architecture.md) và [AGENTS.md](../../AGENTS.md).

**Giới hạn quyết định** — Lời gọi do kịch bản tạo. Tám công cụ chỉ xử lý bản chụp
của dữ liệu mẫu, không có quyền truy cập tùy ý vào ổ đĩa. Chưa biết model
có chọn đúng tool, Hermes có tái tạo lịch sử đúng hay bộ nhớ có đủ không.
Không báo M1 hoàn thành trước khi có Agent độc lập thực thi và xác minh task thật.

**Bước kế tiếp** — [NEXT_STEPS.md](NEXT_STEPS.md).
