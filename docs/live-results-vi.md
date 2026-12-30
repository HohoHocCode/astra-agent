# Astra 1.22 trên laptop 6 GB VRAM

**Khi hết quota, bạn vẫn có thể hỏi Qwen về mã nguồn và chạy thử agent
trên các dự án mẫu.** Máy đã cài riêng Qwen4-35B-A3B và Basalt-Ada Boost.
Astra nói chuyện với engine trên chính máy này. Cụm từ “OpenAI-compatible”
mô tả cách đóng gói yêu cầu và câu trả lời. Việc suy luận ở đây không đi
qua tài khoản trả phí. Không cần Hermes hoặc Ollama làm trung gian.

[Hướng dẫn chạy trên máy đã chuẩn bị](local-guide-vi.md) · [Các phép đo chi tiết](live-results.md) · [Cách chấm](live-method.md)

Bộ nguồn có thể khôi phục riêng khi mất mạng. Nó chứa công cụ CPU, mã
tích hợp và các bài kiểm tra. Muốn tiếp tục sinh câu trả lời, bạn phải
giữ riêng bộ model, driver, engine, launcher và cấu hình đã kiểm chứng.
Nếu đang thiếu RAM, hãy dùng nhánh CPU để duyệt mã mẫu, lập kế hoạch
và chạy test. Nhánh này không tự sinh lời giải bằng ngôn ngữ tự nhiên.

Mình đã chạy thử chính ví dụ PowerShell trong hướng dẫn. Qwen giải thích
đúng bằng tiếng Việt vì sao `len(set([2, 2, 3]))` bằng 2. Riêng lượt suy
luận kèm kiểm tra mất 13,31 giây. Toàn bộ phiên mất 71,83 giây do còn
nạp model, kiểm tra trước khi chạy và nhả tài nguyên trước khi in đáp án.

## Chi phí chạy trên máy thật

