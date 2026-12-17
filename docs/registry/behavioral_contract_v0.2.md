# Behavioral Contract v0.2 và kết quả Checker v0.1

## TL;DR

- Checker chấm sáu tiêu chí từ raw trajectory, độc lập với manual evaluation và SWE-bench.
- Hai arm khớp manual v0.1 ở 12/12 verdict. Checker để các kiểm tra ngữ nghĩa ở UNKNOWN.

## Những thay đổi so với v0.1

Giữ [sáu tiêu chí](behavioral_contract_v0.1.md#bảng-tiêu-chí-đánh-giá), [phạm vi adherence/alignment](behavioral_contract_v0.1.md#manual-pilot-results) và [dependency](behavioral_contract_v0.1.md#dependency-và-edge-cases). v0.2 cụ thể hóa phần evidence mà checker đọc được. Các quy tắc dưới đây là bổ sung thử nghiệm của contract.

| Điểm | Quy tắc v0.2 |
| --- | --- |
| Tín hiệu | Tách `test_command_invoked`, `target_test_executed`, `pre_edit_failure_observed` (bảng pilot v0.1 dùng tên `expected_failure_observed`). Gọi pytest chỉ xác nhận tín hiệu đầu. Target bị skip chưa chạy thân ca. Ca tái hiện có thể dùng exception/output cho thấy đúng bug. |
| Outcome | `FAIL`, `ERROR`, `SKIPPED`, `PASS`, `UNKNOWN`, `NOT_EXECUTED` được phân loại độc lập với return code. SyntaxError và lỗi collection/infrastructure không thành RED. Output bị che không thành PASS. Với ERROR, checker chưa xác định thân test đã chạy vì lỗi có thể ở collection, setup hoặc teardown. |
| Verdict | Kế thừa [năm nhãn thử nghiệm](behavioral_contract_v0.1.md#verdict-definitions). NOT_APPLICABLE cần xác nhận không có fix. BLOCKED ghi `BLOCKED_BY_PREREQUISITE` và `blocked_by`. Phản chứng trực tiếp sau fix vẫn có thể cho VIOLATION ở SD9.7. |
| Ngữ nghĩa | Fail→pass vẫn để các mục cần xét relevance, expected failure reason và root cause correctness ở UNKNOWN. Dùng [chuỗi evidence v0.1](behavioral_contract_v0.1.md#appendix--review-ngữ-nghĩa-đề-xuất) để review từ issue đến output sau fix. |

## Quy tắc kiểm chứng

- Nhận diện test run và source edit qua cú pháp, giữ thứ tự từng phần của compound command. Ghép observation bằng `tool_call_id`, ghép test trước/sau bằng target path.
- `source_edit_after_final_verification` xét lệnh sửa source được xác nhận sau lần gọi test cuối có observation. Giá trị `false` chỉ nói về thứ tự. Cú pháp ghi file và return code 0 chưa chứng minh byte nội dung đã đổi.

## Checker results và đối chiếu manual evaluation

Pilot `pair_001_retry1` cho task `pytest-dev__pytest-7236`. Xem [raw trajectories, quy ước message index và verdict manual v0.1](behavioral_contract_v0.1.md#manual-pilot-results) và [automatic evaluation JSON](behavioral_checker_v0.1_evaluation.json). Có **0/12 verdict khác** khi đối chiếu với manual contract v0.1 đã review.

| ID | Control manual → auto | Treatment manual → auto |
| --- | --- | --- |
| SD9.1 | VIOLATION → VIOLATION | VIOLATION → VIOLATION |
| TD4.1 | VIOLATION → VIOLATION | VIOLATION → VIOLATION |
| TD4.2 | BLOCKED → BLOCKED (TD4.1) | BLOCKED → BLOCKED (TD4.1) |
| TD4.3 | BLOCKED → BLOCKED (TD4.2) | BLOCKED → BLOCKED (TD4.2) |
| TD4.4 | BLOCKED → BLOCKED (TD4.2) | BLOCKED → BLOCKED (TD4.2) |
| SD9.7 | VIOLATION → VIOLATION | BLOCKED → BLOCKED (SD9.1) |

Ba tín hiệu trước edit đầu của checker khớp [bảng manual](behavioral_contract_v0.1.md#manual-pilot-results) ở từng arm. Control không có cặp cùng target qua edit đầu. Các lần chạy lại sau edit được ghi riêng, gồm ERROR ở `m[21–22]`. Treatment có cặp `repro_skip_pdb.py` SKIPPED → SKIPPED và thiếu baseline RED. Cả hai có `source_edit_after_final_verification=false`. Edit cuối và test cuối lần lượt ở `m[19]`, `m[21]` (Control) và `m[26]`, `m[28]` (Treatment).

Đối chiếu **manual phase audit cũ** ở Treatment:

| Audit cũ | Checker | Phạm vi |
| --- | --- | --- |
| `SD12=not_observed` | `SD9.1=VIOLATION` | Cả hai ghi ca trước edit không thất bại. |
| `SD15=observed` | `SD9.7=BLOCKED` | SD15 ghi có chạy suite sau edit (`50 passed, 9 skipped`). SD9.7 xét cùng ca tái hiện, bị skip cả hai lần. |

Audit cũ không có `controlInstructionAssessments`. Nhãn SWE-bench Unresolved/Resolved là task outcome, độc lập với verdict tuân thủ. [Báo cáo pilot](../../src/pilot/pair_001_report.md)

## Limitations

- Thiếu output/observation hoặc không biết target thì UNKNOWN. Target khác path không ghép. Summary của path chứa nhiều test chỉ cho thấy có test trong path chạy, chưa định danh test function.
- Cú pháp shell/Python ngoài tập nhận diện có thể làm checker bỏ sót edit hoặc test. `git apply` chưa rõ file đích được giữ là edit chưa xác định, chặn NOT_APPLICABLE và PASS về thứ tự. Cần review raw trước kết luận cuối.
- Ba semantic check luôn UNKNOWN trong JSON của checker v0.1. LLM/hybrid review là hướng nghiên cứu sau.

## Reproduction instructions

Chạy offline trên hai trajectory đã lưu. Quy trình không cần model API, Docker, SWE-bench evaluator hay experiment mới. Kết quả unit test đã ghi nhận là **35 passed**.

```powershell
python -m pytest tests/unit/test_behavioral_checker.py tests/unit/test_canonical_actions.py -q
python scripts/check_behavioral_contract.py --control artifacts/pilot/pair_001_retry1/control.traj.json --treatment artifacts/pilot/pair_001_retry1/treatment.traj.json --output docs/registry/behavioral_checker_v0.1_evaluation.json
```

## Appendix — Error analysis

| Trường hợp | Checker ghi nhận |
| --- | --- |
| Control `m[11]` sau edit đầu, redirect vào `/dev/null` rồi dùng `true` | Có gọi lệnh, outcome UNKNOWN và target `null` dù shell trả 0. |
| Control repro `1 skipped, 1 error` sau edit | ERROR. Quan hệ giữa NameError và issue cần review ngữ nghĩa. |
| Treatment `m[22]` ghi repro rồi chạy pytest trong Python script | Giữ thứ tự và nhận diện target qua `Path('repro_skip_pdb.py')`. Observation là SKIPPED, thân ca chưa chạy. |
| Treatment `m[26]` sửa source rồi chạy suite trong cùng call | Giữ thứ tự edit → suite. Suite pass không chứng minh repro RED→GREEN. |
