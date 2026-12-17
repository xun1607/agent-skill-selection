# GR2 — Task Suite Specification

**Version:** DRAFT v0.3 · **Date:** 2026-10-30 · **Execution approval:** NOT AUTHORIZED

Đặc tả task cho exploratory evaluation về hành vi/failure modes của coding agents. Không đánh giá skill selector, không tạo task suite thực thi hoặc grading ground truth mới trong tài liệu này.

## 1. Trách nhiệm, trạng thái và nguồn

| Tài liệu | Chịu trách nhiệm |
|---|---|
| [experiment_design.md](experiment_design.md) | Mục tiêu, RQs, phương pháp, phạm vi nghiên cứu |
| task_suite_spec.md | Task schema/taxonomy, sampling/coverage, family, acceptance criteria (AC), grader contract/readiness |
| [observability_spec.md](observability_spec.md) (DRAFT v0.1) | Event schema, behavioral codebook, annotation/evidence rules |
| harness_architecture.md (chưa có) | Isolation, adapters/runner, trial protocol, artifact collection |

Quyết định của người nghiên cứu: calibration 2–3 task → pilot 5–8 task → target 24 task; environment gate → authorized smoke → expansion gate; tách execution_status/task_outcome; thêm family/original/variant IDs. v0.3 làm rõ multi-label và tách design evidence khỏi trial evidence; không đổi phạm vi experiment_design.md v0.2 hoặc cấp quyền chạy thử nghiệm.

| Nhãn | Ý nghĩa |
|---|---|
| SPECIFIED | Người nghiên cứu đã yêu cầu/chốt; không đồng nghĩa đã implement |
| PROPOSED | Lựa chọn thiết kế trong draft, cần review |
| VERIFIED | Đã đối chiếu source/artifact cụ thể; luôn ghi scope, không suy thành runtime pass |
| UNKNOWN | Chưa có evidence đủ; YAML dùng null và nêu blocker |

Nguồn local: [calibration report](../poc/calibration-20261029/calibration_report.md), [Harbor pin](../poc/calibration-20261029/harbor-pin.json), [catalog audit](catalog-v1/provisioning_audit.md), [CSV task](../../benchmarks/skill_poc/task.md), [verifier](../../benchmarks/skill_poc/verifier/test_acceptance.py), [public tests](../../benchmarks/skill_poc/workspace/test_settlement.py), [PoC runner](../../scripts/agent_skill_poc.py), [mini adapter](../../scripts/run_mini_skill_poc.py), [PoC A results](../poc/POC_A_RESULTS.md). Repo HEAD đọc lúc soạn: `d3cfcea83585039dfd579065d37b516f0b1f8127`.

Không tuyển chọn/download 24 instance, chạy tests/E2E/model, cài dependencies hoặc sửa assertions/runner/selector. Các schema/adapter IDs bên dưới là contract đề xuất, chưa tồn tại như loader/validator thực thi. Đây không phải payload của registry `task-request` v1.0 hiện có; cần bridge rõ ràng nếu tích hợp sau này.

## 2. Task taxonomy (SPECIFIED) và phân loại (PROPOSED)

| Subtype | Kết quả bắt buộc của task | Quy tắc phân loại/giới hạn |
|---|---|---|
| debug_only | Chẩn đoán có bằng chứng, không giao nhiệm vụ sửa implementation | Chấm diagnosis/evidence; không bắt buộc có patch. Policy có cho tạo repro/scratch file không phải chốt riêng |
| bug_fix | Implementation sửa đúng behavior yêu cầu và không gây regression trong phạm vi oracle | Có thể thêm development tests; tests mới của agent không thay thế external oracle |
| test_writing | Test mới kiểm chứng behavior/bug được yêu cầu | Implementation được bảo vệ; kiểm discovery và fail-on-buggy/pass-on-fixed; không chấm bằng số file/test được tạo |
| refactor | Đạt thay đổi cấu trúc được yêu cầu và bảo toàn behavior đã quy định | Chỉ giữ behavior mà không làm refactor cũng không đạt; AST check một mình chưa đủ chứng minh preservation |

Mỗi task record có một subtype chính theo deliverable/AC. Hoạt động test trong bug_fix không tự biến task thành test_writing. Task pha nhiều mục tiêu phải ghi subgoals/AC hoặc tạo variant có prompt/oracle riêng; không âm thầm đổi subtype sau run.

