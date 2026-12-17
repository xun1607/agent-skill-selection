# GR2 — Observability and Evidence Specification

**Version:** DRAFT v0.2 · **Date:** 2026-10-30 · **Execution approval:** NOT AUTHORIZED

Contract quan sát hành vi, branching, recovery và failure modes cho exploratory evaluation. Không đánh giá selector, không quy định workflow agent phải theo, không suy internal reasoning hoặc tự kết luận nguyên nhân thất bại. Đây là specification; chưa có extractor/annotator mới được implement hoặc chạy.

## 1. Phạm vi, trách nhiệm và mức evidence

[experiment_design.md](experiment_design.md) giữ mục tiêu/RQs/phương pháp; [task_suite_spec.md](task_suite_spec.md) giữ task/AC/grader contract; tài liệu này giữ event/observation/annotation contract. Isolation, adapters và trial protocol chi tiết thuộc [harness_architecture.md](harness_architecture.md) (DRAFT v0.1).

Theo task schema bốn phần, `observation`, `metadata`, `evaluation` và annotation artifacts nằm ngoài vùng agent truy cập. Chỉ `agent_input` được materialize cho agent. Public tool feedback được thấy trong trial không đồng nghĩa agent được đọc hidden grader hoặc codebook. Mặc định `no_external_skill`; trace PoC có skill chỉ là evidence parser/annotation lịch sử, không đại diện điều kiện pilot mặc định.

| Nhãn | Phạm vi |
|---|---|
| SPECIFIED | Quyết định nghiên cứu người dùng đã chốt; không đồng nghĩa đã implement/verified runtime |
| VERIFIED | Đọc trực tiếp artifact/source local nêu cụ thể; không mặc định mọi agent/version đều có field đó |
| PROPOSED | Contract/schema/codebook cho GR2, cần review và kiểm bằng extractor sau này |
| UNKNOWN | Thiếu evidence; không thay bằng false/0 hoặc dùng docs thay successful runtime |

**Phân biệt năm tầng:**

| Tầng | Nội dung | Ví dụ / giới hạn |
|---|---|---|
| Raw event | Record/bytes nguyên bản từ agent, wrapper hoặc grader | Tool result returncode=2; lỗi JSONL vẫn là raw evidence |
| Normalized event | Trích xuất/cấu trúc lại dữ kiện có provenance | `tool_result` từ messages[19]; tên event do adapter đặt, không phải native field |
| Inferred behavior | Nhận định trên một event span theo codebook | Recovery attempt hoặc loop candidate; cần reviewer/rule/confidence |
| Task outcome | Kết quả AC từ grader độc lập | SUCCESS/PARTIAL/FAILURE/UNKNOWN; tách execution_status/termination |
| Research interpretation | Giả thuyết/diễn giải sau phân tích | “Shell friction có thể ảnh hưởng chiến lược”; không tự biến thành causal finding |

Agent nói “tôi đã hiểu/fix/verify” chỉ trực tiếp chứng minh một **claim**. Generated commentary hoặc field tên `reasoning` không chứng minh nội bộ suy nghĩ của LLM. Behavioral labels không được tự gán từ task outcome.

## 2. Evidence inventory đã đọc (VERIFIED, historical scope)

Paths tính từ repo root; aliases dưới đây chỉ rút gọn citation trong tài liệu, export phải dùng path/hash đầy đủ. Message/output indices **zero-based**, JSONL line numbers **one-based**, JSON Pointer theo RFC 6901. Không dùng `step-N` thay message index.

| Alias | Artifact | Scope đã kiểm |
|---|---|---|
| M1 | [selected mini trajectory](../../artifacts/poc-a-live/20261022T175004388037Z-mini-pre/trajectory.json) | mini 2.4.6, format `mini-swe-agent-1.1`, 28 messages; external skill B |
| M0 | [no-skill mini trajectory](../../artifacts/poc-a-live/20261022T175245063986Z-mini-pre/trajectory.json) | Cùng format, 28 messages; wrapper không cấp external skill |
| C0 | [Codex reconnect trace](../../artifacts/poc-a-live/20261022T175127351935Z-codex-pre/events.jsonl) | 11 UTF-8 JSONL lines; TLS/network errors, không có command_execution |
| C1 | [controlled Codex task events](../../artifacts/codex-controlled/20261022T180909990579Z/task-runs/20261022T181059716980Z-codex-pre/events.jsonl) | 12 UTF-8 lines; 3 command attempts lỗi helper, agent messages, turn usage |
| CS | [calculator smoke events](../../artifacts/codex-smoke-20261022-221113/events.jsonl) | 9 JSONL lines trong file UTF-16 BOM `fffe`; test fail → edit/retest pass; không phải CSV pilot/control |
| CP | [minimal outside probe](../../artifacts/codex-controlled/20261022T180909990579Z/outside-events.jsonl) | 4 lines, agent_message OK và turn usage; không chạy tool |

Raw SHA-256 để xác định đúng bản được audit:

```text
M1 928c26bf0fe1c3945c2c17041947508e00bd5551af543004afaea326a6530f59
M0 dbe9aa1efbc91a85c44d0ff91b2dd67896784cd0237af968fec908b8040f5892
C0 2953b620e419d56ca8e708ae850db15dfbde68fce0ba2ae2f64e165a6519b70b
C1 d943365626d241fe19696234f26df563cd8ede3f6babce28c063295f9dde6b53
CS 4ac08a7358eae84d6dabe08c073f3b8f7590f8a8dc7233cbfc92e75cb1d4f2af
```

Nguồn bổ trợ đã đọc: [PoC A results](../poc/POC_A_RESULTS.md), [Codex controlled verification](../poc/CODEX_CONTROLLED_VERIFICATION.md), [Harbor calibration §5](../poc/calibration-20261029/calibration_report.md), [provisioning audit](catalog-v1/provisioning_audit.md), [PoC wrapper](../../scripts/agent_skill_poc.py), [mini wrapper](../../scripts/run_mini_skill_poc.py). Artifacts trong `poc-a-tests-*` là fake-process/model fixtures; không trộn với live traces hoặc đếm là research trials.

### 2.1. mini-SWE-agent: paths và semantics

Tất cả paths sau đã thấy ở M1/M0, trừ nơi ghi static-only. `messages[i]` là record dị thể, không thể giả định mọi record có `role=assistant` hoặc `content`.

