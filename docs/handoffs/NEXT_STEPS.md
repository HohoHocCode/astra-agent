# Thứ tự tiếp tục

Các bước dưới đây là kế hoạch, chưa phải quyền thực thi.

## Khi còn thiếu RAM

1. Đã có [runtime CPU](../runtime.md) và 430 bài smoke. Trước khi nối engine
   thật, cần chốt riêng đường dẫn ghi, GPU lock, quyền sở hữu, giám sát liên tục
   và cách xác minh giải phóng tài nguyên thật. Giữ guard gốc.
2. Đã có [truy xuất chỉ đọc](../repository-intelligence.md) và
   [lập kế hoạch](../planning-engine.md) cùng [bộ nhớ](../experience-memory.md).
   [Gói 1.15](../storage-results.md) cho thấy RAM giảm chi phí so với
   Hybrid ghi đĩa. Chưa quan sát được lợi thế trung vị theo cặp so với
   Stateless. [Gói 1.16](../lifecycle-results.md) đã kiểm tra chất lượng
   theo thời gian và chi phí bỏ lịch sử trên dữ liệu mẫu. Giữ mặc định tắt.
   [Gói 1.17](../self-analysis-results.md) tạo đề xuất có bằng chứng.
   [Gói 1.18](../sandbox-results.md) thử X01 trên bản sao tạm. Mức tăng
   chỉ xuất hiện ở một nhóm đường gọi trực tiếp. [Gói 1.19](../generalization-results.md)
   cho kết quả `STRESS_ONLY`. Chưa đưa X01 vào chính sách mặc định.
   [Gói 1.20](../recovery-results.md) cho kết quả `RECOVERY_SUPPORTED`
   trên bộ Z. R01 giải thêm năm ca Check ở mức 12 lượt nhưng chưa giúp
   ở mức bốn lượt. [Gói 1.21](../recovery-transfer-results.md) cho kết quả
   `LIMITED_GENERALIZATION`. R01 chỉ đổi ba quyết định trên Mixed Check
   và giữ nguyên cả 14 cặp Stress đủ điều kiện. Ở 12 lượt, cả chín ca Check
   chưa đạt đều dừng vì giới hạn số lần thử. Hướng đề xuất là dùng dữ liệu
   mới để phân biệt tác động của việc chọn điểm quay lui, nhận ra đường
   gián tiếp và tiêu hao lượt thử. Giữ nguyên giới hạn của Planner gốc.
   Giữ các nhóm Check A, X, Y, Z và G ngoài quá trình tinh chỉnh.
   Trình kế hoạch riêng và chờ duyệt.
   Chưa cho phép áp dụng thay đổi tự động hay đọc repo cá nhân.
   Tiếp tục giữ Planner chỉ đọc, không mở shell hay nhận đường dẫn repo cá nhân.
   Giữ nguyên [khôi phục mã nguồn](../recovery-guide-vi.md) và giới hạn
   ba file nguồn cho luồng sửa theo mẫu.
3. Xem [đối chiếu benchmark](../benchmark-selection.md) và [quy tắc chấm](../evaluation.md).
   Chỉ xem xét thử BFCL sau khi xác minh tool calling với backend thật.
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