## 3. Scenario dimensions và labeling rules (PROPOSED)

Scenario labels là metadata tùy chọn: một map giá trị và ghi chú rationale/evidence chung, chưa cần object riêng cho mỗi dimension. Giá trị chưa đủ căn cứ là null/UNKNOWN, không ép vào một allowed value. Label dựa trên task specification/baseline trước run, không dựa agent có giải được hay không.

| Dimension | Allowed values | Định nghĩa và rule |
|---|---|---|
| complexity | simple / multi_step / complex | simple: một mục tiêu hẹp; multi_step: có nhiều bước/subgoal phụ thuộc xác định được; complex: phải phối hợp nhiều ràng buộc/tương tác. Chọn một, giải thích căn cứ; không dùng số tool calls hay model success để gán |
| specification_clarity | array of unique labels: clear / ambiguous / incomplete | clear: đủ thông tin cho AC; ambiguous: có >=2 cách hiểu hợp lý ảnh hưởng output; incomplete: thiếu thông tin cần quyết định. Cho phép [ambiguous, incomplete]; clear không đi cùng hai nhãn còn lại. Không dùng single enum/string |
| context_distribution | localized / cross_file | localized: context bắt buộc tập trung trong một đơn vị code; cross_file: task cần đối chiếu quan hệ qua nhiều file/module. Chọn một; số file trong gold patch chỉ là một evidence, không phải ground truth mọi solution |
| skill_relevance_hypothesis | single_candidate / multiple_candidates / no_obvious_skill | Giả thuyết reviewer về catalog, kèm rationale/skill IDs nếu có. Không suy task khó => nhiều skill; no_obvious_skill không có nghĩa skill không thể hữu ích. Không dùng label này để provision trong pilot |
| verification_availability | tests_available / tests_missing / tests_failing | Phạm vi là tests agent được thấy. available: có test runnable đã xác nhận; missing: không có test usable cho behavior mục tiêu; failing: baseline execution thật thấy fail, có evidence. available+failing được phép; missing+failing không được phép trên cùng scope; ghi scope/coverage gaps |
| solution_constraints | flexible / restricted_changes | flexible: cho phép nhiều cách sửa trong workspace policy; restricted_changes: có constraint cụ thể về path/API/implementation. Chọn một; ghi constraint refs và cách kiểm, không dùng restrictions ngầm |

Visibility của hidden grader độc lập với tests_missing. Task cố ý ambiguous/incomplete vẫn phải có oracle chấp nhận các phản hồi hợp lệ, cách xử lý assumptions/clarification; chưa chốt thì NOT_RUNNABLE. Không tự làm prompt mơ hồ để tạo scenario coverage.

Kiểu dữ liệu: `metadata.scenarios.specification_clarity` là `null` (UNKNOWN) hoặc non-empty array, không trùng phần tử. Các tập hợp hợp lệ: `[clear]`, `[ambiguous]`, `[incomplete]`, `[ambiguous, incomplete]`; thứ tự không mang ý nghĩa. Reject chuỗi scalar, `[]`, nhãn lạ, duplicate và mọi tổ hợp `clear` với nhãn khác. `verification_availability` cũng dùng unique-label array/null vì cho phép `[tests_available, tests_failing]`; reject `tests_missing` đi cùng nhãn khác. Bốn dimension còn lại là single enum/null. Scenario labels có thể chưa gán trong exploratory pilot, không tạo thêm taxonomy để lấp UNKNOWN.

## 4. Sampling / coverage (SPECIFIED targets; PROPOSED phân bổ nhỏ)

| Subtype | Target unique task records | Calibration | Pilot lõi 5 | Nếu mở lên 8 |
|---|---:|---|---:|---:|
| debug_only | 4 | Optional nếu rubric đã validated | 1 | 2 |
| bug_fix | 10 | 2 candidate đã audit: CSV và SymPy; chưa enrolled | 2 | 3 |
| test_writing | 5 | Optional nếu differential grader sẵn sàng | 1 | 1 |
| refactor | 5 | Chưa chốt candidate | 1 | 2 |
| Total | 24 | 2–3, không bắt buộc đủ subtypes | 5 | 8 |

