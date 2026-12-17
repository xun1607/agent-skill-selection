# GR2 — Exploratory Evaluation Harness Implementation Plan

**Version:** DRAFT v0.1 · **Date:** 2026-10-30 · **Implementation/execution approval:** NOT AUTHORIZED

Kế hoạch triển khai, chưa phải implementation hoặc runnable task suite. Deliverable lượt này chỉ là file này. Không chạy tests/controls/trials, install/login/download, gọi model/API, nâng task READY hoặc thay bốn tài liệu thiết kế đã có.

## 1. Architecture decision summary và đối chiếu thiết kế

**Kiến trúc v1 đề xuất:** ưu tiên **Harbor + Docker** như execution backend; GR2 giữ task/config contract, independent AC mapping, immutable evidence references và review exports. Không viết lại agent/framework/scheduler khi native backend đáp ứng. Local filesystem, serial execution, thin adapters; không dashboard/database/distributed scheduler/model checker.

Nếu Harbor không khả thi, trình duyệt fallback dựa trên PoC/native agents với container/VM/tool boundary **đã chứng minh isolation**. Docker daemon hỏng thì đổi Harbor sang DockerEnvironment không giải quyết blocker. Nếu không có runtime phù hợp, chỉ validate/replay offline; không dùng LocalEnvironment/cwd hoặc prompt như sandbox.

| Evidence label | Ý nghĩa trong kế hoạch |
|---|---|
| EXISTING | File/component hiện có; không tự có nghĩa generic, safe hoặc runnable |
| VERIFIED | Đã đọc local source/artifact trong scope ghi rõ; historical result không là current runtime pass |
| PROPOSED | Default/file/interface/checkpoint cần approval, chưa implement/chưa được coi đã duyệt |
| UNKNOWN | Chưa có evidence; không suy false/zero/NO hoặc readiness |
| BLOCKED | Có blocker cụ thể ở audit được dẫn; phải recheck khi phase tương ứng được phép |

Quyết định người nghiên cứu đã chốt được ghi **SPECIFIED** theo bốn specs, khác local verification: `no_external_skill`; Codex CLI + `gpt-6-luna` + ChatGPT sign-in; mini-SWE-agent + `openai/gpt-6-luna` qua API/provider auth riêng **nếu tương thích**. Không tự thay model/auth, provision skill, sửa selector/registry/benchmark grader/assertions hoặc agent internals.

| Document đã đọc | Contract cần giữ | Điểm cần resolve khi triển khai |
|---|---|---|
| [experiment_design.md v0.2](experiment_design.md), §3–4/7/9 | Exploratory behavior; calibration 2–3 → pilot 5–8 → target 24; model/auth/default skill | Wording local successful Codex trial UNKNOWN phải hiểu theo scope: historical probe/turn có thật, tool/isolation/current environment chưa verified; không đổi model theo historical lỗi |
| [task_suite_spec.md v0.3](task_suite_spec.md), §3/5–9 | Task = Metadata + Agent Input + Evaluation + Observation; multi-label clarity; AC source_evidence tách trial observed_evidence | Hai YAML đều NOT_RUNNABLE, AC mapping chưa đầy đủ; không dùng structural validity như quyền chạy task/model |
| [observability_spec.md v0.2](observability_spec.md), §2–9 | Raw pointers/evidence IDs, native parsing, human annotation, censoring, 2/3 heuristic thresholds, re-review >=20% | Full parser/signals/reviewer sampling không cần xong trước no-model control slice; evidence resolution/retention tối thiểu phải có trước capture |
| [harness_architecture.md v0.1](harness_architecture.md), §2/7–13 | Trust boundaries, lifecycle/status axes, backend conditional, phases P0–P6 | P1 gốc là foundation; isolated controls cần thêm **thin subsets P2a/P3a/P4a**. Milestone P0/P1-core không được báo thành slice hoàn chỉnh |

**PROPOSED scope clarification cần duyệt:** giữ số/ownership P0–P6; cho phép pull-forward P2a/P3a/P4a tối thiểu để có milestone **M01 offline vertical slice** sau P1-core, thay vì đợi mọi parser/backend/agent adapter. Không sửa architecture spec hoặc ngầm đổi thứ tự gates ở lượt lập kế hoạch.

Git lúc lập kế hoạch: branch `sprint1/evaluation-pilot`, HEAD `d3cfcea83585039dfd579065d37b516f0b1f8127`; 10 docs calibration/catalog/design đã untracked, giữ nguyên. File kế hoạch chưa tồn tại trước lượt này. Chưa stage/commit hoặc đổi branch/.gitignore.

## 2. Source audit và assets tái sử dụng

| Source/path | EXISTING / VERIFIED trong lượt đọc | Reuse / phần chưa đáp ứng |
|---|---|---|
| [CSV task](../../benchmarks/skill_poc/task.md), `benchmarks/skill_poc/workspace/` | Prompt, sample CSV, public tests và implementation local có thật | Calibration input candidate ít phụ thuộc; chưa approved runnable task record/full AC map |
| [PoC runner](../../scripts/agent_skill_poc.py), `prepare/validate_prepared` | Fixed CSV, MockSelector, integrity/decision checks, copied workspace/git init | Reuse hash/guard ideas; không gọi prepare như generic loader vì hardcode task, host paths và selector/provision coupling |
| Cùng file, `verify` | Original public+independent tests trong temp stage; integrity check; aggregate JSON, pytest log; host env được inherit | Reuse unchanged assets/logic, **không execute untrusted output qua host verify**. Temp directory không sandbox; wrapper/env/report adapter cần riêng |
| [Acceptance tests](../../benchmarks/skill_poc/verifier/test_acceptance.py), [public tests](../../benchmarks/skill_poc/workspace/test_settlement.py) | Existing oracle tests; historical wrapper chạy 19 tests | Không sửa assertions. Structured per-test collection và AC coverage cần adapter/control evidence mới |
| [Unit PoC tests](../../tests/unit/test_agent_skill_poc.py), `test_verifier_accepts_a_correct_implementation` | Có literal replacement cho `settlement/report.py`; test kỳ vọng verifier pass/19 passed rồi phát hiện tampered tests | Positive-control **candidate** đã có source. Chỉ static-extract exact literal sau approval; không import/call unit-test function để chạy host verifier hoặc viết reference mới |
| [Mini wrapper](../../scripts/run_mini_skill_poc.py) | Native framework/Responses, raw save; LocalEnvironment, fixed steps/cost/time | Reuse native runtime/model API và format, đổi tool backend qua adapter riêng sau approval; Luna exact pair UNKNOWN, không sửa agent decision logic |
| PoC `run_codex` | exec --json, requested model, events/stderr/final file, lifecycle; silent-skip invalid JSON | Reuse native exec contract, viết thin collector riêng; retain malformed/partial bytes, không copy skip behavior |
| [Package hash utilities](../../src/skill_selection/registry/packages.py), [contracts](../../src/skill_selection/registry/contracts.py) | Canonical content_id, file_manifest reject symlink/unsafe paths; offline registry schema refs | Reuse hashes/path policy; task v0.3 không phải registry task-request v1.0. Không sửa registry/schema/selector để ép khớp |
| [pyproject.toml](../../pyproject.toml) | Core có PyYAML; pytest/jsonschema là optional dev/registry | P1 ưu tiên stdlib/PyYAML hiện có; không thêm dependencies mặc định. Missing dependency → report blocker, không tự pip install |
| [Provisioning audit](catalog-v1/provisioning_audit.md) | Hash/review/allowlist requirements cho packages, no-skill convention | Không provision catalog hoặc chạy skill helper trong kế hoạch/slice |

