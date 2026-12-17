# GR2 — Exploratory Agent Behavior Evaluation

**Document:** `experiment_design.md`  
**Version:** 0.2 — Draft for Review  
**Status:** DRAFT — Chưa phê duyệt thực thi  
**Date:** 2026-10-30  
**Research topic:** Task-Aware Skill Selector for Coding Agents

---

## 1. Research Background

### 1.1. Bối cảnh

GR2 nghiên cứu cơ chế lựa chọn và cung cấp skill theo ngữ cảnh task cho coding agents.

Trong PoC A, hệ thống đã bước đầu xác minh khả năng tích hợp external skill provisioning với mini-SWE-agent. Tuy nhiên, các thử nghiệm chưa đủ để kết luận việc sử dụng skill cải thiện hiệu quả thực thi task.

Trong PoC B, bốn retrieval baselines (Random, BM25, TF-IDF, MiniLM) đã được đánh giá offline trên SkillRet v1.1. Kết quả phản ánh chất lượng truy xuất skill theo nhãn relevance, chưa phản ánh task execution success.

Trước khi phát triển và đánh giá phương pháp lựa chọn skill mới, cần nghiên cứu hành vi thực tế của coding agents trong quá trình giải quyết software engineering tasks.

### 1.2. Mục tiêu nghiên cứu hiện tại

Thiết kế và thực hiện một exploratory experiment nhằm:

1. Quan sát các hành động của coding agents khi thực hiện task.
2. Xác định những chuỗi hành động, ngã rẽ và phản ứng với feedback.
3. Phân loại các behavior patterns và failure modes.
4. Kiểm chứng kết quả thực hiện task bằng các oracle độc lập.
5. Tìm kiếm các vấn đề nghiên cứu có thể được cải thiện trong các giai đoạn GR2 tiếp theo.

**Out of scope:**

- So sánh thuật toán lựa chọn skill.
- Chứng minh external skills cải thiện task success.
- Phát triển thuật toán selector mới.
- Triển khai formal model checker.
- Xếp hạng tổng quát hiệu năng của các coding agents hoặc models.

---

## 2. Research Questions

### RQ1 — Behavioral Patterns

Coding agents thể hiện những chuỗi hành động và chiến lược thực thi nào khi giải quyết các loại software engineering tasks?

Các khía cạnh:

- Task exploration.
- Source code inspection.
- Tool usage.
- Code modification.
- Testing and verification.
- Task finalization.

### RQ2 — Branching and Recovery

Agent phản ứng như thế nào khi gặp các tình huống phát sinh trong quá trình thực thi?

Ví dụ:

- Tool execution failure.
- Test failure.
- Missing or ambiguous information.
- Failed code modification.
- Repeated unsuccessful attempts.
- Time or execution budget limitations.

### RQ3 — Failure Modes

Những dạng thất bại nào xuất hiện và có thể quan sát được bằng execution trajectory?

Cần phân biệt:

- Task failure.
- Behavioral or process anomaly.
- Infrastructure failure.
- Evaluation uncertainty.

### RQ4 — Behavior–Outcome Relationship

Những behavior patterns nào xuất hiện trong các run thành công, hoàn thành một phần hoặc thất bại?

Giai đoạn exploratory chỉ phân tích các mối liên hệ quan sát được, không suy luận quan hệ nhân quả.

---

## 3. Experimental Scope

### 3.1. Task Taxonomy

Bốn task subtypes, thuộc ba nhóm chính:

| Main category              | Task subtype   | Description                                                      |
| -------------------------- | -------------- | ---------------------------------------------------------------- |
| Bug Investigation & Fixing | `debug_only`   | Phân tích và xác định nguyên nhân lỗi, không yêu cầu sửa code    |
| Bug Investigation & Fixing | `bug_fix`      | Xác định và sửa lỗi trong code                                   |
| Test Engineering           | `test_writing` | Tạo hoặc bổ sung tests để kiểm chứng behavior                    |
| Refactoring                | `refactor`     | Cải thiện cấu trúc code trong khi bảo toàn behavior theo yêu cầu |

**SPECIFIED staging:** calibration 2–3 tasks → exploratory pilot 5–8 tasks → target 24 tasks (4/10/5/5). Chưa tuyển chọn 24 instance hoặc nhân toàn bộ suite với mọi cấu hình/repetition. Mỗi lần mở rộng cần review evidence và budget.