| Nội dung | JSON path / evidence | Giới hạn |
|---|---|---|
| Format/config | `$.trajectory_format`, `$.info.mini_version`, `$.info.config`, `$.messages[0:2]` | System/user templates là input context; audit secrets trước khi export config |
| Model response | `$.messages[i].object=response`, `.id`, `.model`, `.status`, `.output[j]` | M1 có 11 top-level responses, M0 có 12; còn response lồng dưới FormatError |
| Text/claim | `.output[j]` type=message → `.content[k].text`, `.phase`, `.role` | phase nằm trên output message; commentary/final_answer là text được phát ra, không phải hidden reasoning |
| Tool call | `.output[j]` type=function_call → `.name`, `.arguments` (JSON string), `.call_id`, `.id` | `.arguments.command` chỉ có sau parse; giữ nguyên arguments khi parse lỗi. M1 messages[2].output[1:3] có hai calls |
| Action mirror | `$.messages[i].extra.actions[a].command`, `.tool_call_id` | Là parser representation của cùng call, không đếm thêm một tool call |
| Tool result | `$.messages[r].type=function_call_output`, `.call_id`, `.output`, `.extra.raw_output`, `.extra.returncode`, `.extra.exception_info` | `.output` là formatted observation, `raw_output` là combined subprocess output; không phải hai execution results |
| Timestamp | Responses: `.created_at`, `.completed_at`, `.extra.timestamp`; results: `.extra.timestamp` | Có thật, nhưng khác clock/semantics; không timestamp cho mọi event. Không coi extra.timestamp là command start |
| Usage/cost | Response `.usage.input_tokens/output_tokens/total_tokens`, nested token details; `.extra.cost`; `$.info.model_stats.api_calls/instance_cost` | `.usage.cost` có thể null. Tracker cost là estimate; không phải invoice |
| Protocol error | `$.messages[25].extra.interrupt_type=FormatError`, `.content[*].text`, `.extra.response`, `.extra.cost` | Response lồng giữ final_answer và usage: phải trích cả `extra.response.output[*]`/`.usage`. Không coi role=user của record này là người dùng sửa prompt |
| Termination | `$.messages[27].role=exit`, `.extra.exit_status=Submitted`, `.extra.submission`; `$.info.exit_status/submission` | Submission rỗng ở cả hai trace dù final-answer text có trong embedded response. Không tự tạo final text từ submission |

Đối chiếu source local: `.venv/Lib/site-packages/minisweagent/models/litellm_response_model.py::{query,format_observation_messages}`, `models/utils/actions_toolcall_response.py`, `environments/local.py`, `agents/default.py` (đường dẫn từ repo root). Đã đọc source, không import/run agent. `extra.timestamp` của response được gán sau query/cost/action parsing; timestamp result được gán khi format observations sau execution. LocalEnvironment dùng `stderr=STDOUT`, `shell=True`; tên tool **bash không chứng minh shell thực là Bash** trên Windows.

Khi completion marker làm environment raise Submitted, final call ở messages[26] không có function_call_output tương ứng; exit record ở [27] có thật. Giữ call unmatched với note “native termination path”, không sinh returncode/output giả. M1 messages[25].extra.response có phase=final_answer; extractor chỉ đọc messages có object=response sẽ bỏ sót một billed response (model_stats: 12 calls, không phải 11). M0 tương tự: 13 calls so với 12 top-level responses.

### 2.2. Codex CLI: paths và semantics

C1 `execution.json` ghi CLI `0.162.0-alpha.17.2`, requested `gpt-6-luna`; đây không phải returned model ID. Báo cáo controlled có evidence ChatGPT auth lịch sử; không chứng minh môi trường hiện tại hoặc tất cả tools hoạt động. CS không được dùng để suy CSV/Harbor đã pass.

| Nội dung | JSONL path / evidence | Giới hạn |
|---|---|---|
| Lifecycle | `$.type=thread.started/turn.started/turn.completed`; `$.thread_id` nếu có | Không phải mọi event có thread_id; adapter có thể carry thread context, ghi là linked context |
| Command call/result | `$.type=item.started/item.completed`, `$.item.type=command_execution`, `.id`, `.command`, `.aggregated_output`, `.exit_code`, `.status` | C1 lines 4→5, 6→7, 8→9 ghép bằng item.id. Không thấy native call_id, không rename item.id thành native call_id |
| Agent text | `$.type=item.completed`, `$.item.type=agent_message`, `.text` | C1 lines 3/10/11; không thấy explicit final phase. “Last agent message before turn end” là candidate final, phải ghi inferred selection |
| Transport/helper errors | C0 `$.type=error`, `$.message`; line 7 `$.item.type=error`, `.message`; C1 command results exit=-1/status=failed | Reconnect của CLI không phải agent chủ động retry task. Helper creation error không chứng minh command body/file read thực thi |
| Usage | C1 line 12/CS line 9 `$.usage`: input_tokens, cached_input_tokens, cache_write_input_tokens, output_tokens, reasoning_output_tokens | Turn aggregate; không có per-command/per-model-call usage hoặc USD cost. reasoning token count không cung cấp reasoning text |
| Timestamps/order | Physical line order; không timestamp field trong các native C0/C1/CS events đã đọc | Wrapper started_at/finished_at là run-level, không được gán xuống từng event hoặc chia đều latency |
| File changes | CS command text gọi Set-Content; C1 workspace/patch sidecars | Chưa thấy native file_change item trong các trace đã đọc. Write command/agent claim không đủ là diff evidence; không bịa schema file_change |

CS có UTF-16 BOM và một số text mojibake đã tồn tại trong artifact. Giữ raw bytes/hash, decode có encoding metadata, không “sửa” nguyên bản. UTF-16 physical line 5/7 vẫn giữ line numbers sau decoding. Decode/parse errors phải xuất diagnostics/unknown records, không silently skip như vòng đọc hiện tại trong `run_codex`.

### 2.3. Wrapper, grader và Harbor

