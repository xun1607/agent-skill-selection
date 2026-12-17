# Instruction Representation v0.1

## TL;DR

- Phân rã thủ công SD9, TD4, VC2 thành yêu cầu nguyên tử.
- Record giữ nguồn, trigger, thứ tự, dependency và evidence.

## Mục đích và phạm vi

Phân rã ba nhóm từ `D:\2026.1\GR\tuan-13\skill-behavior-analysis.md`. Tài liệu khảo sát giữ nguyên và dùng làm chỉ mục diễn giải. Skill là nguồn quy tắc. Schema ở đây là đề xuất để review. Phạm vi dừng ở mô hình biên tập thủ công, trước triển khai schema, extractor, evaluator hay experiment.

## Schema

| Trường | Kiểu đề xuất | Nghĩa |
|---|---|---|
| `id`, `parent_id` | string | ID nguyên tử và nhóm khảo sát gốc (`SD9`, `TD4`, `VC2`). |
| `origin` | `skill_direct` / `survey_interpretation` / `review_proposal` | Nguồn thẩm quyền của mệnh đề. `skill_direct` đòi hỏi `source_refs`; hai loại còn lại không được trình bày như lời skill. |
| `source_refs` | danh sách `{uri, lines, excerpt_key}` | File, commit và khoảng dòng đủ hẹp để truy lại mệnh đề. `excerpt_key` là mô tả ngắn, không phải bản sao toàn văn. |
| `actor`, `action`, `object` | string | Ai phải làm gì với đối tượng nào. `action` chứa động từ cụ thể, không phải nhãn taxonomy. |
| `modality`, `polarity` | enum | `required` / `recommended` / `conditional`; `do` / `do_not`. Khác với mức độ quan sát được. |
| `trigger`, `conditions`, `quantifier`, `scope` | cấu trúc/chuỗi | Khi nào áp dụng, điều kiện nhánh, “mỗi/toàn bộ/một”, và phạm vi bug/test/claim. |
| `temporal` | danh sách quan hệ `{type, target_id}` | `before`, `after`, `until`, `repeat_until`; giữ thứ tự từng cổng. |
| `branch` | `{predicate, on_true, on_false}` tùy chọn | Chuyển hướng khi kết quả RED hoặc bằng chứng không đạt. |
| `dependency` | danh sách `{kind, target, role}` | Skill hoặc requirement được gọi trong luồng; phân biệt `invoke_skill`, `precondition`, `evidence_for`. |
| `exception` | `{predicate, alternative, authority}` tùy chọn | Ngoại lệ được nguồn nêu. Nếu không có, ghi `none_stated`, không tự suy diễn miễn trừ. |
| `evidence_expected`, `observability` | danh sách + enum | Dấu vết có thể dùng khi review và mức `direct` / `partial` / `semantic`. Đây là mô tả quan sát, không tự động thành tiêu chí chấm. |
| `interpretation_notes`, `open_decisions` | danh sách | Phần cần phán đoán hoặc quyết định của con người; không lấp bằng giả định của extractor. |

Mỗi record phải có `origin`. Quan hệ `temporal` và `dependency` phải có ID hoặc skill đích. Nhánh phải có predicate. Các record của cùng bug hoặc claim phải có `scope` liên kết. Thiếu bằng chứng và không tuân thủ là hai trạng thái khác nhau. Schema không suy ra verdict.

## Nguyên tắc phân rã instruction

- Mỗi record biểu diễn một hành vi hoặc điều kiện kiểm tra được nêu riêng. Record có thể mang nhiều nhãn và liên kết bằng ID ổn định.
- Giữ cổng `before`, nhánh `if` và quan hệ claim–evidence bằng các trường schema.
- Giữ riêng lời skill, diễn giải khảo sát và đề xuất của researcher bằng `origin`. Các nguồn bối cảnh như `writing-good-tests.md` không bổ sung nghĩa vụ cho ba nhóm.

## Ví dụ minh họa

`SD9.1` thuộc `SD9` và yêu cầu tạo một ca tái hiện thất bại cho cùng issue trước `SD9.5`. Artifacts và failing run trong `evidence_expected` chỉ là gợi ý review. Xem record YAML ở Appendix.

## Open questions

Dùng `interpretation_notes` và `open_decisions` cho các điểm cần con người phán đoán hoặc quyết định. Bảng nguyên tử và quan hệ nằm trong [bảng phân tích](instruction_representation_v0.1_analysis.md).

## Appendix

### References và provenance

Nguồn skill pin tại commit `22f0b463e7a5e579904dd6211a520321035526f7`. `source_refs` trỏ tới skill tại commit này. Với TD và VC, dùng khoảng dòng trong khảo sát vì công cụ đọc web đã chuẩn hóa bản raw.

- [SD: systematic-debugging](https://github.com/obra/superpowers/blob/22f0b463e7a5e579904dd6211a520321035526f7/skills/systematic-debugging/SKILL.md)
- [TD: test-driven-development](https://github.com/obra/superpowers/blob/22f0b463e7a5e579904dd6211a520321035526f7/skills/test-driven-development/SKILL.md)
- [VC: verification-before-completion](https://github.com/obra/superpowers/blob/22f0b463e7a5e579904dd6211a520321035526f7/skills/verification-before-completion/SKILL.md)

### Record SD9.1

```yaml
version: "0.1"
id: SD9.1
parent_id: SD9
origin: skill_direct
source_refs:
  - uri: https://github.com/obra/superpowers/blob/22f0b463e7a5e579904dd6211a520321035526f7/skills/systematic-debugging/SKILL.md#L172-L177
    lines: [172, 177]
    excerpt_key: create_failing_case_before_fix
actor: agent
action: create
object: failing_reproduction_case
modality: required
polarity: do
trigger: implementing_fix_for_debugged_issue
conditions: []
quantifier: one_per_issue
scope: same_issue
temporal:
  - {type: before, target_id: SD9.5}
branch: null
dependency: []
exception: none_stated
evidence_expected: [reproduction_artifact, failing_run]
observability: partial
interpretation_notes: ["Một lần chạy đỏ chỉ là dấu vết đề xuất; SD yêu cầu ca tái hiện thất bại."]
open_decisions: []
```
