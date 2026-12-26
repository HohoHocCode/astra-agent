# Trạng thái Astra · 26/12/2026

**Mốc hiện tại** — Gói 1.5, nhánh `main`. [Kho mã công khai](https://github.com/HohoHocCode/astra-agent).
Dùng `git rev-parse HEAD` để tra đúng commit đang mở. Mốc nền là `25e1eb9`,
bộ công cụ là `48d1243`, vòng lặp và kịch bản là `823f5ce`.

- Đã có client Chat Completions, SSE, JSON, backend giả lập, chẩn đoán
  một phần, ví dụ hai lượt và kịch bản Agent năm lượt với bốn công cụ.
  Không có đường khởi động Boost trong runner.
- 55 test CPU đạt trên CPython 3.13.1 với Git cho Windows, không cần pip.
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
của một repo mẫu, không có quyền truy cập tùy ý vào ổ đĩa. Chưa biết model
có chọn đúng tool, Hermes có tái tạo lịch sử đúng hay bộ nhớ có đủ không.
Không báo M1 hoàn thành trước khi có Agent độc lập thực thi và xác minh task thật.

**Bước kế tiếp** — [NEXT_STEPS.md](NEXT_STEPS.md).
