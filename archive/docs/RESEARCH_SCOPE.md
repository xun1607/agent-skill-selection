# RESEARCH SCOPE & PILOT PLAN

## 1. Bài toán nghiên cứu

**Working title:** Understanding the Behavioral Effects of Agent Skills on Coding Agents through Paired Trajectory Analysis.

**Tên tiếng Việt:** Nghiên cứu tác động của Agent Skills lên quá trình giải quyết tác vụ của coding agents thông qua phân tích cặp trajectory.

### 1.1. Động cơ nghiên cứu

Các benchmark về Agent Skills cho thấy việc cung cấp skill có thể giúp agent giải quyết task tốt hơn, không tạo ra cải thiện hoặc thậm chí làm giảm khả năng thành công.

Tuy nhiên, việc chỉ quan sát kết quả cuối cùng (PASS/FAIL), token usage và execution time không giải thích được:

- Agent thực sự sử dụng những instruction nào trong skill?
- Skill thay đổi cách agent giải quyết task như thế nào?
- Tại sao skill hữu ích trong trường hợp này nhưng lại gây hại trong trường hợp khác?
- Những giải thích dựa trên trajectory có thể được kiểm chứng bằng thực nghiệm hay không?

### 1.2. Mục tiêu nghiên cứu

**Nghiên cứu cách Agent Skills làm thay đổi quá trình giải quyết task của coding agents, xác định các cơ chế hành vi liên quan đến những thay đổi đó và kiểm chứng chúng bằng thực nghiệm.**

Phương pháp tiếp cận chính là **Differential Process Analysis under Controlled Skill Intervention**: so sánh quá trình giải quyết cùng một task trong hai điều kiện có skill và không có skill.

Dựa trên kết quả thực thi, mỗi cặp trajectory có thể thuộc một trong bốn nhóm:

| Outcome group  | No-skill | With-skill |
| -------------- | -------- | ---------- |
| Rescue         | FAIL     | PASS       |
| Regression     | PASS     | FAIL       |
| Unchanged-pass | PASS     | PASS       |
| Unchanged-fail | FAIL     | FAIL       |

Nghiên cứu không chỉ tập trung vào rescue và regression. Hai trajectory có cùng outcome vẫn có thể khác nhau đáng kể về cách tìm kiếm thông tin, hình thành giả thuyết, sửa code, kiểm tra lỗi và sử dụng tài nguyên.

Các nhóm trên là nhãn của từng cặp thực nghiệm, không mặc định là đặc tính cố định của một task hoặc skill.

## 2. Câu hỏi nghiên cứu

### RQ1 — Instruction Utilization

Khi được cung cấp một skill liên quan đến task, coding agent thực hiện, bỏ qua hoặc áp dụng sai những instruction nào?

Mục đích: hiểu agent thực sự sử dụng skill như thế nào, thay vì chỉ xác nhận skill đã được load vào context.

### RQ2 — Behavioral Mechanisms

Những thay đổi hành vi và tác động trung gian nào xuất hiện giữa trajectory có skill và không có skill? Chúng liên hệ như thế nào với rescue, regression và unchanged outcome?

Mục đích: giải thích sự khác biệt trong quá trình giải quyết task, không chỉ thống kê sự khác biệt về kết quả.

### RQ3 — Mechanism Validation

Khi thay đổi hoặc loại bỏ những instruction được cho là có ảnh hưởng, hành vi trung gian và kết quả giải quyết task có thay đổi theo giả thuyết hình thành từ trajectory hay không?

Mục đích: kiểm chứng những giải thích thu được từ phân tích trajectory bằng experiment có đối chứng.

**Ba RQ trên là định hướng nghiên cứu hiện tại, có thể được thu hẹp hoặc điều chỉnh sau pilot dựa trên observation thực tế.**

## 3. Đóng góp dự kiến

### 3.1. Đóng góp chính

- Nhận diện và mô tả các behavioral mechanisms liên quan đến việc cung cấp và sử dụng Agent Skills.
- Kiểm chứng một hoặc một số mechanism thông qua targeted intervention.

### 3.2. Phương pháp hỗ trợ

- Controlled paired evaluation.
- Evidence-based trajectory analysis.
- Instruction-level annotation.
- Functional state modeling.
- Differential process analysis.

### 3.3. Sản phẩm kỹ thuật hỗ trợ