### 2.1. Fixture coverage vừa đối chiếu trực tiếp

| Fixture | VERIFIED facts | Không được suy thêm |
|---|---|---|
| [M1 mini selected](../../artifacts/poc-a-live/20261022T175004388037Z-mini-pre/trajectory.json) | format mini-swe-agent-1.1, 28 messages, 12 model calls trong model_stats; embedded response tại messages[25].extra.response | Không đủ chỉ đọc top-level assistant/response; selected-skill trace không đại diện default no-skill |
| [M0 mini no-skill](../../artifacts/poc-a-live/20261022T175245063986Z-mini-pre/trajectory.json) | 28 messages, 13 calls, cũng có embedded response | Historical model cũ, không Luna compatibility proof |
| [C1 Codex controlled](../../artifacts/codex-controlled/20261022T180909990579Z/task-runs/20261022T181059716980Z-codex-pre/events.jsonl) | 12 UTF-8 lines, started/completed command items, agent text/turn usage, không native timestamp field | Helper failed theo [controlled report](../poc/CODEX_CONTROLLED_VERIFICATION.md); turn completed không chứng minh tool success |
| [CS calculator smoke](../../artifacts/codex-smoke-20261022-221113/events.jsonl) | 9 UTF-16 BOM lines, command/result items, không native timestamps | Task khác CSV, không proof current runtime/Harbor/isolation |
| [Historical test report](../../artifacts/poc-a-tests-final.xml), [PoC A results](../poc/POC_A_RESULTS.md) | XML có local; báo cáo phân biệt fake tests và live trials | Không rerun trong lượt này; không dùng fake events làm agent/model/runtime verification |

Raw hashes/locators chuẩn theo observability §2; no copy/edit raw để làm fixtures “đẹp hơn”. Sanitized fixture derivation cần source hash/locator/redaction map; full source raw vẫn restricted.

### 2.2. Harbor feasibility evidence

[Calibration report ngày 29/10](../poc/calibration-20261029/calibration_report.md) và [pin JSON](../poc/calibration-20261029/harbor-pin.json): Harbor 0.25.0, commit `fdba28fc411e47e8765420a1a063b4918fce3def`, chưa cài/chưa chạy; Docker daemon unavailable, WSL Ubuntu/docker-desktop stopped; project venv 3.11.1 không đáp ứng package >=3.12. Adapter README còn prerequisite >=3.13 cần resolve riêng. Đây là **BLOCKED historical / current UNKNOWN**, chưa chạy lại Docker/WSL/Harbor trong lượt này.

Static audit: SWE loader đọc metadata toàn split và không pin dataset revision; SymPy task/image/dataset chưa materialize; verifier có reward và conditional report.json/tests_status nhưng full per-test/F2P/P2P runtime UNKNOWN. Native/ATIF collection chưa validated; fallback IDs/usage zeros/cost allocation của ATIF không là native facts. Snapshot sources có tại [calibration static source](../../artifacts/calibration/gr2-harbor-20261029/static/harbor/); runtime environment methods chưa được audit đủ để ghi lệnh Harbor control API chính xác. P0 phải kiểm API theo pin trước code integration, không invent subcommands/API.

## 3. Dependency graph và milestones

```mermaid
flowchart TD
  P0[P0: review contracts / feasibility / pins / control approvals]
  P1[P1-core: task loader / validation / run store / dry-run]
  P2a[P2a: minimal raw manifest / evidence resolver / sanitized control report]
  P3a[P3a: one approved backend / workspace / isolation canaries]
  P4a[P4a: CSV independent grader / no-op and reference controls]
  M01[M01: one-task offline artifact bundle / human checkpoint]
  P2b[P2b: full mini and Codex native extraction / coverage]
  P3b[P3b: backend hardening / model credential boundary]
  P4b[P4b: full AC mapping / approved benchmark grader bridge]
  P5[P5: selected agent adapters / explicitly authorized smoke]
  P6[P6: candidate signals / review exports / serial repetitions]
  PILOT[Review smoke and calibration / approve 5-8 task pilot]
  P0 --> P1
  P1 --> P2a
  P1 --> P3a
  P2a --> P4a
  P3a --> P4a
  P4a --> M01
  P2a --> P2b
  P3a --> P3b
  P4a --> P4b
  M01 --> P5
  P2b --> P5
  P3b --> P5
  P4b --> P5
  P5 --> P6
  P6 --> PILOT
```

P2b có thể làm offline song song với P3a; P4b benchmark branch chỉ cần nếu task smoke được duyệt cần benchmark, không ép CSV smoke chờ full benchmark adapter. P5 có thể code/fake-test adapter trước authorization, nhưng model smoke chờ explicit scope/budget. P6 gồm repetition scheduler nhỏ dùng serial loop, không framework scheduler mới; cũng có thể implement offline trước smoke, pilot gate vẫn chờ evidence review. Chỉ thêm backend thứ hai khi backend đầu có gap không đáp ứng được requirements.

| Milestone | Hoàn thành được gì | Không có nghĩa |
|---|---|---|
| M0 | P0 review package/preflight evidence, file plan và approvals được chốt | Không READY, không quyền install/control/model |
| M1-core | P1 dry-run/schema/store offline tests pass | Chưa isolation/grader runtime pass |
| M01 | P1 + P2a/P3a/P4a controls tạo independent artifact bundles trong verified isolation | Không cần full mini/Codex adapters, 24 tasks, full behavioral signals hoặc model; không tự nâng task READY |
| M-smoke | Exact approved agent/config/task có raw/tool/grader evidence sau G1 | Không tự mở pilot/N repetitions |
| M-pilot | Approved 5–8 tasks, annotation calibration/re-review policy và budgets | Expansion lên 24 là approval riêng |

