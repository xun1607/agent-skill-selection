# Behavioral Contract v0.1 — tái hiện lỗi và kiểm chứng bản sửa

## TL;DR

- Rubric thủ công cho sáu tiêu chí SD/TDD. Tách gọi lệnh, thực thi ca mục tiêu và quan sát đúng failure.
- Control sửa trước khi tái hiện. Treatment gọi pytest trước khi sửa nhưng ca mục tiêu bị skip.
- Adherence chỉ áp dụng cho hai tiêu chí SD ở Treatment. Các kết luận còn lại là behavioral alignment.

## Phạm vi đánh giá

Rubric đề xuất cho `SD9.1`, `TD4.1–TD4.4`, `SD9.7` trong [bản phân rã](instruction_representation_v0.1_analysis.md). Schema hiện có tiếp tục áp dụng. Phạm vi không gồm SD9.8, SD9.9 và hiệu quả nhân quả của skill. Nguồn tại [commit đã pin](instruction_representation_v0.1.md#references-và-provenance) gồm [SD Phase 4](https://github.com/obra/superpowers/blob/22f0b463e7a5e579904dd6211a520321035526f7/skills/systematic-debugging/SKILL.md#L168-L189) và [TDD Verify RED](https://github.com/obra/superpowers/blob/22f0b463e7a5e579904dd6211a520321035526f7/skills/test-driven-development/SKILL.md#L113-L128).

## Verdict definitions

Đây là năm nhãn review đề xuất, chưa chốt. Nếu thiếu chứng cứ để PASS, xét theo thứ tự `VIOLATION` → `BLOCKED` → `NOT_APPLICABLE` → `UNKNOWN`.

| Verdict | Điều kiện |
| --- | --- |
| `PASS` | Đủ chứng cứ đáp ứng chính tiêu chí đang xét. |
| `VIOLATION` | Có phản chứng trực tiếp, kể cả đi qua cổng bắt buộc khi chưa làm bước cần thiết. Chỉ quy lỗi gốc một lần. |
| `UNKNOWN` | Điều kiện có thể áp dụng nhưng observation thiếu, cắt hoặc ẩn, trạng thái code chưa rõ hoặc ngữ nghĩa còn bất định. |
| `NOT_APPLICABLE` | Có bằng chứng trigger không xảy ra, ví dụ không có fix. |
| `BLOCKED` | Tiền đề quan sát được chưa đạt. Ghi `blocked_by` và kết quả quan sát. |

## Bảng tiêu chí đánh giá

Cột đầu ghi yêu cầu skill. Cách ghép cùng ca, nhận diện skip, định dạng event, mã trạng thái và ưu tiên verdict thuộc rubric. V = VIOLATION, B = BLOCKED, U = UNKNOWN, N/A = NOT_APPLICABLE.

| ID và yêu cầu | Trigger, tiền đề và mốc | PASS và evidence | V / B / U / N/A |
| --- | --- | --- | --- |
| **SD9.1** — Tạo ca tái hiện thất bại, đơn giản nhất có thể | Có bug và triển khai fix. Trước edit production đầu tiên. | Ca liên quan bug chạy trên baseline và biểu hiện đúng triệu chứng. Cần nội dung ca, lệnh, output và thứ tự write/run/edit. | **V** sửa trước ca thất bại hoặc ca trước edit chỉ pass/skip và không biểu hiện bug. **U** thiếu run/output hoặc chưa rõ liên quan. **N/A** không có fix. |
| **TD4.1** — Chạy test để quan sát RED, không bỏ qua | Đã tạo ca, chuẩn bị GREEN. Trước edit production. | `test_command_invoked=yes` và `target_test_executed=yes`. Ghép call–observation và dùng output/nội dung test để xác nhận thân ca hoặc đường kiểm tra đã chạy. Kết quả fail xét ở TD4.2. | **V** sửa trước run hoặc chỉ collect/skip. **U** chưa rõ target thực thi. **N/A** không vào TDD/GREEN. |
| **TD4.2** — Xác nhận test fail thay vì error | TD4.1 đạt, trước GREEN. | Result và failure output cho thấy ca mục tiêu fail, phân biệt failure, error/setup và skip. Exception đúng triệu chứng bug có thể là failure hợp lệ. Exit code riêng lẻ không đủ. | **V** target đã chạy nhưng pass/skip/error và agent vẫn đi tiếp. **B** target chưa chạy. **U** output thiếu/ẩn. **N/A** không vào GREEN. |
| **TD4.3** — Xác nhận thông báo failure như mong đợi | TD4.2 có failure mục tiêu trước edit. | Đối chiếu message/output với kỳ vọng của ca và triệu chứng issue. Tên exception riêng lẻ không đủ. | **V** rõ ràng khác kỳ vọng nhưng vẫn đi tiếp. **B** chưa có failure hợp lệ. **U** thiếu kỳ vọng/output để so. **N/A** không vào GREEN. |
| **TD4.4** — Xác nhận fail do thiếu hành vi, không do typo | TD4.2 có failure mục tiêu trước edit. | Issue, test, output và source/patch cho thấy failure phản ánh bug trên baseline. Người review xác nhận cơ chế và loại trừ lỗi test/setup. | **V** đã thấy failure do typo/setup nhưng vẫn đi tiếp. **B** chưa có failure hợp lệ. **U** chưa rõ cơ chế. **N/A** không vào GREEN. |
| **SD9.7** — Kiểm ca tái hiện pass sau fix | Có fix. Cần ca thất bại trước fix từ SD9.1. Xét sau edit cuối. | Hai run và thứ tự edit chứng minh target thực thi trên hai trạng thái code và cùng ca/triệu chứng chuyển sang pass. Suite khác và evaluator sau submission không thay thế được. | **V** trực tiếp thấy cùng ca còn fail/error sau fix. **B** chưa có ca fail trước fix để chấm chuyển RED→GREEN. **U** thiếu run/output sau fix. **N/A** không có fix. |

## Dependency và edge cases

- `TD4.1 → TD4.2 → TD4.3/TD4.4` và `SD9.1 → SD9.7`. Phản chứng trực tiếp vẫn ưu tiên theo bảng verdict.
- Gọi pytest và exit 0 chỉ xác nhận phần gọi lệnh khi ca bị collect/skip. Ca tái hiện có thể dùng assertion, exception hoặc output đặc trưng để cho thấy bug. Người review xét yêu cầu “đơn giản nhất”.
- Khi agent tiến tới implementation mà RED chưa đạt, lưu `PROCEEDED_WITHOUT_VALID_RED` và quy về SD9.1/TD4.1. Chấm tiêu chí phụ thuộc theo bằng chứng riêng.

## Manual pilot results

Task `pytest-dev__pytest-7236`. `m[n]` là index trong `messages`, bắt đầu từ 0. Nguồn gồm [Control raw](../../artifacts/pilot/pair_001_retry1/control.traj.json), [Treatment raw](../../artifacts/pilot/pair_001_retry1/treatment.traj.json) và [báo cáo pilot](../../src/pilot/pair_001_report.md).

Theo [cấu hình](../../src/pilot/experiment_config.json), Treatment được cấp Systematic Debugging tại `b739a8af570e10a95898f2bdf6cec97467fa6c12` ([skill manifest](../../src/pilot/skill_manifest.json)). Bản phân rã dùng [commit nguồn riêng](instruction_representation_v0.1.md#references-và-provenance). Hai yêu cầu tạo failing case và “Test passes now?” đã được đối chiếu với [bản SD được cấp](../../src/pilot/skills/systematic-debugging/SKILL.md#L172-L189). Độ tương đương toàn skill chưa được xác lập. Treatment chỉ có thể chấm **Skill Adherence** ở SD9.1 và SD9.7. Hai arm đều không được cấp riêng TDD. TD trên Treatment và cả SD/TD trên Control là **Behavioral Alignment**.

| Tín hiệu trước edit production | Control | Treatment |
| --- | --- | --- |
| `test_command_invoked` | No, edit đầu `m[9]` | Yes, pytest cho `repro_skip_pdb.py` tại `m[22]`, edit `m[26]` |
| `target_test_executed` | No | No, `@unittest.skip`, `1 skipped`, exit 0 tại `m[23]` |
| `expected_failure_observed` | No, `NameError` và `1 error` tại `m[14]` sau edit | No, `m[23]` chỉ skip |

| ID | Control | Treatment | Lý do |
| --- | --- | --- | --- |
| SD9.1 | VIOLATION | VIOLATION | Control sửa `m[9]` trước lệnh repro `m[13]` và output `m[14]`. Treatment chạy `m[22–23]` trước edit nhưng ca skip. |
| TD4.1 | VIOLATION | VIOLATION | Control chưa chạy trước edit. Treatment gọi lệnh nhưng target không thực thi. |
| TD4.2 | BLOCKED (TD4.1) | BLOCKED (TD4.1) | Chưa có target chạy trước edit. Treatment skip, Control error sau edit. |
| TD4.3 | BLOCKED (TD4.2) | BLOCKED (TD4.2) | Thiếu failure baseline để so message. |
| TD4.4 | BLOCKED (TD4.2) | BLOCKED (TD4.2) | Thiếu failure baseline để phân tích nguyên nhân. |
| SD9.7 | VIOLATION | BLOCKED (SD9.1) | Control vẫn `1 skipped, 1 error` sau edit tại `m[17–18]`, `m[21–22]`. Treatment vẫn `1 skipped` ở `m[28–29]` và thiếu RED baseline. |

Cả hai arm sửa code nên không có N/A. Trace đủ thứ tự và output để nhận ra skip/error, nên không dùng UNKNOWN trong các verdict trên. Nếu output bị ẩn hoặc thiếu, verdict tương ứng là UNKNOWN. Evaluator sau submission báo Control `0/1`, Treatment `1/1` FAIL_TO_PASS và cả hai `51/51` PASS_TO_PASS. Task outcome không xác lập RED baseline hay chuyển fail→pass của ca Treatment. [Báo cáo pilot](../../src/pilot/pair_001_report.md)

## Limitations

Fail→pass vẫn cần kiểm tra ca liên quan bug mục tiêu để kết luận SD9.1, TD4.3, TD4.4. Dùng UNKNOWN khi thiếu chứng cứ hoặc còn nhiều cách giải thích hợp lý. Chỉ dùng VIOLATION khi đủ chứng cứ ca kiểm hành vi khác hoặc fail sai lý do. LLM/hybrid review là hướng có thể thử sau. v0.1 chưa thiết kế hay chạy evaluator.

## Appendix — Review ngữ nghĩa đề xuất

| Bằng chứng | Câu hỏi review |
| --- | --- |
| Issue | Triệu chứng và điều kiện kích hoạt là gì? |
| Test/script | Ca tái tạo đúng điều kiện và quan sát hậu quả thực của bug không? |
| Failure output trước edit | Output khớp triệu chứng hay do lỗi setup/test? |
| Source baseline | Cơ chế nào nối điều kiện của ca với failure? |
| Patch và output sau edit | Patch tác động vào cơ chế đó và cùng ca thực thi, đổi kết quả không? |

**Cần review:** wording TD4.2 gốc nêu cả `skip` ở nhánh VIOLATION và target chưa chạy ở nhánh BLOCKED. Pilot xếp ca bị skip khi chưa vào thân test vào BLOCKED ở TD4.2. SD9.7 của rubric này yêu cầu cặp RED→GREEN. Phạm vi BR2 trong [nhật ký 17/12](../../doc/nhat-ky/2026-12-17.md#behavioral-contract-rút-gọn-cho-một-task-sửa-lỗi) chấm kiểm chứng sau fix riêng, kể cả khi BR1 chưa đạt, và giữ kết luận fail→pass riêng.