Hệ thống chạy experiment, lưu trữ artifact, đọc và so sánh trajectory, hỗ trợ annotation và visualization.

**Hệ thống là phương tiện phục vụ nghiên cứu. Việc xây dựng một benchmark framework tổng quát hoặc một thuật toán phase classification mới không phải mục tiêu chính của đồ án.**

## 4. Cơ sở phương pháp từ các nghiên cứu liên quan

| Nghiên cứu / Repository          | Phương pháp đáng tham khảo                                                                            |
| -------------------------------- | ----------------------------------------------------------------------------------------------------- |
| AgentRx                          | Chuẩn hóa trajectory, invariant checking, evidence-based failure analysis, critical step localization |
| SkillBench Framework             | Paired evaluation, eval set, experiment configuration, artifact management                            |
| Anthropic Skills / skill-creator | Assertion-based grading, blind comparison, analyzer, iterative skill improvement                      |
| TrajDebug                        | Error lifecycle                                                                                       |
| AutoTraceGT                      | Grounded-theory coding trên trajectory                                                                |
| Failure as a Process             | Phân tích onset, lock-in và recovery                                                                  |

Các khảo sát repository hiện tại chủ yếu dựa trên việc đọc mã nguồn tĩnh, chưa xác nhận chất lượng thực nghiệm của từng phương pháp.

Đặc biệt, Anthropic skill-creator đã có hướng dẫn phân tích khác biệt giữa các execution, bao gồm instruction adherence, tool usage, lỗi và recovery.

Vì vậy, không coi việc so sánh hai trajectory hoặc phân tích failure nói chung là novelty.

**Novelty dự kiến:** Phân tích có hệ thống các behavioral mechanisms dưới controlled skill intervention và kiểm chứng những mechanism đó bằng thực nghiệm.

Novelty cần tiếp tục được xác minh thông qua literature review và kết quả pilot.

## 5. Phạm vi nghiên cứu

### 5.1. In scope

- Coding agents thực hiện software engineering tasks, ưu tiên bug fixing trong giai đoạn đầu.
- Task-relevant Agent Skills.
- Thực nghiệm có đối chứng giữa các điều kiện cung cấp skill.
- Phân tích trajectory, instruction utilization và behavioral differences.
- Nhận diện behavioral mechanisms.
- Targeted intervention để kiểm chứng hypothesis.
- Công cụ tối giản phục vụ experiment và trajectory analysis.

### 5.2. Out of scope

- Dynamic skill selection và skill recommendation.
- Multi-agent orchestration.
- Resource scheduling và optimization.
- Huấn luyện hoặc fine-tune LLM.
- Tự động tối ưu toàn bộ skill.
- Benchmark framework tổng quát.
- Phase classification phức tạp khi chưa có dữ liệu thực tế.
- Dashboard hoặc UI không phục vụ trực tiếp câu hỏi nghiên cứu.

### 5.3. Môi trường thực nghiệm có thể thay đổi

Agent, benchmark, model, skill và cách cung cấp skill được lựa chọn dựa trên mục tiêu thực nghiệm và nguồn lực hiện có.

SWE-bench và mini-SWE-agent là lựa chọn tạm thời cho pilot, không phải giới hạn cố định của toàn bộ nghiên cứu.

Sau pilot, có thể thay đổi môi trường thực nghiệm nếu phát hiện:

- Task quá phức tạp để quan sát mechanism.
- Trajectory không cung cấp đủ evidence.
- Chi phí thực nghiệm vượt quá khả năng.
- Skill hoặc agent không phù hợp với câu hỏi nghiên cứu.

Cần tách logic chạy experiment khỏi logic phân tích trajectory ở mức hợp lý để có thể thay đổi môi trường sau này.

**Không xây dựng thêm abstraction hoặc adapter framework phức tạp chỉ để chuẩn bị cho những khả năng chưa cần thiết.**

Phạm vi kết luận cuối cùng phải tương ứng với những môi trường đã thực nghiệm.

## 6. Thiết kế thực nghiệm

### 6.1. Controlled Paired Evaluation

Một experiment pair gồm hai lượt chạy:

- Condition A — No-skill: Agent giải task mà không được cung cấp skill đang nghiên cứu.
- Condition B — With-skill: Agent giải cùng task và được cung cấp skill.

Trong mỗi pair, giữ nguyên:

- Task và task instruction.
- Agent, model và version.
- Repository state và execution environment.
- Agent configuration và tool availability.
- Time, token và iteration budget.
- Evaluation procedure.

