# Astra 1.24 · Từ câu hỏi đến bản bàn giao mã nguồn

Giả sử bạn muốn biết hàm nào gọi `validate_pear`. Bạn có thể yêu cầu
Astra chỉ ra file, số dòng, nơi khai báo và quan hệ import trước khi
dành quota cho việc đọc và sửa. Trên Windows, đứng ở thư mục gốc Astra
và chạy bằng Python 3.13.

```powershell
py -3.13 -I -B -S scripts/repo_intel.py brief fixture "Which function calls validate_pear directly?" --format markdown
```

Trong bộ mẫu, xem `src/orchard/intake.py` dòng 4. Dòng này gọi
`validate_pear(units)` trong `accept_pear`. Mở thêm `src/orchard/rules.py`
để đối chiếu điều kiện hợp lệ. Phân biệt **nơi gọi** với **nơi định nghĩa**.
Nếu một file xuất hiện ở đầu danh sách mà thiếu dòng cần tìm, hãy ghi
nhận là thiếu bằng chứng.

## Đọc bằng chứng trước khi chuyển cho người khác

1. Kiểm tra tên dự án, phiên bản nguồn và mã nhận diện snapshot.
2. So sánh `requested` với `used`. Khi Repowise không dùng được, xem
   `fallback` và `reason`. Astra có thể trả về bằng chứng từ Graph.
3. Kiểm tra đoạn trích tại đúng dòng. Phần `imports` mô tả liên kết tĩnh.
   Một lời gọi gián tiếp lúc chạy có thể không hiện ra.
4. Đọc `suggested_tests` và `uncertainties`. Không có test nào được chạy
   chỉ vì được liệt kê. Người rà soát cần xác nhận nguyên nhân và tái hiện lỗi.
5. Dùng `--format prompt` để nhận một gói JSON gọn, tối đa 12 KiB kể cả
   câu hỏi và chỉ dẫn. Xem lại dữ liệu nhạy cảm rồi mới tự chuyển cho
   Qwen, Codex hoặc Claude. Astra không gửi nội dung cho dịch vụ nào.

```powershell
py -3.13 -I -B -S scripts/repo_intel.py brief fixture "Hàm nào gọi validate_pear?" --arm routed --format prompt
py -3.13 -I -B -S scripts/benchmark_repowise.py fixture --split dev
```

Hai lệnh này chạy được khi không cài Repowise. Câu hỏi có tên duy nhất
có thể đi thẳng qua Graph. Dùng tiếng Anh và giữ nguyên tên hàm khi muốn
so sánh với bộ đo đã đăng ký. Bộ so khớp từ khóa chưa được đánh giá riêng
với câu hỏi thuần tiếng Việt.

## Dùng chỉ mục tùy chọn

Khi có tài nguyên, xem [quy trình cài và phục hồi](repowise-integration.md).
Chỉ `setup_repowise.py --download` và `repo_intel.py fetch` cần Internet.
Tách gói cài và hai bản nguồn công khai khỏi bộ phục hồi Astra. Kiểm tra
mã băm trước khi cài lại. Khi đã có dữ liệu cục bộ, có thể tạo chỉ mục
và truy vấn riêng cho từng bộ nguồn.

```powershell
py -3.13 -I -B -S scripts/repo_intel.py inventory blinker
py -3.13 -I -B -S scripts/repo_intel.py index blinker
py -3.13 -I -B -S scripts/repo_intel.py status blinker
py -3.13 -I -B -S scripts/repo_intel.py brief blinker "Where is make_ref defined?" --arm fusion --format markdown
```

`fixture` là dữ liệu giả lập. `blinker` và `hooks` là hai phiên bản
công khai cố định. Công cụ không nhận đường dẫn bất kỳ. Khi bản sao có
tên file không được Astra hỗ trợ, xem danh sách `excluded`. Bản sao Git
được tạo trong thư mục riêng nên `why`, `risk` và `impacted-tests` chỉ
phản ánh bản sao đó. Không dùng các kết quả này để suy ra quyết định
của tác giả, đánh giá rủi ro phát hành hoặc bỏ qua test.

Trước khi lập chỉ mục cần ít nhất 3 GiB RAM trống, CPU dưới 18% và không
tranh tài nguyên với phiên khác. Tiến trình bên ngoài bị giới hạn ở
1 GiB và dừng khi RAM trống xuống dưới 2 GiB. Mỗi lần chỉ chạy một lệnh.
Nếu thấy `memory_busy`, `cpu_busy` hay `runtime_busy`, hãy dùng Graph
và dành phần lập chỉ mục cho lúc máy rảnh. Không cần đóng ứng dụng,
mở WSL, bật GPU hoặc cấp API key.

## Diễn giải kết quả

Đọc [báo cáo song ngữ](repowise-benchmarks.md) cùng
[giao thức đo](repowise-design.md). Có ba câu hỏi cần tách riêng.

- **Tìm đúng file hay chưa?** Recall@k đo tỷ lệ file bắt buộc có mặt
  trong k vị trí đầu. Hit@k chỉ cần một file đúng.
- **Có đủ mã nguồn để trả lời hay chưa?** Mọi dòng được yêu cầu phải
  nằm trong đoạn trích đã đối chiếu với snapshot. Điểm này không chứng
  minh model hiểu hoặc sửa được lỗi.
- **Có tiết kiệm quota hay chưa?** Số byte và ước tính token chỉ cho
  thấy lượng dữ liệu. Cần đo token thật, lượt tìm lại và chất lượng
  trong cùng điều kiện. Không quy đổi số byte thành phần trăm quota.

Muốn quay lại luồng mặc định, bỏ `--external` khi đo hoặc chọn
`--arm graph` khi tạo bản bàn giao. Các lệnh cũ trong `run.py` vẫn độc lập.
