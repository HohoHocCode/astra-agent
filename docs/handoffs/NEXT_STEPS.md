# Thứ tự tiếp tục

Các bước dưới đây là kế hoạch, chưa phải quyền thực thi.

## Sau 1.26

1. Dùng [luồng đọc mã](../context-v3-guide-vi.md) khi cần dẫn chứng.
   Giữ bước kiểm tra thủ công sau khi xác nhận vị trí. Chưa giao cho
   model tự sửa lỗi hay tự áp dụng bản vá.
2. [Sáu cặp mới](../context-v3-results.md) đã chốt kết quả. Không dùng
   chúng để chỉnh trọng số, thêm ngoại lệ hoặc chọn lại phiên bản.
   Nếu mở nghiên cứu khác, nên kiểm tra trên Dev xem việc giữ đủ thân hàm,
   điều kiện và thao tác đi kèm có cải thiện câu trả lời không.
3. Chỉ triển khai một giai đoạn mới khi đã duyệt thiết kế, bộ câu hỏi
   độc lập, ngưỡng quyết định và tài nguyên. Không khởi động lại các thử
   nghiệm cũ cùng lúc.

## Sau 1.25

1. Dùng [ví dụ tiếng Việt](../context-builder-guide-vi.md) khi cần đọc
   mã trên CPU. Giữ v2 tùy chọn vì có hai câu Check bị mất bằng chứng.
   Không dùng lại Check để chỉnh trọng số, đặt quy tắc hoặc chọn model.
2. Nếu tiếp tục nghiên cứu, dùng Dev để thử bảo toàn định nghĩa và các
   dòng kiểm thử cần thiết trong cùng giới hạn byte. Đăng ký câu hỏi
   mới trước khi đánh giá. Đo riêng lợi ích với người đọc hoặc model.
3. Chỉ thử model khi chủ máy báo có tài nguyên và duyệt phạm vi.
   Giữ các thí nghiệm 1.22B và 1.23 đang tạm dừng.

## Quy trình tùy chọn của 1.24

1. Bắt đầu bằng [ví dụ chỉ đọc](../repowise-guide-vi.md) và kiểm tra
   [trạng thái xác minh](../verification.md). Giữ các phiên bản nguồn,
   câu hỏi, tập Dev và Check theo [đăng ký](../repowise-design.md).
2. Phép so sánh đoạn trích đã thực hiện trong [gói 1.25](../context-builder-results.md).
   Giữ riêng câu hỏi, điểm số và kết quả của [gói 1.24](../repowise-benchmarks.md).
3. Dùng [các bước tùy chọn](../repowise-integration.md) khi máy đủ RAM
   và CPU. Không chạy song song với tác vụ nặng khác. Nếu phiên ngoài
   dừng, không tính lần dở dang vào điểm và không tăng hạn mức.
4. Chờ chủ máy báo có thể dùng GPU trước khi so sánh Qwen trên sáu
   câu ghép cặp. Chuẩn bị trước đầu vào L0 Graph, L1 Repowise, L2 kết hợp
   và L3 ứng viên CPU (BM25 cho tìm file OSS). Chỉ dùng Distill với đầu ra
   đã kiểm tra khả năng khôi phục và rút gọn. Dừng tiến trình phân tích
   trước khi tải model. Giữ nguyên Boost, giới hạn và bộ chấm độc lập.
   Đo cả chi phí lập chỉ mục, tìm lại, token và xác minh. Chỉ mở rộng
   khi kết quả có thể làm thay đổi lựa chọn. Không tự gửi bản bàn giao,
   thay đổi dự án ngoài hay mở pull request.

## 1.22B và 1.23 đang tạm dừng

1. Xem [kết quả đã đo](../live-results-vi.md) và [hồ sơ xác minh](../verification.md).
   Kiểm tra đúng phiên bản, hạn mức, nguồn điện và tài nguyên trước mỗi đợt.
   Nhường phiên khác nếu trùng tải. Không nạp model khi chấm bằng WASI.