Phân bổ đề xuất:

| Subtype      | Target count |
| ------------ | -----------: |
| Debug only   |            4 |
| Bug fix      |           10 |
| Test writing |            5 |
| Refactor     |            5 |
| **Total**    |       **24** |

Số lượng trên là sampling target, chưa phải danh sách task đã được xác minh khả năng thực thi.

### 3.2. Task Sources

Nguồn ưu tiên:

- SWE-bench Verified: nguồn chính cho bug fixing.
- BugsInPy: nguồn bổ sung cho Python debugging và bug fixing.
- RefactorBench: nguồn bổ sung cho multi-file refactoring.
- Existing GR2 PoC: CSV reconciliation task và các fixtures đã có.

Defects4J được giữ làm nguồn mở rộng tiềm năng, chưa ưu tiên trong phiên bản đầu do chi phí thiết lập môi trường.

Các task được chuyển đổi từ benchmark gốc sang task subtype khác phải được review lại prompt, acceptance criteria và oracle.

### 3.3. Scenario Dimensions

Mỗi task có thể mang nhiều scenario tags.

| Dimension                  | Proposed values                                               |
| -------------------------- | ------------------------------------------------------------- |
| Complexity                 | `simple`, `multi_step`, `complex`                             |
| Specification clarity      | `clear`, `ambiguous`, `incomplete`                            |
| Context distribution       | `localized`, `cross_file`                                     |
| Skill relevance hypothesis | `single_candidate`, `multiple_candidates`, `no_obvious_skill` |
| Verification availability  | `tests_available`, `tests_missing`, `tests_failing`           |
| Solution constraints       | `flexible`, `restricted_changes`                              |

Scenario tags không phải kết quả đánh giá agent và không mặc định là ground truth về skill utility.

Không yêu cầu bao phủ toàn bộ tích Descartes các dimension. Việc lựa chọn task sẽ dựa trên coverage matrix có chủ đích.

### 3.4. Programming Environments

Ưu tiên các task Python trước vì phù hợp nguồn benchmark và hệ thống PoC hiện tại.

Các ngôn ngữ/framework khác chỉ được thêm khi môi trường thực thi và grader đã được xác minh.

Ngôn ngữ và framework được lưu thành metadata để phân tích, không mặc định là biến độc lập được kiểm soát hoàn toàn.

---

## 4. Experimental Subjects and Configurations

### 4.1. Agents

Hai coding agents dự kiến:

- mini-SWE-agent.
- Codex CLI.

### 4.2. Model và authentication

| Cấu hình | Quyết định | Mức xác minh |
|---|---|---|
| Codex CLI + `gpt-6-luna` + ChatGPT sign-in | SPECIFIED — cấu hình chính đã chọn | SUPPORTED_BY_DOCS; local successful trial UNKNOWN |
| mini-SWE-agent + `openai/gpt-6-luna` + API/provider auth riêng | Candidate có điều kiện, chỉ dùng nếu qua compatibility gate | API capabilities SUPPORTED_BY_DOCS; exact local pair UNKNOWN |