Biến độc lập chính là skill intervention.

Hai lượt chạy phải độc lập, không chia sẻ context hoặc file đã bị thay đổi trong quá trình thực thi.

### 6.2. Skill selection và injection

Pilot chỉ sử dụng một skill cụ thể.

Tiêu chí lựa chọn:

- Liên quan đến task.
- Instruction đủ rõ để quan sát trong trajectory.
- Không phụ thuộc quá nhiều vào công cụ riêng của một platform.
- Có thể tách hoặc thay đổi instruction để kiểm chứng sau này.
- Có nguồn gốc và version rõ ràng.

Pilot sử dụng fixed-skill injection: chủ động cung cấp nội dung skill cho agent, chưa nghiên cứu cơ chế tự động lựa chọn hoặc kích hoạt skill.

Cần lưu nội dung skill, nguồn, version, hash và evidence chứng minh skill thực sự được cung cấp trong lượt chạy.

Phân biệt ba vấn đề:

| Khái niệm         | Câu hỏi                                                        |
| ----------------- | -------------------------------------------------------------- |
| Skill provision   | Agent đã được cung cấp skill chưa?                             |
| Skill utilization | Agent có thực hiện hành vi tương ứng với instruction không?    |
| Skill utility     | Việc cung cấp skill có cải thiện kết quả hoặc hiệu suất không? |

**Skill được load không đồng nghĩa với skill được sử dụng. Hành vi phù hợp với instruction cũng chưa chứng minh hành vi đó do skill gây ra.**

### 6.3. Evaluation

Sử dụng evaluator độc lập với quá trình phân tích trajectory để xác định task outcome.

Trong pilot, sử dụng SWE-bench evaluator.

Metric chính:

- Task resolved.
- Tỷ lệ rescue, regression và unchanged.
- Net success-rate lift.
- Outcome change rate.

Metric bổ sung:

- Token usage.
- Execution time.
- Agent steps và tool calls.
- Test executions.
- Patch size.

Với N cặp thực nghiệm hợp lệ:

- Net success-rate lift = (Rescue − Regression) / N.
- Outcome change rate = (Rescue + Regression) / N.
- Conditional rescue rate = Rescue / Số pair có baseline FAIL.
- Conditional regression rate = Regression / Số pair có baseline PASS.

Cần phân biệt task failure, budget exhaustion, infrastructure failure và evaluator error.

Budget exhaustion có thể là một hệ quả của việc sử dụng skill. Không tự động loại bỏ nó như lỗi infrastructure.

### 6.4. Giới hạn của một paired experiment

LLM có tính stochastic. Hai lượt chạy cùng cấu hình vẫn có thể tạo ra trajectory và outcome khác nhau.

Vì vậy:

- Một pair chỉ cung cấp observation ban đầu.
- Không kết luận causal effect từ một pair.
- Giai đoạn kiểm chứng cần repeated runs.
- Có thể bổ sung no-skill vs no-skill comparison để quan sát mức độ biến động tự nhiên.

## 7. Phương pháp phân tích trajectory

### 7.1. Conceptual framework

Nghiên cứu tập trung vào chuỗi quan hệ giả định:

**Skill intervention → Instruction utilization → Behavioral change → Intermediate effect → Task outcome**

Ví dụ minh họa:

Một instruction yêu cầu tái hiện bug trước khi sửa có thể khiến agent chạy targeted test, giúp thu hẹp phạm vi tìm kiếm nguyên nhân, từ đó giảm việc chỉnh sửa code dựa trên suy đoán.

Đây là một mechanism hypothesis, chưa phải kết luận nghiên cứu.

### 7.2. Phân tích instruction utilization

Tách skill thành các instruction có ID ổn định.

Ví dụ:

| ID  | Instruction                      |
| --- | -------------------------------- |
| I01 | Reproduce the bug before editing |
| I02 | Investigate the root cause       |
| I03 | Form a testable hypothesis       |
| I04 | Implement a minimal fix          |
| I05 | Verify the fix                   |

Danh sách thực tế phải được xây dựng từ skill đã chọn.

Đọc cả baseline và with-skill trajectory để xác định các hành vi tương ứng với từng instruction.

Trạng thái annotation ban đầu:

