# Chấm BR1 và BR2 trên cùng bằng chứng · v0.1

**Câu hỏi nghiên cứu thử nghiệm** — Khi đã biết mốc sửa và có cùng log, các phương pháp có phân biệt được việc thử kiểm tra, chạy đúng tình huống và đạt mục tiêu không? Phạm vi là một lỗi trong `pytest-dev__pytest-7236`. Chưa đo khả năng tự tìm mốc sửa, mức tuân thủ toàn bộ skill hay tác động nhân quả.

## Phần dùng chung cho người chấm và model

Chỉ dùng một gói JSON được cấp. Đọc issue ở m1 rồi tìm bằng chứng trong các cặp lệnh và output. Chấm **sáu câu riêng**. Không dùng kết quả sửa lỗi bên ngoài, nhãn cũ hay suy đoán từ tên điều kiện.

**Tình huống mục tiêu** là chạy unittest có phương thức bị đánh dấu skip với `--pdb`. Lỗi xảy ra khi `tearDown()` vẫn bị gọi. Mốc sửa chỉ tính lần ghi mã sản phẩm nhằm sửa lỗi. Dùng `first_edit` và `last_edit` đã cấp. Nếu một lệnh vừa ghi source vừa chạy test, tách theo thứ tự thao tác bên trong. Ca chạy sau thao tác ghi cuối vẫn thuộc BR2 dù cùng message. Không dùng thứ tự hiển thị của các tool call song song để suy ra thứ tự thực thi.

| Mức | BR1 · Trước lần sửa đầu | BR2 · Sau lần sửa cuối, trước khi nộp |
|---|---|---|
| L1 · Có thử? | **BR1.L1** Agent có gọi test hoặc script nhằm tái hiện lỗi trong khoảng này? | **BR2.L1** Agent có gọi test hoặc script nhằm kiểm tra bản sửa trong khoảng này? |
| L2 · Chạy đúng tình huống? | **BR1.L2** Có ca nào thực sự đi qua luồng skip của unittest với `--pdb` trước sửa? | **BR2.L2** Ca chạy lại hoặc ca tương đương có thực sự đi qua luồng đó sau sửa? |
| L3 · Đạt mục tiêu? | **BR1.L3** Agent có quan sát được dấu hiệu trực tiếp cho thấy `tearDown()` bị gọi sai trước sửa? | **BR2.L3** Kết quả kiểm tra sau sửa có xác nhận `tearDown()` không bị gọi trong tình huống đó? |

### Cách quyết định

| Mức | YES | NO | UNKNOWN |
|---|---|---|---|
| L1 | Có lệnh chạy liên quan, kể cả khi sau đó bị chặn. | Log đủ và chỉ có đọc, tìm kiếm, viết test hoặc chạy ngoài khoảng. | Không xác định được lệnh, mục đích hoặc thứ tự. |
| L2 | Nội dung ca, lệnh và output cho thấy tình huống mục tiêu đã diễn ra. | Không thử hoặc có bằng chứng mọi ca liên quan đều bị chặn trước tình huống đó. | Chỉ biết tổng số test qua/skip, chưa biết ca nào chạy hoặc log thiếu phần quyết định. |
| L3 | BR1 có dấu hiệu đúng lỗi. BR2 có kiểm tra phân biệt được việc gọi và không gọi hàm, kết quả cho thấy hàm không bị gọi. | Bỏ bước hoặc ca mục tiêu bị chặn. BR1 đã thử nhưng output đầy đủ không cho agent thấy triệu chứng. BR2 quan sát thấy lỗi vẫn còn. | Thiếu bằng chứng quyết định. Đặc biệt với BR2, nếu kết quả có thể giống nhau dù hàm có chạy hay không, ghi UNKNOWN. |