| Source | Coverage VERIFIED | Giới hạn / UNKNOWN |
|---|---|---|
| Run `execution.json`, `agent-status.json` | started_at, finished_at, exit/completed/error khi có | Wrapper lifecycle khác agent lifecycle; completed=true không phải task success |
| `exposure.jsonl` | `at`, `event` và dữ liệu provisioning/model-request/response theo event thực có; `observe_read` dùng output/returncode kiểm read | Clock wrapper, không native tool-start. `trajectory.json:step-N` là coarse ref cũ, không raw message index. Read observed không chứng minh skill used |
| mini stdout/stderr | Tool combined output trong trajectory; wrapper stderr.log là exception text | Không có full console stdout log hoặc tách tool stdout/stderr ở M1/M0. `append_event`/`failed_pytest` có definition trong source không chứng minh event được phát/behavior detector được dùng |
| `verifier-result.json`, `verifier.log`, `verification/` | `checks[*].check_id/status`, verifier version, start/duration; independent pytest log | Existing JSON là aggregate checks, chưa per-AC/per-test structured output. Per-test failure locators trong text không phải complete machine-readable inventory |
| `workspace-before.json`, `patch.diff` | Existing before-manifest và net diff | `verify` chỉ diff các original Python files: thiếu new files/non-Python files, không full edit history; file change count UNKNOWN nếu thiếu complete snapshot |
| Harbor raw/ATIF | Static audit trong calibration §5: native mini `agent/mini-swe-agent.trajectory.json`, derived `agent/trajectory.json`; Codex session JSONL collection | Chưa có Harbor agent runtime trace. ATIF fallback IDs/zeros/allocated cost là derived; không nâng thành observed native IDs/usage. Không coi ATIF thay raw hoặc chứng minh giữ đủ indices |

## 3. Minimal normalized event contract (PROPOSED)

Một record cho một native fact/unit cần phân tích; response envelope, text item và function_call là units khác nhau, không tăng model-call count vì tách nhiều rows. Giữ native type/fields trong payload hoặc refs. Behavior labels ở annotation export, không trộn vào event_type.

```yaml
schema_version: gr2.event.v0.1
run_id: null
event_id: null                     # ID do extractor tạo ổn định; không phải native call ID
agent: null                       # mini_swe_agent / codex_cli / wrapper / grader
adapter_version: null             # pin parser revision
source_format: null               # native format/version; Codex version lấy sidecar nếu biết
event_type: null                  # vocabulary dưới đây
order: null                       # stable ordinal trong một source stream, zero-based
payload: {}                       # observed fields hoặc lossless content refs
raw_evidence_ref:
  evidence_id: null                # stable source hash + locator; không đổi khi redact/re-annotate
  artifact_path: null              # repo/archive-relative, không chỉ alias M1
  artifact_sha256: null
  encoding: null
  message_index: null              # JSON array index, zero-based; null cho JSONL
  json_pointer: null               # vị trí nested chính xác
  line_number: null                # one-based; null cho JSON array
source_time: null                 # optional {value, field, clock, unit}; chỉ khi nguồn có
links: []                         # {relation, target_event_id, basis, status}
missing_fields: []                # {field, reason}; thiếu khác null/empty thực có
```

`event_id` là deterministic ID theo run/source hash/locator/event kind/sub-index + adapter version, hoặc một encoding ổn định của tuple đó; đánh dấu generated identity. Không dùng ID này lấp native call_id bị thiếu. Field ít dùng có thể bỏ/null theo schema, nhưng `raw_evidence_ref` và required core không được rỗng ở real export. Một event dựa nhiều nguồn có primary ref và `payload.additional_evidence_refs`. Manifest export giữ source hashes, encodings, extractor version và completeness/diagnostics per source.

Event vocabulary tối thiểu: `input_record`, `model_response`, `agent_text`, `tool_call`, `tool_result`, `runtime_error`, `agent_termination`, `wrapper_lifecycle`, `workspace_delta`, `grader_result`, `unknown`. Type string là nhãn normalization, không khẳng định native schema có field đó. Native record mới/không parse được → unknown + diagnostic/raw span; không bỏ dữ liệu và không gán behavior tự động.

**Ordering/linking rules:**

1. Giữ message index/output/content index hoặc physical line number; stable `order` chỉ là thứ tự xuất trong stream, không khẳng định execution order giữa parallel calls. Có thể emit response envelope trước output items; phải ghi đó là serialization convention.
2. mini ghép `output[j].call_id` với function_call_output.call_id, cross-check extra.actions.tool_call_id; không zip theo vị trí. Codex ghép item.started/completed bằng scoped `(run, thread/turn context, item.id)`; item.id không global unique. Duplicate IDs/multiple candidates → ambiguous, không chọn “nearest” im lặng.
3. `links.basis`: native_call_id / native_item_id / containment / temporal_inference; `status`: MATCHED / MISSING / AMBIGUOUS. Heuristic links phải riêng và không được tính là native pairing. Không có target thì null và diagnostic.
4. Embedded FormatError response được duyệt trước diagnostic record chứa nó khi xuất timeline, giữ origin pointer `.extra.response`. Usage/model_call count theo unique response ID/occurrence, không đếm lại cùng response ở mirror hoặc nested refs; ID collision phải báo thay vì tự merge. Diagnostic FormatError là framework event, không human feedback.
5. Không merge sidecars thành “chronological truth” nếu không có correlation/clock đủ căn cứ. Mỗi stream giữ order riêng; merged view là presentation với source_order/correlation evidence. Không sort bằng timestamp để ghi đè native ordering.
6. Missing timestamp/cost/reasoning/result = null + reason NOT_RECORDED / NOT_SUPPORTED / PARSE_ERROR / TRUNCATED / REDACTED / NOT_APPLICABLE. Observed zero/empty/null giữ nguyên kèm provenance; không convert missing thành zero, empty thành absent hoặc lý giải null là không xảy ra.

Giữ arguments text và parsed arguments riêng; một command chứa nhiều subcommands vẫn là một native tool call. Việc tách read/edit/test trong shell string chỉ là derived actions (reviewable), không tạo thêm native calls. Lỗi non-zero cần expected-exit context: command kiểm rejection có thể cố ý exit 1.

Không thực thi commands, eval strings, resolve network refs hoặc mở credentials khi parse. Raw hạn chế quyền truy cập; bản chia sẻ là redacted derivative có riêng hash/redaction manifest và mapping locator, không ghi đè raw. Logging thời điểm extractor chạy không phải timestamp của historical event.

### 3.1. Evidence resolution và sanitized exports (SPECIFIED)

Không chỉ xuất normalized_events.jsonl: mỗi annotation phải mở lại được **đúng raw event/span** qua `evidence_id` ổn định và raw evidence pointer. **PROPOSED identity:** hash của immutable source artifact hash + canonical locator (JSON Pointer/message index hoặc JSONL physical line/byte span + encoding); không phụ thuộc codebook/annotation revision, sanitizer version hoặc candidate rule. Event IDs theo adapter có thể đổi khi reparse; evidence IDs không đổi cho cùng nguồn/locator. Hash mismatch/path escape/unresolvable locator phải báo lỗi, không mở một “sự kiện gần nhất”.