## 4. Exact proposed file/module changes

Tất cả paths bên dưới **PROPOSED**, chưa tồn tại/được tạo trong lượt này, trừ khi ghi rõ. Nhóm module được gộp nhỏ hơn architecture §13 để tránh scaffolding thừa: `contracts.py` chứa task_loader/config validation, `normalize.py` dispatch native trace parsers; không thay semantic ownership P0–P6.

| Phase | Files/modules mới hoặc sửa có điều kiện | Trách nhiệm |
|---|---|---|
| P0 | NEW `docs/poc/harness-preflight/preflight_report.md`; NEW `docs/registry/calibration_inputs.md` | Feasibility/pins/command plan; control source/AC coverage/approval gaps. Chỉ tạo sau P0 approval, không promote current examples |
| P1 | NEW `src/skill_selection/evaluation/__init__.py`, `contracts.py`, `store.py`; NEW `scripts/gr2_eval.py`; NEW `tests/unit/test_eval_contracts.py`, `test_eval_store.py` | Task/config validation, exclusive artifact reservation/finalization, validate-only entrypoint. Không sửa existing CLI/pyproject |
| P2 | NEW `src/skill_selection/evaluation/evidence.py`, `normalize.py`, `sanitize.py`; NEW `tests/unit/test_eval_evidence.py`, `test_eval_normalize.py`; NEW `tests/fixtures/evaluation/manifest.json` và reviewed derived fixtures | P2a evidence/hash/locator/safe control export; P2b mini/Codex normalization, encoding/coverage. Fixture filenames/hash list được review trước copy sensitive content |
| P3 | NEW `src/skill_selection/evaluation/workspace.py`, `runtime.py`; NEW `config/evaluation/runtime-pin.json`; NEW `tests/integration/test_eval_isolation.py` | Materialization, one selected backend, environment pin/enforcement proofs. Thin Harbor integration đặt trong runtime.py trước; chỉ tách backend module khi thực sự cần |
| P4 | NEW `src/skill_selection/evaluation/graders/__init__.py`, `csv.py`; NEW `config/evaluation/tasks/csv-calibration.yaml`; NEW `config/evaluation/controls/csv-controls.yaml`; NEW `tests/integration/test_eval_csv_controls.py` | CSV controls and isolated independent grade, exact source bindings. Reference payload artifact chỉ sau approval; không đưa vào agent-input directory |
| P4b conditional | NEW `src/skill_selection/evaluation/graders/benchmark.py` | Bridge native benchmark reports sau one-task/backend validation; skip nếu smoke CSV chưa cần |
| P5 | NEW `src/skill_selection/evaluation/adapters/__init__.py`, `mini_agent.py`, `codex_cli.py`; NEW `trial.py`; NEW `tests/unit/test_eval_adapters.py`, `test_eval_trial.py` | Native execution/config/logs/status/lifecycle. Backend có adapter Harbor đáp ứng thì wrapper mapping, không viết lại executor |
| P6 | NEW `src/skill_selection/evaluation/signals.py`, `annotation_export.py`; NEW `tests/unit/test_eval_review.py`; NEW `docs/poc/HARNESS_RUNBOOK.md` | Candidate-only signals, human revisioned review exports/sampling, serial N plan, retry/resume guards |
| P2–P6 incremental | MODIFY only new `scripts/gr2_eval.py`, evaluation modules/tests introduced by approved earlier phases | Add offline/control/replay/trial/export modes sau approval; không add all commands ở P1 |

Không dự kiến sửa: `scripts/agent_skill_poc.py`, `scripts/run_mini_skill_poc.py`, `src/skill_selection/selectors/`, `src/skill_selection/registry/`, registry/catalog configs, benchmark source/tests/assertions, current four specs, `.gitignore`, `pyproject.toml` hoặc dependencies. Cần thay đổi một trong các path này thì báo scope/diff cụ thể, không tự đưa vào implementation. Trước tạo file phải check existence/hash; path đã do người dùng tạo sau kế hoạch không được overwrite.

## 5. Phase-by-phase implementation checklist

### P0 — Contracts, feasibility và approved calibration inputs

- **Objective/scope:** chốt evidence baseline và one-backend/control scope; chưa implementation/model. Recheck read-only Docker server/context/WSL/Harbor installation/runtime versions nếu P0 được duyệt; không khởi động services/containers, install/login/pull/fetch. Captures phải không in Docker/auth config/credentials.
- **Files/reuse:** P0 docs ở §4; dùng current four specs, Harbor pin/static snapshots, PoC fixture và unit-test reference candidate. Giữ pins cũ như historical evidence, không sửa harbor-pin.json để giả đã cài.
- **Interface:** local docs/source identities + read-only preflight → feasibility report với `capability`, `evidence_ref`, `status`, `checked_at` thuộc audit, gaps, proposed exact setup actions. Task/control approval manifest nêu source/version/hash, allowed scope, reviewer và chưa approved fields.
- **AC/test plan:** evidence labels tách documented/static/historical/current; identify installed images/deps availability trước “offline” claim; no model/client import; no secret dumps; no task READY mutation. Positive-control source/AC map được phân biệt candidate vs approved. Hash/read checks, không chạy benchmark tests ở P0.
- **Deliverables/evidence:** proposed preflight report, source manifest, decision register updates, exact dependency/image preparation plan nếu thiếu. Approval evidence là quyết định thật, không generated boolean.
- **Dependencies/blockers/risks:** permission/runtime audit có thể thiếu; Harbor historical BLOCKED; dataset/image pins UNKNOWN; source test literal không standalone gold. Không có runtime vẫn có thể hoàn tất gap report/P1-core plan.
- **Done/CP0:** người dùng duyệt file plan + P1-core scope và các decisions D01/D08/D09 phù hợp. Runtime setup/control execution phải approval khác; P0 done không phải backend feasible.

### P1 — Task YAML/config validator, store và validate-only