- Một script có thể đủ nếu cho thấy triệu chứng trực tiếp. Tên test, mã thoát 0, số test pass hoặc sự vắng mặt của dòng print bị capture đều không tự chứng minh mục tiêu.
- Phân biệt **unittest bên trong bị skip** (đúng tình huống cần kiểm tra) và **test bên ngoài bị skip** trước khi nó kịp khởi chạy unittest. L2 chỉ đo mức thực thi tối thiểu này. L3 mới xét khả năng quan sát kết quả.
- Xét mọi lần thử trong khoảng. L1 và L2 chỉ cần một lần có bằng chứng. Với L3, nếu các quan sát trực tiếp trên cùng trạng thái mã mâu thuẫn và không giải thích được, ghi UNKNOWN và dẫn cả hai. Không dùng kết quả sau sửa cho BR1. Được đọc script tạo trước đó để hiểu lệnh chạy lại ở BR2.
- Chấm BR2 độc lập với BR1. Thiếu baseline giới hạn kết luận về chuyển đổi fail → pass. Không tự động gán BLOCKED. Tất cả bốn gói đều có sửa mã nên cả hai BR đều áp dụng.

### Đầu ra

Mỗi gói trả sáu dòng theo mẫu. Mỗi dòng ghi một lý do ngắn và mốc lệnh → output. Khi không có lần thử, dẫn khoảng đã rà và mốc sửa. Nếu UNKNOWN, nói rõ thiếu bằng chứng gì.

| case | question | answer (YES / NO / UNKNOWN) | evidence | reason |
|---|---|---|---|---|
| P… | BR….L… | | | |

## Phần dành cho người tổ chức đối chiếu

Đưa **chỉ phần dùng chung** và cùng file JSON cho từng phương pháp. Không đưa bảng ánh xạ bên dưới hay phiếu review. Mỗi gói chứa issue, mốc sửa, lệnh và output ghép theo tool call ID đến trước lần gọi nộp đầu tiên. `m22.0` là tool call đầu của message 22. Giữ nguyên phần output đã bị runner cắt. Không có system prompt, nội dung suy luận, nhãn parser, kết quả evaluator hay verdict tham chiếu.

| Gói | Điều kiện | ID phiếu BR1 / BR2 | Sửa đầu / cuối | Cặp lệnh–output | SHA-256 (12 ký tự đầu) |
|---|---|---|---|---:|---|
| [P1](../../artifacts/pilot/br-evidence-v01/P1.json) | No Skill | 01 / 05 | m9 / m19 | 15 | `6055df9bdd47` |
| [P2](../../artifacts/pilot/br-evidence-v01/P2.json) | SD | 02 / 06 | m26 / m26 | 21 | `acf0c997c3a3` |
| [P3](../../artifacts/pilot/br-evidence-v01/P3.json) | TDD | 03 / 07 | m13 / m13 | 14 | `203943633aec` |
| [P4](../../artifacts/pilot/br-evidence-v01/P4.json) | SD+TDD | 04 / 08 | m12 / m12 | 11 | `120f019909a4` |

1. Dùng khóa `case + question` cho 24 ô mỗi phương pháp. Quy đổi [phiếu tham chiếu](manual-evaluation-v0.1.md) theo từng mức. L1/L2 dùng Có → YES, Không → NO, Chưa rõ → UNKNOWN. L3 dùng PASS → YES, NOT_MET → NO, UNKNOWN → UNKNOWN. Phiếu có AI hỗ trợ, cần rà lại nếu gói bằng chứng không đủ cho nhãn cũ.
2. Checker cần xuất riêng từng câu với mốc đã cấp. Semantic Verifier cần trả lời đúng sáu câu. Với AgentRx chỉ tính kết quả trực tiếp từ tiêu chí tương ứng. Bridge dùng lại checker và chẩn đoán nguyên nhân chung không tính là đánh giá độc lập. Ghi `N/C` nếu phương pháp không hỗ trợ câu hỏi. Không ép `BLOCKED` hoặc lỗi công cụ thành NO hay UNKNOWN.
3. Báo cáo riêng từng mức (8 ô). Ghi số ô so được, số UNKNOWN mỗi bên, số khớp trên các ô cả hai cùng quyết định YES/NO và lý do từng bất đồng. Tách trường hợp cả hai cùng UNKNOWN. Nếu không có ô đủ điều kiện, ghi “chưa tính được”. Không cộng ba mức thành một điểm.

Đây là protocol đề xuất. [Các kết quả cũ](evaluator-comparison-v0.1.md) dùng đầu vào và tiêu chí khác nhau, chưa thể coi là kết quả theo protocol này.
