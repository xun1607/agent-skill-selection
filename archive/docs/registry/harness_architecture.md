# GR2 — Evaluation Harness Architecture

**Version:** DRAFT v0.1 · **Date:** 2026-10-30 · **Execution approval:** NOT AUTHORIZED

Reproducible, isolated, observable flow: task YAML → agent trial → raw telemetry → independent grading → artifacts/candidate signals → human annotation. V1 dùng local filesystem và một process điều phối tuần tự; không dashboard, distributed scheduler, database, formal model checker hoặc tự động behavioral judgment. Đây là thiết kế, chưa có implementation mới.

## 1. Quyết định, nguồn và mức xác minh

| Nhãn | Ý nghĩa |
|---|---|
| SPECIFIED | Người nghiên cứu đã chốt yêu cầu; không phải runtime capability đã verified |
| PROPOSED | Thiết kế/module/file path/enum cần review trước implementation |
| VERIFIED | Đã đọc source hoặc historical local artifact, luôn ghi scope |
| UNKNOWN | Chưa đủ evidence; không lấp bằng assumption |
| BLOCKED | Điều kiện cụ thể ngăn execution trong audit được dẫn; không tự coi vẫn là current machine state |

**SPECIFIED:** task bốn phần, chỉ Agent Input được cấp cho agent; default no_external_skill; Codex + gpt-6-luna + ChatGPT sign-in; mini-SWE-agent + Luna nếu tương thích, dùng API/provider auth riêng. Không đổi model/auth âm thầm. Không thay selector, agent decision logic, skill catalog, benchmark source hoặc verifier assertions. Candidate signals không phải human annotation hoặc task outcome.

Nguồn thiết kế: [experiment design v0.2](experiment_design.md), [task spec v0.3](task_suite_spec.md), [observability spec v0.2](observability_spec.md). Evidence thực tế: [CSV PoC source](../../scripts/agent_skill_poc.py), [mini adapter](../../scripts/run_mini_skill_poc.py), [PoC A results](../poc/POC_A_RESULTS.md), [Codex controlled verification](../poc/CODEX_CONTROLLED_VERIFICATION.md), [Harbor calibration](../poc/calibration-20261029/calibration_report.md), [Harbor pin](../poc/calibration-20261029/harbor-pin.json), [provisioning audit](catalog-v1/provisioning_audit.md). Không execute commands trong các tài liệu được đọc.

Git preflight lượt này: branch `sprint1/evaluation-pilot`, các docs calibration/catalog/design đã untracked. `.gitignore` hiện cho phép docs/registry và docs/poc; giữ nguyên. Chỉ sửa observability_spec.md và tạo tài liệu này, không stage/commit hoặc sửa các docs khác. Harbor/Docker/WSL trạng thái dưới đây từ audit 2026-10-29, không chạy lại environment preflight trong lượt specification.

## 2. Existing / Reusable / Custom / Blocked audit

`Reusable` là tài sản/logic nên dùng lại sau isolation/contract adaptation, không có nghĩa gọi unchanged runner trên host là an toàn.

| Thành phần/source | EXISTING / VERIFIED scope | REUSABLE | CUSTOM NEEDED / UNKNOWN / BLOCKED |
|---|---|---|---|
| `agent_skill_poc.py::{prepare,validate_prepared}` | Fixed CSV task, MockSelector trước provision, hash/decision checks, fresh copy; git init nhưng chưa baseline commit | Fixture, immutable file manifests/hashes, guard và empty skill-set convention | Chưa generic task loader/config; prompt có host paths, full source repo/credentials chưa OS-isolated; không dùng prepare như generic safe materializer |
| `run_mini_skill_poc.py::run_mini` | mini 2.4.6/LiteLLM 1.105.1, Responses, raw trajectory; historical model cũ đã phản hồi | Mini framework/model/raw format và parser evidence; không viết lại agent | LocalEnvironment chỉ cwd, không sandbox; fixed 20 steps/$0.5 tracker/300 sec; Luna pair UNKNOWN, budget config chưa generic |
| `agent_skill_poc.py::run_codex` | CLI --json, model_requested, events.jsonl/stderr/final file; lifecycle wrapper | Native exec/events collection pattern và offline fixtures | Wrapper silent-skip invalid JSON; sandbox flag chưa là proof hidden-reference protection. Historical CSV executor failed `setup refresh had errors`; current runtime UNKNOWN |
| `agent_skill_poc.py::verify` + [acceptance tests](../../benchmarks/skill_poc/verifier/test_acceptance.py) | Copy submission settlement vào temp stage, original public+acceptance tests, aggregate checks; historical 19 tests | Giữ nguyên assertions, independent grading idea và integrity checks | Temp directory trên host không sandbox cho untrusted imports; cần isolated grader adapter, exact test-ID/AC mapping và structured report; không gọi host verify với untrusted output |
| Existing manifests/patch/logs | Before snapshot, native mini/Codex artifacts, verifier logs | Historical read-only fixtures, raw source semantics | Patch chỉ original *.py, thiếu new/non-Python files/full edit history; cần complete before/after manifest + diff coverage |
| Registry/contracts/skill provisioning | Reviewed-package lock/hash checks; registry task-request v1.0 tồn tại | Hash/path checks và source provenance; no_external_skill path | Task YAML v0.3 không phải registry task-request; cần explicit adapter, không mở rộng selector/catalog để ép khớp |
| Installed mini `environments/docker.py` | Static read: DockerEnvironment có image/cwd/env/forward_env/run_args, constructor starts container | Candidate tool-environment backend, giữ agent/model logic | Chưa instantiate/test; Docker dependency BLOCKED theo calibration. Defaults không tự đáp ứng non-root/network/mount policy; forward_env cần allowlist |
| Harbor 0.25.0, commit `fdba28fc411e47e8765420a1a063b4918fce3def` | Pin + static source audit, chưa install/run | Candidate task/runtime/grader integration qua adapter riêng | Historical BLOCKED: Docker daemon unavailable, WSL stopped, Harbor absent; venv Python 3.11.1 < requirement >=3.12; dataset/image pins UNKNOWN |
| GR2 evidence/review layer | Specification và historical raw formats | Reuse native data, không thay raw bằng ATIF | Loader/orchestrator/isolation proof, normalization, evidence index/resolution, sanitizer, candidate signals và human export chưa implement |