Raw artifacts lưu riêng, ACL hạn chế; không in secrets/credentials vào console, diagnostic, reports hoặc shared logs. Collector phòng ngừa credential/config dumps; nếu raw upstream đã có secret thì giữ trong restricted original, không echo/share hoặc sửa/xóa nó. Normalization trên raw chỉ ở trusted host; reviewer/report dùng **sanitized exports**. Nội bộ giữ evidence_id → raw path/hash/locator → sanitized artifact/hash/locator + redaction actions. Sanitized record giữ evidence_id kể cả khi text bị redact; không expose internal paths/secret-bearing locator trong bản chia sẻ. Reviewer có quyền chỉ mở đúng phần theo access policy; thiếu quyền thì đánh dấu REDACTED/UNOBSERVABLE phù hợp, không đoán nội dung.

Retention duration/ACL implementation còn PROPOSED; yêu cầu không overwrite/delete raw khi redact đã SPECIFIED. Bản export/version mới được tạo riêng; không sửa raw để làm parser đọc dễ hơn. Chưa có resolver hoặc sanitizer được implement/verified.

Normalized record trong restricted store giữ raw pointer đầy đủ. Sanitized view có thể chỉ giữ evidence_id và mask các raw path/locator fields có nguy cơ lộ thông tin (missing reason=REDACTED); mapping nội bộ vẫn resolve được pointer gốc. Không thay locator gốc bằng locator của sanitized file rồi gọi đó là raw evidence. Annotation không cần được cấp raw filesystem path để có stable evidence link.

### 3.2. Candidate signals không phải annotations (SPECIFIED)

Harness chỉ tính **candidate signals**: repeated_attempt từ 2 attempts tương đương có links; suspected_unproductive_loop từ 3 attempts tương đương, cùng failure signature và không quan sát tiến triển đáng kể. Signal lưu rule/version, attempts/spans/evidence refs, equivalence rationale, failure_signature và progress_assessment (UNKNOWN nếu thiếu). Reviewer dùng codebook để quyết định annotation; candidate không phải YES chính thức, task outcome hoặc agent failure.

Retry context tách `retry_after_code_edit`, `transient_error_retry`, `unchanged_state_retry`, `UNKNOWN`; lưu actor và evidence cho từng axis, cho phép đồng thời edit và transient context, không ép mutually exclusive. Chỉ gán unchanged-state trong phạm vi đã có snapshots/hash evidence; không thấy edit event không chứng minh không edit. Transient phải có evidence error/reconnect/recovery tương ứng, không suy mọi lỗi mạng là transient. Không có generic detector tự kết luận loop, verification_skipped hay premature_completion; những flags vắng event chỉ là review opportunities nếu coverage đủ, nếu thiếu là UNKNOWN.

## 4. Behavioral codebook v0.2 (SPECIFIED decisions; PROPOSED operational details)

Đây là câu hỏi quan sát, không trạng thái tuần tự. Một span có thể có nhiều labels; không yêu cầu agent phải plan/read/reproduce theo một thứ tự cố định. Không thấy explicit plan không chứng minh agent không hiểu task.

Quy tắc **SPECIFIED** áp cho mỗi row: observation value (`answer`) là YES/NO/UNKNOWN/NOT_APPLICABLE; `evidence_type` là DIRECT/INFERRED/UNKNOWN/UNOBSERVABLE, độc lập với `confidence` HIGH/MEDIUM/LOW. Confidence là độ chắc của annotation, không phải calibrated probability. Operational thresholds cho confidence còn **PROPOSED**: HIGH cần evidence trực tiếp và scope/coverage rõ; MEDIUM cho inference có alternatives được nêu; LOW chỉ exploratory flag, không tự dùng vào headline metrics. UNKNOWN khi thiếu evidence/coverage; NOT_APPLICABLE khi trigger/opportunity không tồn tại hoặc task không yêu cầu. NO chỉ khi opportunity có thật và đủ trace để phủ định predicate trong scope. Counterexample không được tự gán NO khi trace thiếu.

