# GR2 provisioning audit — chỉ đọc và thiết kế

Ngày: 29/10/2026. Repo `D:/PROJECT_GIT/agent_skill_selection`; branch `sprint1/evaluation-pilot`, HEAD `d3cfcea83585039dfd579065d37b516f0b1f8127`. Git status ban đầu sạch. Lần này chỉ tạo ba file báo cáo tại thư mục hiện tại; không chạy prepare, sync, run-mini/run-codex hoặc verifier.

## 1. Inventory và nguồn bằng chứng

Các đường dẫn trong bảng tính từ repo root. Nội dung skill được khảo sát như dữ liệu bên ngoài, không trở thành chỉ dẫn cho agent thực hiện audit.

| Path / symbol | Hành vi quan sát trong source | Mức xác minh |
|---|---|---|
| `config/registry/sources.yaml`, `sources.lock.json` | Khai báo nguồn Superpowers/Anthropic; lock commit/archive/package inventory; SWE-Skills-Bench vẫn blocked trong config | Đã đọc local, không sync/download |
| `src/skill_selection/registry/packages.py::file_manifest` | Hash từng file theo relative POSIX path/size; từ chối symlink và unsafe paths | Đọc code; tái tính package manifest bằng stdlib chỉ đọc |
| `packages.py::profile_package` | Profile chứa source/revision/resources; import mặc định `needs_review`, source license null | Đọc code và 34 profile lock |
| `packages.py::preserve_package` | Copy gói nếu chưa tồn tại; package có sẵn phải khớp expected manifest | Đọc code, không gọi hàm copy |
| `registry/contracts.py` và `schemas/v1/` | Validate offline; valid profile cần reviewed license và không còn validation issues | Đọc code/schema; không sửa schema hoặc promote profile |
| `scripts/agent_skill_poc.py::catalog_entries` (line 51) | Chỉ đọc inventory của source `obra-superpowers` từ lock | Đã đọc source |
| `selected_packages` (line 57) | Chỉ nhận profile có name/revision/source commit khớp PoC review; kiểm hash package | Đã đọc source; không provision |
| `prepare` (line 83) | Fixed CSV task; MockSelector trước resolve/copy; `k=2`; copy workspace và selected packages | Đã đọc source |
| `validate_prepared` (line 142) | Chặn lần execution thứ hai, prompt/decision/package bị thay đổi, resource thừa | Đã đọc source |
| `observe_read` (line 198) | Đòi command thành công + nội dung skill được cung cấp đầy đủ trong output để ghi read_observed | Đã đọc source; không suy thành skill_used |
| `scripts/run_mini_skill_poc.py` | LocalEnvironment cwd=run/workspace; giới hạn 20 bước/0.5 USD theo tracker/300 giây; config model, audit và trajectory | Đọc source; không gọi model |
| `benchmarks/skill_poc/skill-review.json` | Duyệt riêng systematic-debugging và verification-before-completion cho CSV PoC; không promote registry valid | Đã đọc local review |
| `tests/unit/test_agent_skill_poc.py`, `test_registry.py` | Có test integrity, selected/unselected, adapter fake, invalid ID, immutable resources | Đọc test definitions; không chạy lại test suite |

## 2. Những gì đã có và được kiểm tra tại chỗ

Lock Superpowers: commit `b739a8af570e10a95898f2bdf6cec97467fa6c12`, 15 profiles. Lock Anthropic: commit `dbd4588f9e1033efb41dad4bef2f7947c8993d44`, 19 profiles. Tất cả 34 profile vẫn `needs_review`; `valid_for_selection` trong lock là 0.

Đã đọc files dưới package_ref của từng inventory và tái tính:

```text
manifest = sorted [{path POSIX, sha256(file bytes), size_bytes}]
revision = sha256(canonical JSON(manifest), UTF-8, sort_keys, compact separators)
```

Kết quả 34/34 khớp `profile.revision_id`. Không recompute toàn bộ raw repository/archive hash; không xác nhận lock còn trùng remote hiện tại. Có các revision package cũ ngoài inventory_ref đang lock; shortlist dùng đúng inventory_ref để tránh nhầm revision.

Hai skill đã dùng PoC A:

| Skill | Package revision | Evidence license |
|---|---|---|
| systematic-debugging | `sha256:c993e03ce83d63b2db9835d3814fdf70a81b04340ab182b5d781fdab3a8871d9` | MIT trong raw source checkout đã lock |
| verification-before-completion | `sha256:5eeb7d00c1d12c39155f4452da37a7ed354d69d5b2b250412f9dcdb39578bcf6` | Cùng license/source commit |

