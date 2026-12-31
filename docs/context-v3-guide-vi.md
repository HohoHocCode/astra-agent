# Astra 1.26 · Đọc mã và kiểm tra từng trích dẫn

Khi đọc một repo, bắt đầu bằng một câu có thể kiểm tra trực tiếp trong mã.
Ví dụ dưới đây hỏi hàm nào gọi `validate_pear`. Bạn có thể tự xem từng
dòng, đối chiếu câu trả lời hoặc dùng model cục bộ khi máy rảnh.

## 1. Đọc nguồn trên CPU

Chạy từ thư mục gốc bằng PowerShell 7 và Python 3.13. Ví dụ `fixture`
không cần tải model, cài Repowise hoặc kết nối mạng.

```powershell
$q = "Hàm nào gọi validate_pear?"
py -3.13 -I -B -S scripts/repo_intel.py brief fixture $q --arm bm25 --builder v3 --recover --format markdown
```

Trong `src/orchard/intake.py`, dòng 3 định nghĩa `accept_pear` và dòng 4
gọi `validate_pear(units)`. Định nghĩa của hàm được gọi nằm ở dòng 1 của
`src/orchard/rules.py`. Một trích dẫn chỉ đến dòng import chưa đủ để chứng
minh có lời gọi hàm. Từng khối có mã như `E02` và tối đa tám dòng liên tiếp.
Số đứng trước `|` là số dòng thật, bắt đầu từ 1.

V3 chỉ dùng `graph` hoặc `bm25` và ngân sách `micro`. Tùy chọn `--recover`
cho phép bổ sung tối đa một file trong bản nguồn đã kiểm tra. Nếu có năm
file, nó có thể thay file cuối. Astra ghi lại cả `native_ranked`, `ranked`
và `recovered`. Tên trùng cần thêm bằng chứng phân biệt. Bỏ `--recover`
để giữ thứ hạng cũ. Bỏ cả `--arm`, `--builder` và `--recover` để trở về
Graph với v1.

## 2. Tự kiểm tra một câu trả lời mẫu

Đoạn sau dùng câu trả lời tự viết để thử bộ kiểm tra. Lấy đúng mã khối
từ câu lệnh ở bước 1. Mỗi khi thay câu hỏi, nguồn, bộ xếp hạng hay chế
độ tìm bổ sung, hãy lấy lại yêu cầu và mã kiểm tra.

```powershell
$q = "Hàm nào gọi validate_pear?"
$packet = py -3.13 -I -B -S scripts/repo_intel.py brief fixture $q --arm bm25 --builder v3 --recover --format request | ConvertFrom-Json
if ($LASTEXITCODE -ne 0) { throw "Không tạo được yêu cầu" }
$reply = '{"status":"answer","answer":"accept_pear calls validate_pear.","citations":["E02","E03"]}'
$reply | py -3.13 -I -B -S scripts/repo_intel.py verify-citations fixture $q --arm bm25 --recover --sha256 $packet.sha256
```

`--format request` chứa `system`, `prompt` kết thúc bằng LF và SHA-256
của hai chuỗi ghép bằng một LF. Giữ mã SHA-256 từ chính lần chuẩn bị đó.
Không dùng giá trị do model tự trả về. Bộ kiểm tra đọc một đối tượng JSON
UTF-8 từ stdin, dựng lại gói nguồn và chỉ trả về vị trí của các mã đã chọn.
Nó từ chối mã lạ, khóa trùng, nội dung quá dài hoặc gói nguồn khác.
`--format prompt` chỉ xuất phần nội dung cho vai trò người dùng.

`locations_verified` xác nhận các vị trí đã gửi cho model. Người đọc vẫn
phải kiểm tra nội dung phát biểu, điều kiện áp dụng và những phần có thể
bị bỏ sót. Một model có thể chọn đúng mã của một khối không liên quan.
Khi thiếu bằng chứng, câu trả lời hợp lệ có dạng sau.

```json
{"status":"insufficient","answer":"Thiếu phần gọi hàm.","citations":[]}
```

## 3. Hỏi model đã cài trên máy

Lệnh xem trước cho biết số khối, số byte và mã kiểm tra. Lệnh này chỉ
đọc dữ liệu có sẵn.

```powershell
py -3.13 -I -B -S scripts/repo_ask.py fixture "Hàm nào gọi validate_pear?" --arm bm25 --recover
```

Chỉ thêm `--live` khi được phép dùng GPU và máy đã có bản Boost cùng cấu
hình cục bộ của Astra. Lệnh sẽ kiểm tra tài nguyên, gửi đúng một lượt
không kèm công cụ, chờ xác nhận giải phóng model rồi kiểm tra trích dẫn.
Nếu máy bận, lệnh trả `host_busy` với mã thoát 3. Không tự thử lại hay
gọi dịch vụ thương mại. Giữ mã nguồn, lời nhắc và câu trả lời ở máy cá nhân.

Ví dụ trên dùng kho mô phỏng. Hai lựa chọn còn lại là `blinker` và
`hooks`, chỉ dùng các bản đã chuẩn bị theo [hướng dẫn repo](repowise-guide-vi.md).
Luồng này không nhận đường dẫn repo tùy ý, không chạy mã được trích dẫn,
không sửa repo và không áp dụng bản vá.

## 4. Kiểm tra độ phủ

```powershell
py -3.13 -I -B -S scripts/verified_context_dev.py
```

Lệnh đo độ phủ trên 24 câu mô phỏng. Thêm `--public-dev` khi đã có cả
hai bản nguồn để đo thêm 16 câu Dev. Kết quả tách số câu có đủ dòng
(`complete`), số dòng cần thiết đã đưa vào (`anchors`), số byte, thời gian
và các câu được hoặc mất dòng. Cả hai bộ này được dùng để phát triển.
Xem [thiết kế](context-v3-design.md) và [kết quả](context-v3-results.md)
để phân biệt độ phủ đầu vào với chất lượng trả lời trên câu mới.
