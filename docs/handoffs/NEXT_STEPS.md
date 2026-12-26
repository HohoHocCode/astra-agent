# Thứ tự tiếp tục

Các bước dưới đây là kế hoạch, chưa phải quyền thực thi.

## Khi còn thiếu RAM

1. Lập bảng các đường dẫn supervisor phải ghi, cách lấy GPU lock, xác minh
   ownership, hủy và cleanup. Trình phạm vi ghi riêng trước khi chạy.
2. Đã có checkpoint, sửa file mẫu có hoàn tác, mô phỏng supervisor và 15 bài
   smoke theo kịch bản. Giữ phạm vi ghi của Agent trong fixture có sẵn.
   Không mở shell, không nhận đường dẫn repo từ bên ngoài. Nếu cần mở rộng,
   trình trước phạm vi và cách kiểm chứng.
3. Xem [kế hoạch đánh giá](../evaluation.md) trước khi chọn benchmark bên ngoài.
4. Các lần công bố tiếp theo cần đúng phạm vi duyệt. Giữ riêng tư tệp nghiên cứu,
   cấu hình máy, bản cài và log chưa lọc.

## Khi được duyệt và đủ tài nguyên

- **1B** — Kiểm tra nguồn điện, tài nguyên, integrity và hai preflight. Một engine
  tại một thời điểm. Xác minh start/health/auth/model/stop và cleanup lặp lại.
- **1C** — So sánh JSON và SSE trực tiếp. Buộc có call ID, arguments hợp lệ,
  kết quả ngẫu nhiên và đáp án cuối chính xác. Tách trường hợp tự chọn tool
  với trường hợp buộc gọi. Nếu lỗi, cô lập tầng gây lỗi trước khi thêm adapter.
- **2** — Kiểm chứng vòng lặp với model thật ở chế độ chỉ đọc, sau đó mới
  xem xét cho model chọn công cụ sửa fixture và chạy test có giới hạn.
- **3** — Tích hợp Hermes riêng nếu baseline đã ổn. Kiểm tra RAM, auxiliary
  provider, fallback, gateway và lưu lượng mạng.
- **4–5** — Khôi phục offline và đánh giá có đối chứng. Không dùng dữ liệu đánh giá
  riêng của dự án inference cũ.
- **6–8** — Chỉ tối ưu sau khi có baseline. Tự sửa lỗi trên bản sao, giữ test
  độc lập và để người dùng quyết định mọi lần áp dụng.

Dừng phần liên quan nếu cần sửa file đã ghim, nới guard, chi phí ngoài dự kiến
hoặc mở thêm quyền. Chưa có lịch tự chạy GPU hay cơ chế chạy nền.