Ngày 30/12, mình đã [đối chiếu hồ sơ 74 phiên](live-results.md#resource-cost-of-the-released-runs)
với bản ghi của engine. Có 575 yêu cầu, kể cả câu trả lời sai và phép
thử lặp. Thời gian khởi động trung vị gồm kiểm tra là 31,56 giây.
Với 569 lượt trả về dạng luồng, người dùng thấy nội dung đầu tiên sau
3,53 giây ở trung vị và 6,35 giây ở phân vị 95. Các số này chưa gồm
thời gian nạp model. Tốc độ sinh trung bình theo tổng thời gian giải mã
là 28,54 token/giây.

VRAM cao nhất đạt 5.104,6 MiB, cách ngưỡng dừng khoảng 75 MiB. RAM trống
ít nhất còn 1,723 GiB, chỉ dư khoảng 126 MiB so với ngưỡng. Đó là lý do
cần kiểm tra lại tài nguyên trước mỗi đợt. Có 37 phiên bị loại, gồm 16
lần nhường WSL, 5 lần nhường CPU, 15 lần dừng khi kiểm tra, khởi động
hoặc thu hồi tài nguyên và một lần chưa nhận đủ lời gọi công cụ.

## Làm được đến đâu?

| Việc cần làm | Bằng chứng trên máy thử | Cách sử dụng |
| --- | --- | --- |
| Chọn công cụ và dùng kết quả | Đạt 12/12 phép thử giao thức qua 21 yêu cầu, kể cả khi hai kết quả về theo thứ tự ngược | Có thể để model chọn trong danh sách cho phép. Astra vẫn phải kiểm tra tham số. |
| Đọc mã và giải thích | Đúng câu trả lời ở 5/5 bài. Chỉ 4 bài có đủ dòng mã chứng minh. Khi tự tìm thêm định nghĩa trực tiếp thì đạt 5/5. | Yêu cầu dẫn chứng tại nơi gọi và nơi định nghĩa. Tính cả lượt tìm thêm vào chi phí. |
| Sửa mã trong bản sao tạm | Cấu hình ban đầu qua 2/4 bài. Hai thử nghiệm bổ sung khắc phục được từng lỗi đã biết. | Cho xem diff, chạy test độc lập và giữ quyền hoàn tác. |
| Duyệt thay đổi | Có lần model chấp thuận phép nhân trong khi đề bài cần phép cộng. | Giữ kiểm thử bắt buộc. Không để quyết định của model tự cấp quyền ghi. |

Trong bài tra cứu, Astra chỉ tạo giá trị ngẫu nhiên sau khi nhận được
lời gọi hợp lệ. Đáp án đúng cần dùng giá trị vừa sinh. Bài sửa có chủ
đích thử một phép tính sai để kiểm tra quy trình khôi phục. Kết quả
test lần lượt là 2/4, 1/4, hoàn tác, rồi 4/4 sau bản sửa mới. Thí nghiệm
này chưa chứng minh model tự nhận ra và sửa được một lỗi bất kỳ.

Khi chạy lại với mã xác nhận mới, bài sửa phép tính vẫn cần chín lượt
hỏi. Bài sửa hai tệp của luồng thanh toán tăng từ 12 lên 17 lượt. Cả hai
đã qua test độc lập và trả thư mục về trạng thái ban đầu. Trong tám cặp
duyệt diff tách khỏi công cụ ghi, số quyết định đúng tăng từ 4 lên 7 khi
có số liệu kiểm thử. Đây là hai lượt trên bốn diff. Cả hai lần chấp thuận
phép nhân sai đều biến mất, nhưng model vẫn bác một thay đổi hợp lệ.

## Khi nào có thể bỏ qua một lượt hỏi model?

Trong bài truy vết, hãy hình dung một hàm gọi qua nhiều lớp. Nếu đi
nhầm nhánh, đọc lại từ đầu sẽ tốn lượt. Astra có thể giữ các dòng đã
kiểm chứng, dự trù đủ lượt để hoàn thành những đường mà cách cũ có
thể kiểm tra và dùng phần dư để thử nhánh khác. Đó là `reserved`.

| Giới hạn đọc mỗi bài | Đọc lại từ gốc | Giữ bằng chứng và dự trù lượt đọc | Số bài đúng cũ bị mất |
| --- | ---: | ---: | ---: |
| 4 | 29/64 | 35/64 | 0 |
| 6 | 37/64 | 57/64 | 0 |
| 12 | 47/64 | 64/64 | 0 |

Ở mức sáu lượt, phương án này giải thêm 20 bài và giảm tổng lượt đọc
từ 287 xuống 243. Một chiến lược khác đạt 59/64 nhưng làm mất một bài
trước đó đã đúng. Các số trên đến từ [bộ bài mô phỏng CPU](route-results.md).
Kết quả phụ thuộc vào khả năng nhận biết cấu trúc của những tệp này.

### Khi nào đáng lưu kinh nghiệm?

Nếu mã nguồn thay đổi mà đường dẫn tệp giữ nguyên, kinh nghiệm cũ có thể
kéo việc tìm kiếm sang nhánh sai. Trên 64 ca đổi tuyến, dùng đường dẫn
làm khóa gây mất sáu bài đúng. So khớp toàn bộ ảnh chụp tránh được cả sáu,
đồng thời bỏ qua cơ hội tái sử dụng khi mã chỉ thay đổi nhẹ.

Trong [lần kiểm tra riêng với 128 bài mới](route-composition-results.md),
nếu đã có lịch sử sáu lượt từ đúng phiên bản đó, tận dụng đường đi cũ
giúp tăng từ 63 lên 81 bài đúng khi mỗi bài chỉ được đọc bốn lần.
Tổng lượt đọc giảm từ 429 xuống 387. Nếu chạy cả một vòng chỉ để học,
phải trả thêm 551 lượt và lặp lại khoảng 14 vòng tương tự mới bù được
chi phí đọc. Vì vậy ưu tiên tận dụng lịch sử đã có. Không tự bật bộ nhớ
lâu dài hay thay cấu hình mặc định dựa trên kết quả này.

## Nên giao việc gì cho model?

Năm bài Dev cùng yêu cầu truy vết một hàm, tìm chính xác chuỗi trả về và
chỉ ra tệp cùng số dòng. Một bài không có kết quả. Đó là bài duy nhất
mà sáu phương án dùng lời đáp tự do đều giải được ngay từ đầu.

| Phân công trên năm bài | Bài qua | Lượt hỏi model | Lượt đọc nguồn |
| --- | ---: | ---: | ---: |
| Đưa toàn bộ mã cho model | 1 | 5 | 27 |
| Để model vừa chọn công cụ vừa trả lời (ReAct) | 1 | 22 | 21 |
| Model lập kế hoạch rồi thực hiện | 1 | 32 | 21 |
| CPU chọn tệp, model trả lời | 1 | 5 | 20 |
| Model gửi kế hoạch JSON, CPU thực hiện | 0 | 5 | 5 |
| CPU tìm đường, chỉ hỏi model khi có nhiều lựa chọn | 5 | 2 | 20 |
| Thêm phản hồi kiểm tra bằng chứng | 1 | 20 | 21 |
| Thêm hướng dẫn quay lui và số lượt còn lại | 1 | 26 | 20 |
| Chỉ dùng thuật toán CPU `reserved` | 5 | 0 | 20 |

Lượt đọc trên bảng là số lần cung cấp mã cho bên xử lý. Nhánh đọc toàn
bộ thấy cả tệp không thể gọi tới. Các agent còn lại có tối đa sáu lần
gọi công cụ mỗi bài. Năm bài trên dùng chung một ngữ pháp Python nhỏ.
Kết quả không đại diện cho khả năng giải thích mọi kho mã thực tế.

**Một lỗi định dạng có thể che khuất khả năng xử lý.** Khi model xếp
hạng tệp bằng JSON tự do, bộ kiểm tra từ chối cả năm kế hoạch. Cùng
danh sách tệp, nếu yêu cầu gọi đúng công cụ có schema, cả năm kế hoạch
đều hợp lệ và qua bài. Nhưng cách lấy thứ tự tệp có sẵn cũng qua năm
bài và chỉ cần 20 lượt đọc, so với 22 lượt khi hỏi model xếp hạng.

Với bài trả lời từ ngữ cảnh có sẵn, 23/24 lượt ban đầu có đủ mã để
chứng minh kết quả, nhưng không lượt nào in đủ giá trị cần tìm.
Khi giải thích rõ `CODE` là giá trị chuỗi và cho ví dụ ở một dòng khác,
22/24 lượt qua trọn vẹn. Đây là tám cách đóng gói lại ba bài gốc.
Cách chỉ giữ hai lượt đọc cuối trả lời đúng cả ba nhưng mất bằng chứng
ở một bài. Chi phí token thấp vì cắt mất nguồn có thể làm sai quyết định.

## Từ bài hàm ngắn đến một tệp mã hoàn chỉnh

Trên mười bài đầu từ mỗi bộ, Qwen đạt 10/10 ở BFCL Python đơn giản,
10/10 ở HumanEval+ và 9/10 ở MBPP+. Một lời giải MBPP qua hết ví dụ
cơ bản nhưng trượt 36 trường hợp bổ sung có dấu câu. Khi chuyển sang
năm tệp Python của Aider Polyglot, lần đầu chỉ có 62/97 test qua và
không tệp nào hoàn thành. Chỉ thông báo thất bại giúp tăng lên 64/97,
còn kèm số lượng và tên test trượt thì đạt 62/97. Cả hai vẫn là 0/5 tệp.

Khi model được xem một nửa số phương thức kiểm thử, kết quả còn phụ
thuộc việc có giữ lời giải sai trong hội thoại hay không.

| Cách chia test | Giữ lời giải cũ | Viết lại từ đầu | Thay đổi ở test không cho xem |
| --- | --- | --- | --- |
| A | 0/5 tệp, 73/97 test | 2/5 tệp, 90/97 test | Thêm 9, mất 0 |
| B | 0/5 tệp, 75/97 test | 2/5 tệp, 79/97 test | Thêm 3, mất 2 |

Cả hai lần đều sửa trọn `list-ops` và `simple-linked-list`. Hai test
bị mất ở lần B cùng thuộc `phone-number`. Vì vậy cần xác nhận trên
10 module khác. Ở bước kiểm tra bộ chấm, lời giải tham chiếu đã qua
197/197 test và chưa mã khởi đầu nào qua đủ test của module tương ứng.

Nếu chỉ tính lượt sửa, viết lại từ đầu tiết kiệm 15,1% token ở cách chia
A và 14,8% ở B. Tính cả lượt sinh mã đầu tiên, mức tiết kiệm còn **9,6%
và 9,5%**. Cộng chi phí cả năm bài rồi chia cho hai bài giải được, mỗi
bài hoàn thành tốn khoảng 7.144 hoặc 7.290 token. Khi giữ lời giải sai,
model lặp nguyên đáp án cũ ở 1/5 bài trong A và 2/5 trong B sau khi bỏ
khoảng trắng hai đầu. Khi viết lại, không có lần lặp nào trong hai nhóm.

Ở ba nhóm BFCL tiếp theo, Qwen chọn đúng hàm và tham số ở 9/10 bài
`multiple`, 7/10 bài `parallel` và 10/10 bài `parallel_multiple`. Trong
nhóm `parallel` có hai lần trả về sai số lượng lời gọi. Bài đầu tiên
kiểm tra khi nào cần từ chối gọi công cụ chưa trả lời trọn vẹn.

Mã sinh ra được chạy trong các phiên CPython WASI riêng, có giới hạn bộ
nhớ, thời gian và số phép tính. Các bài gọi công cụ chỉ được chấm về
hàm và tham số, không thực thi các thao tác mô tả trong đề. Xem
[nguồn và giới hạn từng bộ](public-pilots.md). Đây là các mẫu thử cục
bộ, chưa có điểm toàn bộ benchmark hoặc kết quả SWE-bench Verified.

## Thử sửa chính mã nguồn Astra

[Bài thử sáu hàm](function-repair.md) dùng các bản sao trong bộ nhớ.
Bản gốc đạt 36/36 kiểm tra. Sau khi cài một lỗi ở mỗi bản sao của năm
hàm, kết quả còn 20/36 và chỉ hàm được giữ nguyên qua đủ các kiểm tra.
Các số này đo khả năng phát hiện lỗi của bộ chấm. Chưa có điểm tự sửa
của model trên sáu hàm.

Model chỉ thấy hai ví dụ mỗi hàm. Bốn trường hợp khác được chấm sau khi
đã cố định hai lượt trả lời. Muốn chuyển sang thử cải tiến thuật toán,
cần hoàn thành ít nhất bốn hàm, trả lời `KEEP` cho hàm vốn đã đúng và
không làm mất kiểm tra từng qua ở mã khởi đầu hoặc ở lượt đầu. Mọi bản
sửa được giữ dưới dạng đề xuất riêng để người dùng xem xét.