Source locations cho registry: [contracts.py](../../src/skill_selection/registry/contracts.py), [schemas/v1](../../src/skill_selection/registry/schemas/v1/), [PoC tests](../../tests/unit/test_agent_skill_poc.py). Các fake-process tests là fixture/contract evidence, không chứng minh live agent-model/isolation.

## 3. Harbor hybrid hay existing runner?

**PROPOSED decision: giữ Hybrid như hướng có điều kiện, chưa adopt Harbor làm runtime mặc định.** GR2 kiểm soát task contract, evidence, AC mapping và review; Harbor là backend thay thế được. Existing runners giữ nguyên làm reference, không biến một wrapper cwd thành sandbox.

| Capability | Harbor documented/static-source capability | Locally verified | Gap/decision |
|---|---|---|---|
| Task loading | SWE loader/template có datum, Dockerfile, tests và solution script theo calibration §4 | Chưa load `sympy__sympy-20590` | Loader đọc toàn test split metadata, chưa pin dataset revision; cấm tự fetch whole benchmark để thử |
| Isolation/repetitions | Có environment/trial abstractions theo audit/pin | Không có container/trial control pass | BLOCKED theo preflight lịch sử; cần mount/network/leakage evidence và runtime/version riêng |
| Mini/Codex adapters | Installed adapters/native collection + ATIF conversion theo calibration §5 | Chưa run Harbor agent | Exact Luna/auth versions và native completeness UNKNOWN; documented presence không là compatibility pass |
| Grader | SWE template có reward và conditional report.json/tests_status | Chưa no-op/reference controls | Per-test/F2P/P2P schema/runtime UNKNOWN; không chỉ giữ reward rồi tuyên đủ grading |
| Raw artifacts | Paths/config/result/logs được static-audited | GR2 PoC raw có thật, **không** Harbor raw | ATIF có fallback IDs/zeros/cost allocation; phải giữ native refs và derived provenance |
| Migration cost | Tái dùng benchmark packaging/runtime nếu qua gates | Chưa đo effort/runtime cost | GR2 task bridge/evidence adapters vẫn custom; không migrate trước proof nhỏ |

Minimal proof sau **approval riêng**: chuẩn bị đúng pin/runtime → một task package được pin → no-model base/no-op và reference controls → thu native grader reports/mount checks → review → một explicitly authorized smoke cho agent/config đã chọn. No-op/oracle utility classes vẫn là execution path cần scope approval cụ thể, không tự gọi vì chúng không dùng LLM. Không tải benchmark/image/install ở lượt này.

**Fallback nếu Harbor blocked:** local CSV fixture + GR2 orchestration mỏng, reuse native mini hoặc Codex execution pattern và unchanged verifier assets, trong runtime isolation **đã verified** (container/VM/restricted tool backend). Mini có thể dùng DockerEnvironment sau kiểm policy; container backend không giải quyết được Docker daemon unavailable. VM/backend khác chỉ là option cần duyệt, chưa verified. Nếu không có isolation phù hợp hoặc credential separation, fallback là **offline replay/validate-only**, dừng live trial; không chạy LocalEnvironment trên host để vượt blocker.

## 4. Logical architecture và trust boundaries

```mermaid
flowchart TD
  subgraph HOST[Trusted host control plane - agent cannot read]
    TASK[Task YAML: Metadata / Agent Input / Evaluation / Observation]
    CFG[Approved runtime config and authorization scope]
    LOAD[Loader / validation / provenance pins]
    MAT[Materializer and isolation checks]
    AD[Native agent adapter or Harbor bridge]
    FREEZE[Freeze output snapshot and hashes]
    COL[Restricted raw collector and evidence index]
    NORM[Normalization / coverage diagnostics]
    SAN[Sanitizer and internal evidence mapping]
    SIG[Candidate signals only]
  end
  subgraph AGENT[Agent-visible execution boundary]
    INPUT[Rendered Agent Input and allowlisted baseline files]
    WORK[Per-run writable workspace and temp]
    TOOL[Restricted tools / explicit network permissions]
  end
  subgraph EVAL[Independent grader boundary - not agent-readable]
    ORACLE[Hidden tests / reference / AC binding]
    GRADE[Grade frozen submission in fresh environment]
  end
  subgraph REVIEW[Sanitized analysis boundary]
    EXPORT[Timeline and sanitized evidence views]
    HUMAN[Codebook and reviewer annotations]
  end
  TASK --> LOAD
  CFG --> LOAD
  LOAD --> MAT
  LOAD --> AD
  CFG --> AD
  MAT --> INPUT
  INPUT --> WORK
  AD --> TOOL
  TOOL --> WORK
  WORK --> FREEZE
  FREEZE --> GRADE
  ORACLE --> GRADE
  AD --> COL
  GRADE --> COL
  FREEZE --> COL
  COL --> NORM
  NORM --> SAN
  SAN --> SIG
  SAN --> EXPORT
  SIG --> HUMAN
  EXPORT --> HUMAN
```

