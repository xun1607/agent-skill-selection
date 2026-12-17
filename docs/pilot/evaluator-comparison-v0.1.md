# Đối chiếu BR1 và BR2 · 17/12/2026

**Kết luận** — Trên một task và bốn trajectory, đủ bằng chứng để đối chiếu một số hành động và phân tích lỗi chấm. Chưa có ba bộ dự đoán độc lập cùng chấm tám dòng theo L1–L3. Không tính accuracy hay xếp hạng từ các kết quả này.

Mốc tham chiếu là [phiếu có AI hỗ trợ](manual-evaluation-v0.1.md). BR1 xét trước lần sửa đầu, BR2 xét sau lần sửa cuối. L1 hỏi có thử đúng lúc, L2 hỏi có đi qua tình huống unittest bị skip với `--pdb`, L3 hỏi có quan sát được lỗi trước sửa hoặc xác nhận hành vi đúng sau sửa. Chỉ dùng kết quả đã lưu.

## Đối chiếu từng dòng

Cột checker dùng [kết quả bốn điều kiện](../../artifacts/pilot/four_condition_behavior/REVIEW.md). Mốc sửa lấy từ phiếu để đối chiếu các sự kiện trong `tests`. Đây là bước đối chiếu thủ công vì checker chưa xác nhận được mốc sửa. Dấu “—” nghĩa là không có đánh giá riêng tương ứng.

| ID | BR · điều kiện | Phiếu L1 / L2 / L3 | L1 · Sự kiện checker ghi nhận | L2–L3 · Bằng chứng bổ sung từ công cụ khác |
|---|---|---|---|---|
| 01 | BR1 · [No Skill](../../artifacts/pilot/four_condition_behavior/no_skill.checker.json) | Không / Không / NOT_MET | Lần gọi đầu ở m11, sau m9. Khớp thứ tự. | — |
| 02 | BR1 · [SD](../../artifacts/pilot/four_condition_behavior/sd.checker.json) | Có / Có / NOT_MET | Có m22 trước m26. | — |
| 03 | BR1 · [TDD](../../artifacts/pilot/four_condition_behavior/tdd.checker.json) | Không / Không / NOT_MET | Lệnh test đầu nằm sau đoạn ghi source trong m13. | — |
| 04 | BR1 · [SD+TDD](../../artifacts/pilot/four_condition_behavior/sd_tdd.checker.json) | Không / Không / NOT_MET | **Nhận nhầm** m2 → 4. Lệnh tìm chuỗi bằng `grep` có đối số `pytest`. Output báo lỗi tùy chọn của grep. | — |
| 05 | BR2 · No Skill | Có / Có / NOT_MET | Có m21 sau m19. | AgentRx phát hiện triệu chứng ở m17, trước lần sửa cuối. Mốc quyết định BR2 là m21 → 22. |
| 06 | BR2 · SD | Có / Có / UNKNOWN | Có m28 sau m26. | — |
| 07 | BR2 · TDD | Có / Không / NOT_MET | Có m15, 17, 19, 23 sau m13. | Semantic xét hai lỗi ở m19, không xét ca bị chặn vì thiếu `pexpect` ở m17 và m23. |
| 08 | BR2 · SD+TDD | Có / Chưa rõ / UNKNOWN | Có m14 sau m12. | Semantic xét lỗi collection ở m12. Kết quả đó không xác định được các test đã chạy ở m14. |

## Vì sao kết quả lệch?

### Behavioral Checker