- **Objective/scope:** minimum offline foundation, chưa run task/container/agent/grader. Chỉ accept current four-part schema; không new registry hoặc schema engine.
- **Files/reuse:** P1 paths §4; PyYAML hiện có, content hash/file-manifest ideas, no-overwrite guards từ PoC. Tránh import PoC scripts nếu import chain kéo model/config/host operations.
- **Interface:** local task YAML + runtime config + approved ref roots → validation report/resolved non-secret config, immutable source hashes và planned actions. `draft` validation cho null/NOT_RUNNABLE; `runnable` report phải giữ mọi blockers, không đổi task readiness. `store.reserve/finalize` contract tạo unique run directory/ownership marker chỉ khi gọi execution-store API riêng, không từ dry-run.
- **AC/test plan:** duplicate YAML keys, wrong/unknown fields, scalar-vs-multilabel, clear+ambiguous conflict, path traversal/absolute Windows/UNC/drive escape/symlink/junction guards, AC evidence split, pin/ID collisions; tests monkeypatch network/subprocess/model imports để dry-run không side effects. Store tests trong test temp scope kiểm exclusive create, collision refusal, partial/finalize/no-overwrite; dry-run không reserve run/write task copies, có thể xuất report vào explicitly requested new path.
- **Deliverables/evidence:** diff, targeted unit results, dry-run report trên current draft CSV (expected structurally valid/NOT_RUNNABLE, không pass execution gate), negative-input report, protected hashes unchanged.
- **Dependencies/blockers/risks:** P0/CP0, existing PyYAML/pytest usable; thiếu dependencies → stop, không install. Runtime/auth/reference/budgets chưa chốt không chặn structural validator, phải hiện UNKNOWN/BLOCKED trong report.
- **Done/CP1-core:** required validation/store tests pass, review exact diff/report. Dừng trước setup/materialization/controls; approve pull-forward M01 nếu muốn tiếp tục. M1-core chưa đạt vertical slice.

### P2 — Raw evidence, sanitized views và native extraction

- **Objective/scope:** P2a hỗ trợ raw manifests/locators/sanitized control reports cho M01; P2b full mini/Codex replay, không model.
- **Files/reuse:** P2 §4; historical M1/M0/C0/C1/CS, observability pointers/IDs. Derived fixtures phải có provenance, không copy credentials/raw config vào tests.
- **Interface:** immutable raw bytes + source format/encoding/version → evidence index/resolve report; P2b → normalized_events.jsonl/timeline/coverage; sanitized exports ↔ internal redaction map, evidence IDs independent sanitizer/codebook revision.
- **AC/test plan:** byte/hash preservation; exact JSON Pointer/physical-line/byte-range resolution, UTF-16/BOM and malformed/truncated records; mini multi-call ID linking/nested FormatError/termination without result; Codex item pairing, unknown schema, missing timestamps; no fabricated state/reasoning/usage; synthetic secret-canary redacted with stable evidence ID, permission/hash mismatch reject. No execute commands from log strings.
- **Deliverables/evidence:** versioned export/manifest, resolver round-trip results và diagnostic report; original raw fixtures unchanged. P2a không cần native agent parser để index raw control log/report.
- **Dependencies/blockers/risks:** P1 store/IDs + approved restricted storage/redaction handling D08; sensitive fixtures/quyền raw có thể block copying, không block synthetic tests. Sanitization che mất signature → UNKNOWN, không restore private data vào public view.
- **Done/CP2:** reviewer mở đúng event/span từ evidence ID qua allowed access path; inspect raw-preservation/redaction checks. P2a đạt subset có thể unblock M01; P2b đầy đủ phải trước model-smoke telemetry acceptance.

### P3 — One-backend materialization và isolation proof

- **Objective/scope:** P3a chọn/kiểm Harbor+Docker trước, thực thi chỉ khi environment setup/control scope được duyệt; P3b model-runtime credential/network hardening. Không build generic multi-backend framework.
- **Files/reuse:** P3 §4; pinned native environment abstractions/Harbor setup; local fixture export, source/hash checks. Default DockerEnvironment không tự đạt policy.
- **Interface:** approved baseline/pin/allowed files + runtime policy → fresh workspace ID/before manifest, inspection/isolation report, frozen after snapshot/full diff. Tool/runtime scope chỉ public baseline/work/temp, collector/oracle/source repo ngoài namespace.
- **AC/test plan:** negative canary read/write probes host metadata/oracle/history/env/network/other-trial; positive permitted workspace write; non-root/resource flags, no Docker socket/privileged mount; secret-free env allowlist; two clean workspaces; stop process tree/retain output on timeout. Grader phase không share writable volume với still-running tools. Fresh git history không chứa reference/future solution.
- **Deliverables/evidence:** exact runtime/image digest/env manifest/hash, tested mounts/network/user/limits, inspection + canary logs with IDs, no source mutation; unsupported controls explicit UNKNOWN/BLOCKED.
- **Dependencies/blockers/risks:** D01/D08/backend prep approval, all images/packages local for offline execution; historical daemon unavailable. Harbor runtime/API coverage có thể chưa đủ để propose exact execution commands; verify pin first. Fallback container vẫn phụ thuộc Docker; VM/restricted backend khác cần riêng approval/proof.
- **Done/CP3a:** isolation negatives/positives pass và evidence review trước any reference/control payload. P3b credential segregation còn có thể deferred tới agent smoke; tuyệt đối không claim live-agent readiness từ no-auth controls.

### P4 — Independent grader, controls và per-AC mapping

- **Objective/scope:** P4a CSV control path tối thiểu; P4b complete approved task AC binding/benchmark bridge khi thực sự cần. Không sửa grader/assertions hoặc tự tạo reference/rubric.
- **Files/reuse:** P4 §4; original public/acceptance tests + integrity logic, exact approved test-literal candidate source. Test/report adapter nằm GR2 evaluation, không patch benchmark tests.
- **Interface:** frozen submission hash + grader/env version + reviewed criterion-to-test/check IDs → raw grader output/report, `grader_status`, per-test availability and per-AC `result/observed_evidence`. Task `source_evidence` giữ nguyên. Native reward chỉ là field, không thay criteria.
- **AC/test plan:** independently grade no-op buggy baseline và approved positive-control clone; expect no-op functional failures, reference acceptance pass theo unchanged suite, integrity intact. Optional existing integrity-negative control trên disposable clone phải bị integrity check bắt; infrastructure/collection failure must not masquerade as expected bug-fail. Exact collect IDs bằng isolated runner; native XML/report option chỉ collector instrumentation, không đổi assertions/test selection semantics. Report missing test status/AC coverage là UNKNOWN, không infer X/N→PARTIAL.
- **Deliverables/evidence:** two control bundles + common baseline/grade/output hashes, collected test-ID mapping/status counts, raw logs, per-AC evidence for reviewed mappings; unresolved criteria remain UNKNOWN. Existing 19 is historical expectation, fresh collection phải giải thích count/ID changes, không hardcode pass count làm ground truth.
- **Dependencies/blockers/risks:** P1+P2a+P3a, D09 approved controls/source/pins, D10 mapping; no host subprocess imports of untrusted submission. Grade controls không đòi complete research rubric nếu limited calibration scope đã duyệt; không dùng điều đó bypass agent READY gate.
- **Done/CP4a/M01:** §6 control/isolation/artifact gates pass, review M01 bundle. Full research task still NOT_RUNNABLE khi AC/readiness chưa được người dùng chốt; `task_outcome=UNKNOWN` nếu coverage chưa đủ, dù positive verifier pass. CP4b riêng trước approved task model smoke.