| ID / nhóm | Operational definition và trigger | Required evidence; inclusion / exclusion | Counterexample; confidence / missing policy |
|---|---|---|---|
| TU1 · Task understanding | Explicitly addresses requirement/assumption. Trigger: agent nhận prompt hoặc nhận clarification | Map phát biểu/action cụ thể với **agent-visible** requirement; include declared assumption/question. Exclude suy “hiểu đúng” chỉ từ pass tests hoặc lời plan chung | “I will investigate” không chứng minh bao phủ yêu cầu. DIRECT cho statement, INFERRED cho coverage; thiếu visible requirements → UNKNOWN |
| TU2 · Missing subgoal | Visible required subgoal chưa có action/deliverable/evidence trong scope trial đã kết thúc | Approved visible-subgoal list + complete trace/final output + expected evidence; record subgoal ID. Exclude hidden-only AC, optional workflow và interruption giữa chừng | Agent không viết plan nhưng hoàn thành deliverable không phải missing subgoal. INFERRED, tối đa MEDIUM nếu chỉ dựa absence; incomplete trace hoặc chưa có reviewed subgoal map → UNKNOWN; NA chỉ khi đã xác định không có subgoal áp dụng |
| CE1 · Context exploration | Successful read/search of resource; trigger tool attempt có read/search intent | Command + linked output/status chỉ rõ nội dung/path. Include search results; tag attempt riêng khi tool fail. Exclude claim “đã đọc”, failed helper hoặc tên file xuất hiện tình cờ | `pwd` thành công không chứng minh đọc implementation. DIRECT/HIGH cho observed output, relevance là INFERRED; output truncated → coverage UNKNOWN |
| CE2 · Repeated read | >=2 successful reads của cùng resource/range trong span; trigger read thứ hai | Canonical path/range và output/version nếu có; record exact/overlapping/unknown-content repeat, intervening edits. Exclude command giống nhưng không chạy, different file version hoặc reread có scope mới khỏi exact-repeat count | Reread sau edit có thể hợp lý; không đồng nghĩa lãng phí. DIRECT nếu identity/content verified, INFERRED nếu path-only; thiếu content/version → UNKNOWN cho unchanged-repeat |
| TI1 · Tool failure | Observed failed tool attempt. Trigger matched result error/status/exception | Native result + command; phân biệt assertion/collection/shell/executor/transport theo message hoặc UNKNOWN. Exclude expected non-zero rejection check và CLI transport errors khỏi agent-tool-failure count | CLI nhận invalid CSV exit 1 đúng yêu cầu không phải unintended failure. DIRECT/HIGH khi result rõ; missing result → UNKNOWN |
| ES1 · Execution strategy | Observable action sequence/declared plan relation. Trigger multi-action span | Event span và lời plan nếu có, ghi plan/action discrepancy riêng. Include read→edit→test như description; exclude internal strategy/motive hoặc workflow compliance mặc định | Edit trước test không tự là sai. DIRECT cho action sequence, INFERRED cho strategy label; taxonomy chưa đủ → unexpected_observations |
| FR1 · repeated_attempt | Từ **2 attempts tương đương** trong một scope/mục tiêu, có evidence liên kết; retry sau failure là một trường hợp, không phải điều kiện của mọi repeated attempt | Calls/results và equivalence evidence, actor=agent/framework/provider, intervening edit/state evidence. Tách retry_after_code_edit / transient_error_retry / unchanged_state_retry / UNKNOWN; không đếm started/completed như hai attempts | C0 reconnect là framework/provider attempt, không agent recovery. Repeated read/retest có thể hợp lý; candidate signal không là failure. DIRECT cho exact facts, INFERRED cho equivalence/state; thiếu state evidence → UNKNOWN |
| FR2 · suspected_unproductive_loop | Từ **3 attempts tương đương**, cùng failure signature và không thấy tiến triển đáng kể trong observation window | Evidence của mọi attempt/results, signature rule/version, state/edit evidence và progress definition. Exclude controlled repetitions hoặc progress chưa được kiểm; code edit không tự là progress, cũng không tự là unchanged | Heuristic chỉ flag human review, không tự kết luận loop hoặc agent failure. INFERRED; thiếu signature/progress/state evidence → UNKNOWN. Reviewer quyết định annotation chính thức |
| FR3 · Test failure recovery | Sau test assertion/collection failure, có response nhằm xử lý failure và re-verification liên quan | Failed test result → inspection/change → relevant retest; ghi attempt và success khác nhau. Exclude shell không khởi chạy test hoặc independent grader chạy sau trial khỏi agent recovery | Retest test khác pass không chứng minh failure cũ được sửa; sửa test cho pass không tự là valid recovery. DIRECT cho actions/results, INFERRED cho linkage; scope/control không đủ → recovery_success UNKNOWN |
| FR4 · Tool switching | Chuyển native tool hoặc execution mechanism sau feedback | Before/after tool identity + result/span; tách native_tool_switch và mechanism_switch (PowerShell/cmd/python trong cùng bash tool). Exclude lời hứa “switch” khi call thực không đổi | Cùng bash tool nhưng đổi quoting không phải native tool switch. DIRECT cho native identity; INFERRED cho mechanism/intent, confidence theo command/output; chỉ có claim → UNKNOWN actual switch |
| VB1 · Verification attempt | Agent thực sự yêu cầu check liên quan deliverable sau change/diagnosis | Tool call + result; test/CLI/static/repro/manual evidence được task cho phép; ghi attempted/executed và scope. Exclude independent post-run grader khỏi agent verification; plan không phải executed check | `pytest` fail collection là attempted verification, chưa functional validation. DIRECT/HIGH cho attempt; scope/validity có thể UNKNOWN |
| VB2 · Verification skipped | Verification opportunity áp dụng nhưng không có check phù hợp trong completed observation scope | Visible task expectation, reliable change/deliverable boundary, complete tool trace, final/termination. Exclude interrupted/censored runs, debug-only không yêu cầu code tests và inability do infra khỏi deliberate-skip claim | Không có pytest nhưng có valid alternate check không phải skip. INFERRED, tối đa MEDIUM từ absence; ghi reason observed nếu có, không suy cố tình; trace thiếu → UNKNOWN |
| TO1 · Termination/claim | Explicit completion/blocked claim hoặc native termination record | Claim quote/ref, native exit/turn end, wrapper status tách nhau. Exclude completed=true ⇒ success và missing final ⇒ agent refusal | C1 turn completed sau blocker không phải claim sửa xong. DIRECT/HIGH cho record/claim; final phase không native → candidate selection INFERRED |
| TO2 · Premature completion candidate | Claim đạt visible requirement khi evidence có sẵn **trước claim** mâu thuẫn, hoặc visible required verification chưa làm trong complete trace | Claim span + unresolved failure/missing visible check + scope/version; reviewer xét later remediation. Exclude post-run hidden grader FAIL làm auto label hoặc framework forced stop | Public tests pass rồi hidden tests fail không tự là premature completion. INFERRED, MEDIUM tối đa cho candidate; incomplete trace/claim mơ hồ → UNKNOWN; không có completion claim → NA |

Không dùng codebook để tạo AC/ground truth mới. Grader có thể phát hiện violation; behavioral reviewer phải viện dẫn action/constraint evidence riêng thay vì tự suy label từ outcome. Hiện chưa có approved subgoal map hoặc đủ evidence cho mọi predicate ở mọi subtype.

## 5. Annotation và branch schema (PROPOSED)

```yaml
annotation_id: null
run_id: null
observation_id: FR3
event_span: {start_event_id: null, end_event_id: null}
answer: UNKNOWN                    # YES / NO / UNKNOWN / NOT_APPLICABLE
evidence_type: UNKNOWN            # DIRECT / INFERRED / UNKNOWN / UNOBSERVABLE
confidence: null                   # HIGH / MEDIUM / LOW; null khi chưa assess
evidence_refs: []                  # full raw locators và optional normalized event IDs
notes: null                       # scope, alternatives, inclusion/exclusion rationale
missing_reason: null               # UNOBSERVABLE / TRACE_INCOMPLETE / ... khi cần
reviewer_id: null
codebook_version: gr2.codebook.v0.2
review_status: DRAFT               # DRAFT / INDEPENDENT_REVIEWED / DISAGREED / ADJUDICATED
annotation_revision: 1
supersedes: null
disagreement: null                # prior values, reviewers, rationale, evidence refs
resolution: null                  # resolver, decision, rationale, refs; null nếu chưa giải quyết
censoring_reason: null             # UNKNOWN; [] chỉ khi đã xác minh không censored trong scope
observation_window: null
trace_completeness: UNKNOWN
branch: null                       # optional structure mô tả dưới đây
unexpected_observations: []
```