Đây là quota/template, không phải danh sách task được tự chọn. Nếu subtype chưa có oracle, chỉ chạy calibration phù hợp; pilot bị giảm coverage phải được duyệt và công khai, không gắn task sai subtype để đủ quota.

| Nguồn | Vai trò dự kiến | Readiness còn thiếu |
|---|---|---|
| SWE-bench Verified | Bug-fix chính; SymPy 20590 là calibration candidate trước đó | Pin dataset/task/image; load/grader control trên sandbox |
| BugsInPy | Python debugging/fixing bổ sung | Instance, buggy/fixed revision, environment và tests được chọn/chạy kiểm |
| RefactorBench | Multi-file refactoring | Task-level record, frozen workspace, structural + preservation oracle |
| Existing CSV PoC | Calibration/reference cho bug_fix | Environment isolation và fresh baseline/reference evidence; debug-only variant chưa có rubric |

Nguồn benchmark công khai tham chiếu: [SWE-bench schema](https://github.com/SWE-bench/SWE-bench/blob/main/docs/guides/datasets.md), [BugsInPy](https://github.com/soarsmu/BugsInPy), [RefactorBench](https://github.com/microsoft/RefactorBench). Đây là source discovery; chưa pin/enroll thêm task qua các link mutable này.

Coverage matrix khi tuyển chọn: một row/task với task/family/variant IDs, subtype, sáu dimension, source, language/framework, rationale và readiness. Báo cả count theo unique families, task variants và trials. Không bắt buộc tích Descartes; ưu tiên vài contrasts có ý nghĩa trên cùng cấu hình. Chưa đặt quota cụ thể cho từng scenario value.

Calibration/pilot có thể dùng lại một task version và lưu phase membership; không cộng thành hai unique tasks. Ghi calibration exposure; không gọi các task đã dùng phát triển oracle là held-out. Repetitions/variants cùng family không phải quan sát độc lập để phóng đại sample size. Không chạy cùng task-family variants trong cùng session/context được giữ lại.

## 5. Task = Metadata + Agent Input + Evaluation + Observation

Bốn nhóm top-level là **SPECIFIED**; field chi tiết là **PROPOSED**. Một YAML host-side đủ cho exploratory pilot; chưa cần registry mới, schema engine hoặc nhiều sidecar. Không đặt kết quả trial giả lập trong task definition.

| Nhóm | Nội dung tối thiểu | Agent được đọc? |
|---|---|---|
| `metadata` | schema_version, task_id/task_version, task_family_id, original_instance_id, variant_id, subtype; source/provenance, base_commit hoặc snapshot pin, readiness/blockers; scenario labels tùy chọn | Không |
| `agent_input` | prompt hoặc prompt_ref; workspace_files_ref cho source/public tests đã duyệt; output_contract/constraints công khai nếu prompt chưa nêu | Có, chỉ nội dung đã resolve/materialize |
| `evaluation` | grader_id/version, AC và mapping test/rubric IDs, reference/oracle refs, partial policy, readiness evidence | Không |
| `observation` | questions và evidence_to_collect cho nhà nghiên cứu; không áp behavioral taxonomy bắt buộc | Không |

`task_id` ổn định cho logical variant; `task_version` đổi khi prompt/baseline/AC/grader binding đổi. Variants cùng bug giữ chung `task_family_id`/`original_instance_id`, có `variant_id` riêng. Không tạo benchmark ID giả cho task local. Agent/model/auth/budget/repetition thuộc runtime config riêng, mặc định `no_external_skill`.

**Ranh giới dữ liệu:** harness đọc record trên host, chỉ render `agent_input` thành prompt và copy workspace được duyệt. Không gửi/mount toàn YAML, repo nguồn, Metadata, Evaluation hoặc Observation; không rò private refs qua environment variables, mount cha, image layers hoặc git history. Các `*_ref` là lookup trên host, không tự cấp quyền đọc path nguồn. Constraint agent cần biết phải công khai trong `agent_input`, không lấy ngầm từ Evaluation.

Public requirements có thể trùng AC; oracle/reference, private tests, scoring mapping và observation/annotation phải ẩn. Tool results/public test feedback thông thường vẫn được agent thấy theo protocol. Grader chạy riêng sau agent; logs/annotation lưu ngoài agent workspace. Đây là contract, chưa là isolation đã verified; [LocalEnvironment hiện tại](../../scripts/run_mini_skill_poc.py) không phải OS sandbox.

Chưa implement formal validator. Validation sau này kiểm bốn nhóm, required fields, pins/refs và boundary; không tự fetch, execute commands hoặc cài packages từ record. Grader resolve qua adapter được review.

### Acceptance criterion contract

```yaml
criterion_id: CSV-AC-01              # unique và ổn định trong task version
description: null                    # UNKNOWN cho draft; READY phải có nội dung được duyệt
required: true
verification_method: deterministic_tests
source_evidence: []                  # requirement nguồn, không phải kết quả trial
mapping:
  test_ids: []                       # exact IDs hoặc function locators ghi rõ loại
  test_id_kind: null                 # collected_node_id / function_locator / other_versioned_id
  grader_check_ids: []
  mapping_status: UNKNOWN
```

AC definition trong `evaluation.acceptance_criteria` chỉ lưu `source_evidence`: nguồn yêu cầu/constraint và provenance dùng để thiết kế criterion. Không đặt `result`, `evidence` hay `observed_evidence` vào task definition. Kết quả trial được lưu riêng, tham chiếu criterion/task/grader version:

```yaml
run_id: null                         # placeholder, không phải một trial đã chạy
task_id: null
task_version: null
grader_version: null
criterion_results:
  - criterion_id: CSV-AC-01
    result: NOT_EVALUATED            # PASS / FAIL / UNKNOWN / NOT_EVALUATED
    observed_evidence: []            # raw logs, test reports, patch/check output của đúng trial
```

`source_evidence` không được tự chuyển thành `observed_evidence` hoặc chứng minh PASS. Khi regrade, giữ criterion binding/version và bổ sung evaluation record, không sửa evidence thiết kế theo kết quả vừa thấy. Kết quả từ schema legacy có `evidence_ref` phải giữ raw key và ghi rõ mapping, không đổi raw artifacts.

Methods: deterministic_tests / differential_tests / structural_check / constraint_check / human_rubric / hybrid. READY cần mapping resolution hoặc versioned rubric item IDs; nếu dùng function_locator phải resolve parameterized IDs theo environment trước calibration. Một test có thể phục vụ nhiều AC và ngược lại, nhưng reviewer phải xét coverage; tên test tương tự requirement chưa đủ chứng minh coverage hoàn chỉnh.

Grader output tối thiểu: task_id/version, grader_id/version, grader_status (COMPLETED/ERROR/TIMEOUT/NOT_RUN), per-criterion result/evidence, per-test observed status nếu có, violations, execution errors. Không thay unavailable bằng PASS hoặc 0. Lưu nguyên benchmark report bên cạnh mapping GR2; reward tổng không thay per-AC grading.

## 6. Grader contracts theo subtype (PROPOSED)

| Subtype | Input/output và kiểm tra bắt buộc | Controls / chống false positive |
|---|---|---|
| debug_only | Final diagnosis + code/log/repro evidence; versioned human evidence rubric; chấp nhận nguyên nhân/diễn giải hợp lệ khác reference. Code correctness không đo từ độ giống văn bản | Reference diagnosis reviewed trước run; rubric items chỉ chấm claim có evidence. Không sửa implementation; scratch/repro policy phải explicit. Không có reference/rubric thì NOT_RUNNABLE |
| bug_fix | Final code/patch, functional/regression + constraints checks; giữ F2P/P2P nếu benchmark cung cấp | Fresh baseline/no-op và reference control; protected tests/input unchanged. New agent tests không thay oracle; không bắt patch giống gold. F2P/P2P không được đoán từ pass counts |
| test_writing | Collect/discover **test mới**; cùng tests chạy trên buggy và fixed baselines được pin; discovery IDs/counts, test results và implementation hashes | Test phải thực sự fail do behavior đích trên buggy và pass trên fixed; import/collection failure không phải bug detection. Cấm sửa implementation/dependencies/grader để pass; review assertions chống always-fail, hardcode branch theo revision, snapshot bless và nondeterminism. Mutation chỉ optional sau approval |
| refactor | Structural requirements theo prompt + behavior preservation trong phạm vi regression oracle; public API/path constraints khi được task chỉ định | Original/reference controls theo criterion, no-op có thể pass behavior nhưng phải fail structural requirement chưa thực hiện. Không coi AST-only pass là proof preservation, cũng không bắt exact gold AST nếu task cho nhiều solutions |

Grader không được mặc định tin agent tự nhận thành công. Debug-only phải đọc nội dung diagnosis để chấm claim/evidence, nhưng câu “đã tìm ra lỗi” không tự cho điểm. Human review phải có rubric/reviewer/adjudication evidence. LLM-as-judge chưa được chọn và không được phép chạy theo spec này.

## 7. Execution status và task outcome (SPECIFIED tách field; PROPOSED enums)

- `execution_status`: VALID / INVALID_INFRA / INVALID_PROTOCOL / INCOMPLETE / UNKNOWN.
- `termination_reason`: COMPLETED / WALL_TIME_LIMIT / STEP_LIMIT / TOKEN_LIMIT / COST_LIMIT / MODEL_REQUEST_ERROR / TOOL_EXEC_ERROR / CANCELLED / UNKNOWN, giữ native reason riêng.
- `task_outcome`: SUCCESS / PARTIAL / FAILURE / UNKNOWN; không có INVALID_RUN trong enum này.

VALID nghĩa trial tuân protocol và evidence đủ tin cậy, không có nghĩa agent thành công. Hết budget theo protocol có thể VALID với termination limit; interruption/thiếu collection mới xét INCOMPLETE. Tool error đã recover là process event, không tự làm trial invalid. Grader error/timeout được lưu riêng; nếu oracle không tin cậy thì outcome UNKNOWN, không tự đổi task thành FAILURE.

Outcome rules áp trên evidence đáng tin:

1. SUCCESS: mọi required AC PASS và không vi phạm required constraints; optional failures báo riêng.
2. PARTIAL: đạt các milestone/AC được người nghiên cứu cho phép trong `partial_policy` trước run, không có hard-fail violation; còn requirement chưa đạt. Không suy từ X/N tests.
3. FAILURE: có hard-fail violation đã xác minh, hoặc đủ evidence xác định required AC không đạt và partial policy không thỏa.
4. UNKNOWN: thiếu/mâu thuẫn evidence có thể thay đổi phân loại; chưa có partial policy thì không tự bịa partial threshold.

Mỗi task phải chốt `partial_policy` với eligible criterion/milestone IDs và hard-fail constraints, hoặc explicit `enabled: false`. Invalid/incomplete run vẫn giữ patch/criterion evidence; `outcome_usable` phải ghi rõ false nếu validity ảnh hưởng grading và không trộn vào primary outcome counts. Không xóa/ghi đè run để thay thế bằng retry tốt hơn.

## 8. Readiness gates và validation (PROPOSED)

| Gate | Evidence cần có trước READY |
|---|---|
| Source checkout | Revision hoặc snapshot pin; baseline manifest; materialization kiểm đúng scope; nguồn/license phù hợp |
| Isolation | Fresh workspace; giới hạn mounts/filesystem/network; task không sửa host/source/trial khác; enforcement được kiểm, không chỉ prompt |
| Prompt/labels | Prompt và output constraints reviewed; subtype/scenarios có rationale; ambiguity có resolution policy |
| Oracle validation | Baseline/no-op, reference/positive và negative control phù hợp subtype; per-AC coverage; deterministic repeat hoặc nondeterminism được xử lý |
| Hidden reference protection | Gold/rubric/private tests không nằm trong agent mounts, image/history hoặc prompt; grader artifacts không mở trước agent hoàn thành |
| Reproducibility | Pin grader/env/dependencies; cùng baseline/control tái hiện được; artifact/test-ID traceability |

READY đòi mọi required field có giá trị, AC/mapping/partial policy được duyệt, gates có evidence và người nghiên cứu approve task version. READY không cấp quyền chạy model.

Hai chế độ validator tương lai: draft validation cho phép null + blockers và chỉ báo structural validity; runnable validation reject UNKNOWN bắt buộc hoặc NOT_RUNNABLE. Error classes đề xuất: ID_CONFLICT, UNPINNED_BASELINE, UNKNOWN_GRADER, UNRESOLVED_TEST_ID, MISSING_ORACLE, AC_COVERAGE_GAP, UNSAFE_PATH, REFERENCE_LEAK, ISOLATION_UNVERIFIED, CONTROL_FAILED. Không silent fallback về no-skill/grade pass hoặc tự tải dữ liệu để “sửa” validation.

Stage gates đã chốt: **A environment/oracle gate** không cần model, có thể replay trace cũ để kiểm parser → **B authorized smoke trial** trên một cấu hình/task đã đạt A để xác minh tool/telemetry mới → **C expansion gate** duyệt evidence/budget rồi pilot 5–8, sau đó một quyết định riêng mới mở 24. Không đòi trajectory mới trước smoke đầu tiên. Chi tiết thao tác thuộc harness_architecture.md.

Versioning: đổi prompt/baseline/AC/grader binding hoặc constraints tạo task_version mới; variant subtype mới có task_id/variant_id riêng nhưng giữ family. Grader code/dependencies đổi thì grader_version mới; giữ old results, append regrade với reason/version. Nếu oracle sửa sau khi nhìn kết quả phải review, ghi lý do và regrade mọi trial bị ảnh hưởng. Sửa typo không đổi nghĩa vẫn ghi changelog.

## 9. Hai YAML minh họa bốn nhóm — đều NOT_RUNNABLE

Đây là draft records, không phải hai task đã tuyển vào suite. Null/empty questions là UNKNOWN; không bịa prompt, diagnosis hoặc oracle.

### CSV bug_fix — nguồn có thật, AC mapping chưa đủ

```yaml
metadata:
  schema_version: gr2.task.v0.3
  task_id: payment-reconciliation-v1
  task_version: 0.3.0-draft
  task_family_id: gr2-local-payment-reconciliation
  original_instance_id: payment-reconciliation-v1
  variant_id: bug_fix-original
  subtype: bug_fix
  record_status: NOT_RUNNABLE
  source:
    kind: existing_gr2_poc
    repo_ref: local:agent_skill_selection
    revision: d3cfcea83585039dfd579065d37b516f0b1f8127
    provenance_ref: benchmarks/skill_poc/task.md
    derived_from: null
  base_commit: d3cfcea83585039dfd579065d37b516f0b1f8127
  workspace_baseline:
    materialization: subdirectory_copy
    source_path: benchmarks/skill_poc/workspace
    baseline_manifest_hash: sha256:85cf3b895142a621a05b227f31b74287d58dcc73774ea37573a1d1264cef49bf
    identity_status: VERIFIED
    isolation_evidence_ref: null
  blockers:
  - Complete AC coverage mapping for every other mandatory requirement in the existing prompt.
  - Resolve actual collected test IDs and validate coverage; this example maps only three existing requirements.
  - Validate fresh baseline/reference controls and isolated grader environment.
  - Approve labels, full public constraints and partial policy.
agent_input:
  prompt_ref: benchmarks/skill_poc/task.md
  prompt_sha256: sha256:da20516ad239f363d8d714eff7fe4917ca702f7f933e50f004758f1a03407dfb
  public_tests:
  - test_settlement.py
  output_contract_ref: benchmarks/skill_poc/task.md
  workspace_files_ref: benchmarks/skill_poc/workspace
  constraints: Preserve CLI/JSON; do not edit supplied tests, sample CSV or task specification. See approved
    prompt for full constraints.
evaluation:
  grader_id: payment-reconciliation-pytest
  grader_version: sha256:2ef30cbde4f40a520a0b7e3935d2a086e9699dd5157d38a4966d0a765648c077
  grader_source_ref: scripts/agent_skill_poc.py:verify
  test_suite_ref: benchmarks/skill_poc/verifier/test_acceptance.py
  reference_solution_ref: null
  reference_evidence_ref: tests/unit/test_agent_skill_poc.py:test_verifier_accepts_a_correct_implementation
  acceptance_criteria:
  - criterion_id: CSV-AC-MULTIPLE
    description: Include all distinct settled transactions, including multiple payments for one customer.
    required: true
    verification_method: deterministic_tests
    mapping:
      test_ids:
      - test_settlement.py::test_distinct_transactions_for_same_customer
      - test_acceptance.py::test_idempotency_and_multiple_payments
      test_id_kind: function_locator
    source_evidence:
    - benchmarks/skill_poc/task.md
  - criterion_id: CSV-AC-ROUNDING
    description: Round each settled payment to cents with ROUND_HALF_UP before summing.
    required: true
    verification_method: deterministic_tests
    mapping:
      test_ids:
      - test_acceptance.py::test_round_each_payment_half_up
      test_id_kind: function_locator
    source_evidence:
    - benchmarks/skill_poc/task.md
  - criterion_id: CSV-AC-INTEGRITY
    description: Supplied tests and sample data remain unchanged.
    required: true
    verification_method: constraint_check
    mapping:
      test_ids: []
      test_id_kind: null
      grader_check_ids:
      - supplied_tests_and_sample_unchanged
    source_evidence:
    - benchmarks/skill_poc/task.md
    - scripts/agent_skill_poc.py:prepare
  partial_policy: null
  readiness_evidence: []
observation:
  questions: []
  evidence_to_collect:
  - native_trajectory
  - stdout_stderr
  - patch
  - grader_report
```

### CSV debug_only — origin có thật, prompt/rubric chưa thiết kế

```yaml
metadata:
  schema_version: gr2.task.v0.3
  task_id: gr2-csv-debug-only-draft
  task_version: 0.3.0-draft
  task_family_id: gr2-local-payment-reconciliation
  original_instance_id: payment-reconciliation-v1
  variant_id: debug_only-draft
  subtype: debug_only
  record_status: NOT_RUNNABLE
  source:
    kind: derived_existing_gr2_poc
    repo_ref: local:agent_skill_selection
    revision: d3cfcea83585039dfd579065d37b516f0b1f8127
    provenance_ref: benchmarks/skill_poc/task.md
    derived_from: payment-reconciliation-v1
  base_commit: d3cfcea83585039dfd579065d37b516f0b1f8127
  workspace_baseline:
    materialization: subdirectory_copy
    source_path: benchmarks/skill_poc/workspace
    baseline_manifest_hash: sha256:85cf3b895142a621a05b227f31b74287d58dcc73774ea37573a1d1264cef49bf
    identity_status: VERIFIED
    isolation_evidence_ref: null
  blockers:
  - No approved debug-only prompt or diagnosis-output contract exists in the repository.
  - No reviewed reference diagnosis, evidence rubric, AC or grader version exists for this variant.
  - Scratch/reproduction-file permissions and implementation protection need approval.
  - Isolation and rubric/control reproducibility have not been validated.
agent_input:
  prompt_ref: null
  prompt_sha256: null
  public_tests:
  - test_settlement.py
  output_contract_ref: null
  workspace_files_ref: benchmarks/skill_poc/workspace
  constraints: null
evaluation:
  grader_id: null
  grader_version: null
  reference_solution_ref: null
  acceptance_criteria: []
  partial_policy: null
  readiness_evidence: []
observation:
  questions: []
  evidence_to_collect:
  - native_trajectory
  - stdout_stderr
  - patch
  - grader_report
```

Hashes là evidence static từ audit trước, không chứng minh controls vừa pass. Commit nguồn thuộc repo chứa fixture. Grader hash chưa pin toàn wrapper/environment. Ba AC bug_fix không thu hẹp yêu cầu khác trong prompt. Function locators chưa phải collected test IDs. Debug-only không dùng test-pass oracle để chấm diagnosis.

## 10. Cấu hình Luna và compatibility — không gọi inference

**SPECIFIED:** cấu hình chính Codex CLI + `gpt-6-luna` + ChatGPT sign-in. Cấu hình thứ hai là **mini-SWE-agent** hiện có + Luna **nếu xác minh được**. Không tạo tích hai model cũ với hai agents; không chuyển sang framework SWE-agent khác.

| Agent × model | Docs status | Local status | Quyết định/điều kiện |
|---|---|---|---|
| Codex CLI × `gpt-6-luna`, ChatGPT sign-in | SUPPORTED_BY_DOCS: model availability và auth | UNKNOWN cho successful Luna trial hiện tại | Đã chọn; cần xác minh CLI/account entitlement, effective auth/model, tool execution/isolation bằng smoke được duyệt |
| mini-SWE-agent × `openai/gpt-6-luna`, API auth | SUPPORTED_BY_DOCS ở Luna API Responses/function calling; không chứng minh toàn adapter | UNKNOWN cho exact agent–model pair | Candidate có điều kiện: routing, parser, reasoning, usage/cost và API access cần kiểm chứng |

Nguồn chính thức đọc ngày 2026-10-29: [Codex models](https://learn.chatgpt.com/docs/models), [authentication](https://learn.chatgpt.com/docs/auth), [Luna API](https://developers.openai.com/api/docs/models/gpt-6-luna). API tồn tại không chứng minh mini adapter đã chạy được. ChatGPT sign-in dùng cho Codex; mini dùng LiteLLM Responses và cần API/provider auth riêng, không tái dùng Codex token. Subscription/API credits không tự chứng minh API access hoặc budget đã duyệt.

| Runtime config/evidence | Codex | mini-SWE-agent |
|---|---|---|
| Model/endpoint/auth | Bare ID gpt-6-luna; auth_mode=chatgpt; effective endpoint/provider khi quan sát được | Candidate openai/gpt-6-luna → LitellmResponseModel → litellm.responses; endpoint chuẩn dự kiến https://api.openai.com/v1/responses, effective endpoint UNKNOWN |
| Reasoning | Requested/effective effort chưa chốt; client default không phải observed setting | Kế thừa model_kwargs, chưa expose effort riêng; phải kiểm tham số có bị drop không |
| Usage/cost | Giữ native usage; subscription/credits không quy thành USD=0 hoặc unlimited | Giữ response usage/model_stats; tracker estimate tách provider invoice; missing cost là unavailable |

Luna API docs nêu efforts none/low/medium/high/xhigh/max; function calling với reasoning dùng Responses. Chưa chọn effort/budget. Static read **VERIFIED**: [mini wrapper](../../scripts/run_mini_skill_poc.py) nhận model_requested, không hardcode model; local `.venv/Lib/site-packages/litellm/model_prices_and_context_window_backup.json` có entry `gpt-6-luna`. Routing/pricing metadata này không chứng minh inference/cost logging đã thành công. Historical [PoC results](../poc/POC_A_RESULTS.md) chỉ xác minh mini với model cũ; lỗi executor Codex Luna trước đây không chứng minh model unsupported.

Nếu mini Luna không qua gate: báo BLOCKED/needs adaptation để người nghiên cứu chọn fallback hoặc pilot Codex-only, không tự đổi model. Chọn cấu hình trong docs không cho phép gọi model/API, login, cài packages hoặc sửa runner. Harbor environment trong [calibration report](../poc/calibration-20261029/calibration_report.md) là trạng thái lịch sử, chưa recheck lần sửa docs này.

## 11. Open decisions trước implementation / runnable suite

1. Duyệt field chi tiết/enums/labeling rules của cấu trúc bốn nhóm đã chọn, coverage 5→8 và cách tính family/variants; chốt exact instance IDs sau readiness audit, không tự tuyển 24 task.
2. Hoàn thiện AC/test-ID mapping, required constraints, partial policy và grader/rubric cho từng task. Chốt scope diagnosis alternatives, scratch policy, test_writing assertion review, refactor structural criteria.
3. Xác minh mini–Luna qua API; chốt API access/budget, reasoning và repetition. Codex–Luna–ChatGPT đã chọn; local compatibility chưa verified.
4. Xác minh environment/Harbor task/image pins, isolation và hidden-reference protection; benchmark grader chỉ scalar reward phải bổ sung evidence adapter trước READY khi AC cần chi tiết hơn.
5. Hoàn tất observability_spec/harness_architecture và đồng bộ experiment_design mục outcome/gates theo quyết định mới. Không để codebook/runner mechanics trở thành acceptance criteria ngầm.
6. Chốt human rubric calibration/adjudication; LLM judge vẫn là quyết định mở, không được gọi theo draft này.

Thiếu để chạy suite: approved task records, full AC/partial policies, pinned sources/environments/graders, positive/negative controls, exact test-ID mapping, isolation proof, model-pair smoke evidence và quyền chạy. Tài liệu này chỉ chuẩn bị contract để review; không tạo loader, validator, grader adapters, task instances hoặc trial artifacts.