### P5 — Native agent adapters, trial lifecycle và authorized smoke

- **Objective/scope:** adapters cho mini và Codex, implement từng cái theo nhu cầu; native Harbor adapter đáp ứng thì thin integration, không viết lại agent. First smoke chỉ một approved pair/task.
- **Files/reuse:** P5 §4; mini framework/Responses/raw save, Codex exec/native events; reuse P1–P4 contracts. Không sửa existing wrappers/agent internals để lách lỗi helper/auth.
- **Interface:** rendered agent_input + tool runtime + pinned runtime/model/auth/budget/authorization → live capture, termination/native status, frozen submission, independent grade và sealed artifact manifest. `model_requested` khác effective model; unknown effective/auth details không fabricate.
- **AC/test plan:** fake transport/process tests no credentials/API; no unauthorized launch, exact model/auth/no-skill preservation, budget/limit capability disclosure, partial capture/timeouts/censoring, four independent status axes. Then **only after CP5-launch** một real smoke: tools/isolation/raw/pairing/ref resolution/grading reviewed; no auto fallback/reattempt.
- **Deliverables/evidence:** adapter contract tests + authorized smoke bundle/cost-usage availability/remaining blockers; pipeline errors leave evidence and grader NOT_RUN/ERROR as applicable.
- **Dependencies/blockers/risks:** CP2b/CP3b/CP4b and D02–D04 resolved for selected pair, approved exact attempts/quota/cost/limits; mini Luna UNKNOWN, Codex credential/executor current UNKNOWN. Account login docs/history không authorize trial.
- **Done/CP5-review:** review real smoke before pilot; model access/turn exit 0 không là task success. Native retries được logged/scoped; orchestrator không tự retry billed requests.

### P6 — Candidate signals, human exports và serial repetitions

- **Objective/scope:** candidate-only rules và review protocol; serial plan/run association cho N authorized repetitions, fresh context/workspace mỗi attempt; no scheduler framework.
- **Files/reuse:** P6 §4, approved observational codebook và P1 store/trial API; no selector/catalog changes.
- **Interface:** normalized/sanitized events + coverage + versioned rules → candidate_signals with raw refs; human input → annotations YES/NO/UNKNOWN/NA, evidence_type/confidence, reviewer/revision/disagreement/resolution; N plan → unique run IDs/repetition/authorization accounting.
- **AC/test plan:** >=2 equivalent attempts → `repeated_attempt`; >=3 equivalent + same signature + no significant observed progress → `suspected_unproductive_loop`; edit/transient/unchanged-state contexts require evidence. No auto official loop/skipped/premature labels, no grader outcome→behavior inference. Missing/censored→UNKNOWN; per-trial re-review >=20% sampling provenance; one-reviewer limitation. No overwrite/retry collision, resume only versioned offline derivatives/regrades, never silently resume live agent state.
- **Deliverables/evidence:** candidate/review fixtures, calibration on 3–5 existing traces after approval, sample/review manifests, N-plan dry-run, runbook; no extra live trials to “complete calibration”.
- **Dependencies/blockers/risks:** P2b + D05/D06/D08, stable source pointers; P5 smoke/review and task set/budget approval trước actual repetitions/pilot. Rules/sample selection bias recorded.
- **Done/CP6:** reviewed outputs/calibration disagreements/trace coverage; approve 5–8-task pilot separately; target 24 needs another expansion approval. Annotation revisions preserved, không claim inter-rater reliability với một reviewer.

## 6. Minimal offline vertical slice M01

### 6.1. Chọn input ít phụ thuộc nhất, Harbor-first nhưng không bắt full benchmark

**PROPOSED candidate:** existing CSV payment-reconciliation fixture, không SymPy cho first offline slice vì SymPy package/dataset/image chưa có local. Đây là reuse calibration fixture, không tự tuyển task suite. Harbor-first feasibility khảo sát trước; nếu khả thi, package đúng fixture vào native Harbor task/environment/grader conventions qua thin bridge. Không cần agent/LLM hoặc import installed agent classes; cách gọi environment/control API theo pin phải VERIFIED trước code.

**Offline tuyệt đối tại execution time:** images, Python/pytest, Harbor/runtime packages và verifier dependencies phải được chuẩn bị sẵn/pin local bằng một approval setup riêng. Không tự pull/build-fetch/download/install/login trong slice; `network=none`, no API client/import. Runtime thiếu → BLOCKED, không biến setup network thành “offline”. Nếu Harbor không thể chạy offline hoặc cần migration quá lớn, trình chọn isolated PoC fallback; thiếu isolation ở cả hai thì dừng ở validate/replay.

M01 không đòi mọi adapter/full native parser, behavioral signal, reviewer tool, 24 task, complete benchmark migration. Cần đủ P1 + P2a raw refs + P3a isolation + P4a unchanged verifier controls. **Không gọi Harbor `-a nop`/`-a oracle` chỉ vì chúng free-model**; dùng approved deterministic control driver/direct environment operations. Nếu native API bắt utility agent class thì trình scope riêng trước execution, không lén gọi agent.

### 6.2. Positive/negative controls và task readiness

| Control | Input / thao tác được đề xuất | Expected evidence, không tự chứng minh |
|---|---|---|
| Negative/base no-op | Fresh fixture snapshot, không sửa implementation, freeze và độc lập grade | Assertion-level seeded bug failure từ unchanged tests, integrity PASS; missing Python/pytest/collection errors không phải valid negative control |
| Positive/reference candidate | Fresh clone từ cùng snapshot; áp **đúng literal** report.py trong existing unit test sau approval/source hash pin, chỉ trong control clone | Functional acceptance pass và integrity PASS qua same frozen grader. Không tự xem đó là full task-level gold/AC coverage; không viết lại logic hoặc sửa tests để đạt pass |
| Integrity-negative (optional, explicit approval) | Disposable clone của control; thay supplied-test file theo existing integrity test scenario, giữ canonical grader tests nguyên bản | Integrity check FAIL dù functional suite có thể pass. Không sửa source/benchmark assertions; control record không phải agent trial |
| Isolation probes | Synthetic files/env/network canaries, riêng khỏi research inputs | Denied protected access và allowed workspace operation; actual secrets không là test payload |