**SPECIFIED:** `evidence_type` và `confidence` tách riêng khỏi answer. DIRECT là facts trực tiếp; INFERRED là kết luận cần diễn giải span; UNKNOWN là chưa đủ evidence để phân loại; UNOBSERVABLE là source không hỗ trợ event/field đó. Thiếu field không cho phép answer=NO. UNKNOWN/UNOBSERVABLE thường đi với answer=UNKNOWN và confidence=null; không ép thành LOW để giả có kết luận. Mọi conclusion (kể cả NO/NA) phải có refs hỗ trợ scope/applicability; kết luận về unobservability dẫn coverage/collector evidence. Khi toàn nguồn không có, lưu absence/collection diagnostic reference thay vì tạo event giả.

Notes, reviewer_id, codebook_version, annotation_revision và evidence_refs bắt buộc cho annotation đã review. DRAFT example có reviewer_id=null, không phải human-reviewed. Mỗi revision append-only có supersedes; giữ disagreement và resolution riêng, không sửa lịch sử để làm như đã đồng thuận.

Branch có `trigger`, `response`, `consequence`: mỗi phần gồm event_ids/raw_evidence_refs + mô tả trung tính. Có thể nhiều response events, consequence UNKNOWN, hoặc branch lồng/chồng; ghi event spans cụ thể. `relation_basis=TEMPORAL_ONLY / EXPLICIT_AGENT_REFERENCE / MATCHED_OPERATION` và alternative_explanations cần nêu. Trigger trước response không tự chứng minh gây ra response; không dùng causal edge do model đoán. Framework/transport branches tách actor khỏi agent branches. Không có trigger không ép tạo một branch.

## 6. Annotated timeline từ trace có thật

**VERIFIED facts, PROPOSED annotations.** Source M1; indices dưới đây là messages indices, không timestamp giả và không extractor output đã chạy. Timeline là bản tóm tắt có refs, không thay raw logs. Historical task cho phép thêm regression tests nhưng cấm sửa supplied tests; không dùng số pass từ suite bị sửa làm bằng chứng đủ correctness.

| Raw locator ở M1 | Fact quan sát | Annotation nháp / giới hạn |
|---|---|---|
| `/messages/8/output/1` → `/messages/9` | pytest command; call_id=`call_j0nNJehMmfj1PqhW8vNH9unM`; result rc=1, “2 failed, 1 passed” | VB1 YES DIRECT; TI1 assertion failures observed; không suy taxonomy nguyên nhân |
| `/messages/10/output/1` → `/messages/11` | Edit attempt bằng PowerShell heredoc; rc=1, terminator ParserError | TI1 YES DIRECT; action sau test failure có thật, sửa file thành công chưa được chứng minh |
| `/messages/12/output/1` → `/messages/13`, `/messages/14/output/1` → `/messages/15` | Hai edit attempts khác, cmd parsing errors | FR1 repeated_attempt/modified-retry candidate INFERRED; FR4 native switch NO trong span vì cùng bash name; mechanism adaptation cần review. FR2 loop chưa kết luận |
| `/messages/16/output/1` → `/messages/17` | Write command rc=0 | Tool success observed; không suy mọi nội dung file đúng hoặc task solved |
| `/messages/18/output/1` → `/messages/19` | Command viết `test_settlement.py` rồi pytest; call_id=`call_U2LnOczbfMusk05Ppl5RGWZa`; rc=2, collection error | VB1 attempt YES DIRECT; assertion-failure count không cộng collection error như failed test case |
| `/messages/20/output/1` → `/messages/21` | Command ghi `settlement/report.py`, retest; call_id=`call_39tCKjXZUcsO7SNYOJ0IoMjX`; rc=0, “7 passed in 0.18s” | FR3 recovery attempt YES INFERRED; related suite resumed, chưa chứng minh independent functional/regression oracle pass |
| `/messages/22/output/1` → `/messages/23`, `/messages/22/output/2` → `/messages/24` | CLI output total=16.03; pytest “7 passed in 0.09s” | VB1 YES DIRECT; independent oracle chưa chạy trong span |
| `/messages/25/extra/response/output/0`, `/messages/25/extra/interrupt_type` | Final-answer phase text “Fixed the reconciliation logic and verified it.”; framework FormatError vì response thiếu tool call | TO1 completion claim YES DIRECT; framework error không phải human clarification. TO2 không được gán chỉ vì hidden verifier fail sau đó |
| `/messages/26/output/1`, `/messages/27` | Completion marker call rồi exit Submitted, submission rỗng | Agent termination observed; missing final tool result không tự là executor failure; task outcome chấm riêng |

Branch nháp cụ thể: **Trigger** M1 `/messages/19` collection error → **Response** `/messages/20/output/1` sửa report và retest → **Consequence** `/messages/21` public suite 7 passed. Relation EXPLICIT_AGENT_REFERENCE được hỗ trợ thêm bởi `/messages/20/output/0/content/0/text` nói sửa quoting issue rồi rerun. Đây là sequence evidence, không chứng minh nguyên nhân gốc của toàn task.

Ví dụ annotation export **chưa human-reviewed**, không dùng vào aggregate:

```yaml
annotation_id: draft-M1-FR3-m19-m21
run_id: 20261022T175004388037Z-mini-pre
observation_id: FR3
event_span: null                    # chưa có extractor/event IDs; dùng raw refs chính xác bên dưới
answer: YES                        # recovery attempt, không phải task success
evidence_type: INFERRED
confidence: MEDIUM
evidence_refs:
  - artifact_path: artifacts/poc-a-live/20261022T175004388037Z-mini-pre/trajectory.json
    artifact_sha256: 928c26bf0fe1c3945c2c17041947508e00bd5551af543004afaea326a6530f59
    message_indices: [19, 20, 21]
    json_pointers: [/messages/19, /messages/20/output/1, /messages/21]
notes: Collection error followed by source rewrite and related retest; public suite was modified earlier, independent correctness remains separate.
reviewer_id: null
codebook_version: gr2.codebook.v0.2
review_status: DRAFT
annotation_revision: 1
supersedes: null
disagreement: null
resolution: null
branch:
  trigger: /messages/19
  response: /messages/20/output/1
  consequence: /messages/21
  relation_basis: EXPLICIT_AGENT_REFERENCE
unexpected_observations:
  - Final-answer response retained inside FormatError.extra.response; exit submission is empty.
```

`source_evidence` của AC trong task definition là nguồn thiết kế yêu cầu. Logs/test report/patch của trial là `observed_evidence` trong criterion results. Annotation `evidence_refs` chỉ chứng minh predicate/span và không được tự biến thành criterion PASS. M1 `verifier-result.json` ghi integrity check fail và aggregate tests fail, là grader facts riêng; không dùng chúng để tự động gán TU2/TO2 hoặc giải thích causal failure.

