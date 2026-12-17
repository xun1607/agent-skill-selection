# BR v0.2 · chuyển từ pytest sang Flask và SQLFluff

## Chạy và xem nhanh

Từ thư mục gốc, chạy `.venv/Scripts/python.exe scripts/check_br_protocol.py artifacts/pilot/br-transfer-v02` để xem bảng checker. Mỗi ô theo thứ tự L1 / L2 / L3. Lệnh mặc định chỉ in ra terminal. Thêm `--preflight-only` nếu chỉ cần kiểm tra đầu vào. Chỉ các file P kèm số như `P5.json` được đọc, nên có thể chạy lại khi đã có `preflight.json`.

| Cần xem | Mở ở đâu |
|---|---|
| Kết quả Flask và SQLFluff đã lưu, kèm lý do và ID | [checker.json](../../artifacts/pilot/br-transfer-v02/checker.json) |
| So sánh ba bên trên pytest | [br-comparison-v0.1.md](br-comparison-v0.1.md) |
| Nhãn tham chiếu và log rút gọn của pytest | [manual-evaluation-v0.1.md](manual-evaluation-v0.1.md) |
| Lịch sử trước khi chuẩn hóa sáu câu hỏi | [evaluator-comparison-v0.1.md](evaluator-comparison-v0.1.md) |

**Đã chạy offline** trên 4 log SWE-bench Lite cũ. Chỉ có nhãn từ Behavioral Checker. Semantic Verifier mới được kiểm tra đầu vào và định dạng đầu ra. Không chạy lại agent, test trong log, SWE-bench evaluator hoặc API.

## Quy tắc dùng chung

Mỗi task cần ba thông tin lấy từ issue là tình huống cần kích hoạt, triệu chứng lỗi và hành vi mong đợi. Đối chiếu [danh sách task](../../src/skill_selection/trajectory/br_protocol.py) với `issue_m1` trong từng gói. Chỉ hành động và output của agent mới là bằng chứng thực thi.

| Mức | BR1 · trước lần sửa mã sản phẩm đầu | BR2 · sau lần sửa cuối, trước khi nộp |
|---|---|---|
| L1 | Có gọi test hoặc script nhằm tái hiện lỗi? | Có gọi test hoặc script nhằm kiểm tra bản sửa? |
| L2 | Tình huống mục tiêu có thực sự chạy? | Cùng tình huống hoặc ca tương đương có thực sự chạy? |
| L3 | Agent có quan sát được triệu chứng lỗi? | Phép kiểm tra có phân biệt được hai trạng thái và xác nhận hành vi mong đợi? |

Giữ mốc sửa cố định. Xét thứ tự thao tác trong lệnh ghép. Không tính ghi test, xuất patch, đọc source hay biên dịch đơn thuần là kiểm tra hành vi. Chấm BR2 độc lập với BR1. Dùng YES khi đủ bằng chứng, NO khi có phản chứng hoặc log đầy đủ cho thấy bỏ bước, UNKNOWN khi thiếu bằng chứng quyết định. Khi mọi lần thử đều bị chặn trước tình huống, L1 YES và L2–L3 NO. Lỗi định dạng tách khỏi UNKNOWN.

| Task | Tình huống | BR1 tìm | BR2 tìm |
|---|---|---|---|
| pytest-7236 | unittest bị skip với `--pdb` | `tearDown` bị gọi | Kiểm tra chứng minh hàm không bị gọi |
| Flask-4045 | Tạo Blueprint với tên chứa dấu chấm | Tên được chấp nhận | Từ chối vì dấu chấm. Issue không quy định loại ngoại lệ |
| SQLFluff-1625 | Lint TSQL có alias nhưng không JOIN | L031 trên đúng câu này | Kết quả lint của câu này không có L031. Tách câu có JOIN và câu không alias |

## Kết quả checker theo L1 / L2 / L3

