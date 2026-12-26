# Trạng thái Astra · 26/12/2026

**Mốc hiện tại** — Gói 1, Phase 1A. Nhánh local `main`. Dùng `git rev-parse HEAD`
để tra đúng commit đang mở. Chưa phát hành hay tạo remote cho mốc này.

- Đã có client Chat Completions, bộ đọc SSE và JSON, backend giả lập, chẩn đoán
  một phần và ví dụ hai lượt. Không có đường khởi động Boost trong runner.
- CPython 3.13.1, không cần pip. Chạy [hướng dẫn Windows](../START_VI.md)
  và đọc [kết quả kiểm tra](../verification.md).
- Tham chiếu cho giai đoạn tiếp theo là Qwen4-35B-A3B, Basalt-Ada Boost
  và ứng viên Hermes v1.1.1. Hermes chưa được tích hợp.
- Giữ mô hình hoạt động độc lập với quota và ưu tiên tuần tự. Tránh sử dụng
  tài nguyên GPU cho đến khi người dùng sẵn sàng.
- RAM trống trong các lần quan sát của phiên này thấp hơn ngưỡng 5,85 GiB.
  Đo lại trước khi xem xét chạy thật. Không đóng ứng dụng của người dùng.
- Giữ nguyên model, launcher, pinned files, guard và dữ liệu nghiên cứu cũ.
  Xem [ràng buộc kiến trúc](../architecture.md) và [AGENTS.md](../../AGENTS.md).

**Giới hạn quyết định** — Parser có thể ghép lời gọi do fixture tạo. Chưa biết model
có chọn đúng tool, Hermes có tái tạo lịch sử đúng hay bộ nhớ có đủ không.
Không báo M1 hoàn thành trước khi có Agent độc lập thực thi và xác minh task thật.

**Bước kế tiếp** — [NEXT_STEPS.md](NEXT_STEPS.md).
