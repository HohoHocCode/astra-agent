# Context Builder v2 · Đọc mã nguồn với Astra 1.25

Astra có thể tìm và trích đúng các dòng mã để bạn kiểm tra trước khi giao
việc cho một model. V2 là tùy chọn. Ví dụ dưới đây dùng Python 3.13 trên
Windows, không cần mạng, Git, Repowise hoặc model. Đứng ở thư mục gốc
của bản mã đã khôi phục hoặc nhánh 1.25.

## Tìm nơi gọi một hàm

```powershell
py -3.13 -I -B -S scripts/repo_intel.py brief fixture "Hàm nào gọi validate_pear?" --arm bm25 --builder v2 --format markdown
```

Trong bộ mẫu, `accept_pear` gọi `validate_pear` ở dòng 4 của
`src/orchard/intake.py`. Định nghĩa ở dòng 1 của `src/orchard/rules.py`.
Khi kiểm tra, đọc cả câu lệnh gọi lẫn định nghĩa. Một tệp được xếp hạng
cao hoặc một gợi ý kiểm thử chưa đủ để xác nhận nguyên nhân lỗi.

## Đọc có kiểm chứng

1. Kiểm tra `source`, `revision` và `snapshot`. Mỗi phiên bản nguồn có
   số dòng riêng. Xem `excluded` để biết tệp nằm ngoài phạm vi.
2. `ranked` cho biết tối đa năm đường dẫn đi vào bước chọn đoạn.
   `context.evidence` cho biết đoạn thật sự được chuyển. Danh sách thứ
   hai có thể ít tệp hơn nếu không có tín hiệu đủ mạnh.
3. Đọc `start`, `end` và `text` cùng nhau. `focus` gợi ý dòng trọng tâm.
   `symbol` và `role` hỗ trợ tìm kiếm. Chữ `partial` nhắc rằng ngữ cảnh
   chỉ là đoạn trích. Khi không thấy bằng chứng phù hợp, xem `no_match`.
4. Kiểm tra `used` và `fallback` nếu có yêu cầu công cụ ngoài. V2 chỉ
   thay bước chọn đoạn sau khi đã xếp hạng. Không bật Repowise nếu bạn
   chỉ cần hai bộ xếp hạng CPU.
5. Đọc `uncertainties` trước khi suy luận và kiểm tra lại test được
   đề xuất. Bản bàn giao không chạy test hay tự thay đổi mã.

```powershell
py -3.13 -I -B -S scripts/analyze_context.py fixture "Hàm nào gọi validate_pear?" --arm bm25
py -3.13 -I -B -S scripts/repo_intel.py brief fixture "Hàm nào gọi validate_pear?" --arm bm25 --builder v2 --format prompt
```

Lệnh đầu giải thích cách chọn. Thêm `--detail` khi cần xem những câu lệnh
không có tín hiệu, bị xếp thấp hoặc bị loại vì thiếu chỗ. Lệnh sau in JSON
gọn để bạn kiểm tra và tự chuyển khi cần. Tổng đầu vào gồm câu hỏi, chỉ
dẫn, trích dẫn, thông tin phụ và ký tự xuống dòng phải vừa 12 KiB.
Ngân sách bằng chứng chỉ là 8 KiB. JSON in đẹp và Markdown dành cho
người đọc có thể dài hơn.

## Hai thư viện Python công khai

Nếu trên máy đã có hai bản nguồn của gói 1.24, có thể dùng ngay các lệnh
sau. Nếu thiếu nguồn, xem [quy trình lấy bản đã khóa](repowise-integration.md#optional-setup-on-windows).
Chỉ cần bản nguồn để chạy Graph và BM25.

```powershell
py -3.13 -I -B -S scripts/repo_intel.py brief blinker "Where is make_ref defined?" --arm bm25 --builder v2 --format markdown
py -3.13 -I -B -S scripts/repo_intel.py brief hooks "Where is BuildBackendHookCaller defined?" --builder v2 --format prompt
```

Mỗi câu hỏi sẽ dùng đúng phiên bản công khai đã chọn. Không truyền đường
dẫn dự án khác hoặc nội dung chứa bí mật vào CLI.

## Quay lại bản cũ

Bỏ `--builder v2` hoặc dùng `--builder v1` để lấy hành vi trước đây.
Mặc định vẫn là Graph và v1. V2 chỉ hỗ trợ `micro` trong nghiên cứu này.
Không cần xóa dữ liệu hay sửa cấu hình.

[Thiết kế thí nghiệm](context-builder-design.md) · [Kiến trúc](context-builder-v2.md)
· [Kết quả và giới hạn](context-builder-results.md)
