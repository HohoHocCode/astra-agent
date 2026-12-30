# Chạy Astra khi hết quota

Có hai cách dùng trên máy đã chuẩn bị. Nếu GPU đang bận, bạn vẫn chạy được
bộ công cụ phân tích, lập kế hoạch và kiểm thử CPU. Khi đủ tài nguyên, có
thể gửi câu hỏi trực tiếp cho Qwen hoặc cho Qwen lựa chọn công cụ trên dự án mẫu.

## 1. Kiểm tra bộ nguồn

Mở PowerShell tại thư mục chứa `run.py`. Bản CPU cần Python 3.13, với Git
cho những lệnh đọc trạng thái Git. Bạn có thể chạy từ bộ nguồn đã khôi phục.

```powershell
py -3.13 -I -B -S run.py doctor offline
py -3.13 -I -B -S run.py plan demo
py -3.13 -I -B -S run.py routes planning
```

Các lệnh này dùng dữ liệu mẫu và thuật toán cục bộ. Chúng không sinh câu
trả lời bằng model. Đọc [thiết kế](route-study.md) và [bảng kết quả](route-results.md)
để hiểu số liệu. Lệnh `run.py doctor` cũ vẫn chỉ chẩn đoán một phần.

### Dùng phần CPU trong Ubuntu trên WSL2

Vào thư mục chứa `run.py` từ Ubuntu. Các lệnh sau đã được kiểm tra trên
Ubuntu 24.04 với Python 3.12.3 có sẵn, không cần cài thêm gói.

```bash
python3 -I -B -S run.py demo
python3 -I -B -S run.py agent
python3 -I -B -S run.py routes planning
python3 -I -B -S run.py routes memory
```

[Kết quả đối chiếu](verification.md) khớp với các bộ đếm trên Windows
khi bỏ số đo thời gian. Các lệnh trên dùng dữ liệu mẫu. Kiểm thử đầy đủ,
khôi phục và giám sát Boost vẫn dùng Windows. Hãy để WSL và các phiên
khác tự kết thúc trước khi nạp model trên GPU.

## 2. Kiểm tra cài đặt riêng

Bản GPU chỉ hỗ trợ bộ Boost đã được phê duyệt cho máy thử nghiệm. Máy cần
giữ nguyên model Qwen4, engine, launcher, thư viện của launcher, driver,
các tệp bằng chứng, guard và GPU lock. Bộ ZIP trên GitHub không chứa chúng.
Không cần tài khoản OpenAI, biến môi trường API, Ollama hoặc Hermes.

Khi khôi phục sang một bản sao mới trên cùng máy, hãy chép riêng tệp cấu hình
`private/boost.json` từ bản cài đã tin cậy. Hai trường `root` và `python` là
đường dẫn tuyệt đối đến thư mục chứa `code/boost_terminal.py` và trình
`python.exe` mà launcher đã kiểm chứng. Không tải tệp cấu hình từ người khác.
Không điền khóa dịch vụ vào đó. Đây là dữ liệu cục bộ, đã được Git bỏ qua.

```powershell
py -3.13 -I -B -S -X utf8 scripts/live.py doctor
```

Lệnh kiểm tra bản cài và chụp tình trạng máy mà không nạp model. Nếu
`candidate` là `false`, xem RAM khả dụng, ứng dụng dùng GPU, CPU, nguồn điện
và tình trạng máy ảo. Cắm sạc. Để phiên đang làm việc khác kết thúc trước.
Không tự tắt WSL, ứng dụng của phiên khác hay hạ giới hạn để ép chạy.

## 3. Hỏi Qwen về một đoạn mã

```powershell
py -3.13 -I -B -S -X utf8 scripts/live.py ask
```

Nhập một câu hỏi rồi nhấn Enter. Lệnh cũng nhận văn bản UTF-8 qua stdin với
giới hạn 12 KiB. Ví dụ trong PowerShell 7, khi có đủ tài nguyên, có thể chạy

```powershell
"Vì sao len(set([2, 2, 3])) bằng 2? Giải thích ngắn gọn." |
    py -3.13 -I -B -S -X utf8 scripts/live.py ask
```

Đây là một câu hỏi độc lập, tối đa 1.024 token đầu ra. Không mở thư mục cá
nhân, không có công cụ ghi tệp hoặc thực thi câu trả lời. Chỉ hiện văn bản
sau khi xác nhận giải phóng engine. Kết quả có thể sai. Không đưa thông tin
bí mật vào câu hỏi hoặc chạy lệnh do model đề xuất khi chưa kiểm tra.