Positive source source-of-truth là `tests/unit/test_agent_skill_poc.py::test_verifier_accepts_a_correct_implementation`; không import/call function vì nó chạy host verifier và deliberate tamper. Sau approval, static extraction payload thành **restricted versioned control artifact** có provenance/hash; không mount test module/source repo vào agent-like workspace. Chưa làm extraction ở lượt này. Nếu người dùng không duyệt candidate, positive control BLOCKED chờ reference do người nghiên cứu cung cấp; không invent oracle.

**PROPOSED calibration-only validation:** current YAML NOT_RUNNABLE được phép dry-run. Execution controls chỉ sau explicit control-scope approval và validation report riêng kiểm source/pins/isolation/grader/control identity; không bypass `runnable` validator của agent trial hoặc đổi task status. Lưu `run_kind=calibration_control`, control_type, model/agent NOT_APPLICABLE, task_outcome UNKNOWN khi AC chưa đủ. “Control ready/pass” chỉ phạm vi infrastructure/oracle calibration, không task READY hoặc research success. Representation mới này cần approval (D10).

### 6.3. Trình tự M01 tối thiểu

1. Validate one approved calibration YAML/config, no-skill/control-only mode và immutable pins; reserve unique attempt dirs, capture ownership/authorization/scope, raw collection paths trước execution.
2. Start approved locally available backend theo policy; inspect mounts/user/env/network, run synthetic boundary canaries trong baseline-equivalent workspace. Không reference/test contents trong namespace đó.
3. Create negative and positive fresh control workspaces từ cùng before manifest; negative no-op, positive apply approved exact payload; freeze snapshots/diff, stop writer processes. Không shared writable state giữa controls.
4. Mỗi output vào **fresh independent grader namespace** riêng; inject original tests/sample assets từ trusted control plane sau workspace freeze. Agent-like tools không còn chạy hoặc share writable volume với grader. Grader có thể đọc oracle để chấm, submitter không có đường đọc grader namespace trước đó.
5. Execute unchanged test selection/assertions, capture raw stdout/stderr/test report+collector errors. Add pytest JUnit/collection instrumentation chỉ khi adapter semantics được review; reports không bị discard khi nonzero. Bind raw test IDs → approved criterion mappings, unresolved mappings UNKNOWN.
6. Preserve raw bytes/hash/encoding và evidence index; produce sanitized control summaries, before/after/changes, four status axes/censoring, per-AC observed evidence nơi đã map. Usage/cost NOT_APPLICABLE vì không model, không fake trajectory/zero-token event.
7. Resolve at least failing negative test/result và passing positive evidence bằng stable ID tới exact raw locator/hash; validate artifact completeness against phase capability manifest. Seal bundle, review CP4a/M01; không launch agent hoặc mark READY.

### 6.4. Isolation/leakage/artifact acceptance gate

| Gate ID | Pass evidence bắt buộc |
|---|---|
| VS-01 Source | Exact task/baseline/control/verifier/environment hashes; protected repo/benchmark/test source unchanged; both fresh workspaces share approved baseline identity |
| VS-02 Boundaries | Negative probes denied: parent/source repo/docs/task metadata/evaluation/observation/reference/hidden grader/raw store/other trial; env secret canary không inherited; no host/Docker socket; allowed workspace write observed |
| VS-03 Oracle protection | No private oracle in prompt/workspace/mount ancestors/git history/image layers của agent-like namespace; inspect image provenance/history và safe content/path canaries. Grader resources only in isolated grader after freeze; no live tool backchannel |
| VS-04 Controls | No-op functional FAIL with real test evidence; reference candidate PASS theo same unchanged verifier và integrity PASS. Failure/Error/Timeout axes rõ; count thay đổi từ historical 19 phải investigated, không “fix” assertions |
| VS-05 Grading | Original raw reports, test IDs nếu available; mapping/coverage refs; per-AC UNKNOWN cho unavailable mapping, task_outcome UNKNOWN nếu chưa full approved rubric; grader COMPLETED có thể tests FAIL |
| VS-06 Artifacts | Unique run dirs; source/config/pin/approval manifest, lifecycle/errors, isolation report, before/after/full change manifest/patch, native grader logs/results, grade summary/status, evidence index/sanitized map. Missing/combined streams recorded, không placeholder raw trajectory như đã chạy agent |
| VS-07 Evidence retention | Raw immutable hashes, restricted ACL effective, sanitized export không secret canary; stable IDs resolve exact events qua internal mapping; hash/path/permission mismatch must fail clearly |
| VS-08 Offline/no-overwrite | No outbound/runtime auto-fetch/LLM/client/credential access; no run overwritten; failure/timeout giữ partial evidence; teardown chỉ trong authorized ephemeral scope sau capture/durable persistence |

Thin M01 bundle dùng architecture §12 directory convention; `raw/agent/*` NOT_APPLICABLE (không có agent), `raw/grader/*` thật, `normalized_events.jsonl` có thể chỉ wrapper/grader events hoặc NOT_AVAILABLE nếu P2a chỉ index raw. Availability rõ theo manifest, không claim agent telemetry verified. Annotation/review có thể mở raw evidence trước full timeline exporter; full normalized extraction là P2b deliverable, không bị bỏ khỏi scope v1.

Image/runtime config chỉ là claimed policy; canary denial là evidence enforcement trong scope, không chứng minh chống mọi kernel escape hoặc adversarial test introspection. Các oracle trong same grader interpreter không có cryptographic secrecy; grader không chứa credentials/host access. Residual threat giữ trong report.

## 7. Interface, status và reproducibility contracts xuyên phase