2. Với [10 module mới](../public-pilots.md#running-the-confirmation), chỉ
   thử lại bài sai, mỗi cách đúng một lần, giữ thứ tự hai lượt đã đăng ký.
   Dùng các phiên đã nhả tài nguyên. Không lấy kết quả dở dang để tính điểm.
3. Hoàn tất các so sánh Dev trước khi chọn phương án vào
   [lần kiểm tra trực tiếp trên Check](../live-method.md#first-live-confirmation-on-check).
   Tách chi phí đọc, lập kế hoạch, gọi model, chấm và thời gian nạp.
4. Chạy [đối chứng và thử sửa hàm](../function-repair.md) theo đúng thứ tự.
   Chỉ xem xét nghiên cứu tối ưu bước chọn ngữ cảnh khi đạt ngưỡng mở rộng.
   Không để model áp dụng bản sửa hay sửa bộ chấm.

## Khi còn thiếu RAM

1. Đã có [runtime CPU](../runtime.md) và 430 bài smoke. Làm theo
   [hướng dẫn Windows](../START_VI.md) khi máy thiếu tài nguyên. Kiểm tra
   [đường chạy thật](../local-guide-vi.md) riêng. Giữ guard gốc.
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
   chưa đạt đều dừng vì giới hạn số lần thử. [Gói 1.22](../route-results.md)
   đã tách tác động của các lựa chọn này trên cây Python mới. Tiếp theo,
   cần kiểm tra phạm vi áp dụng ngoài ngữ pháp cây định tuyến, kể cả khi
   đồ thị có chu trình hoặc nhiều đường đến cùng một module. Giữ nguyên
   giới hạn của Planner gốc.
   Giữ các nhóm Check A, X, Y, Z và G ngoài quá trình tinh chỉnh.
   Trình kế hoạch riêng và chờ duyệt.
   Chưa cho phép áp dụng thay đổi tự động hay đọc repo cá nhân.
   Tiếp tục giữ Planner chỉ đọc, không mở shell hay nhận đường dẫn repo cá nhân.
   Giữ nguyên [khôi phục mã nguồn](../recovery-guide-vi.md) và giới hạn
   ba file nguồn cho luồng sửa theo mẫu.
3. Xem [đối chiếu benchmark](../benchmark-selection.md) và [quy tắc chấm](../evaluation.md).
   Giữ [mẫu công khai](../public-pilots.md) tách khỏi bộ smoke. Không dùng
   bài đã xem làm dữ liệu xác nhận độc lập cho một cải tiến mới.
4. Các lần công bố tiếp theo cần đúng phạm vi duyệt. Giữ riêng tư tệp nghiên cứu,
   cấu hình máy, bản cài và log chưa lọc.

## Khi được duyệt và đủ tài nguyên

- Giữ [hai lần kiểm tra khởi động](../live-method.md), một engine duy nhất
  và cơ chế nhường phiên khác. Khi đổi model hoặc backend, đo lại JSON, SSE,
  liên kết kết quả công cụ và khả năng xử lý lỗi.
- Kiểm tra việc chuyển từ dự án mẫu sang dự án mã nguồn mở có giấy phép rõ
  ràng trong bản sao dùng một lần. Cần kế hoạch riêng cho quyền truy cập,
  cô lập, giới hạn mạng, chi phí và hoàn tác.
- Hermes là phương án tùy chọn. Chỉ đánh giá riêng khi xác minh được đường
  chạy độc lập, bộ nhớ và cách vô hiệu hóa mọi dịch vụ ngoài ý muốn.
- Diễn tập khôi phục trên máy sạch nếu có điều kiện. Không dùng bộ đánh giá
  riêng của dự án inference cũ. Giữ test độc lập và để người dùng quyết
  định việc áp dụng mọi thay đổi mặc định.

Dừng phần liên quan nếu cần sửa file đã ghim, nới guard, chi phí ngoài dự kiến
hoặc mở thêm quyền. Chưa có lịch tự chạy GPU hay cơ chế chạy nền.