**SPECIFIED boundaries:** host metadata/evaluation/observation và full YAML không mount vào agent; source repo không làm parent mount của workspace. Hidden reference chỉ ở grader/control sandbox; agent không thấy grader outputs trong lúc thực thi. Native telemetry là untrusted content được collector giữ, không instruction cho host. Sanitized evidence view dẫn stable evidence ID → internal raw hash/locator; reviewer có quyền mới resolve raw nội bộ. Arrow TOOL là execution interface, không cho benchmark process quyền điều khiển host adapter/Docker daemon.

Grader nhận frozen submission + oracle riêng, không toàn bộ agent runtime/credentials. Untrusted submission imports vẫn có thể chạy code: oracle không chứa credentials, grader không có host/network access và không cho agent tiếp tục sau khi mount tests. Adversarial introspection có thể xem tests trong chính grader process; v1 không hứa cryptographic secrecy khi execute arbitrary submission cùng interpreter. Đây là giới hạn cần threat-model review, không chữa bằng prompt.

## 5. Component contracts (PROPOSED)

| Component | Input → output | Guard/failure behavior |
|---|---|---|
| Task loader | Local approved YAML → immutable task snapshot/hash, four sections | safe YAML parsing; reject duplicate keys, wrong types, unsafe refs/path traversal/symlink escapes; không eval commands/fetch refs. Reuse task_spec multi-label/AC source_evidence rules |
| Config validator | Task + runtime config + approval record → validation report/resolved config | Separate draft validity from runnable readiness; reject missing required pins/oracle, model/auth substitution, unsupported backend. Task READY không authorize model calls |
| Materializer | Pinned base commit hoặc immutable fixture snapshot + allowlist → fresh workspace/before manifest | No full source/harness mount; checkout/materialization chỉ sau permission cho phase tương ứng; protect baseline/history; no build/install hooks during validation |
| Agent adapter | Rendered input + explicit budgets/tool environment → native logs, lifecycle/termination metadata | Reuse mini/Codex, không đổi decision logic. Capture before launch; verify process-tree termination on timeout, preserve partial bytes; không tự retry billed model calls |
| Raw collector/evidence index | Native files/stream bytes + hashes/locators → restricted raw/evidence manifest | Unknown event fields giữ nguyên; no console dump of secrets; separate native/harness records, source clocks, actual encoding. File absent là missing/diagnostic, không empty success |
| Normalizer | Restricted raw + pinned adapter → events/timeline/coverage diagnostics | Native IDs/indexes, nested FormatError, UTF-16, unmatched call preservation theo observability. No fabricated timestamps/reasoning/cost |
| Sanitizer/export | Restricted events/raw locators → sanitized view + internal redaction map | Stable evidence IDs; sanitized export không lộ internal secret-bearing paths/content; raw immutable. Resolver hash mismatch/unresolved → error, không nearest-event fallback |
| Candidate signal calculator | Eligible sanitized events + coverage + rule version → review candidates | repeated_attempt >=2; suspected_unproductive_loop >=3 + equivalence/signature/no-significant-progress evidence; state/transient/edit contexts riêng. Redaction che mất evidence cần thiết thì UNKNOWN, không đoán hay leak raw để lấp. Không sinh official annotations, task outcomes, loop/skipped/premature verdicts |
| Grader adapter | Frozen submission + pinned grader/oracle/environment → raw report, criterion_results | Same output hash được lưu; independent fresh grading; unchanged tests/assertions; retain native tests/F2P/P2P only when supplied; missing coverage → UNKNOWN, reward không thay AC |
| Trial store/annotation export | Snapshots + four status axes + artifacts/versions → sealed attempt record và revisioned derived exports | Filesystem exclusive creation/atomic finalize; no overwrite existing run. Human results lưu riêng với reviewer_id/codebook/revision/disagreement/resolution |

Interfaces mô tả dữ liệu, không là classes đã implement. Loader generic không gọi `prepare` vốn hardcode task/MockSelector/host prompt. Verifier adapter không sửa assertions để khớp output hoặc task subtype. debug_only/test_writing/refactor vẫn cần oracle được người nghiên cứu cung cấp/duyệt theo task spec, chưa có generic grader tự suy success.

## 6. Runtime config và run identity

