# Thứ tự tiếp tục

Các bước dưới đây là kế hoạch, chưa phải quyền thực thi.

## Khi còn thiếu RAM

1. Rà quyền công bố và danh tính tác giả Git. Chỉ đưa source Astra, test tự viết,
   tài liệu và kết quả đã lọc lên repository được duyệt. Không đưa thư mục
   nghiên cứu cá nhân hoặc file cài đặt lên GitHub.
2. Lập bảng các đường dẫn supervisor phải ghi, cách lấy GPU lock, xác minh
   ownership, hủy và cleanup. Trình phạm vi ghi riêng trước khi chạy.
3. Nếu cần tiếp tục bằng CPU, thiết kế test cho vòng lặp và chính sách tool
   dựa trên fixture độc lập. Ghi riêng hành vi mock và năng lực chưa thử của model.
4. Xem [kế hoạch đánh giá](../evaluation.md) trước khi chọn benchmark bên ngoài.

## Khi được duyệt và đủ tài nguyên

- **1B** — Kiểm tra nguồn điện, tài nguyên, integrity và hai preflight. Một engine
  tại một thời điểm. Xác minh start/health/auth/model/stop và cleanup lặp lại.
- **1C** — So sánh JSON và SSE trực tiếp. Buộc có call ID, arguments hợp lệ,
  kết quả ngẫu nhiên và đáp án cuối chính xác. Tách trường hợp tự chọn tool
  với trường hợp buộc gọi. Nếu lỗi, cô lập tầng gây lỗi trước khi thêm adapter.
- **2** — Agent độc lập, chỉ đọc trước, sau đó sửa fixture và chạy test có giới hạn.
- **3** — Tích hợp Hermes riêng nếu baseline đã ổn. Kiểm tra RAM, auxiliary
  provider, fallback, gateway và lưu lượng mạng.
- **4–5** — Khôi phục offline và đánh giá có đối chứng. Không dùng dữ liệu đánh giá
  riêng của dự án inference cũ.
- **6–8** — Chỉ tối ưu sau khi có baseline. Tự sửa lỗi trên bản sao, giữ test
  độc lập và để người dùng quyết định mọi lần áp dụng.

Dừng phần liên quan nếu cần sửa file đã ghim, nới guard, chi phí ngoài dự kiến
hoặc mở thêm quyền. Chưa có lịch tự chạy GPU hay cơ chế chạy nền.
