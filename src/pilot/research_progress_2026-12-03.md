# Báo cáo tiến độ nghiên cứu — 03/12/2026

## Tóm tắt dễ hiểu

Mục tiêu của nghiên cứu là xem skill **Systematic Debugging** có làm thay đổi cách coding agent tìm lỗi, sửa lỗi và kiểm tra bản sửa hay không. Kết quả task đúng hay sai vẫn quan trọng, nhưng riêng kết quả đó không cho biết agent đã làm việc như thế nào.

Hôm nay đã xây xong **lớp đọc và chuẩn hóa hành động** từ hai trajectory có sẵn của pilot `pytest-dev__pytest-7236`. Lớp này giúp truy lại từng lệnh và kết quả của nó. Đồng thời, đã thống nhất quy tắc gán sáu phase theo **mục đích hành động**. Chưa xây bộ tự động gán phase; chưa chạy thêm agent, Docker, model API hoặc SWE-bench experiment.

## 1. Tài liệu và phương pháp đã tham khảo

| Công trình | Họ làm gì? | Ta học được gì? |
| --- | --- | --- |
| [Process-Centric Analysis of Agentic Software Systems](https://arxiv.org/html/2512.02393) và [Graphectory](https://github.com/Intelligent-CAT-Lab/Graphectory) | Biến hành động của agent thành graph, rồi rút ra chuỗi giai đoạn làm việc. Paper chủ yếu dùng ba giai đoạn: tìm vị trí lỗi, sửa và kiểm tra. Repo hiện có thêm hỗ trợ mini-SWE-agent. | Cách giữ thứ tự hành động, xem agent quay lại bước cũ hay lặp việc. Ba nhãn của họ chưa đủ để thay trực tiếp cho sáu phase của đề tài. |
| [Interpreting Coding Agents Through Their Behavioral Trajectories](https://arxiv.org/html/2611.17440) và [trajectory-analyzer](https://github.com/SWE-rebench/trajectory-analyzer) | Ghép từng tool call với kết quả chạy, rồi phân loại bằng các luật cố định: tìm kiếm, đọc file, sửa file, chạy test... | Cách tạo một bản ghi cho mỗi tool call, giữ trường hợp không rõ, và lưu luật đã dùng để có thể kiểm tra lại. Loại hành động chưa cho biết mục đích hay phase. |

Các công trình trên là nguồn tham khảo phương pháp. [Parser của project](../skill_selection/trajectory/canonical.py) được viết mới; [codebook](canonical_action_codebook_v0.1.md) ghi nguồn và license.

## 2. Thiết kế pipeline hai lớp

`Trajectory gốc → Canonical Action → Semantic Phase`

- **Lớp 1 — Canonical Action:** ghi lại agent *đã gọi lệnh gì*, lệnh có những thao tác nào, observation nào trả về, và parser đã dựa vào luật nào. Đây là thông tin có thể truy về raw trajectory.
- **Lớp 2 — Semantic Phase:** đọc thêm lời agent và bối cảnh để đánh giá *agent muốn làm gì*: Investigation, Root cause analysis, Reproduction, Implementation, Verification hoặc Submission. Lớp này còn phân biệt mục đích, kết quả chạy, và việc giả thuyết nguyên nhân đã được kiểm chứng hay chưa.

Hiện mới hoàn thành lớp 1 và guideline cho lớp 2. Outcome của evaluator và gold patch không được dùng để nhận diện hành động hoặc suy ra phase.

## 3. Kết quả Canonical Action Parser v0.1

Parser hỗ trợ đúng format `mini-swe-agent-1.1` của pilot. Mỗi tool call có ID ổn định, vị trí message/lệnh/kết quả, danh sách thao tác theo thứ tự và bằng chứng phân loại. Một message chứa nhiều tool call vẫn được tách thành nhiều bản ghi. Message `exit` là một sự kiện kết thúc riêng.

| Kiểm tra | Control | Treatment |
| --- | ---: | ---: |
| Tool call được ghi nhận | 16/16 | 22/22 |
| Ghép đúng observation bằng `tool_call_id` | 16/16 | 22/22 |
| Thiếu / ghép mơ hồ / dùng lại observation | 0 / 0 / 0 | 0 / 0 / 0 |
| Event ID bị trùng | 0 | 0 |
| Tool call có nhiều thao tác đáng kể | 8 | 10 |
| Nhãn chính `UNKNOWN` | 0 | 0 |

Có ba lệnh Python của Treatment được gắn `OTHER_OPERATION`: parser biết lệnh đã được gọi, nhưng chưa nhận diện chắc mục đích của đoạn Python. Đây không phải là ba tool call bị mất. Có thể xem đủ **38 hàng** trong [bảng audit](../../artifacts/pilot/pair_001_retry1/canonical_v0.1/audit.md), hai [file JSON kết quả](../../artifacts/pilot/pair_001_retry1/canonical_v0.1/) và [cách chạy parser](canonical_action_codebook_v0.1.md#run-on-a-new-trajectory).

## 4. Quy tắc gán phase và phát hiện về RCA

[Semantic Phase Annotation Guideline v0.1](semantic_phase_annotation_guideline_v0.1.md) quy định phase theo **mục đích**, không suy ra chỉ từ tên lệnh. Ví dụ, chạy test trước khi sửa chưa chắc là Reproduction; một lần cố tái hiện lỗi trả về `1 skipped` vẫn có thể thuộc phase Reproduction, nhưng **chưa tái hiện được lỗi**. Một tool call có thể chứa cả sửa code và chạy test, tức nhiều phase theo thứ tự. Phase có thể lặp lại hoặc không xuất hiện.

Đã kiểm tra lại Treatment message `[14]` và `[18]`. Phần `content` ở cấp message trống, nhưng text tại `extra.response.choices[0].message.content` nêu rõ giả thuyết: cơ chế `--pdb` hoãn `tearDown` có thể ảnh hưởng đến nhánh test bị skip. Observation `[15]` cho thấy `unittest.TestCase.run()` trả về sớm khi skip; `[19]` và `[21]` cho thấy lịch sử code liên quan. Observation `[20]` báo `bad revision` dù mã thoát của cả lệnh là 0 do có pipe. Những dữ kiện này cho thấy agent **đã nêu và điều tra giả thuyết**, chưa đủ để kết luận giả thuyết đúng; lần chạy trước sửa tại `[22–23]` chỉ trả về `1 skipped`.

Vì vậy, nhãn RCA tại `[14, 18]` được giữ. [Manual annotation](annotations/pair_001_retry1.json) nay lưu riêng `phaseEvidence` và `hypothesisValidation = indeterminate`. Mục SD09 được sửa thành “đã quan sát thấy việc nêu giả thuyết”; mục SD10 về kiểm tra giả thuyết vẫn giữ nguyên. [Bản cũ và lịch sử sửa](annotations/CHANGELOG.md) được lưu lại; [pilot report](pair_001_report.md) cũng đã sửa dòng SD09 cho nhất quán.

## 5. Những giới hạn đã xác nhận

| Giới hạn | Bằng chứng trong pilot | Cách hiểu đúng |
| --- | --- | --- |
| Nhãn chính không kể hết một lệnh ghép | `treatment:22:0` và `treatment:26:0` đều có sửa file **và** chạy test. | Xem danh sách `contained_operations_ordered`, không chỉ `primary_operation`. |
| `MUTATE_FILE` không có nghĩa là sửa source | `control:13:0` tạo script dưới `/tmp`; `treatment:22:0` tạo script tái hiện lỗi. | Cần xem file đích và kết quả thực thi. |
| Python `inspect.getsource()` có thể bị gắn `OTHER_OPERATION` | `treatment:14:0` và `treatment:22:2` đọc phần nội bộ của `unittest`. | Parser v0.1 chưa hiểu đầy đủ Python inline. |
| `sed` lọc đầu ra Git có thể bị gắn `READ_FILE` | `treatment:14:2` và `treatment:18:0–2` dùng `git diff/show ... \| sed -n ...`. | Ở đây `sed` lọc dữ liệu từ pipe, không trực tiếp đọc file. |
| Canonical Action một mình chưa nhận diện được RCA | Giả thuyết ở raw message `[14, 18]`, không nằm trong JSON canonical. | Khi gán phase phải quay lại raw text theo message index. |

Một ca khác cần thận trọng là `control:11:0`: test output bị chuyển vào `/dev/null` và `|| true` có thể che lỗi. Mã thoát 0 của tool call không chứng minh test đã pass. Những giới hạn trên đã được ghi vào [validation report](canonical_action_validation_v0.1.md); chưa mở rộng parser hàng loạt.

## 6. Kiểm tra đã thực hiện

Chạy `python -m pytest tests/unit/test_canonical_actions.py tests/unit/test_pilot_experiments.py -q`: **12/12 test pass**. Test bao phủ ghép nhiều tool call, lệnh ghép, heredoc, observation thiếu hoặc mơ hồ, `1 skipped`, event kết thúc và đủ 38 tool call trong pilot. Hai đoạn bằng chứng RCA trích trong annotation cũng đã được đối chiếu khớp raw text. Các test này kiểm tra parser và dữ liệu hiện có; chúng **chưa** chứng minh nhãn semantic phase sau này sẽ đúng.

## 7. Việc tiếp theo

1. Chốt mẫu annotation ở mức **từng thao tác**, gồm vị trí raw, mục đích, bằng chứng, thao tác có thực sự chạy không, kết quả và trạng thái kiểm chứng giả thuyết.
2. Duyệt thủ công 38 tool call theo guideline, đặc biệt những lệnh ghép và ca chưa rõ; lưu phần sửa nhãn tách khỏi JSON canonical.
3. Có thêm một lượt đối chiếu nhãn giữa người gán hoặc một quy trình phân xử có ghi lại lý do, trước khi dùng nhãn làm dữ liệu đánh giá.
4. Khi bộ nhãn tham chiếu ổn định, mới thử bộ gán phase bằng luật rõ ràng và so với nhãn thủ công. Một cặp pilot hiện tại chỉ giúp kiểm tra pipeline và quan sát ban đầu, chưa đủ kết luận skill có hiệu quả chung.