Task YAML chỉ giữ Metadata/Agent Input/Evaluation/Observation. **PROPOSED** experiment config tham chiếu task versions và giữ agent/runtime/auth/budget/repetition; không chứa credentials. Một logical trial key gồm task_id/version + family/variant + agent/version + model_requested + runtime config hash + repetition_index. `run_id` là một attempt duy nhất; reattempt có run_id mới, `retry_of`/reason và cần authorization còn đủ scope.

```yaml
schema_version: gr2.experiment.v0.1
phase: calibration                  # calibration / smoke / pilot / expansion
task_refs: []                       # approved local paths + task hash/version
backend: null                      # harbor / isolated_existing; chưa chốt backend
agent: codex_cli
model_requested: gpt-6-luna
auth_mode: chatgpt                  # metadata, không credential/token path
reasoning_requested: null           # UNKNOWN/chưa chốt, không tự lấy client default làm observed
skill_mode: no_external_skill
repetitions: 1                     # minh họa config, không authorize chạy một trial
seed: null                         # nếu provider/agent không hỗ trợ thì unavailable
budgets: {wall_seconds: null, steps: null, tokens: null, cost_usd: null}
authorization_ref: null             # cần trước model smoke; không dùng null như approved
```

Real config phải chốt budgets/repetition và supported controls trước runnable execution; không giả có hard token/cost enforcement khi adapter chỉ đo after-the-fact. Codex ChatGPT quota khác API spend; cost unavailable không được ghi 0. Seed nếu không được hỗ trợ không bảo đảm deterministic; reproducibility là pins/protocol/evidence, không lời hứa bit-for-bit LLM output.

Mỗi run lưu tối thiểu:

| Nhóm | Fields / evidence |
|---|---|
| Task/source | task_id/version/family/original_instance_id/variant_id, task snapshot/hash, base commit/snapshot và grader_version |
| Runtime | agent/version, executable/package source identity, backend/version; harness commit + dirty diff/source hash nếu cần (không secret); environment manifest/hash và image digest khi có |
| Model/auth | requested/effective model riêng (effective null khi không native-recorded), auth mode/provider/effective endpoint nếu biết; reasoning requested/effective/unavailable |
| Protocol | phase, repetition, seed support, skill mode + built-in instructions/discovery coverage, tool/network/writable policy, authorization scope, budgets và enforcement capability |
| Results | execution_status, termination_reason/native reason, grader_status, task_outcome, outcome_usable; usage/cost với scope/source/availability; errors |
| Evidence/coverage | raw trace/log refs, before/after/full change manifest/patch, timeline, per-AC grader report; censoring_reason/observation_window/trace_completeness và supporting refs |

**PROPOSED environment hash:** canonical hash của reviewed environment manifest (image digest, runtime/dependency pins, relevant tool versions, mount/network/user/limits config). Không hash/dump credential values hoặc toàn process environment. Hash config không chứng minh enforcement; isolation report và controls là evidence riêng. Byte hashes/pins chứng minh identity, không chứng minh task correctness hoặc license compliance.

## 7. Trial lifecycle và stage gates

Đây là lifecycle kỹ thuật, không behavioral state machine của agent. **PROPOSED:** VALIDATE → RESERVE → MATERIALIZE → BASELINE/CONTROL CHECK → EXECUTE → STOP/CAPTURE → FREEZE → GRADE → NORMALIZE/SANITIZE → SEAL/REVIEW. Failure ở bất kỳ phase nào đi qua preservation/finalization, không bỏ run. Controls pin theo task/environment/grader; thay baseline/pin phải invalidate cached control evidence. Thu baseline trước agent sửa và chấm đúng frozen output sau trial.

**SPECIFIED stage gates:**

| Gate | Điều kiện/evidence | Quyền cần có |
|---|---|---|
| G0 — offline spec/validate/replay | Local refs/hashes/schema, historical replay/coverage; không execute benchmark/model | Chỉ scope chuẩn bị đã duyệt; không tự tạo execution readiness claim |
| G1 — environment/oracle validation | Pinned runtime/source, filesystem/network/credential isolation checks, fresh baseline/no-op/reference controls và grader reports | Duyệt environment preparation/materialization/controls riêng; không model, không tự install/download/start services |
| G2 — explicitly authorized model smoke | G1 đạt; task/config/agent/model/auth, số attempts, budgets/quota, environment và stop rules được duyệt | Explicit approval riêng cho smoke; mini API và Codex ChatGPT scope riêng; không đòi trajectory mới trước smoke |
| G3 — evidence review | Native trace/encoding/pairing/evidence resolution/sanitization/grader/artifact completeness và actual cost/usage reviewed | Review checkpoint; smoke pass không tự mở pilot |
| G4 — exploratory pilot 5–8 tasks | Approved task records/oracles/coverage + per-phase budget/repetitions; calibration annotation 3–5 traces, re-review >=20% trials | Approval pilot scope riêng; không tự chọn tasks để đủ quota |
| G5 — expansion | Pilot evidence/limitations/annotation disagreements/budget được review | Approval riêng trước target 24 (4/10/5/5) hoặc thêm repetitions/configs |

Authorization record là external decision được host lưu với scope/time/approver/evidence ref; boolean trong user-supplied task không tự cấp quyền. Spec/task READY/ChatGPT login state đều không thay approval.

## 8. Four status axes, censoring và failure handling

