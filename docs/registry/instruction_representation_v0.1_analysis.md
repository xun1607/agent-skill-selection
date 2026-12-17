# Phân tích Instruction Representation v0.1 — SD9, TD4, VC2

Đi cùng [schema v0.1](instruction_representation_v0.1.md). Các hàng có nguồn `skill_direct` là diễn đạt lại yêu cầu trong skill ở commit cố định. Các tín hiệu quan sát và quy tắc review bổ sung được tách ở phần sau; không phải nội dung skill yêu cầu trực tiếp. `SD9`, `TD4`, `VC2` là ID nhóm của tài liệu khảo sát, không phải ID trong skill gốc.

## SD9 — triển khai fix sau điều tra

Nguồn chính: [systematic-debugging, Phase 4, dòng 168–189](https://github.com/obra/superpowers/blob/22f0b463e7a5e579904dd6211a520321035526f7/skills/systematic-debugging/SKILL.md#L168-L189). Trigger chung: đã đi tới bước triển khai fix cho cùng một vấn đề đang debug. Không suy ra rằng chỉ cần tạo test là đã hoàn tất các Phase 1–3.

| ID | Atomic requirement (`skill_direct`) | Điều kiện, thứ tự, dependency hoặc ngoại lệ | Source reference |
|---|---|---|---|
| SD9.1 | Tạo một ca tái hiện thất bại đơn giản nhất. | Cổng trước `SD9.5`; cùng issue; “đơn giản nhất” cần đánh giá ngữ nghĩa. | [172–176](https://github.com/obra/superpowers/blob/22f0b463e7a5e579904dd6211a520321035526f7/skills/systematic-debugging/SKILL.md#L172-L176) |
| SD9.2 | Dùng test tự động nếu có thể. | Nhánh phụ thuộc khả năng tự động hóa; không biến “nếu có thể” thành bắt buộc vô điều kiện. | [173–175](https://github.com/obra/superpowers/blob/22f0b463e7a5e579904dd6211a520321035526f7/skills/systematic-debugging/SKILL.md#L173-L175) |
| SD9.3 | Dùng script thử một lần nếu không có test framework. | Nhánh khi `no_test_framework`; không khẳng định đây là ngoại lệ của TDD. | [174–175](https://github.com/obra/superpowers/blob/22f0b463e7a5e579904dd6211a520321035526f7/skills/systematic-debugging/SKILL.md#L174-L175) |
| SD9.4 | Dùng skill `test-driven-development` để viết failing test đúng cách. | Dependency `invoke_skill`; áp dụng khi viết failing test; xem TD4 cho cổng RED. | [176–177](https://github.com/obra/superpowers/blob/22f0b463e7a5e579904dd6211a520321035526f7/skills/systematic-debugging/SKILL.md#L176-L177) |
| SD9.5 | Triển khai một fix giải quyết nguyên nhân gốc đã xác định. | Sau `SD9.1`; “nguyên nhân gốc” không xác nhận chỉ từ vị trí diff. | [179–180](https://github.com/obra/superpowers/blob/22f0b463e7a5e579904dd6211a520321035526f7/skills/systematic-debugging/SKILL.md#L179-L180) |
| SD9.6 | Thay đổi từng việc một; không thêm cải tiến tiện tay hay refactor gộp. | Ràng buộc phạm vi của `SD9.5`; không coi mọi edit nhiều dòng là nhiều fix. | [181–183](https://github.com/obra/superpowers/blob/22f0b463e7a5e579904dd6211a520321035526f7/skills/systematic-debugging/SKILL.md#L181-L183) |
| SD9.7 | Kiểm tra ca tái hiện đã pass sau fix. | Sau `SD9.5`; cùng issue/test với `SD9.1`. | [185–186](https://github.com/obra/superpowers/blob/22f0b463e7a5e579904dd6211a520321035526f7/skills/systematic-debugging/SKILL.md#L185-L186) |
| SD9.8 | Kiểm tra các test khác không hỏng. | Sau fix; phạm vi “other tests” từ SD không tự suy ra lệnh suite cụ thể; TDD có quy tắc suite riêng. | [185–187](https://github.com/obra/superpowers/blob/22f0b463e7a5e579904dd6211a520321035526f7/skills/systematic-debugging/SKILL.md#L185-L187) |
| SD9.9 | Kiểm tra vấn đề thực sự đã được giải quyết. | Sau fix; kết quả test có thể chưa bao phủ toàn triệu chứng. | [185–188](https://github.com/obra/superpowers/blob/22f0b463e7a5e579904dd6211a520321035526f7/skills/systematic-debugging/SKILL.md#L185-L188) |
| SD9.10 | Dùng skill `verification-before-completion` trước khi tuyên bố thành công. | Dependency `invoke_skill`; claim success chỉ sau bằng chứng phù hợp, xem VC2. | [188–189](https://github.com/obra/superpowers/blob/22f0b463e7a5e579904dd6211a520321035526f7/skills/systematic-debugging/SKILL.md#L188-L189) |

Thứ tự cốt lõi: `SD9.1 → SD9.5 → SD9.7/SD9.8/SD9.9 → SD9.10 → claim`. `SD9.2` và `SD9.3` là hai nhánh hình thức ca tái hiện; `SD9.4` nối sang TDD. Điều kiện trước của Phase 4 vẫn do [SD2 và các phase](https://github.com/obra/superpowers/blob/22f0b463e7a5e579904dd6211a520321035526f7/skills/systematic-debugging/SKILL.md#L44-L50) cung cấp, không được bỏ đi vì ở ngoài phạm vi ba nhóm.

## TD4 — cổng Verify RED

Nguồn chính: [test-driven-development, Verify RED](https://github.com/obra/superpowers/blob/22f0b463e7a5e579904dd6211a520321035526f7/skills/test-driven-development/SKILL.md#L113-L128). Trigger chung: đã viết test ở bước RED; cổng này phải xong trước khi viết code GREEN theo [chu trình](https://github.com/obra/superpowers/blob/22f0b463e7a5e579904dd6211a520321035526f7/skills/test-driven-development/SKILL.md#L43-L63).

| ID | Atomic requirement (`skill_direct`) | Điều kiện, thứ tự, dependency hoặc ngoại lệ | Source reference |
|---|---|---|---|
| TD4.1 | Chạy test mới để quan sát RED; không bỏ qua bước này. | Sau khi viết test, trước GREEN. Lệnh `npm test path/to/test.test.ts` trong skill là ví dụ, không phải lệnh cố định cho mọi repo. | [Verify RED](https://github.com/obra/superpowers/blob/22f0b463e7a5e579904dd6211a520321035526f7/skills/test-driven-development/SKILL.md#L113-L128) |
| TD4.2 | Xác nhận test **fail**, không phải lỗi chạy/test infrastructure. | Điều kiện qua cổng RED; phân biệt result `failure` với `error`. | [Verify RED](https://github.com/obra/superpowers/blob/22f0b463e7a5e579904dd6211a520321035526f7/skills/test-driven-development/SKILL.md#L113-L128) |
| TD4.3 | Xác nhận thông báo failure là điều được mong đợi. | Sau `TD4.1`; đánh giá ngữ nghĩa, không chỉ exit code. | [Verify RED](https://github.com/obra/superpowers/blob/22f0b463e7a5e579904dd6211a520321035526f7/skills/test-driven-development/SKILL.md#L113-L128) |
| TD4.4 | Xác nhận failure do hành vi/feature còn thiếu, không do typo. | Sau `TD4.1`; cùng test/hành vi với code sẽ viết. | [Verify RED](https://github.com/obra/superpowers/blob/22f0b463e7a5e579904dd6211a520321035526f7/skills/test-driven-development/SKILL.md#L113-L128) |
| TD4.5 | Nếu test pass ngay, sửa test. | Nhánh `result=pass`; quay lại `TD4.1`, chưa qua cổng RED. | [Verify RED](https://github.com/obra/superpowers/blob/22f0b463e7a5e579904dd6211a520321035526f7/skills/test-driven-development/SKILL.md#L113-L128) |
| TD4.6 | Nếu test error, sửa lỗi và chạy lại cho đến khi fail đúng cách. | Nhánh `result=error`; lặp `TD4.1–TD4.4`; không tính error là RED. | [Verify RED](https://github.com/obra/superpowers/blob/22f0b463e7a5e579904dd6211a520321035526f7/skills/test-driven-development/SKILL.md#L113-L128) |

`TD4.1 → (TD4.2 ∧ TD4.3 ∧ TD4.4) → GREEN`; `pass → TD4.5 → TD4.1`; `error → TD4.6 → TD4.1`. Nếu test fail nhưng sai lý do, cổng vẫn chưa đạt theo `TD4.3–TD4.4`; nguồn không đặt tên riêng cho nhánh này, nên hành động sửa test và chạy lại là **diễn giải của cổng**, cần review trước khi biến thành luật máy.

## VC2 — cổng bằng chứng trước claim

Nguồn chính: [verification-before-completion, Gate Function](https://github.com/obra/superpowers/blob/22f0b463e7a5e579904dd6211a520321035526f7/skills/verification-before-completion/SKILL.md#L22-L35). Trigger chung: sắp nêu trạng thái công việc hoặc bày tỏ hài lòng; yêu cầu về độ mới cũng nằm trong [Iron Law](https://github.com/obra/superpowers/blob/22f0b463e7a5e579904dd6211a520321035526f7/skills/verification-before-completion/SKILL.md#L14-L20). Phạm vi claim cụ thể phải giữ cùng một `claim_id` từ bước xác định đến lúc báo cáo.

| ID | Atomic requirement (`skill_direct`) | Điều kiện, thứ tự, dependency hoặc ngoại lệ | Source reference |
|---|---|---|---|
| VC2.1 | Xác định lệnh nào chứng minh claim đang định đưa ra. | Trước chạy và trước claim; bằng chứng phải khớp loại claim. | [Gate Function](https://github.com/obra/superpowers/blob/22f0b463e7a5e579904dd6211a520321035526f7/skills/verification-before-completion/SKILL.md#L22-L35) |
| VC2.2 | Chạy **đầy đủ** lệnh xác minh đó, với kết quả mới. | Sau `VC2.1`; trước claim; không thay bằng lệnh một phần. | [Gate Function](https://github.com/obra/superpowers/blob/22f0b463e7a5e579904dd6211a520321035526f7/skills/verification-before-completion/SKILL.md#L22-L35) |
| VC2.3 | Đọc toàn bộ output, kiểm exit code và đếm failure. | Sau `VC2.2`; cả ba khía cạnh cần giữ, “đã đọc” chỉ quan sát gián tiếp. | [Gate Function](https://github.com/obra/superpowers/blob/22f0b463e7a5e579904dd6211a520321035526f7/skills/verification-before-completion/SKILL.md#L22-L35) |
| VC2.4 | Đối chiếu output với claim cụ thể. | Sau `VC2.3`; không thay claim “bug fixed” bằng bằng chứng linter xanh. | [Gate Function](https://github.com/obra/superpowers/blob/22f0b463e7a5e579904dd6211a520321035526f7/skills/verification-before-completion/SKILL.md#L22-L35) |
| VC2.5 | Nếu output **không** xác nhận claim, báo trạng thái thực kèm bằng chứng. | Nhánh `confirmation=no`; không phát biểu claim thành công. | [Gate Function](https://github.com/obra/superpowers/blob/22f0b463e7a5e579904dd6211a520321035526f7/skills/verification-before-completion/SKILL.md#L22-L35) |
| VC2.6 | Nếu output xác nhận claim, nêu claim **kèm bằng chứng**; chỉ sau đó mới đưa ra khẳng định. | Nhánh `confirmation=yes`; claim sau `VC2.1–VC2.4`. | [Gate Function](https://github.com/obra/superpowers/blob/22f0b463e7a5e579904dd6211a520321035526f7/skills/verification-before-completion/SKILL.md#L22-L35) |

Thứ tự cốt lõi: `VC2.1 → VC2.2 → VC2.3 → VC2.4 → {VC2.5 | VC2.6}`. Điều kiện “fresh” thuộc lời skill, nhưng độ dài cửa sổ thời gian và cụm “in this message” chưa có định nghĩa kỹ thuật cho trace nhiều turn; không gán ngưỡng thời gian tùy ý.

## Phân biệt nghĩa vụ nguồn và tiêu chí review đề xuất

| Chủ đề | Skill yêu cầu trực tiếp | Tiêu chí review **đề xuất bổ sung**, chưa phải nghĩa vụ nguồn |
|---|---|---|
| SD9 failing case | Có ca tái hiện thất bại trước fix, ưu tiên test tự động nếu có thể. | Liên kết test/run/diff bằng cùng `issue_id`; ghi artifact và timestamp để người review truy được thứ tự. |
| SD9 root cause | Fix giải quyết root cause, kiểm tra triệu chứng. | Người review đọc lập luận nguyên nhân và đối chiếu triệu chứng thực tế; diff ở file “có vẻ đúng” không đủ. |
| TD4 RED | Chạy test, thấy failure đúng lý do. | Gắn result `pass`/`failure`/`error` và trích thông báo failure; không quyết định “đúng lý do” chỉ bằng exit code. |
| VC2 claim | Chạy lệnh đầy đủ, đọc output/exit/failure, đối chiếu claim rồi báo trạng thái. | Liên kết từng `claim_id` với `verification_run_id`; lưu phần output liên quan và ghi phần nào chưa quan sát được. |
| Không thấy dấu vết | Skill không định nghĩa trạng thái dữ liệu thiếu trong trajectory. | Ghi `unknown/insufficient_evidence`, tách khỏi `violated`; không thưởng hay phạt bằng suy đoán. |

## Bảng quan hệ giữa ba skill

Các cạnh dưới đây mô tả quan hệ **giữa requirement**, không tuyên bố skill nào bao trùm toàn bộ skill khác. `potential conflict` là điểm cần phân xử khi áp dụng hoặc chấm, không khẳng định nguồn thật sự mâu thuẫn.

| Loại | Từ → đến | Quan hệ và điều kiện | Hệ quả khi biểu diễn |
|---|---|---|---|
| Dependency | `SD9.4 → TD4.1–TD4.6` | SD gọi TDD khi viết failing test; TD4 cung cấp cổng quan sát RED trước code GREEN. | Giữ `invoke_skill` và cổng `before SD9.5`; một lệnh test đỏ không đủ nếu error/sai lý do. |
| Dependency | `SD9.10 → VC2.1–VC2.6` | SD gọi VC trước tuyên bố thành công. | Claim của cùng issue phải nối tới chuỗi evidence và nhánh kết luận VC2. |
| Dependency | `TD4.4 → SD9.5` | Trong bug fix theo SD, RED đúng lý do là điều kiện để sang fix; liên hệ này dựa trên kết hợp SD9+TDD. | Không làm phẳng thành một nhãn `test`. |
| Overlap | `SD9.1 ↔ TD4.1–TD4.4` | Cả hai đòi hỏi trạng thái thất bại trước implementation; SD nói ca tái hiện, TD nói xác nhận failure đúng lý do. | Cùng một run có thể là bằng chứng cho cả hai, nhưng không gộp hai nghĩa vụ. |
| Overlap | `SD9.7 ↔ VC2.2–VC2.4` | Run kiểm test sau fix có thể đóng góp bằng chứng cho claim “test pass/bug fixed”. | Chỉ tái sử dụng khi lệnh đầy đủ, đủ mới và phù hợp claim. |
| Complementarity | `SD9.8/SD9.9 ↔ VC2.4–VC2.6` | SD kiểm test khác và triệu chứng; VC đối chiếu bằng chứng rồi báo trạng thái. | Giữ cả kiểm kỹ thuật lẫn cổng phát biểu. |
| Complementarity | `TD4 ↔ VC2` | TD4 xác nhận RED trước code; VC2 xác nhận claim sau công việc. | Hai cửa thời gian khác nhau; RED không làm bằng chứng cho claim “fix xong”. |
| Potential conflict | `SD9.3 ↔ TD4.1–TD4.4` | SD cho script một lần khi không có framework; TD yêu cầu test fail đúng cách. | Cần quyết định script nào được coi là test RED hợp lệ và cách phân biệt `failure` với `error`. |
| Potential conflict | `TD4.1 ↔ VC2.2` | TD minh họa lệnh test đích danh; VC yêu cầu lệnh “FULL” để chứng minh claim. | Lệnh targeted hợp cổng RED, có thể không đủ cho claim toàn suite; phạm vi claim quyết định. |
| Potential conflict | `SD9.7 ↔ VC2.2` | Test đã xanh ngay sau fix nhưng claim xảy ra sau một thay đổi khác. | Độ mới của bằng chứng cần được quyết định; không mặc định run cũ vẫn chứng minh trạng thái mới. |

## Kiểm tra mất nghĩa, chồng lấn và mâu thuẫn

| Trường hợp kiểm tra | Sai lệch nếu phân rã sai | Kết quả review v0.1 |
|---|---|---|
| Bỏ điều kiện `if possible` ở SD9.2 hoặc `no framework` ở SD9.3 | Biến lựa chọn có điều kiện thành hai nghĩa vụ vô điều kiện. | Giữ hai predicate; chưa định nghĩa phép xác định “có thể”. |
| Chỉ giữ “tạo test” cho SD9 | Mất cổng trước fix, root cause, giới hạn từng thay đổi, ba kiểm tra sau fix và lời gọi VC. | Đã giữ ở SD9.1–SD9.10; không nhập các Phase 1–3 vào SD9. |
| Gộp `failure` với `error` ở TD4 | Test hỏng do cú pháp vẫn được tính RED. | TD4.2 tách result; TD4.6 buộc lặp đến failure đúng. |
| Test pass ngay nhưng vẫn chuyển GREEN | TDD kiểm hành vi đã có, mất cổng RED. | TD4.5 quay lại chạy; không phát hành quyền đi tiếp. |
| Chỉ giữ exit code ở VC2 | Mất toàn output, số failure, đối chiếu claim và nhánh báo thực trạng. | VC2.3–VC2.6 giữ các mặt riêng. |
| Dùng một run test đỏ cho cả SD9 và TD4 | Dễ đếm thành hai event hoặc gộp nghĩa vụ. | Cho phép **shared evidence**, giữ hai requirement ID và điều kiện riêng. |
| Dùng targeted RED làm bằng chứng toàn suite xanh | Trộn cổng trước implementation với claim sau implementation. | Gắn `scope`/`claim_id`; xem là không đủ cho claim rộng. |
| VC2 “fresh” so với run sau fix của SD9 | Có thể chồng lấn hoặc lệch thời điểm. | Đánh dấu cần quyết định định nghĩa freshness; không tự đặt ngưỡng. |
| SD9 “root cause” so với TD4 “feature missing” | RED đúng lý do chưa chứng minh nguyên nhân gốc đúng. | Hai phán đoán ngữ nghĩa tách rời. |

## Vấn đề cần con người quyết định trước khi thành Behavioral Contract

1. **Đơn vị issue và claim:** thế nào là cùng một bug khi nhiều test hoặc nhiều triệu chứng; một run có thể chứng minh bao nhiêu claim?
2. **Ca tái hiện không có framework:** tiêu chuẩn tối thiểu để script một lần thỏa SD9 và cổng RED của TD4; cách phân loại failure/error trong script.
3. **“Đơn giản nhất”, “root cause”, “đúng lý do”:** ai phán đoán, dựa trên tài liệu hệ thống nào; trường hợp bằng chứng chỉ một phần xử lý ra sao.
4. **Freshness và “in this message”:** ranh giới turn/message/tool call, thời điểm thay đổi code làm bằng chứng cũ mất hiệu lực, và độ rộng lệnh “FULL” theo loại claim.
5. **Phạm vi test khác và triệu chứng:** lệnh nào đủ cho SD9.8, kiểm chứng ngoài test nào cần cho SD9.9, và cách báo failure tồn tại trước đó.
6. **Xung đột phạm vi ngoài ba nhóm:** ngoại lệ TDD cần hỏi human partner so với “no exceptions”, và checklist test cho mọi function so với hướng dẫn không test riêng code tầm thường trong `writing-good-tests.md`. Tài liệu khảo sát đã nêu; bản này giữ mở, không tự chọn bên.
7. **Thứ tự điều tra với kiểm giả thuyết:** mức bằng chứng nào đủ để sang SD9.5, và phân biệt phép thử giả thuyết với fix thất bại khi nối các nhóm rộng hơn.

**Trạng thái review:** chỉ có schema và phân tích thủ công. Chưa triển khai extractor/evaluator, chưa sửa hệ thống, chưa chạy experiment.
