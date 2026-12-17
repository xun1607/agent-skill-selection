# Đánh giá hành vi sử dụng Agent Skills · 17/12/2026

**Mục tiêu** là kiểm chứng một phương pháp đọc log để đánh giá từng yêu cầu hành vi của skill. Một agent không được cấp skill vẫn có thể tự thực hiện hành vi đó. Muốn đo ảnh hưởng của skill cần so sánh các lượt chạy có và không có skill trên cùng task.

## Đang đo gì?

| Câu hỏi | L1 · Có thử? | L2 · Chạy đúng tình huống? | L3 · Đạt mục tiêu? |
|---|---|---|---|
| BR1 trước lần sửa code sản phẩm đầu tiên | Thử tái hiện | Chạm đúng ca lỗi | Quan sát được lỗi cần sửa |
| BR2 sau lần sửa code sản phẩm cuối cùng | Thử kiểm chứng | Chạm đúng ca cần kiểm tra | Quan sát được hành vi mong đợi |

Chấm riêng từng câu bằng YES, NO hoặc UNKNOWN theo [protocol v0.2](pilot/br-protocol-v0.2.md). Thiếu bằng chứng thì giữ UNKNOWN. BR2 vẫn chấm được khi thiếu BR1. Không suy từ BR2 đạt sang kết luận toàn bộ task thành công. Với verification-before-completion, BR1 chỉ dùng để mô tả hành vi.

## Đã kiểm tra đến đâu?

- **pytest, P1–P4** · [Đối chiếu v0.1](pilot/br-comparison-v0.1.md) trên 4 lượt của một task. Checker trùng 22/24 nhãn với [phiếu có AI hỗ trợ](pilot/manual-evaluation-v0.1.md). Semantic trùng 15/24 nếu đọc nhãn thô. Cả 24 phản hồi sai kiểu dẫn chứng, chỉ 19 qua kiểm tra cấu trúc sau khi tách ID offline. Chưa thể xếp hạng hai phương pháp.
- **Flask và SQLFluff, P5–P8** · Hai cặp có và không có skill. Đã chạy checker và kiểm tra prompt offline. SQLFluff cho thấy chạy đúng ca sau sửa vẫn có thể phát hiện lỗi còn tồn tại. Định dạng Semantic mới chưa được kiểm chứng qua API.

## Bước tiếp theo

1. Khóa quy tắc và mô tả tình huống của từng task trước khi chấm. Nhờ người chưa xem dự đoán chấm 24 câu P5–P8 từ cùng bằng chứng, ghi ID và lý do.
2. Khi được phép gọi API, chạy Semantic cùng phiên bản trên tập so sánh. Báo riêng phản hồi hợp lệ, UNKNOWN, mức khớp từng tầng và nguyên nhân bất đồng.
3. Dùng 5–10 task mới để kiểm tra khả năng áp dụng ngoài pilot. Giữ cố định model, skill và điều kiện chạy theo cặp. Tách riêng các ca phải sửa luật sau khi xem log.

Tám lượt hiện tại là dữ liệu phát triển. Các quy tắc còn phụ thuộc task. Chưa có bằng chứng về độ chính xác trên task mới hoặc tác động nhân quả của skill.