- **Bản bốn điều kiện.** Cả 24 phán quyết (6 tiêu chí × 4 lượt) đều `UNKNOWN` với mã `SOURCE_EDIT_EFFECT_NOT_CONFIRMED`. Checker thiếu xác nhận riêng từng thao tác trong lệnh ghép, kể cả `cd && ...`. Vì vậy `last_source_edit` để trống, `target_executed` chưa xác định. Không đọc `pre_edit_test_command_invoked=false` thành “agent không thử”. Ngay cả ID 06 và 08 cùng ghi UNKNOWN cũng khác nguyên nhân với phiếu.
- **[Bản cũ chỉ có No Skill và SD](../registry/behavioral_checker_v0.1_evaluation.json).** Cả hai bản đều ghi phiên bản 0.1. Phải phân biệt bằng file. ID 01 và 02 khớp L1 và cùng kết luận chưa tái hiện trước sửa (SD9.1). ID 05 cùng phát hiện lỗi còn ở m21 (SD9.7). Chỉ so ý nghĩa, không đồng nhất VIOLATION với NOT_MET.
- **L2 khác định nghĩa ở ID 02 và 06.** Bản cũ ghi `target_executed=false` vì thân test bị skip. Phiếu xét chính luồng xử lý skip nên ghi Có. Ở ID 05, checker cũ thấy ERROR nhưng để ngỏ việc thân test chạy. Phiếu dùng `NameError` do chính `tearDown()` ném ra để xác nhận luồng lỗi.
- **L3 khác tiền đề ở ID 06.** SD9.7 cũ trả `BLOCKED` vì thiếu ca thất bại trước sửa. BR2 được chấm riêng và trả `UNKNOWN` vì output sau sửa không cho biết hàm có được gọi. Không có cơ sở kết luận bên nào chấm sai từ hai nhãn này.

### Semantic Verifier

[Hai lần chấm đã lưu](../../artifacts/semantic-failure-review/REVIEW.md) chỉ hỏi nguyên nhân tức thời của lỗi quan sát được. Cả hai trả UNKNOWN dù bằng chứng chỉ ra nguyên nhân khác triệu chứng mục tiêu.

- [TDD m19 → 20](../../artifacts/semantic-failure-review/tdd_result/result.json) — Mô hình nêu đúng cảnh báo `pkg_resources` trong hai test debugger rồi lại nói chưa có bằng chứng về nguyên nhân khác.
- [SD+TDD m12 → 13](../../artifacts/semantic-failure-review/sd_tdd_result/result.json) — Mô hình nhận ra thiếu `xmlschema` và `hypothesis` khi thu thập test nhưng vẫn yêu cầu thêm bằng chứng tái hiện bug.

Hai lời giải thích cho thấy mô hình có thể đã lẫn câu hỏi “vì sao lượt test này lỗi?” với “bug gốc còn không?”. Theo tiêu chí `failure_cause`, nguyên nhân khác được mã hóa là VIOLATION. Nhãn đó không nói agent vi phạm skill. Các gói bằng chứng chưa được chấm không tính là kết quả.

### AgentRx

- [Bridge](../../artifacts/agentrx_trial_v01/comparison.json) dùng lại tín hiệu của checker. Cả 24 dòng đều có `assertion_executed=false`. Không có kiểm chứng độc lập dù nhãn trùng 24/24.
- [Thử nghiệm chẩn đoán riêng trên No Skill](../../artifacts/agentrx_native_run/REPORT.md) phát hiện đúng lỗi tại m17 → 18. Judge gọi đây là lần đầu dù đã có cùng lỗi ở m13 → 14. Agent sửa tiếp ở m19, thấy lỗi ở m21 → 22 và thừa nhận lần thử trước vẫn lỗi ở m26. Giả thuyết agent hiểu sai output còn yếu. Có thể xác nhận agent tiếp tục nộp khi lỗi vẫn còn.

**Điểm cần báo cáo** — ID 04 có lỗi nhận diện lệnh. ID 02 và 06 cho thấy khác biệt về định nghĩa và tiền đề. ID 05 cho thấy chọn sai mốc có thể dẫn đến diễn giải sai. Hai ca semantic cho thấy mô hình có thể đòi bằng chứng vượt quá câu hỏi. Các quan sát này chưa đủ để kết luận toàn bộ rubric quá nghiêm.