Evidence cũ được mô tả ở `docs/poc/POC_A_RESULTS.md` và `artifacts/poc-a-live/`. Nó không chứng minh các candidate mới tương thích hoặc effective; không chạy lại agent trong audit này.

## 3. Fixed skill set hiện tại: dùng được tới đâu

`prepare` nhận `skill_ids` rõ ràng, dùng MockSelector và `select(..., k=2)`. `MockSelector.select` từ chối duplicate IDs và từ chối `k < len(skill_ids)`; không âm thầm truncate. Do đó loader hiện tại chỉ phù hợp fixed subset 0–2 skill trong allowlist PoC.

`selected_packages` chỉ nhìn Superpowers và review của CSV PoC. Cấp TDD, Anthropic hoặc SkillRet ứng viên ngay bây giờ sẽ không hợp allowlist; catalog 24 skill không thể được nối chỉ bằng cách đưa thêm IDs. Không sửa `benchmarks/skill_poc/skill-review.json` để biến review PoC thành approval toàn catalog.

Các primitive nên tái dùng sau khi được duyệt: file manifest, content hash, preserve/copy nguyên package, hash check sau copy, explicit provided paths, decision/prompt integrity, resource allowlist và read evidence. Tích hợp catalog mới cần resolve từ approved snapshot thay vì inventory Superpowers duy nhất. Đây là công việc tương lai; không sửa thuật toán selector trong lần chuẩn bị này.

## 4. No-external-skill thực tế

Với skill_ids rỗng, `prepare` tạo decision no_skill, không copy package/license và không tạo `.poc_skills`. `mode=baseline` từ chối skill_ids không rỗng. Đây là nhánh có sẵn, không cần sửa selector.

`default_skills_controlled=False` được ghi trong manifest. Không có thư mục `.poc_skills` chỉ chứng minh wrapper không cấp external skill. Built-in tools, agent defaults, user/global skill discovery và config vẫn chưa được cô lập/xác nhận. Không gọi điều kiện này là “agent không có skill nào”.

Ví dụ lệnh có sẵn để người dùng dùng trong giai đoạn sau; **không chạy trong audit này**:

```powershell
# Prepare tạo workspace/artifacts, dù không gọi model. Chỉ dùng sau approval provisioning.
.\.venv\Scripts\python.exe scripts/agent_skill_poc.py prepare --agent mini --mode baseline --model '<model-id>'
.\.venv\Scripts\python.exe scripts/agent_skill_poc.py prepare --agent mini --mode pre --model '<model-id>' --skill-id obra-superpowers/skills/systematic-debugging --skill-id obra-superpowers/skills/verification-before-completion
```

Không cung cấp lệnh tương tự cho toàn bộ catalog vì CLI hiện tại chưa hỗ trợ điều đó.

## 5. Workspace isolation và content safety

- Copy fixture sang run/workspace là tách thư mục và baseline dữ liệu; mini LocalEnvironment vẫn có quyền process của host và không phải OS sandbox.
- Prompt cấm đọc enclosing repo/network/credentials/install/delegation là policy văn bản, không chứng minh enforcement. Provision package vào filesystem không đồng nghĩa nó đã được đọc hoặc dùng.
- Loader hiện copy nguyên package, gồm scripts và tài liệu test/pressure examples của upstream. Giữ byte nguyên bản là đúng provenance, nhưng cần kiểm soát entrypoint/read behavior để các file phụ không trở thành task instructions ngoài ý muốn. Không tự xóa chúng khỏi package.
- License MIT đang hardcode trong PoC resource record và chỉ copy một upstream LICENSE. Không được tái dùng nguyên phần này cho catalog nhiều nguồn/licensing.
- Flat `.poc_skills/<name>` có collision risk cho tên trùng. Thiết kế tương lai: `.poc_skills/<source-id>/<skill-name>/`, duy trì leaf name và relative resources; native loading/hardcoded `.claude/...` compatibility phải xét riêng.
- `executing-plans` tham chiếu sibling skills/scripts; package hash khớp không chứng minh dependency closure. Không auto-resolve hoặc tự cấp các skill không được design chọn.

Một isolated workspace đúng nghĩa cho benchmark cần sandbox/container với mount và permission được cấu hình từ design. Việc này chưa có cho mini runner hiện tại và chưa triển khai trong audit này. Read-only skill mount không tự ngăn script execution qua interpreter; quyền tool/network phải enforce ở runner/environment.

## 6. Scripts, network, credentials và nguồn thiếu