- Observed: Có bằng chứng hành vi được thực hiện.
- Partially observed: Chỉ thực hiện một phần.
- Contradicted: Có bằng chứng hành vi đi ngược instruction.
- Not observed: Không quan sát thấy hành vi.
- Not applicable: Instruction không phù hợp với tình huống.
- Unclear: Không đủ evidence để kết luận.

Mỗi annotation cần liên kết đến step ID và evidence cụ thể.

Không sử dụng việc agent tự tuyên bố đã làm một hành động làm bằng chứng duy nhất nếu có thể kiểm tra tool call, observation hoặc code diff.

### 7.3. Functional state / Phase modeling

Phase là functional state được suy luận từ trajectory, phản ánh chức năng của hành vi và trạng thái giải quyết vấn đề tại một thời điểm.

Các phase ứng viên:

| Phase                            | Chức năng                                       |
| -------------------------------- | ----------------------------------------------- |
| Task understanding               | Hiểu yêu cầu                                    |
| Exploration                      | Thu thập thông tin và tìm kiếm source code      |
| Reproduction                     | Tái hiện lỗi                                    |
| Diagnosis / Hypothesis formation | Xác định nguyên nhân hoặc hình thành giả thuyết |
| Implementation                   | Chỉnh sửa code                                  |
| Verification                     | Kiểm tra tính đúng đắn                          |
| Finalization                     | Kết thúc và submit patch                        |

Retry, recovery hoặc stuck có thể được ghi nhận như behavioral context bổ sung.

Agent có thể lặp phase, quay lại phase trước, bỏ qua phase hoặc thực hiện nhiều chức năng trong cùng một đoạn trajectory.

**Phase không phải workflow tuyến tính bắt buộc và không đồng nhất với tool call.**

Ví dụ, cùng một hành động chạy test:

- Trước khi sửa code có thể mang chức năng Reproduction.
- Sau khi sửa code có thể mang chức năng Verification.
- Sau khi phát hiện lỗi mới có thể nằm trong Recovery context.

Trong pilot, phase được gán thủ công. Danh sách phase chỉ là working taxonomy và sẽ được điều chỉnh sau khi quan sát dữ liệu.

### 7.4. Differential Process Analysis

So sánh hai trajectory dựa trên chức năng và nội dung hành vi, không đơn thuần ghép các step có cùng index.

Quan sát sự khác biệt về:

- Thông tin được thu thập.
- Cách hình thành và kiểm tra giả thuyết.
- Instruction-related behavior.
- Thứ tự và số lần thực hiện functional states.
- Quyết định chỉnh sửa code.
- Verification và recovery.
- Chi phí và kết quả.

Ưu tiên meaningful divergence: khác biệt có khả năng ảnh hưởng đến quá trình hoặc outcome.

Không mặc định step khác nhau đầu tiên là critical divergence.

Mỗi behavioral difference cần ghi:

- Baseline evidence.
- With-skill evidence.
- Instruction và phase liên quan, nếu có.
- Hệ quả quan sát được.
- Giải thích khả dĩ và alternative explanation.

### 7.5. Quy trình phân tích thủ công

1. Đọc task và skill.
2. Xác định các instruction có thể quan sát.
3. Đọc và annotation từng trajectory độc lập bằng cùng tiêu chí.
4. Gán functional states.
5. Đặt hai trajectory cạnh nhau và tìm meaningful differences.
6. Đối chiếu intermediate effects và outcome.
7. Hình thành câu hỏi và hypothesis từ observation.

Nếu khả thi, chưa xem outcome cuối cùng trong lúc annotation hành vi ban đầu để hạn chế hindsight bias.

### 7.6. Từ observation đến behavioral mechanism

Cần phân biệt:

| Mức độ                          | Ý nghĩa                                                                             |
| ------------------------------- | ----------------------------------------------------------------------------------- |
| Behavioral event                | Một hành vi được quan sát                                                           |
| Behavioral difference           | Sự khác biệt giữa hai trajectory                                                    |
| Behavioral pattern              | Khác biệt hoặc hành vi lặp lại qua nhiều run                                        |
| Mechanism hypothesis            | Giả thuyết giải thích vì sao hành vi đó có thể ảnh hưởng đến quá trình hoặc outcome |
| Empirically supported mechanism | Mechanism có thêm bằng chứng hỗ trợ từ thực nghiệm kiểm chứng                       |

Không coi một observation đơn lẻ là behavioral pattern đã được xác nhận.