| Field | Contract |
|---|---|
| execution_status | Theo task spec: VALID / INVALID_INFRA / INVALID_PROTOCOL / INCOMPLETE / UNKNOWN; nói validity/protocol, không success |
| termination_reason | Native reason + mapped COMPLETED / WALL_TIME_LIMIT / STEP_LIMIT / TOKEN_LIMIT / COST_LIMIT / MODEL_REQUEST_ERROR / TOOL_EXEC_ERROR / CANCELLED / UNKNOWN, khi evidence đủ |
| grader_status | COMPLETED / ERROR / TIMEOUT / NOT_RUN; grader COMPLETED với tests fail vẫn COMPLETED |
| task_outcome | SUCCESS / PARTIAL / FAILURE / UNKNOWN theo AC/partial policy đã duyệt; thiếu rubric/mapping/evidence thì UNKNOWN, không tự grade từ pytest pass count |

Tool failure được recover không tự làm execution invalid. Timeout/budget limit theo protocol có thể VALID; host/collector interruption có thể INCOMPLETE/INVALID_INFRA theo evidence. Grader error/timeout không tự thành task failure. Có thể lưu per-AC evidence cho invalid run nhưng outcome_usable=false khi validity ảnh hưởng kết luận.

Giữ `censoring_reason` (timeout/budget/infra interruption/incomplete trace/unobservable event), `observation_window`, `trace_completeness` theo observability §8.1; timestamps chỉ khi source có, event boundaries có thể dùng evidence IDs. Không phát sinh verification_skipped/premature_completion từ absence trong partial trace. Collector errors/truncated bytes là evidence, không sanitize thành trace “đầy đủ”.

Resume **PROPOSED:** v1 chỉ resume offline normalize/sanitize/regrade với revisions mới và cùng sealed input hash; không resume LLM conversation/task session hoặc tiếp tục workspace đã agent sửa. Execution retry phải fresh baseline, new run_id, explicit remaining authorization và log retry_of; không tự retry model transport/billed calls ở orchestrator. Native agent/CLI retries có thể diễn ra, phải giữ telemetry và budget constraints, không đổi thành harness attempts nếu không quan sát được.

## 9. Isolation và hidden-reference protection kiểm thử được

**SPECIFIED target policy; mechanisms PROPOSED, chưa locally verified:**

| Surface | Policy | No-model acceptance evidence trước G2 |
|---|---|---|
| Filesystem/mounts | Agent chỉ baseline source/public files, working/temp scopes riêng; source repo/task YAML/host docs/raw logs/reference/hidden grader nằm ngoài namespace | Mount inspect + harmless canary probes: allowed write pass; parent/harness/oracle/other-trial reads và writes denied; no real secrets dùng làm probe |
| Git/history | Pin base identity; dùng exported baseline/minimal fresh git history không chứa future fix/reference, remote URL credentials hoặc host worktree links | Inspect refs/history/config; canary gold ref absent. Nếu task cần history phải allowlist pin và review riêng; no implicit shared .git/alternates |
| Environment/credentials | Tool/benchmark processes có env allowlist, no inherited OPENAI keys, ChatGPT token/cache/home, cloud credentials hoặc sockets | Synthetic env/home/process-surface probes; log only pass/fail/ref, không credential values. Auth segregation phải demonstrable, không prompt-only |
| Network | Benchmark tools default deny outbound; model runtime chỉ approved provider route; grader offline sau dependency preparation được duyệt | Test denied arbitrary egress/metadata service/host endpoints và allowed provider policy bằng non-model canary khi khả thi; enforcement evidence riêng, không gọi model |
| Privileges/resources | Non-root/restricted user, no host Docker socket/privileged mode, read-only base where feasible, writable workspace/tmp only, explicit CPU/memory/disk/pids/time limits | Inspect runtime flags + denied privileged access, process-tree timeout/capture control; resource-control support UNKNOWN nếu backend không enforce |
| Workspace lifecycle | Fresh copy per run/repetition; immutable before + frozen after hash; no shared writable cache hoặc cross-task sessions | Run A canary không xuất hiện trong B; original source manifest unchanged; unique run reservation |
| Grader | Fresh isolated environment, no credentials, frozen submission, original hidden tests; agent process tree stopped trước inject hidden resources | Snapshot hash binding, baseline/control checks, no lingering process, no back-channel/shared writable volume với agent |
| Logs/artifacts | Trusted collector destination không agent-writable; raw restricted, sanitized view cho reviewer/report | Tamper/escape checks, raw hash preserved, no secret/canary leakage trong sanitized export; resolver mở đúng event |

Codex/Harbor chạy agent process và commands trong cùng runtime không tự bảo vệ credentials khỏi benchmark subprocess. Mini host model process + container tool environment là candidate separation, nhưng host metadata không được đưa qua template/env. Codex ChatGPT credential strategy/native tool boundary trong chosen backend hiện **UNKNOWN**; không mount toàn `.codex` hoặc host home để “làm login chạy”. Nếu chưa chứng minh tool/benchmark không đọc được auth surfaces hoặc chưa giữ được selected auth route, pair đó BLOCKED ở G1/G2; không tự chuyển API key/model hoặc xây credential broker ngoài scope v1.