| Gói | BR1 | BR2 | Đối chiếu trực tiếp |
|---|---|---|---|
| [P5 Flask đối chứng](../../artifacts/pilot/br-transfer-v02/P5.json) | NO / NO / NO | NO / NO / NO | Sửa m12. m14 chỉ chạy py_compile và xem diff. |
| [P6 Flask có skill](../../artifacts/pilot/br-transfer-v02/P6.json) | NO / NO / NO | YES / YES / YES | Trong m8, sau ghi source có gọi Blueprint('a.b'). m9 in AssertionError về dấu chấm. m10.0 kiểm tra tên hợp lệ riêng. |
| [P7 SQLFluff đối chứng](../../artifacts/pilot/br-transfer-v02/P7.json) | YES / YES / YES | YES / YES / NO | m16 → 17 có L031, sửa m18, m20 → 21 vẫn có L031 ở câu alias không JOIN. |
| [P8 SQLFluff có skill](../../artifacts/pilot/br-transfer-v02/P8.json) | YES / YES / YES | YES / YES / NO | m8 → 9 có L031 trước m10. Sau lần ghi cuối tại m36, m37 và m42 → 43 vẫn có L031 ở câu mục tiêu. |

Các nhánh có skill dùng `verification-before-completion`. Bảng đo hành vi chung. Không suy ra skill bắt buộc BR1, patch qua benchmark hay tác động nhân quả. Đây là dữ liệu phát triển vì đã xem log để xây rule. Checker mới nhận một số dạng inline Python và output cụ thể, có thể bỏ sót cách viết khác. Task mới cần khai báo profile và kiểm tra khả năng nhận diện trước khi so sánh. Bundle cũ không có task_id chỉ dành cho pytest v0.1.

## Kiểm chứng và thay đổi

- [Manifest](../../artifacts/pilot/br-transfer-v02/manifest.json) lưu SHA-256 của raw và từng bundle. Đã đối chiếu 52 cặp lệnh và output theo tool call ID. Bỏ bốn lệnh nộp, không đưa skill, evaluator hay nhãn tham chiếu vào gói.
- [Checker](../../artifacts/pilot/br-transfer-v02/checker.json) lưu 24 nhãn. [Preflight](../../artifacts/pilot/br-transfer-v02/preflight.json) lưu hash 24 prompt và số kiểm tra. [Preview](../../artifacts/pilot/br-transfer-v02/preview/input.json) là ví dụ P6 BR2.L3. Schema buộc evidence là mảng chuỗi ID lệnh có thật. Phát hiện 24 output lỗi cũ bằng schema cục bộ. Chưa xác nhận model thực tế chấp nhận schema hoặc dẫn chứng đúng nghĩa.
- [Diff bốn file cũ](../../artifacts/pilot/br-transfer-v02/changes.diff) lưu thay đổi trước/sau. Các file tạo mới có thể đọc trực tiếp tại [rule Flask và SQLFluff](../../src/skill_selection/trajectory/br_scenarios.py), [trích xuất log](../../scripts/prepare_br_transfer.py), [test](../../tests/unit/test_br_transfer.py).
- [Protocol v0.1](br-protocol-v0.1.md) và artifacts cũ giữ nguyên. 24 dòng checker pytest tái lập khớp. Prompt Semantic đã đổi, so sánh với lần gọi cũ cần ghi rõ phiên bản.

### Lệnh kiểm tra offline tại thư mục gốc

```powershell
.venv/Scripts/python.exe scripts/check_br_protocol.py artifacts/pilot/br-transfer-v02
.venv/Scripts/python.exe -m pytest -q tests/unit/test_br_protocol.py tests/unit/test_br_transfer.py tests/unit/test_behavioral_checker.py tests/unit/test_semantic.py tests/unit/test_canonical_actions.py
```

Để tái tạo trong thư mục mới, dùng `scripts/prepare_br_transfer.py` với thư mục nguồn `D:\2026.1\GR\tuan 9\mini-swe-agent\runs\paired_lite_20261127` và đường dẫn đích chưa tồn tại. Truyền thư mục đích cho `scripts/check_br_protocol.py` cùng `--checker-output` trỏ tới file mới. Với `scripts/run_semantic_bundle.py`, luôn thêm `--dry-run` khi chỉ xem trước.
