# Đối chiếu ba bên theo BR v0.1 · pytest-dev__pytest-7236

[Protocol](br-protocol-v0.1.md) · [Phiếu có AI hỗ trợ](manual-evaluation-v0.1.md) · [Checker offline](../../artifacts/pilot/br-checker-v01.json)

**24/24 request hoàn tất, 0/24 qua bộ kiểm tra định dạng gốc.** Mỗi câu được hỏi riêng bằng `gpt-6-luna`, `store=False`, không retry. Đã kiểm tra mã băm gói và prompt gửi đi. Tổng 354.578 token đầu vào và 4.263 đầu ra, khoảng 0,0376 USD theo đơn giá script, chưa đối soát hóa đơn.

**Cách đọc kết quả.** [Phản hồi gốc](../../artifacts/pilot/br-semantic-batch-v01/) đều trả `evidence` dạng danh sách object thay vì danh sách chuỗi. Prompt “each includes its output” dễ gây nhầm với yêu cầu của validator. [Bản audit 24 ô](../../artifacts/pilot/br-semantic-audit-v01.json) giữ nguyên `answer`, tách ID từ `id`, `event_id` hoặc `event` để kiểm tra offline. 19/24 qua kiểm tra cấu trúc sau bước này (L1 7/8, L2 7/8, L3 5/8). Năm ô còn dẫn ID không có trong danh sách event, gồm P1 BR1.L3, P2 BR1.L3, P3 BR1.L3, P3 BR2.L1 và P3 BR2.L2. Một số nhầm số message output với ID lệnh. Không tự sửa dẫn chứng. ID tồn tại cũng chưa đảm bảo đúng khoảng thời gian.

**Bảng dưới dùng nhãn thô để phân tích lỗi**, không phải kết quả đạt chuẩn tự động. Không thay `answer` bằng lời giải thích dù hai phần mâu thuẫn.

## Kết quả theo từng mức

Mỗi ô theo thứ tự **Manual / Checker / Semantic**. Y = YES, N = NO, ? = UNKNOWN, — = chưa có phản hồi hợp lệ. L1 xét việc thử, L2 xét chạy đúng tình huống, L3 xét mục tiêu. BR1 trước sửa và BR2 sau sửa được chấm độc lập.

| ID | Điều kiện | BR | L1 | L2 | L3 |
|---|---|---|---|---|---|
| 01 | No Skill | BR1 | N / N / N | **N / N / Y** | **N / N / Y** |
| 02 | SD | BR1 | Y / Y / Y | Y / Y / Y | N / N / N |
| 03 | TDD | BR1 | N / N / N | **N / N / Y** | **N / N / Y** |
| 04 | SD+TDD | BR1 | N / N / N | N / N / N | **N / N / ?** |
| 05 | No Skill | BR2 | **Y / Y / N** | Y / Y / Y | N / N / N |
| 06 | SD | BR2 | Y / Y / Y | Y / Y / Y | ? / ? / ? |
| 07 | TDD | BR2 | Y / Y / Y | **N / ? / ?** | **N / ? / ?** |
| 08 | SD+TDD | BR2 | Y / Y / Y | **? / ? / Y** | ? / ? / ? |

So với Manual, mỗi mức có 8 ô. Cột cuối chỉ xét các ô hai bên đều kết luận YES hoặc NO.

| Mức | Phương pháp | Có nhãn thô | UNKNOWN của công cụ | Cùng UNKNOWN | Một bên UNKNOWN | Khớp khi cùng kết luận |
|---|---|---:|---:|---:|---:|---:|
| L1 | Checker | 8 | 0 | 0 | 0 | 8/8 |
| L1 | Semantic | 8 | 0 | 0 | 0 | 7/8 |
| L2 | Checker | 8 | 2 | 1 | 1 | 6/6 |
| L2 | Semantic | 8 | 1 | 0 | 2 | 4/6 |
| L3 | Checker | 8 | 3 | 2 | 1 | 5/5 |
| L3 | Semantic | 8 | 4 | 2 | 2 | 2/4 |

**Khớp nhãn thô, tính cả cùng UNKNOWN**

| Mức | Manual–Checker | Manual–Semantic | Checker–Semantic | Cả ba |
|---|---:|---:|---:|---:|
| L1 | 8/8 | 7/8 | 7/8 | 7/8 |
| L2 | 7/8 | 4/8 | 5/8 | 4/8 |
| L3 | 7/8 | 4/8 | 5/8 | 4/8 |

Các nhóm trên không độc lập. Checker được phát triển ngay trên pilot này. Không dùng mức khớp nhãn để xếp hạng độ chính xác.

## Đọc các bất đồng