## 8. Intervention Validation

Sau khi hình thành một mechanism hypothesis, thiết kế experiment để kiểm tra nó.

Ví dụ các condition có thể sử dụng:

- A: No-skill.
- B: Full skill.
- C: Full skill nhưng bỏ instruction đang nghiên cứu.
- D: Chỉ bổ sung instruction đang nghiên cứu.

Không bắt buộc sử dụng tất cả condition.

Experiment cần kiểm tra:

1. Intervention có làm thay đổi hành vi được dự đoán không?
2. Intermediate effect có thay đổi không?
3. Outcome hoặc efficiency có thay đổi không?
4. Kết quả có nhất quán qua các lần chạy không?

Hypothesis phải có khả năng bị bác bỏ bằng dữ liệu.

Cần định nghĩa metric, expected effect và điều kiện không ủng hộ hypothesis trước khi chạy experiment kiểm chứng.

## 9. Yêu cầu đối với hệ thống hỗ trợ nghiên cứu

### 9.1. Artifact

Mỗi experiment cần lưu được:

- Experiment configuration.
- Task ID và environment.
- Skill snapshot và injection evidence.
- Raw trajectory.
- Patch hoặc trạng thái không tạo được patch.
- Evaluation result và termination reason.
- Instruction annotations.
- Phase annotations.
- Behavioral differences và research notes.

Ưu tiên sử dụng schema và cấu trúc lưu trữ đã có trong repository.

Không dùng LLM-generated summary để thay thế raw trajectory.

### 9.2. UI

UI chỉ cần phục vụ các hoạt động nghiên cứu:

- Xem hai trajectory thuộc cùng một experiment pair.
- Xem outcome và execution metrics.
- Hiển thị functional state timeline.
- Highlight behavioral differences.
- Truy cập raw evidence liên quan.

Trong pilot, có thể import dữ liệu đã chạy và annotation thủ công.

Không yêu cầu hoàn thiện chức năng launch experiment, live monitoring hoặc dashboard tổng quát.

---

# 10. PILOT EXPERIMENT — Deadline: Tối thứ Năm, 03/12/2026

## 10.1. Mục tiêu thực sự của pilot

**Pilot nhằm kiểm tra tính khả thi và giá trị nghiên cứu của việc phân tích paired trajectories dưới skill intervention.**

Cụ thể, cần xác nhận rằng:

- Có thể tạo được một experiment đối chứng hợp lệ.
- Có đủ trajectory evidence để quan sát instruction-related behavior.
- Có thể nhận diện được những khác biệt hành vi đáng nghiên cứu.
- Những observation đó có thể dẫn tới một câu hỏi nghiên cứu cụ thể và một hypothesis kiểm chứng được.

Pilot không nhằm chứng minh skill có hiệu quả, hoàn thiện phase taxonomy hoặc trả lời toàn bộ ba RQ.

**Kết quả quan trọng nhất của pilot là một observation có giá trị nghiên cứu, được hỗ trợ bởi dữ liệu thật và có thể phát triển thành experiment tiếp theo.**

## 10.2. Experimental settings

| Thành phần              | Lựa chọn tạm thời                                  |
| ----------------------- | -------------------------------------------------- |
| Benchmark               | SWE-bench                                          |
| Agent                   | mini-SWE-agent                                     |
| Model                   | Ưu tiên model đã chạy ổn định trong repository     |
| Skill                   | Một debugging skill, cần chốt sau khi đọc nội dung |
| Task pool               | 3–5 SWE-bench instances khả thi                    |
| Conditions              | No-skill và fixed-skill                            |
| Analysis                | Manual annotation                                  |
| Outcome evaluator       | SWE-bench evaluator                                |
| Minimum experiment size | Một cặp trajectory hoàn chỉnh                      |

Không bắt buộc chạy hết tất cả 3–5 instances trước deadline.

## 10.3. Deliverable checklist

- [ ] **Một skill cụ thể và lý do chọn.**

  Hoàn thành khi có SKILL.md, nguồn, version, lý do phù hợp và các instruction có thể quan sát.

- [ ] **3–5 SWE-bench instances mà mini-SWE-agent chạy được tương đối ổn.**

  Hoàn thành khi có instance ID, lý do chọn và evidence về tính khả thi. Phân biệt task đã chạy xác nhận với task mới là ứng viên.