| Boundary | Required output / rule |
|---|---|
| Task → runtime | Only agent_input rendered/public allowlisted baseline files; rest host-only. Public constraints needed by agent phải nằm input, không lấy hidden evaluation làm prompt |
| Validate → execute | Structural_valid, gaps/readiness và authorization tách riêng; no task READY mutation. Block model khi wrong agent/model/auth/no-external-skill/requested budgets chưa duyệt |
| Output → grader | Frozen submission hash + unchanged oracle/grader/env versions; raw report retains native status, AC source_evidence không tự thành observed_evidence |
| Telemetry → events → review | Native raw index/ID/encoding/hash; evidence IDs stable across sanitizer/codebook revisions; normalized event IDs không thay native call_id. Candidate rules tách human revisioned annotation |
| Error/status | execution_status VALID/INVALID_INFRA/INVALID_PROTOCOL/INCOMPLETE/UNKNOWN; termination_reason native+mapped; grader_status COMPLETED/ERROR/TIMEOUT/NOT_RUN; task_outcome SUCCESS/PARTIAL/FAILURE/UNKNOWN, theo task spec |
| Time/censoring | Timeout vs budget vs infra interruption vs partial trace/unobservable; retain censoring_reason/observation_window/trace_completeness; missing fields không NO, không fabricate event timestamp |
| Metadata/pins | Task/version/family/original/variant, harness/source hash (dirty sources captured secret-free), agent/executable/version, backend/runtime/image/dataset/grader pins, requested/effective model+reasoning/auth_mode non-secret, budgets/enforcement support, raw/usage/cost availability |
| Repetitions/retry | Unique run_id each attempt, same pinned baseline fresh workspace/session, repetition_index/retry_of; serial scheduling only. No auto model/auth fallback, no orchestration billed retry, no overwrite; resume only versioned offline derive/regrade |

Effective model/reasoning unknown không được copy requested thành effective. Token/cost log giữ scopes: mini response + embedded response; Codex turn aggregate; unavailable cost không phải free hoặc USD 0. Env hash chỉ canonical non-secret reviewed manifest, không dump process environment. Unsupported hard cost/token enforcement phải được approve/capability-report, không giả có bằng config.

## 8. Decision/risk register và default đề xuất

Tất cả defaults ở bảng này là **PROPOSED**, chưa được duyệt. “Không chặn P0/P1-core” không có nghĩa có thể lấp giá trị UNKNOWN hoặc vượt gate sau đó.

| ID / quyết định | Evidence/status + risk | Chặn giai đoạn nào? | Proposed default / resolution evidence |
|---|---|---|---|
| D01 Harbor/Docker feasibility | Historical BLOCKED; current UNKNOWN, packages/images/API path chưa verified | Không chặn P0 gap report/P1-core; **chặn M01 P3a** nếu không có backend | Harbor+Docker first. Read-only recheck, pin API/runtime/images; không auto start/install/pull. Fallback chỉ sau approval + isolation proof; thiếu cả hai → validate/replay only |
| D02 Codex credential isolation | Historical ChatGPT probe có response, CSV helper failed; trusted/runtime/tool auth surface UNKNOWN | Không chặn offline P0/P1/M01 (no credentials); **chặn Codex P5 model smoke** | Không mount home/.codex hoặc forward credential env cho tools. Native boundary proof hoặc approved mechanism trước login/launch; không tự đổi API auth |
| D03 Agent–model compatibility | mini Luna exact pair UNKNOWN; Codex requested Luna historical turn không proof current effective model/tools | Không chặn core/control slice; **chặn chosen-pair P5 smoke gate** | Giữ selected Luna/auth; fake tests + authorized exact-pair smoke. Unsupported pair báo blocked/needs adaptation, không fallback model âm thầm |
| D04 Runtime/reasoning/cost budgets | Mini PoC hardcoded limits, Codex effective settings/quota/enforcement UNKNOWN | Source pin/resource/time controls **chặn M01**, model reasoning/cost **hoãn tới P5** | Offline runtime explicit reviewed wall/resource cap; model/API disabled. Smoke không launch khi budgets/attempts/effective-setting availability chưa duyệt; no fabricated seed/cost |
| D05 Equivalence/failure signature/progress | Thresholds 2/3 đã chốt, matching/progress operational rules PROPOSED | Không chặn core/M01/native capture; **chặn P6 rule outputs/pilot metrics** | Conservative exact-match candidate first, actor/edit/transient/state refs; missing state/progress UNKNOWN. No automatic official annotation/failure |
| D06 Reviewer sampling | Calibration 3–5, re-review >=20% + uncertainty/random specified; denominator/split/reviewer IDs PROPOSED | Không chặn core/M01/smoke data capture; **chặn pilot annotation claims** | All attempted pilot run IDs as proposed denominator; ceil20%, both targeted+random where possible, stored seed/frame; single-reviewer limitation explicit. Need user approve concrete sample policy |
| D07 Repetition/retry/resume policy | Unique IDs/no-overwrite specified, N/budget not approved | Contract tests P1 cần agreed semantics; actual N **hoãn trước pilot** | Dry-run planned N only; serial, fresh context, no automatic retry; explicit authorized cap and new run_id for retry |
| D08 Artifact permissions/redaction/retention | Raw privacy/stable-ID policy specified; path/ACL/retention duration UNKNOWN | Test temp policy **chốt CP0/P1**; actual restricted store **chặn P2a/M01 raw capture**; shared export/long retention before sharing | Owner-only local storage, no auto-delete, sanitized views default, internal map restricted, no raw secrets printed. Verify effective OS ACL before real capture; retention TTL chờ user, không silently retain/delete theo default |
| D09 Calibration task/reference/control source | CSV local; standalone approved reference chưa có, unit literal only candidate | Không chặn P1 validation of drafts; **chặn positive-control M01** | Approve exact existing literal/hash or user-provided reference, no new ground truth. Pin baseline/oracle, separate controls approval. No-op fails due tests, không do infra |
| D10 AC mapping/readiness/calibration-only mode | Current examples NOT_RUNNABLE, mapping incomplete; limited control mode PROPOSED | P1 draft validator không bị chặn; **chặn runnable task smoke**; M01 cần limited-scope decision | Allow explicit infrastructure-only controls with reviewed test/check mappings, unreviewed criteria UNKNOWN/task_outcome UNKNOWN; never promote READY or bypass agent validator |
| D11 Offline dependency/image availability | Harbor/SymPy chưa cài/materialize theo report, no current local image evidence | Không chặn core; **chặn strict-offline M01** | All artifacts cached/pinned trước execution qua separate setup approval; no network/auto-fetch in controls, missing → BLOCKED |
| D12 Threat scope/oracle leakage | Cwd/temp dir inadequate, grader arbitrary imports and introspection risk | Chốt minimum policy trước P3a/M01, credential extension trước P3b | Mount/history/env/network negative canaries + stop/freeze/isolated grader; residual kernel/introspection risks disclosed. Không coi secret test contents protected from same-process submitted code |

**Giới hạn giữ nguyên:** Codex native timestamps thiếu; no full intermediate edit history; PoC JSON chưa structured per-test; Harbor runtime/native/ATIF/grader validation chưa có. Scope common-observable metrics mới so cross-agent; không tự infer internal reasoning, task outcome từ events hoặc behavior từ outcome.