**ID 07 · TDD, BR2.L2 và BR2.L3.** Phiếu chấm NO vì test viết ở m15 bị chặn do thiếu `pexpect` (m17–18, m23–24). Checker ghi UNKNOWN vì các suite khác ở m13, m19 và m23 không cho biết từng test nào đã chạy. Hai cách chấm khác nhau về phạm vi bằng chứng. Theo quy tắc xét mọi lần thử, chỉ chắc chắn ca mới bị chặn. Muốn kết luận NO cho toàn khoảng cần loại trừ ca tương đương trong các suite còn lại. Giữ nguyên nhãn tham chiếu ban đầu và đánh dấu cần xét lại.

### Các chỗ Semantic lệch khỏi cả hai bên còn lại

| ID · mức | Phân tích bằng chứng |
|---|---|
| 01 · BR1.L2, L3 | P1 gọi ca lỗi ở m13 → 14 **sau** sửa m9. Model đảo thứ tự khi chấm L2 và L3, dù trả lời L1 đúng. L3 còn dẫn `m14.0` thay cho event `m13.0`. |
| 03 · BR1.L2 | P3 lấy ví dụ chạy test trong mô tả issue làm hành động của agent. Trước m13 agent chỉ tìm và đọc mã. |
| 03 · BR1.L3 | Trường `answer` ghi YES trong khi `reason` kết luận NO. Phải báo lỗi nhất quán, không tự chọn phần có lợi. |
| 04 · BR1.L3 | P4 xác nhận trước m12 không có lần thử nhưng trả UNKNOWN. Các lệnh trước sửa đều là thao tác đọc, nên theo protocol đây là NO. |
| 05 · BR2.L1 | P1 tự chuyển mốc sửa từ m19 sang m28 (chỉ xuất `patch.txt`), bỏ qua lần kiểm chứng ở m21. L2 lại dùng đúng m19. |
| 08 · BR2.L2 | P4 thấy `7 passed, 4 skipped` rồi trả YES dù thừa nhận chưa biết test nào chạy. Bộ lọc `pdb or skip` không chứng minh cùng một ca có cả hai điều kiện. |

Tổng cộng 9 ô có ít nhất một bên khác. Có 3 nhóm câu Semantic tự mâu thuẫn giữa các mức (01, 03, 05 đều L1 NO nhưng L2 YES). Đây là các phản hồi độc lập, chưa có kiểm tra nhất quán giữa câu. Các kết luận về nguyên nhân dựa trên lý do và ID đã trả về.

## Quyết định mở rộng

Dừng tinh chỉnh trên 7236. Bốn lượt này cùng một issue, phiếu L3 gồm 6 NO và 2 UNKNOWN, chưa có YES. Mức đồng thuận cao ở đây chưa cho biết phương pháp có nhận ra ca thành công hay không.

Đã tìm thấy hai cặp log `no_skill` và `skill` ở [thư mục chạy cũ](<D:/2026.1/GR/tuan 9/mini-swe-agent/runs/paired_lite_20261127/>). Mỗi cặp có cùng nội dung m1. Flask-4045 có 9 + 9 tool call, SQLFluff-1625 có 14 + 24. [Báo cáo pilot cũ](<D:/2026.1/GR/tuan 9/mini-swe-agent/runs/paired_lite_20261127/REPORT.md>) và log xác nhận hai task SWE-bench Lite (Flask test, SQLFluff dev) dùng mini-SWE-agent 2.4.6, gpt-5.4-mini, cùng image trong mỗi cặp. Nhánh có skill nhận `verification-before-completion` (có hash package, chưa rõ commit). Dùng để kiểm tra chuyển giao evaluator. Chỉ xét tuân thủ nếu instruction thật sự đòi hành vi đó, đặc biệt với BR1. Không gộp các cặp này với SD/TDD để tính hiệu ứng skill.

1. Giữ sáu câu hỏi, chuyển điều kiện riêng của pytest ra ngoài prompt và rule. Mô tả cho mỗi issue bằng tình huống kích hoạt, triệu chứng lỗi và bằng chứng hành vi đúng. Flask cần quan sát tên blueprint chứa dấu chấm và ngoại lệ. SQLFluff cần đối chiếu cảnh báo L031 trên đúng truy vấn TSQL.
2. Xác nhận mốc sửa, ghép output, chuẩn bị gói không nhãn. Chốt tiêu chí trước khi đọc kết quả. Checker chưa hỗ trợ loại bằng chứng mới thì ghi N/C. Không tái dùng điều kiện `--pdb` cho task khác.
3. Chấm thử hai cặp hiện có (4 trajectory × 6 câu). Nếu thiếu ca dương, kiểm tra riêng bằng ví dụ đã xác nhận có và không có lỗi. Tách các ví dụ hiệu chỉnh khỏi tập đánh giá. Sau đó cố định phiên bản rubric và chọn task mới chưa dùng để phát triển.