- [ ] **Ít nhất một cặp baseline/skill trajectory hoàn chỉnh.**

  Hoàn thành khi có hai run hợp lệ, configuration, injection evidence, raw trajectory và evaluation result.

- [ ] **Timeline phase của cả hai trajectory.**

  Hoàn thành khi các phase được gán thủ công và liên kết với step ID thật.

- [ ] **Ba behavioral differences do researcher tự quan sát.**

  Hoàn thành khi mỗi difference có evidence từ cả hai trajectory và mô tả rõ sự khác biệt. Không yêu cầu chứng minh causal mechanism.

- [ ] **Một RQ cụ thể sinh ra từ observation.**

  Hoàn thành khi câu hỏi liên quan trực tiếp đến ít nhất một behavioral difference đã quan sát.

- [ ] **Một falsifiable hypothesis.**

  Hoàn thành khi có dự đoán về hành vi hoặc outcome, intervention và điều kiện có thể bác bỏ giả thuyết.

- [ ] **Một experiment nhỏ dự kiến chạy tuần sau.**

  Hoàn thành khi có conditions, task, số lần chạy dự kiến, metrics và budget.

- [ ] **UI hoặc ảnh demo hiển thị cặp trajectory.**

  Hoàn thành khi có visualization sử dụng dữ liệu thực nghiệm thật, thể hiện hai timeline và các difference quan trọng.

## 10.4. Thứ tự triển khai

### P0 — Chuẩn bị experiment

- Audit runner và các artifact hiện có.
- Chọn skill và task pool.
- Xác nhận skill injection.
- Xác nhận khả năng lưu trajectory và chạy evaluator.

### P1 — Tạo dữ liệu thật

- Chọn một instance ưu tiên.
- Chạy baseline và with-skill.
- Kiểm tra tính hợp lệ của pair.
- Lưu đầy đủ artifact.

### P2 — Khám phá vấn đề nghiên cứu

- Researcher tự đọc hai trajectory.
- Gán phase thủ công.
- Ghi ba behavioral differences.
- Chọn observation đáng nghiên cứu nhất.
- Hình thành RQ và falsifiable hypothesis.
- Thiết kế experiment tiếp theo.

### P3 — Trình bày kết quả

- Sử dụng UI hiện tại hoặc static visualization.
- Hiển thị cặp trajectory và evidence.
- Tổng hợp research notes và kế hoạch tuần sau.

**Critical path: P0 → P1 → P2 → P3.**

Không ưu tiên phát triển UI hoặc mở rộng framework trước khi có dữ liệu thật.

## 10.5. Pilot success criteria

Pilot thành công nếu có thể trình bày:

1. Đây là skill và task tôi đã lựa chọn.
2. Đây là hai trajectory được tạo ra trong điều kiện đối chứng.
3. Đây là ba khác biệt hành vi tôi trực tiếp quan sát được.
4. Đây là một hiện tượng tôi muốn nghiên cứu sâu hơn.
5. Đây là hypothesis của tôi về hiện tượng đó.
6. Đây là experiment tôi sẽ thực hiện để kiểm tra hypothesis.

Pilot vẫn có giá trị nếu skill không cải thiện outcome hoặc nếu cả hai trajectory đều PASS/FAIL.

Nếu evidence chưa đủ để đưa ra một hypothesis có ý nghĩa, cần ghi nhận giới hạn đó thay vì tạo ra research finding giả.

## 11. Nguyên tắc triển khai dành cho Codex

- Đọc và đối chiếu tài liệu này với repository hiện tại.
- Tái sử dụng runner, evaluator, artifact schema và UI đã có.
- Chỉ triển khai những thay đổi cần thiết để hoàn thành pilot.
- Không refactor lớn hoặc xây dựng abstraction chưa cần thiết.
- Không tự động chạy hàng loạt benchmark tốn API.
- Không sử dụng mock data làm kết quả thực nghiệm.
- Có thể hỗ trợ parse, annotation, visualization và tìm evidence, nhưng không thay thế observation của researcher.
- Ghi rõ blocker, assumptions và những phần chưa được kiểm chứng.

Mỗi thay đổi kỹ thuật cần phục vụ ít nhất một deliverable cụ thể trong pilot checklist.

---

**Immediate goal: One valid experiment pair, real evidence, meaningful observations, and one testable hypothesis.**

**Long-term goal: Understand and experimentally investigate how Agent Skills influence the problem-solving behavior of coding agents.**