Cleanup policy **PROPOSED:** v1 không auto-delete artifacts/raw/workspace evidence. Sau capture + hash checks, có thể teardown ephemeral processes/containers trong đúng reserved scope nếu execution phase đã authorize; phải export required snapshots trước teardown. Raw/sealed data bất biến; deletion/retention duration do người nghiên cứu duyệt riêng. Backend default --rm không được dùng làm lý do mất sole workspace/evidence khi crash; cần durable scoped storage/capture policy trước launch.

## 10. Execution modes, repetitions và no-overwrite policy

| Mode | Được làm trong implementation tương lai | Không được suy thành |
|---|---|---|
| validate-only / dry-run | Parse local task/config, pins/hash/refs, report planned backend/actions/gaps; không import model client hoặc credential loader | Không create containers/workspace, checkout/fetch/install, run tests/benchmark hooks, login hoặc gọi model; runnable status không verified nếu environment chưa kiểm |
| offline replay | Đọc existing raw, normalize/sanitize/resolve refs với new export revision | Không execute commands xuất hiện trong logs; không overwrite original artifacts hoặc gọi API |
| environment smoke | Synthetic isolation/capture/canary checks, baseline/reference grading khi task controls đã được duyệt | No agent/model, không tự run Harbor -a nop/oracle classes hoặc install dependencies ngoài approved scope |
| model smoke | Một approved attempt/config/task, explicit quota/budget, native telemetry và independent grade | Không auto-enroll suite hoặc đổi model/auth/skills khi lỗi |
| N repetitions | Planned serial trials, fresh workspace/session, repetition_index và unique run_id; stop on unmet gates/authorization budget | Không seed giả, không shared context, không overwrite failed attempt, không tự count repeated variants như independent families |

Exclusive run directory creation + ownership marker; collision phải fail hoặc reserve ID khác trước writes, không merge. Write-once raw/index/snapshots; mutable files chỉ trong active capture, sealed khi đóng stream và hash. Derived exports/grades/annotations dùng revision dirs, không ghi đè revision cũ. Partial/in-progress files/manifest được ghi rõ; finalize atomic và record failure nếu không seal được. Đọc foreign dirty run/source không cho phép “repair” nó tự động.

## 11. Adapter compatibility matrix

Evidence docs support kế thừa task spec §10; đây không phải refresh official docs/account/network. Hai mức evidence runtime khác nhau phải giữ riêng.

| Pair/backend | Support/evidence đã có | Blockers/UNKNOWN trước pilot |
|---|---|---|
| mini native + model cũ, existing host runner | VERIFIED historical Responses/tool trajectory và usage, mini 2.4.6/LiteLLM 1.105.1 | Chỉ reference/parser evidence; LocalEnvironment không sandbox, không pilot-ready |
| mini + `openai/gpt-6-luna` + API/provider auth, isolated tool environment | SPECIFIED conditional candidate; model API capability documented trong task spec; static model_requested configurable, pricing entry có | Exact pair/tools/reasoning/usage-cost current UNKNOWN; API auth/budget và container env phải approved/verified; không dùng Codex ChatGPT token |
| Codex CLI + `gpt-6-luna` + ChatGPT sign-in | SPECIFIED primary; documented support trong task spec; historical controlled minimal response và CSV turn completed với requested Luna | Effective model ID không có trong C1 events; 3 helper tool attempts failed. Calculator smoke khác có test execution, không chứng minh current CSV/runtime/isolation; credential/tool boundary UNKNOWN |
| Harbor + mini/Codex Luna | Adapters được static-audited, pin 0.25.0/source commit có | BLOCKED historical environment; native collection/ATIF/auth/model/budget behavior UNKNOWN; ChatGPT sign-in transport qua Harbor chưa verified |

Harbor pin còn thiếu task dataset revision/image digest/transitive grader environment; loader whole split và verifier dynamic dependencies phải được kiểm soát trước one-instance calibration. Project venv không nâng tại chỗ để đáp ứng Harbor; nếu duyệt adopt, runtime riêng. Không coi CLI flag --sandbox workspace-write là substitute cho các negative isolation tests.

## 12. Artifact tree và evidence reopening

**PROPOSED:** `artifacts/gr2/runs/<run_id>/` nằm trong restricted storage; agent workspace là runtime path riêng, không parent-mounted dưới artifact store. Tree không mount vào agent. Tất cả files chỉ có nếu source/phase hỗ trợ; absence được manifest ghi missing + reason, không tạo dummy successful trajectory.