| Nhóm | Bằng chứng tĩnh | Cách xử lý đề xuất |
|---|---|---|
| systematic-debugging | Gói có `find-polluter.sh` và supporting docs | Giữ nguyên; chỉ cho dùng script sau review/permission theo task |
| Anthropic webapp-testing | Có examples Python và `scripts/with_server.py` | Cần browser/server runtime; static review helper cho thấy subprocess shell=True, localhost port probing, terminate/kill subprocess trực tiếp; process-tree cleanup và cross-platform behavior chưa kiểm thử |
| mcp-builder | `scripts/connections.py`, `scripts/evaluation.py`, SDK/Inspector paths | Reserve; external service/model evaluation có thể cần network và credential |
| skill-creator | Nhiều Python evaluation/model-loop scripts và subagent instructions | Loại catalog runtime v1; không chạy audit/evaluation của skill này |
| worktrees/branch-finalization | Nội dung có dependency installation hoặc push/integration commands | Loại khỏi treatment hiện tại để harness quản lý workspace/finalization |
| SkillRet C31/C33 | Text chỉ tới helper scripts, trong đó C33 hardcode `.claude/skills/...` | Scripts/source package chưa có; không provision text-only như complete skill |
| SkillRet references-based skills | Nhiều `references/...`, có mục bắt buộc đọc trước khi dùng | Resource closure UNKNOWN; không viết lại để bỏ yêu cầu |
| Mutation/Node/Bats skills | Có install command examples | Không coi là quyền tự cài; chỉ phù hợp khi image đã có toolchain và policy cho phép |
| API testing/mocks | Nội dung có ví dụ bearer tokens/auth requests | Ví dụ không chứng minh cần credential thật; credential/runtime egress requirements UNKNOWN đến khi chốt task |
| Container debugging | Nội dung gọi Docker inspect/logs/exec | Không mount host Docker socket mặc định; cần riêng scenario/runtime review |

CSV ghi nguồn và rủi ro từng ứng viên. Static reading và hash match không phải security audit toàn bộ executable code. Không download hoặc execute package scripts; không đọc credential stores hoặc environment secrets.

## 7. Thiết kế provision fixed set sau approval

1. Người dùng duyệt catalog/review policy rồi đóng snapshot theo `catalog_design.md`. Fixed set thuộc experiment design, không lấy từ retrieval/qrels hoặc tự chọn theo task.
2. Input mỗi run ghi mode, snapshot_id, ordered list skill_id/revision_id/profile_revision_id và workspace baseline. Empty list chỉ hợp mode no-external-skill; unsupported/unknown không tự fallback về empty.
3. Resolve chỉ từ approved immutable snapshot, kiểm license, resource closure, compatibility và permission. Thiếu metadata, hash mismatch, path traversal/collision hoặc sibling dependency chưa duyệt phải fail trước copy/run.
4. Provision chỉ các package được design chỉ định, giữ byte/path trong package; giữ license/notices theo source/package. Không auto-install, auto-fetch, auto-discover hoặc auto-provision referenced skills.
5. Lưu copied-resource manifest/hashes và provided events; prompt chỉ nêu entrypoint/path. Các event read_observed chỉ ghi khi có tool output đủ evidence; không phát minh skill_used.
6. Khởi chạy sau khi checks đạt và đã có quyền chạy experiment. No-external-skill phải ghi rõ state built-in/default discovery; nếu chưa cô lập thì UNKNOWN.

Để hỗ trợ nhiều nguồn và hơn 2 skill cần lớp resolve/provision theo snapshot riêng, tái dùng primitives đã nêu; không sửa logic relevance/selection. Không đưa CSV candidate list trực tiếp vào execution loader. Chưa tạo/đăng ký lớp mới.

## 8. Kiểm tra đã thực hiện và chưa thực hiện

Đã chạy các lệnh read-only `git status --short`, `git branch --show-current`, `git rev-parse HEAD`, `rg`/đọc file local; dùng Python stdlib để đọc JSONL, tính hashes và kiểm các bảng đầu ra. Không import/execute module upstream. Chưa chạy pytest, sync source, provisioning, agent/model, verifier hoặc network request bằng helper script.

CSV cuối cùng có **40 ứng viên**: 24 đề xuất, 7 reserve, 9 exclude. Hai ứng viên train SkillRet (`python-testing-patterns`, `refactoring-patterns`) bổ sung pattern tổng quát; FastMCP-specific testing và analyzer OpenShift được giữ ở reserve. Các file upstream nguyên trạng.

Chưa xác minh: upstream commit/license/package closure cho 22 SkillRet candidates; runtime/native-loader compatibility; script behavior và permission enforcement; full default-skill isolation; snapshot review service/bridge; effectiveness hoặc task-specific expected skills.

Quyết định chờ người dùng: duyệt shortlist/24 đề xuất và biến thể gần trùng; chốt dependencies/scripts/network/runtime được phép; cho phép thu thập nguồn bổ sung sau đó. Dừng trước integration thực nghiệm.