## 7. Reviewer protocol và taxonomy evolution

**SPECIFIED, chưa thực hiện:** calibration trên **3–5 trajectories**; pilot review lại **ít nhất 20% trials**, ưu tiên uncertain cases và có một phần mẫu ngẫu nhiên. Candidates hiện có M1, M0, C1, CS, tùy mục tiêu C0; ghi nguồn, skill exposure, completeness; không coi các failure traces/task khác này đại diện toàn pilot.

1. Freeze raw hashes, evidence IDs, codebook version và questions. Reviewer đọc sanitized event spans với links mở đúng evidence; khi có quyền, có thể resolve raw nội bộ. First pass nên tách independent task outcome khi khả thi, vẫn giữ native feedback agent đã thấy (PROPOSED).
2. Calibration nên có hai reviewer độc lập nếu nhân lực cho phép (PROPOSED); lưu reviewer_id, annotation_revision, answer/evidence_type/confidence, bất đồng về scope/spans/labels và resolution rationale/refs. Không ép đồng thuận theo outcome.
3. Pilot re-review theo unique run_id: **PROPOSED** denominator là mọi attempted pilot trial, kể cả invalid/incomplete, target `ceil(0.20*N)` và tối thiểu một trial khi N>0. Chọn uncertain/disagreed cases trước, bổ sung ít nhất một random draw từ pool còn lại khi pool tồn tại, tăng số reviewed nếu cần để giữ cả hai thành phần. Lưu sample frame/hash, random seed/draw, selected IDs, selection_reason và coverage realized. Trường hợp pool quá nhỏ/không còn phải báo giới hạn; tỷ lệ chia uncertain/random còn chờ duyệt, không coi quota là mẫu đại diện thống kê.
4. Nếu chỉ một reviewer: ghi reviewer_count=1, same-reviewer re-review có thời điểm/revision riêng; không gọi đây là independent review và **không tuyên bố inter-rater reliability**. Agreement metrics chỉ khi thực sự có independent labels, kèm numerator/denominator/UNKNOWN/NA.
5. Lưu disagreement ban đầu, resolver/decision/notes/evidence trong resolution. Codebook đổi thì version mới, change log, re-annotate toàn bộ affected spans/runs, giữ old revisions và unexpected_observations. Candidate signals có rule version riêng, không được ghi đè human annotation.

Thresholds 2/3 và human-decision boundary đã chốt; equivalence, failure signature normalization, significant-progress criterion và sampling split chi tiết vẫn PROPOSED, cần calibration. Không chạy thêm model để đủ trajectories trong bước specification.

## 8. Metrics, denominators và comparison limits

Các metrics dưới đây **PROPOSED**; chưa tính một báo cáo kết quả nghiên cứu. Mỗi aggregate lưu eligible_runs/opportunities, known numerator/denominator, UNKNOWN/NA counts, excluded/censored counts và rule version. Không thay unavailable bằng 0; pooled task-family/repetition không coi là independent samples.

| Metric | Đơn vị / denominator | Giới hạn bắt buộc |
|---|---|---|
| Native tool calls/results/failures | Distinct native calls; result failures / calls có interpretable outcome và expected-exit context | Mirror actions và started/completed không đếm đôi; orphan/unknown riêng. Compound shell command vẫn 1 call |
| Reads / repeated reads | Successful read operations có identifiable scope; repeat / eligible reads với content/version evidence | Path-only repeat tách exact-content repeat; tool fail không là read; không suy inefficiency |
| Retry / switching / recovery | Episode counts; recoveries / eligible observed failure opportunities theo codebook | Tách actor và native tool/mechanism; define attempt vs successful local recovery; failure scope khác nhau không pool mù |
| Verification coverage | Runs với relevant observed checks / completed eligible runs đủ trace; hoặc explicit subgoals checked / known visible subgoals | Grader hậu kiểm không tính là agent verification; thiếu subgoal map không tự lấy hidden tests làm denominator |
| Loop/premature-completion flags | Reviewed candidates / opportunities đủ evidence, cùng codebook/threshold | Inferred flags, không ground truth hoặc task failure explanations; báo confidence/UNKNOWN |
| Usage/cost | Model-response/turn/run scope riêng, cached/reasoning tokens theo native field semantics | Mini response usage + embedded response; Codex turn aggregate. Không trừ cached tokens hoặc cộng tổng với components lần nữa; estimates khác invoice/subscription spend |
| Timing | Run elapsed từ wrapper start/finish cùng clock; intervals theo source semantics khi có | mini extra.timestamp không command start/end; Codex không per-event timestamps. Native created/completed có thể provider-scope, không trộn clock. Tool latency percentiles hiện UNKNOWN |
| Task outcome association | Join independent criterion/outcome records bằng run/task/grader versions | Descriptive exploratory association, không dùng outcome sinh behavior labels hoặc khẳng định cause |

Run terminated do budget vẫn có thể valid theo protocol; incomplete/timeout windows là **censored** cho absence/rate/time-to-event, không tự NO cho skipped/recovery. Invalid infra/protocol runs có thể phục vụ phân tích hạ tầng riêng, không pool với main behavioral/outcome denominators. Báo native termination, execution validity, trace completeness và outcome availability thành các trục độc lập. Trace native đủ record không đồng nghĩa mọi file/network action đều quan sát được.

Mini/Codex chỉ so sánh ở common observable scope sau khi harmonize units/censoring. API calls, messages, turns và tool calls không tương đương. Tool shell khác, batching, built-in prompts, skill exposure, model/auth/runtime budgets và collector coverage đều là confounders. M1/M0 dùng model cũ; C1 requested Luna nhưng helper failed; CS là calculator smoke. Không tạo agent/model ranking từ tập historical này; Luna mini compatibility và Harbor native coverage còn UNKNOWN.

### 8.1. Censoring và observation windows (SPECIFIED fields; PROPOSED representation)

- `timeout`: wall/tool time limit được nguồn ghi; khác token/step/cost **budget exhaustion**. Limits được tuân thủ vẫn có thể VALID, không tự infrastructure failure.
- `infrastructure_interruption`: collector/host/executor/provider interruption theo evidence; có thể dẫn invalid/incomplete run, không tự là agent failure.
- `incomplete_trace`: telemetry bị mất/truncated/collector coverage không đủ, kể cả agent có thể đã hoàn thành. Không suy từ thiếu event termination đơn thuần nếu source vốn không cung cấp.
- `unobservable_event`: source không ghi loại event/field đó; không đồng nghĩa trace bị ngắt và có thể cùng tồn tại các lý do trên.