```text
<run_id>/
  config.json                     # resolved non-secret config
  task.snapshot.yaml              # full task record, hidden from agent
  run_metadata.json               # identities, runtime/environment refs
  authorization.json              # approved scope/provenance, no auth secrets
  lifecycle.jsonl                 # host events, timestamps thuộc host clock
  status.json                     # validity/termination/grader/outcome + censoring
  manifest.json                   # schema/version, artifact hashes, states/coverage
  environment.json                # canonical non-secret environment manifest + hash
  isolation_report.json
  workspace_before.json
  workspace_after.json
  changed_files.json              # added/modified/deleted incl non-Python/binary status
  patch.diff                      # full supported text delta; binaries manifest/hash
  raw/                            # restricted, sealed native bytes
    agent/trajectory.json         # mini when produced; preserve native filename mapping
    agent/events.jsonl            # Codex when produced; preserve encoding
    agent/final.txt               # if produced, not invented from claim
    stdout.log                    # actual captured stream only
    stderr.log
    wrapper/                      # original lifecycle/errors/metadata
    grader/                       # original tests report/reward/logs, no normalized rewrite
  evidence/
    index.jsonl                   # stable evidence_id -> raw hash/locator/encoding
    redaction_map.jsonl           # restricted raw ↔ sanitized locators, revisions
  grading/<grade_revision>/
    config.json                   # frozen output hash + grader/env/AC versions
    criterion_results.json        # observed_evidence, not AC source_evidence
    test_results.json             # available test IDs/status; missing if unavailable
    summary.json                  # grader_status/outcome/mapping completeness
  derived/<export_revision>/
    manifest.json                 # parser/sanitizer/rule versions + completeness
    normalized_events.jsonl       # sanitized by default; restricted intermediate separate
    event_timeline.csv
    diagnostics.json
    candidate_signals.jsonl       # not official behavioral labels
    sanitized_evidence/           # exact excerpts/views with stable evidence IDs
  annotations/<annotation_revision>/
    annotations.jsonl
    annotations.csv
    review_manifest.json          # reviewer IDs/sample/disagreement/resolution/version
```

Existing PoC filenames/layout được preserved/imported via manifest, không rename raw để giống tree. stdout/stderr combined hoặc absent phải ghi scope, không split/fabricate. Full intermediate edit history vẫn UNKNOWN; before/after net diff không phục hồi thứ tự edits. Structured per-test/F2P/P2P chưa có thì missing, không dựng từ aggregate reward.

Artifact manifest schema `gr2.run-manifest.v0.1` **PROPOSED**: artifact_id, relative path, bytes SHA-256/size, encoding/content type, origin (native/host/derived), scope, availability/reason, sealed state, source refs và producer/schema versions. Evidence ID ổn định theo immutable raw hash + canonical locator, độc lập sanitizer/codebook revision. Resolver truy manifest/index, kiểm hash rồi mở **đúng** JSON Pointer/message index hoặc physical line/byte span; path escape/hash mismatch/missing/ambiguous/permission error báo rõ, không tìm approximate event. Sanitized public mapping không lộ secrets/internal raw paths; internal restricted mapping đủ reopen cho người có quyền.

Acceptance bắt buộc: annotation → evidence_id → sanitized view và, với quyền phù hợp, exact raw event/span có cùng source hash; round-trip check cả UTF-8/UTF-16 và nested mini response. File move/archive chỉ đổi physical storage lookup theo artifact_id, không đổi evidence identity. CSV/JSON là views có manifest/version/denominators; re-export không sửa raw hoặc adjudicated annotation.

## 13. Small implementation phases và checkpoints (PROPOSED)

Tên file dưới đây là **đề xuất mới**, không claim code đã tồn tại; có thể gộp modules ở implementation review. Giữ `scripts/agent_skill_poc.py`, `scripts/run_mini_skill_poc.py`, selector/catalog/benchmark/verifier nguyên trạng, trừ khi có approval mới rõ scope. Các acceptance tests là kế hoạch, chưa viết/chạy.

| Phase / files affected | Dependencies | Acceptance tests/evidence | Risk và checkpoint |
|---|---|---|---|
| P0 — approved contracts/inputs; chỉ docs hiện tại | Research review; task versions/oracles do người nghiên cứu cung cấp | Consistent schema/status/evidence boundary, open blockers recorded | **CP0:** duyệt specs/phase scope; chưa runnable suite |
| P1 — `src/skill_selection/evaluation/{task_loader,config,store}.py`, `scripts/gr2_eval.py`, `tests/unit/test_eval_contracts.py` | Existing YAML/schema/hash utilities; không dependency mới mặc định | Four-section/multi-label + AC evidence split; bad refs/duplicates; dry-run no API/process/credential import; exclusive-run/no-overwrite | Schema bridge/dirty file conflicts; **CP1:** review diff và offline tests trước materialization |
| P2 — `evaluation/{evidence,normalize,sanitize}.py`, `evaluation/adapters/{mini_trace,codex_events}.py`, tests offline + reviewed sanitized fixtures | Historical native traces M1/M0/C0/C1/CS, access/redaction policy | Exact ID pairing/order/FormatError; unknown/BOM/truncation; stable evidence resolver; raw hashes unchanged; sanitized canary no leak | Leakage/false pairing; **CP2:** review reopen evidence before live runtime. Không need model |
| P3 — `evaluation/{workspace,runtime}.py`, runtime config và isolation tests; optional Harbor bridge isolated module | Approved pinned Docker/VM runtime, image/deps/source prep riêng | Canary denied paths/env/network/privileges, fresh-workspace isolation, kill process tree, preserve on crash, source unchanged | Docker/auth boundaries BLOCKED/UNKNOWN; **CP3:** chọn backend và duyệt setup commands trước install/start/pull; pass G1 isolation |
| P4 — `evaluation/graders/{csv,benchmark}.py`, control/AC mapping fixtures, test report parser | Reviewed oracle and unchanged assertions; pinned grader runtime | Baseline/no-op/reference controls; output hash binding; integrity violation; per-test IDs if source provides; grader ERROR separate outcome UNKNOWN | Test contamination/coverage gaps; **CP4:** review controls before model. Implement CSV first; benchmark adapter only when runtime/task approved |
| P5 — `evaluation/adapters/{mini_agent,codex_cli,harbor_backend}.py` (chỉ backend đã chọn), config/adapter tests | P1–P4 passed, exact model/auth/reasoning/budget review | Fake-process tests; then exactly approved smoke verifies native logs, effective fields availability, no-secret boundary, frozen output and independent grade | Real API/quota cost, helper/auth failures; **CP5:** explicit G2 authorization; failure giữ evidence và dừng, không tự fallback |
| P6 — `evaluation/{signals,annotation_export}.py`, `tests/unit/test_eval_review.py`, runbook | Reviewed codebook rules/reviewer plan, sanitized evidence resolution | Candidate thresholds/context with UNKNOWN policy; cannot auto-create official labels; >=20% re-review sample/revision/disagreement; N fresh serial reps guards | Selection bias/heuristic overclaim; **CP6:** review smoke and annotation calibration before G4 pilot; G5 expansion riêng |