Mỗi lần gọi khởi động một phiên mới. Muốn trò chuyện nhiều lượt theo cách cũ,
sau khi xác nhận Astra đã dừng, có thể dùng launcher Boost gốc trên máy.
Chỉ mở một engine tại một thời điểm.

## 4. Kiểm tra Agent

```powershell
py -3.13 -I -B -S -X utf8 scripts/live.py cycle
py -3.13 -I -B -S -X utf8 scripts/live.py protocol --case auto
py -3.13 -I -B -S -X utf8 scripts/live.py readonly --case navigation
py -3.13 -I -B -S -X utf8 scripts/live.py repair --case calculator
```

Kiểm tra từng lệnh trước khi chuyển tiếp. Hai bài sửa mã dùng công thức tính
và quy trình tính tiền trong bản sao tạm có giới hạn. Chỉ các mẫu sửa được
duyệt mới được áp dụng. Mọi lần sửa phải kiểm tra, hoàn tác và dọn thư mục.
Chưa có lệnh cho model tự sửa kho cá nhân hay thay đổi cấu hình mặc định.

Để thử các phương án riêng, chạy từng lệnh khi máy rảnh. `--linked`
tính cả lượt tìm định nghĩa vào ngân sách đọc. `--mode staged` giao
việc đọc, lên trình tự và chạy test cho Astra. Model vẫn phải đề xuất
bản sửa, xem diff và trả lại đúng mã xác nhận dùng một lần. Bài
`correction` cố ý yêu cầu thử phép nhân sai trước khi sửa thành phép cộng.

```powershell
py -3.13 -I -B -S -X utf8 scripts/live.py readonly --linked --case dependency
py -3.13 -I -B -S -X utf8 scripts/live.py repair --mode staged --case correction
py -3.13 -I -B -S -X utf8 scripts/live.py repair --mode staged --case checkout
```

| Mã thoát | Ý nghĩa |
| --- | --- |
| 0 | Luồng đã hoàn thành. Với lệnh sinh dữ liệu công khai, vẫn phải chấm riêng. |
| 1 | Lỗi hoặc phiên bị dừng. Kiểm tra lý do và xác nhận đã nhả tài nguyên. |
| 2 | Có bài không đạt hoặc câu trả lời bị cắt. |
| 3 | Chưa đủ tài nguyên, chưa nạp engine. |

## 5. Thử sửa hàm trong bản sao

Nếu máy chưa đủ RAM để nạp model, lệnh dưới đây chỉ kiểm tra mã nguồn
và thống kê bộ thử. Kết quả dự kiến gồm sáu hàm, năm thay đổi, 12 ví dụ
công khai trong lời nhắc và 24 trường hợp chỉ dùng để chấm.

```powershell
py -3.13 -I -B -S -X utf8 scripts/self_study.py inspect
```

Với bộ WASI đã chuẩn bị, chạy `scripts/self_study.py controls` để kiểm tra
đối chứng. Khi có đủ tài nguyên mới dùng `scripts/live.py improve`.
Tên lệnh này có nghĩa là tạo **đề xuất**. Muốn biết có sửa đúng không,
cần chấm riêng các phiên đã kết thúc bằng `prepare` rồi `score` theo
[hướng dẫn sáu hàm](function-repair.md#reproduce-on-windows).
Các bản diff nằm trong báo cáo cục bộ, không tự áp dụng vào mã nguồn.

## 6. Phục hồi và bảo mật

Đầu ra kỹ thuật nằm trong `private/runs/` và các thư mục phiên riêng của
launcher. Không đưa các tệp này lên GitHub. Tệp thiếu bản ghi `release`
hợp lệ chỉ dùng để chẩn đoán. Khi có `yield_gpu`, `yield_cpu` hoặc
`yield_wsl`, nhường tài nguyên và kiểm tra lại sau. Nếu có lỗi cảm biến
hoặc sai mã băm, giữ nguyên bằng chứng và tìm nguyên nhân. Không sửa thông
số để bỏ qua lỗi.

Bộ nguồn CPU có thể khôi phục độc lập. Muốn tái hiện thí nghiệm công khai
khi mất mạng cần giữ riêng dữ liệu đầu vào đã xác minh trước đó trong
`private/bench/`. Xem [hướng dẫn pilot](public-pilots.md). Việc gọi model
dùng giao thức Chat Completions tại địa chỉ loopback. Đo được việc chạy
không cần quota thương mại không chứng minh toàn bộ Windows đã bị cách ly mạng.