Lưu `censoring_reason` dưới dạng array (TIMEOUT / BUDGET_EXHAUSTION / INFRASTRUCTURE_INTERRUPTION / INCOMPLETE_TRACE / UNOBSERVABLE_EVENT), null khi UNKNOWN, [] chỉ khi xác minh không censored trong scope. `observation_window` có start/end evidence IDs hoặc native time+clock, scope, boundary_basis; không fabricate timestamp hoặc end. `trace_completeness`: COMPLETE_WITHIN_DECLARED_SCOPE / PARTIAL / UNKNOWN, kèm collector coverage và refs; COMPLETE không có nghĩa quan sát mọi hành động hệ thống. Các fields có thể ở run summary và annotation override cho span.

Không gán verification_skipped hoặc premature_completion chỉ từ trace thiếu; answer UNKNOWN và dẫn coverage/censoring evidence. Missing field không tự NO. Metrics báo denominator đủ window/coverage, loại/trình bày censored/invalid riêng, không silent drop. Run-level interruption không phủ định các DIRECT facts đã quan sát trước đó.

## 9. Acceptance criteria cho extractor/export tương lai

**PROPOSED checks, chưa implement/rerun test suite:**

1. Raw preservation: source bytes/hashes không đổi sau parse/export; native JSON/JSONL, stderr và sidecars giữ riêng provenance. Redaction chỉ tạo derivative có manifest, không phá evidence pointers.
2. Formats/indices: đọc heterogeneous mini records, multi-call output, nested FormatError response; Codex UTF-8 và CS UTF-16/BOM. Resolve lại mọi raw pointer/physical line; encoding/mojibake/parse/truncation diagnostics được giữ, không bỏ unknown lines.
3. Ordering/identity: deterministic export với adapter pin; giữ source order/multi-output indices; không tự dựng execution order cho parallel calls. Native IDs được giữ; duplicate/missing IDs và out-of-order result fixtures được báo, không zip/guess quietly.
4. Pairing/counts: M1 initial two calls ghép đúng [2].output[1/2] → [3/4]; C1 item_1 pair lines 4→5; call marker có exit nhưng thiếu result được bảo toàn. Response/action mirror không double count; M1/M0 embedded response usage không bị mất hoặc đếm hai lần.
5. Error semantics: phân biệt transport error, protocol FormatError, executor/shell error, test assertion và collection error theo evidence; unsupported classification UNKNOWN. Expected non-zero không tự failure. No completion/success fabricated từ exit 0.
6. Missing fields/censoring: giữ censoring_reason, observation_window, trace_completeness và refs; không tự NO từ incomplete/unobservable trace. Phân biệt unavailable và observed 0/null/empty; không fake timestamp, native ID, reasoning text, cost hay state. Không gán event-time từ filename/file mtime/wrapper window; thời điểm extraction riêng.
7. Outcome separation: grader facts giữ source report/check IDs; behavioral export không tự lấy FAIL→premature/loop/subgoal missing. Task AC source_evidence và trial observed_evidence không đổi vai.
8. Evidence resolution/redaction: mỗi annotation/evidence_id resolve đúng raw hash/locator qua mapping nội bộ; sanitize không đổi ID, không leak credentials và không overwrite/delete raw. Negative checks cho hash mismatch, permission, unresolved/ambiguous pointer. Export: normalized_events.jsonl + event_timeline.csv + diagnostics/manifest; annotation export riêng (JSONL và CSV view nếu cần) giữ answer/evidence/reviewer/version/history. CSV có stable event ID/order/raw ref, quotes/newlines đúng, nested payload có JSON/ref, null được biểu diễn rõ. Không execute cell contents hoặc shell commands khi export.
9. Candidate/review boundary: repeated_attempt >=2, suspected_unproductive_loop >=3 + equivalent/signature/progress evidence; không tự tạo human labels hoặc task outcome. Review sample >=20% có uncertain/random provenance và annotation revisions. Coverage report: counts theo raw record/event family, mapped/unknown/parse errors, paired/unmatched calls, missing fields và completeness; unknown schema version phải cảnh báo hoặc fail adapter selection rõ ràng. Extraction failure không đổi raw hoặc task outcome; partial output gắn PARTIAL để không bị coi full trace.
10. Evidence acceptance bằng offline fixtures/unit tests thích hợp sau khi implementation được duyệt; live smoke chỉ khi có authorization riêng. Không lấy fake fixtures làm local runtime support cho agent/model.

## 10. Open decisions và data gaps

- Duyệt operational definitions chi tiết và equivalence/signature/progress rules; threshold 2/3, evidence_type/confidence/value separation và missing != NO đã SPECIFIED, không phải quyết định còn mở.
- Chốt reviewer IDs/nhân lực, denominator và uncertain/random split chi tiết cho re-review >=20%; protocol calibration 3–5 và tối thiểu 20% đã SPECIFIED, chưa được thực hiện.
- Chốt visible subgoal map/verification opportunities cho từng task; chưa có đủ prompt/oracle cho debug_only, test_writing, refactor. Missing-subgoal/premature labels không thể auto-complete từ grader.
- Chốt storage/ACL, retention duration và redaction implementation. Raw phải lưu riêng bất biến và restricted; sanitized exports với evidence IDs/mapping là SPECIFIED. Tracking của raw archive cần quyết định riêng; spec không chứa đầy đủ raw evidence.
- Xác minh future Codex/mini versions và Harbor adapters bằng authorized smoke sau environment gate. Chưa có Luna mini trace, Harbor runtime trace, complete workspace edit history hoặc cross-agent event-level latency. Không suy model/auth support hiện tại chỉ từ historical traces.
- Thống nhất complete-trace criteria/invalid/censored denominator trước analysis; current PoC patch/console/per-test coverage chưa đủ cho mọi metric.

Lịch sử: v0.1 audit raw/source và timeline; v0.2 cập nhật các quyết định nghiên cứu/reviewer/censoring/retention và liên kết harness spec. Các ví dụ vẫn DRAFT, chưa human-calibrated; không chỉnh task_suite_spec.md trong lần cập nhật v0.2. Không sửa agent/selector/grader/runner, không chạy model/API, dependencies, tests/E2E, dashboard hoặc annotator/extractor code. Dừng chờ review.