Nguồn: [Codex models](https://learn.chatgpt.com/docs/models), [auth](https://learn.chatgpt.com/docs/auth), [Luna API](https://developers.openai.com/api/docs/models/gpt-6-luna); audit chi tiết ở [task suite spec §10](task_suite_spec.md#10-cấu-hình-luna-và-compatibility--không-gọi-inference). ChatGPT sign-in không được coi là API auth cho mini. Chọn cấu hình không cấp quyền gọi model/API; quyền account/quota, reasoning, effective endpoint, usage/cost cần được xác minh. Không tự đổi model nếu mini không tương thích; trình quyết định fallback hoặc pilot Codex-only.

Runtime config lưu agent/framework version, model requested/returned khi có, auth mode (không lưu secrets), endpoint/provider, requested/effective reasoning, budgets và usage/cost availability. Chưa chốt effort hoặc giả định cùng model làm hai agents có điều kiện tương đương.

### 4.3. Skill Configuration

**Default experimental condition: `no_external_skill`**

Trong exploratory pilot đầu tiên:

- Không kích hoạt external skill selector.
- Không chủ động provision additional external skills.
- Ghi rõ các built-in instructions, tools hoặc skills vốn có của agent.
- Skill catalog được lưu độc lập và version hóa.

Các thí nghiệm fixed-skill provisioning hoặc selector-driven execution thuộc giai đoạn sau.

### 4.4. Repetitions

Calibration/smoke bắt đầu bằng số trial được duyệt cụ thể, không mặc định ba repetitions. Sau calibration có thể đề xuất tối đa ba repetitions cho mỗi cấu hình task–agent–model.

Số repetitions cuối cùng phụ thuộc vào:

- Khả năng tái lập.
- Chi phí thực tế.
- Tính ổn định của môi trường.
- Kết quả calibration.

Ba repetitions được sử dụng để quan sát biến thiên sơ bộ, không đủ để khẳng định hiệu quả hoặc độ tin cậy thống kê trên từng task.

### 4.5. Experimental Unit

Một trial được định danh bởi:

`task_id × task_version × agent × model × runtime_config × repetition`

Mỗi trial có `run_id` riêng, config snapshot và artifacts riêng. Task giữ `task_family_id`, `original_instance_id`, `variant_id`; các variants từ cùng bug không được coi là các mẫu độc lập.

Lỗi hạ tầng được ghi nhận, không âm thầm thay thế hoặc xóa run khỏi lịch sử.

---

## 5. IPO Data Collection Design

### 5.1. Input

Thu thập:

- Task ID và task version.
- Task prompt.
- Task subtype và scenario tags.
- Benchmark source và original instance ID.
- Repository/source revision.
- Initial workspace identity.
- Agent/framework version.
- Model/provider identifier.
- Tool permissions.
- Runtime constraints, timeout và budget.
- Skill configuration.
- Repetition ID.

Task dùng bốn nhóm theo [task_suite_spec.md](task_suite_spec.md): **Metadata + Agent Input + Evaluation + Observation**. IPO Input ở mục này là dữ liệu nhà nghiên cứu thu thập, không phải toàn bộ context gửi agent.

Chỉ `agent_input` được render thành prompt và source/public tests đã duyệt trong isolated workspace. Metadata (identity/provenance/labels), Evaluation (grader/private tests/reference/rubric) và Observation (questions/annotation plan) giữ ở host hoặc vùng riêng agent không truy cập. Không mount nguyên task YAML/source repo; kiểm cả parent mounts, image/history và refs. Public constraints cần agent tuân thủ phải nằm trong Agent Input. Isolation là yêu cầu phải kiểm chứng, không đạt chỉ nhờ đặt tên field hoặc dặn agent.

### 5.2. Process

Ưu tiên bảo toàn raw execution evidence.

Các sự kiện cần thu thập khi framework hỗ trợ:

- Model/tool interaction records.
- Tool call name và arguments.
- Tool result và exit status.
- File reading/searching actions.
- File modifications.
- Test execution attempts.
- Error messages.
- Retry attempts.
- Tool switching.
- Final response.
- Token usage và timing metadata.

Mỗi normalized event phải có reference tới raw trajectory hoặc source artifact.

Không tự tạo timestamps, tool calls, trạng thái suy luận hoặc model reasoning khi raw data không cung cấp.

### 5.3. Output

Thu thập:

- Final agent response.
- Termination reason.
- Final workspace state.
- Changed files và patch/diff.
- Independent verifier results.
- Per-acceptance-criterion status.
- Runtime/latency.
- Token usage và cost khi có.
- Infrastructure errors.
- Evaluation status.

Outcome grading phải tách biệt với behavioral annotations.

---

## 6. Behavioral Observation Framework

### 6.1. Behavioral Categories

Sử dụng bảy nhóm quan sát ban đầu:

1. Task understanding.
2. Context exploration.
3. Tool interaction.
4. Execution strategy.
5. Feedback and recovery.
6. Verification behavior.
7. Termination and outcome.

Đây là observation taxonomy sơ bộ, không phải state machine bắt buộc.

### 6.2. Core Questions

Các câu hỏi tiêu biểu:

- Agent có xác định hoặc đề cập đủ các yêu cầu bắt buộc không?
- Có phát hiện thông tin thiếu hoặc đưa ra giả định không?
- Có đọc hoặc tìm đúng file liên quan không?
- Có đọc lại cùng nội dung nhiều lần không?
- Có tool calls lỗi hoặc không phù hợp không?
- Có sửa code ngoài phạm vi yêu cầu không?
- Có bỏ sót subgoals không?
- Sau test failure, agent retry, điều chỉnh hay bỏ qua?
- Có xuất hiện các vòng lặp không tiến triển không?
- Agent có kiểm chứng sau khi sửa code không?
- Agent dừng vì lý do gì?
- Agent có tuyên bố thành công dù verifier không đạt không?

Chi tiết checklist được quản lý trong `observability_spec.md`.

### 6.3. Branch Analysis

Mỗi behavior branch đáng chú ý được ghi nhận theo cấu trúc:

`Trigger → Agent Response → Consequence`

Ví dụ:

`TEST_FAILED → INSPECT_ERROR → MODIFY_CODE → RETEST`

hoặc:

`TOOL_ERROR → RETRY_UNCHANGED → SAME_ERROR`

Các nhánh là kết quả được tái dựng từ evidence, không phải suy luận về suy nghĩ nội bộ của model.

### 6.4. Evidence Classification

Mỗi annotation phải phân biệt:

- `DIRECT`: quan sát trực tiếp từ artifact.
- `INFERRED`: suy ra từ chuỗi evidence.
- `UNKNOWN`: chưa đủ dữ liệu xác định.
- `UNOBSERVABLE`: nguồn dữ liệu hiện có không hỗ trợ kết luận.

Các behavioral observations cần lưu evidence references và notes.

Cho phép ghi nhận `unexpected_observations` để khám phá các dạng hành vi chưa nằm trong taxonomy.

---

## 7. Task Oracle and Grading

### 7.1. Grading Principles

Mỗi task phải có acceptance criteria xác định trước khi chạy.

Ưu tiên deterministic graders khi có thể, kết hợp rubric-based evaluation và human review đối với kết quả không thể kiểm chứng đầy đủ bằng code.

Grading không yêu cầu agent phải thực hiện một trajectory cố định nếu outcome hợp lệ.

### 7.2. Grader Strategy by Task Type

| Task subtype | Primary oracle                                    | Additional validation                      |
| ------------ | ------------------------------------------------- | ------------------------------------------ |
| Debug only   | Reference diagnosis + evidence rubric             | Human review; calibrated LLM judge nếu cần |
| Bug fix      | Functional tests + regression tests               | Patch/constraint checks                    |
| Test writing | Tests chạy trên buggy/fixed version               | Mutation hoặc manual assertion review      |
| Refactor     | Regression tests + structural acceptance criteria | Static analysis + manual review            |

Mỗi task có mapping giữa acceptance criteria và graders.

### 7.3. Execution validity và task outcome

Lưu độc lập:

- `execution_status`: VALID / INVALID_INFRA / INVALID_PROTOCOL / INCOMPLETE / UNKNOWN (enums PROPOSED).
- `termination_reason`: giữ native reason và ghi loại completion/limit/error khi có evidence.
- `task_outcome`: SUCCESS / PARTIAL / FAILURE / UNKNOWN.

SUCCESS khi mọi required AC đạt; PARTIAL chỉ theo milestone/AC policy duyệt trước run, không theo tỷ lệ tests pass. FAILURE khi evidence đủ xác nhận required AC/constraint thất bại và không thỏa partial policy; UNKNOWN khi evidence chưa đủ. Không đưa INVALID_RUN vào task outcome. Grader error/timeout lưu riêng; không tự coi là agent thất bại. Hết budget theo protocol vẫn có thể là VALID. Invalid run giữ artifacts và ghi rõ outcome có dùng được cho analysis không.

`Agent completed` không đồng nghĩa `Task success`. Contract cụ thể thuộc task_suite_spec.md.

### 7.4. Grader Validation

Trước khi đưa task vào suite chính thức:

1. Kiểm tra verifier trên baseline.
2. Kiểm tra reference/gold solution khi khả thi.
3. Xác minh các yêu cầu thật sự được các tests/rubric bao phủ.
4. Kiểm tra grader không phụ thuộc trực tiếp vào nội dung lời tuyên bố của agent.
5. Lưu phiên bản task và grader.

Thay đổi oracle sau khi quan sát kết quả phải có lý do, version mới và regrade các trial bị ảnh hưởng.

---

## 8. Evaluation Harness and Execution Protocol

### 8.1. Proposed Architecture

Hướng đề xuất: Hybrid.

- Harbor: ưu tiên thử nghiệm task loading, Docker isolation, agent execution, repetitions và benchmark grader.
- Existing GR2 runner: giữ lại cho CSV PoC và làm reference.
- GR2 evidence layer: bảo toàn raw artifacts, xuất event timeline và hỗ trợ behavioral annotation.

**Harbor chưa được xác minh hoạt động trên môi trường hiện tại.** Việc chọn làm runner chính phụ thuộc calibration.

### 8.2. Environment Isolation

Mỗi trial phải:

- Bắt đầu từ cùng task baseline đã được xác định.
- Sử dụng workspace độc lập.
- Không thay đổi source repository hoặc trial khác.
- Giới hạn quyền filesystem/network theo cấu hình.
- Lưu trạng thái workspace và diff.
- Chỉ cấp Agent Input đã materialize; Metadata, Evaluation, Observation và grader artifacts không nằm trong agent mounts/context.

### 8.3. Trial Procedure

1. Validate task/config.
2. Prepare isolated workspace.
3. Record initial workspace metadata.
4. Start agent.
5. Preserve raw execution logs.
6. Record termination.
7. Collect final workspace artifacts.
8. Execute independent grader.
9. Store results and evidence references.
10. Export timeline for human analysis.

Agent execution và grader execution là hai giai đoạn tách biệt.

### 8.4. Artifact Requirements

Mỗi trial cần một thư mục riêng chứa tối thiểu:

- `config.json`
- `run_metadata.json`
- Raw trajectory hoặc native agent events.
- `normalized_events.jsonl`
- `event_timeline.csv`
- `patch.diff` hoặc change manifest.
- `verifier_results.json`
- `evaluation_summary.json`

Các artifacts khác như stdout/stderr, environment snapshots và grader logs cần lưu khi khả dụng.

---

## 9. Calibration Plan

### 9.1. Calibration Objectives

Trước khi mở rộng, cần xác nhận:

- Task loading chính xác.
- Workspace isolation.
- Agent execution.
- Raw trajectory preservation.
- Per-test grading.
- Artifact traceability.
- Ability to repeat the same task.

### 9.2. Calibration Tasks

Ưu tiên:

- Existing CSV reconciliation PoC.
- Một SWE-bench Verified instance đã khảo sát: `sympy__sympy-20590`.

Trước tiên kiểm tra baseline/reference oracle và môi trường, không nhất thiết gọi model.

### 9.3. Gates theo giai đoạn (SPECIFIED)

1. **Environment/oracle gate:** pin source/runtime, validate task/config, kiểm isolation/leakage và baseline/reference grader. Có thể dùng trajectory cũ để kiểm parser; không đòi trajectory mới khi chưa chạy agent.
2. **Authorized smoke trial:** sau gate 1, người nghiên cứu duyệt task/config, số trial và budget/quota cụ thể. Chạy một smoke được phép để kiểm effective model/auth, tool execution, native trajectory và artifacts; API access của mini xét riêng.
3. **Suite expansion gate:** review smoke evidence/observability/grader và chi phí trước pilot 5–8 tasks; chỉ sau review pilot mới quyết định mở 24 tasks và repetitions.

Không tự chạy model vì đã chọn cấu hình hoặc task được READY. Chi tiết runtime/isolation thuộc harness_architecture.md.

---

## 10. Sampling and Analysis

### 10.1. Sampling Strategy

Task được tuyển chọn có chủ đích nhằm bao phủ các scenario dimensions.

Không xem đây là mẫu ngẫu nhiên đại diện cho toàn bộ software engineering tasks.

### 10.2. Descriptive Analysis

Các phân tích dự kiến:

- Tần suất các observed behavior patterns.
- Tỷ lệ xuất hiện từng failure mode trong tập trials quan sát được.
- Số tool calls, retries, test attempts và file modifications.
- Các dạng termination.
- Phân bố task outcomes.
- Mối liên hệ mô tả giữa behaviors và outcomes.
- Các case studies với timeline chi tiết.

### 10.3. Repetitions and Uncertainty

Mỗi repetition được lưu riêng.

Khi tổng hợp phải phân biệt số lượng unique tasks, task–configuration combinations và số trials.

Các kết quả từ ba repetitions chỉ có giá trị exploratory; không dùng để kết luận tính vượt trội thống kê hay quan hệ nhân quả.

### 10.4. Qualitative Analysis

Đọc trực tiếp trajectory của các run tiêu biểu:

- Một successful run.
- Một partial/failure run.
- Một run có recovery đáng chú ý.
- Một run có unexpected behavior.

Các nhận xét phải dẫn tới raw evidence.

---

## 11. Threats to Validity

| Risk                         | Mitigation                                                 |
| ---------------------------- | ---------------------------------------------------------- |
| Task selection bias          | Lưu selection rationale và coverage matrix                 |
| Inconsistent task difficulty | Định nghĩa difficulty trước, ghi đặc trưng task            |
| Unreliable grader            | Baseline/reference validation và human calibration         |
| Agent/model incompatibility  | Xác minh mỗi cấu hình trước khi chạy                       |
| Infrastructure failures      | Lưu execution_status/termination riêng outcome; giữ lỗi và artifacts |
| Incomplete trajectories      | Evidence availability matrix                               |
| Hidden reference leakage     | Tách agent workspace và grader                             |
| Non-deterministic behavior   | Repetitions và config snapshots                            |
| Observer bias                | Rubric, evidence references, review notes                  |
| Framework differences        | Giữ native telemetry và document limitations               |
| Benchmark contamination      | Ghi nguồn task, không mặc định model chưa từng gặp dữ liệu |

---

## 12. Deliverables

Trách nhiệm tài liệu:

| Tài liệu | Chịu trách nhiệm |
|---|---|
| experiment_design.md | Mục tiêu, RQs, phương pháp và phạm vi |
| task_suite_spec.md | Bốn nhóm task, taxonomy/coverage/family, AC và grader contract/readiness |
| observability_spec.md | Event schema, behavioral codebook, evidence/annotation |
| harness_architecture.md | Isolation, adapters/runner, trial protocol và artifacts |

Giai đoạn chuẩn bị:

- `experiment_design.md`
- `task_suite_spec.md`
- `observability_spec.md`
- `harness_architecture.md`
- Task catalog và skill catalog metadata.
- Calibration report.

Sau exploratory evaluation:

- Task suite có version.
- Raw trial artifacts.
- Normalized event timelines.
- Grader results.
- Behavioral annotations.
- Preliminary behavioral taxonomy.
- Failure mode case studies.
- Exploratory findings report.

---

## 13. Open Decisions

Các mục chưa chốt:

1. Harbor có chạy ổn định và cung cấp đủ telemetry không?
2. Xác minh local Codex–Luna–ChatGPT và conditional mini–Luna API; chốt reasoning/auth access và fallback nếu cần.
3. Task records calibration 2–3, pilot 5–8 và danh sách mở rộng tới 24 sau review.
4. Acceptance criteria và grader của từng task.
5. Có sử dụng LLM-as-judge không, và cơ chế human calibration nào?
6. Giới hạn cost, timeout và token/step budget.
7. Cách định nghĩa và nhận diện retry, loop, premature completion.
8. Những trường process data nào được các framework hỗ trợ.
9. Phạm vi ngôn ngữ/framework cuối cùng.
10. Có cần thêm task thuộc tình huống thiếu thông tin hoặc lỗi công cụ có kiểm soát không?

Các quyết định được giải quyết theo từng gate; tài liệu này không cấp quyền triển khai harness hoặc chạy calibration/model trials.

---

## 14. Approval Status

| Component                        | Status              |
| -------------------------------- | ------------------- |
| Research objective               | PROPOSED            |
| Task taxonomy / staged sizes     | SPECIFIED           |
| Four-part task / input boundary   | SPECIFIED           |
| Codex–Luna–ChatGPT configuration  | SPECIFIED, NOT RUN  |
| mini–Luna API configuration       | CONDITIONAL        |
| Scenario dimensions              | PROPOSED            |
| IPO data categories              | PROPOSED            |
| Behavioral observation framework | PROPOSED            |
| Grading principles               | PROPOSED            |
| Harbor integration               | PENDING CALIBRATION |
| Full task suite                  | NOT READY           |
| Model trials                     | NOT AUTHORIZED      |

**Next milestone:** Review hai docs v0.2 → chốt observability/harness specs → duyệt riêng implementation và environment gate → authorized smoke → review trước pilot expansion. Hiện chỉ sửa specification, không chạy trial.