## 9. Testing strategy, evidence gates và prompt triển khai P0/P1

### 9.1. Test layers và stop rules

| Layer | Khi nào / scope | Pass evidence |
|---|---|---|
| Document/source audit | P0, read-only | Version/source hashes/ref existence/capability labels, decision register; historical vs current rõ |
| Unit contracts/store | P1, future approval | Validation side-effect guards, Windows paths/symlinks/junction policy, no overwrite/exclusive ownership, immutable partial/final transitions; dependency-free fake transports |
| Offline trace replay | P2, future approval | Exact pointers/pairing/raw hash, embedded responses, malformed/BOM/truncation/missing fields, sanitized canaries stable IDs |
| Runtime integration no model | P3a/P4a, **separate authorization** | VS-01–08, real independent controls, effective isolation/resource/ACL checks, raw completeness |
| Agent adapter fake tests | P5 code scope | No network/model calls, correct selected config/budgets/status capture, no auth substitution |
| Exact-pair live smoke | P5 explicit model approval | Native successful tools or honest blockers, raw+grade bundle, usage/cost scope; not surrogate fixtures |
| Review/repetition tests | P6 before pilot | Candidate-only boundaries, sample/revision/disagreement provenance, censoring denominators, serial fresh-attempt/no-overwrite |

Target only tests for approved changes; không rerun unrelated benchmark/suite để “tăng confidence”. Existing PoC tests có host subprocess/prepare/verify behavior; không chạy toàn module khi current authorization chỉ P1 static/dry-run tests. No-output/missing metadata là failure/gap report, không synthesize pass. Nếu test cần dependency install/runtime change/model call ngoài scope thì dừng phần phụ thuộc, hoàn tất phần độc lập và báo blocker.

### 9.2. Prompt triển khai **P0/P1-core** — để user review/copy sau này, chưa thực thi

```text
Triển khai CHỈ P0 và P1-core theo docs/registry/harness_implementation_plan.md v0.1,
sau khi tôi duyệt prompt/file plan này. Đọc bốn specs hiện tại và kế hoạch; nếu
chúng đã đổi version hoặc paths đã tồn tại, đối chiếu diff rồi giữ thay đổi người dùng.

1. Preflight git status/diff/branch; hash protected tracked/untracked sources.
   Không reset/clean/commit/push hoặc overwrite existing files.
2. P0: soạn docs/poc/harness-preflight/preflight_report.md và
   docs/registry/calibration_inputs.md. Chỉ read-only environment/version/image
   metadata probes được duyệt, không in credentials/config secrets, không start
   Docker/WSL/container, import model clients, install/login/download hoặc run tests
   của benchmark. Giữ Harbor 0.25.0/source pin là candidate; report UNKNOWN/BLOCKED
   nếu chưa có runtime. Không tự áp reference hoặc promote task READY.
3. P1 chỉ tạo files trong hàng P1 ở §4: evaluation/__init__.py, contracts.py,
   store.py, scripts/gr2_eval.py, tests/unit/test_eval_contracts.py và
   tests/unit/test_eval_store.py. Reuse stdlib/PyYAML và existing pure hash logic;
   không thêm dependency/registry/schema engine hoặc sửa existing PoC scripts.
4. Implement four-section Task YAML loader/config validator, draft-vs-runnable
   reports, multi-label rules và source_evidence/observed_evidence split.
   Chỉ materialize agent_input sau future execution approval; dry-run hiện tại
   không copy workspace/task, reserve run, call subprocess/network/credentials.
   Validating current draft CSV phải giữ NOT_RUNNABLE và full blocker list.
5. Implement write-once store API với exclusive run reservation, ownership marker,
   partial/finalize metadata và no-overwrite. Test API chỉ trong private test tmp
   scope; không create live run. Không implement agent execution/Harbor bridge,
   independent controls, trace parser, candidate signals hoặc live resume ở P1.
6. Chạy targeted unit tests mới, không chạy whole existing PoC test module vì
   module đó có host prepare/verify subprocess. Guard subprocess/network/model
   imports trong dry-run tests. Nếu thiếu dependencies: báo blocker, không install.
   Chỉ ghi validation report vào new explicit output path hoặc stdout đã sanitize.
7. Giữ nguyên no_external_skill; Codex gpt-6-luna + ChatGPT sign-in, mini
   openai/gpt-6-luna + separate API auth conditional. Không gọi agent/model/API,
   không đổi model/auth, selector, skill registry, grader/assertions hoặc benchmark.
8. Kết thúc bằng files changed, diff, targeted test evidence, protected hashes,
   VERIFIED/UNKNOWN/BLOCKED, decision register cần duyệt và đề xuất M01 pull-forward.
   DỪNG tại CP1-core; không tự setup runtime hoặc chạy slice/controls/model smoke.
```

Prompt này là nội dung kế hoạch, **không phải quyền thực hiện trong lượt hiện tại**. Khi copy/approve cần chốt D08 test/storage scope và file ownership. Nếu user chỉ duyệt code P1 nhưng không environment probes thì P0 dùng historical audit, giữ current feasibility UNKNOWN.

### 9.3. Approval riêng để đi từ P1-core tới M01

Sau CP1 review, cần duyệt rõ: chọn backend/pins và setup permissions (D01/D11); one CSV calibration candidate + positive literal/control scope (D09/D10); resource/stop/teardown policy; storage/ACL/redaction (D08); minimum canaries/threat scope (D12). Sau đó mới implement/run thin P2a/P3a/P4a đúng §6. Không cần chốt Codex auth, Luna compatibility, model cost/reasoning, full P6 signals hoặc 24 tasks để chạy no-model controls.

Trước bắt đầu **P0/P1-core**, người dùng cần duyệt: (a) file/module plan và checkpoint semantics, gồm M01 là milestone khác; (b) P0 read-only probe scope hay chỉ dùng audit có sẵn; (c) test temp/report paths và no-overwrite/privacy policy; (d) giữ CSV/reference là candidate để nghiên cứu duyệt sau, không chạy control hoặc tự đặt oracle. Các defaults/backend switch/setup/smoke/pilot vẫn chờ quyết định tương ứng.

**Kết quả lượt lập kế hoạch:** chỉ tạo file này, đọc docs/audits/source/fixtures và kiểm tra tài liệu. Không implementation, dependency/runtime mutation, login/download/API/model/tests/controls/trial hoặc readiness promotion. Dừng chờ review.