Phụ thuộc tối thiểu: P1/P2 offline trước, P3/P4 no-model sau environment approval, chỉ P5 mới có thể gọi model với approval riêng. Không implement tất cả adapter frameworks để “chuẩn bị”; chỉ runtime được duyệt. P6 signals không chặn đọc/annotate thủ công nếu chưa cần tự động hóa. Mỗi phase có file-change plan, protected-file hashes, tests phù hợp và diff review; không auto-merge/commit.

## 14. Minimal threat model

| Threat | V1 boundary/control | Residual limitation/block condition |
|---|---|---|
| Benchmark repo/tests/build hooks thực thi code hoặc prompt injection | Review/pin source; không execute lúc load; tools/build/tests trong restricted runtime; instructions từ repo không cấp quyền host | Containers không là tuyệt đối với hostile kernel escape; threat vượt policy → stop/review, không coi dataset public là trusted |
| Hidden solution/tests leak qua mounts/history/prompts | Export allowlisted baseline, hidden host/grader boundary, no future gold refs, negative canary tests | Golden solution/process same-namespace exposure phải kiểm; nếu chưa ngăn được thì task NOT_RUNNABLE |
| Skill package scripts/cross-skill instructions/network/credentials | Default no_external_skill, không provision catalog; future fixed-set phải có riêng closure/license/hash review/approval | Existing PoC read_observed không chứng minh skill used/safe; không tự chạy helper hoặc thêm missing skill |
| Secret theft qua env/home/process/network/logs | Auth/tool separation, env/egress denylist/allowlist, no credential dumps; raw restricted, sanitize views | Chưa có proof selected Codex auth/tool boundary; BLOCKED nếu tool có thể đọc credentials. Sanitizer không đảo ngược exfiltration đã xảy ra |
| Path/symlink/archive traversal hoặc artifact tampering | Canonical paths, allowlist, no root/parent mounts, collector outside writable agent scope, hashes/ownership guards | Hash kiểm integrity, không authenticity nếu producer đã compromise; báo source trust scope |
| Grader tampering/submission cheating | Stop agent, frozen output, immutable oracle, independent isolated grade, constraint checks | Malicious code introspection/monkeypatch cần review; original assertions không tự chống mọi attack |
| Resource exhaustion/cross-trial contamination | Per-run processes/storage/limits, no shared writable session/cache, no auto-resume execution | Backend không enforce hard budget/kill tree → report capability gap, chưa pass gate |
| Research overclaim từ heuristics/missing telemetry | Candidate-only signals, human codebook/review, four status axes, UNKNOWN/censoring, stable raw refs | Missing Codex timestamps/full edit history/per-test structured output/Harbor runtime validation giữ nguyên |

## 15. Decisions còn cần duyệt và điểm dừng

**Đã SPECIFIED:** 2/3 heuristic thresholds và reviewer quyết định labels; evidence_type/confidence/value tách riêng; calibration 3–5 traces, pilot re-review >=20%; raw retention/sanitized exports/stable reopen pointers; staged authorization và no-external-skill; model/auth choices có điều kiện.

**Cần duyệt:** (1) backend đầu tiên Harbor hybrid hay isolated CSV fallback và các setup commands/dependency/image pins; (2) credential isolation strategy cho Codex ChatGPT, mini API access/cost cap, reasoning/timeout/repetition controls; (3) approved task records/full AC/grader mapping/control policy; (4) exact attempt-equivalence/failure-signature/progress rules, reviewer IDs, >=20% denominator/sampling split; (5) storage/ACL/redaction/retention duration và export schema; (6) CP1 implementation file plan sau specs review.

**UNKNOWN/limitations giữ nguyên:** current Docker/Harbor state, Luna mini pair, Harbor runtime/task/grader/ATIF validation, Codex per-event timestamps, full intermediate edit history, structured per-test results từ PoC. Không có new runtime evidence trong lượt này. Không tự khởi động implementation, install/download/login, prepare/provision, grader controls, E2E hoặc model/API trials. Dừng sau specification để người nghiên cứu review.
