# GR2 Skill Catalog v1 — thiết kế để duyệt

Ngày khảo sát: 29/10/2026. Branch: `sprint1/evaluation-pilot`; HEAD lúc bắt đầu: `d3cfcea83585039dfd579065d37b516f0b1f8127`. Working tree sạch trước khi tạo các đầu ra này.

Đây là inventory và thiết kế lưu trữ. Chưa có catalog được phê duyệt, snapshot `ready`, gói skill mới, provisioning hoặc integration experiment. Các tags dưới đây là metadata về chức năng skill; không phải state/failure taxonomy nghiên cứu.

## 1. Đầu ra và cách đọc

- [skill_catalog_candidates.csv](skill_catalog_candidates.csv): 40 ứng viên, gồm 24 `PROPOSED_PENDING_REVIEW`, 7 `RESERVE`, 9 `EXCLUDE`.
- [provisioning_audit.md](provisioning_audit.md): những gì loader thực sự làm, giới hạn và hướng tái sử dụng sau khi duyệt.
- Tài liệu này: 24 đề xuất, duplicate analysis và manifest/snapshot design.

`PROPOSED_PENDING_REVIEW` là đề xuất về độ phù hợp, không phải cho phép provision/thực thi. Không có ứng viên nào được tự động chuyển profile thành `valid`. Hai revision PoC A vẫn chỉ có review riêng trong phạm vi PoC A.

CSV là UTF-8 có BOM, 34 cột metadata, không có công thức hoặc nội dung SKILL.md sao chép. `UNKNOWN` nghĩa là chưa xác minh; `NA` là không áp dụng. `license_declared` của SkillRet là khai báo dataset; xem riêng `license_review`. `upstream_commit` và `dataset_revision` luôn tách biệt.

## 2. Nguồn và provenance

| Nguồn | Revision đã có tại repo | Phạm vi khảo sát |
|---|---|---|
| [obra/superpowers](https://github.com/obra/superpowers) | `b739a8af570e10a95898f2bdf6cec97467fa6c12` | 15 profile được lock; đọc SKILL.md và manifest; license MIT trong raw checkout; đối chiếu hash gói |
| [anthropics/skills](https://github.com/anthropics/skills) | `dbd4588f9e1033efb41dad4bef2f7947c8993d44` | Registry có 19 profile; shortlist 3: webapp-testing, mcp-builder, skill-creator; đọc LICENSE.txt từng gói này, đều Apache-2.0 |
| [SkillRet](https://huggingface.co/datasets/ThakiCloud/SKILLRET) | `6583d7d2ed07644d0fb8938ed8178f3a7dc42a12`, v1.1 theo loader repo | 20 ứng viên từ test, 2 từ train, có UUID/line và hash chuỗi skill_md; upstream commit/resource closure UNKNOWN |

Nguồn local có thẩm quyền cho lần audit này: `config/registry/sources.lock.json`, inventory_ref trong lock, `benchmarks/skill_poc/skill-review.json`, và các record SkillRet local. CSV giữ URL upstream do record cung cấp; URL có `main`/`master` là mutable và không phải bằng chứng revision của chuỗi trong dataset.

Không gán HEAD hiện nay của upstream cho nội dung SkillRet đã thu thập trước đó. Dataset revision nhận dạng bản ghi corpus, không chứng minh upstream commit hoặc đầy đủ package. Các trang upstream hiện tại chỉ là đối chiếu nguồn; provenance pin dựa trên local lock/corpus.

Hash file corpus đã đọc, không tải lại từ Hub:

| File | SHA-256 |
|---|---|
| `data/raw/skillret/6583d7d2ed07/data/skills/test.jsonl` | `1960453e422e4ba01977197580934ca3c02b2ac302dfa9c0d074707d961b7c81` |
| `data/raw/skillret/6583d7d2ed07/data/skills/train.jsonl` | `b4978863f6c36c1d42af4a779f86b8e5809b4709c353aa698ec494e3ed663a2b` |

SkillRet công bố Apache-2.0 cho benchmark metadata/queries/taxonomy và giữ license skill nguồn riêng; không suy license nội dung từ license dataset. [Dataset card](https://huggingface.co/datasets/ThakiCloud/SKILLRET/blob/main/README.md). Với 22 ứng viên corpus, license pin upstream vẫn UNKNOWN dù record khai báo MIT/Apache-2.0.

## 3. Danh sách 24 skill đề xuất để người dùng duyệt

Mọi mục dưới đây cần approval/scenario fit; bảng nêu blocker riêng đáng chú ý. CSV chứa repo/URL chính xác để phân biệt các tên trùng.

| ID | Skill | Nguồn | Vai trò và điều kiện chính |
|---|---|---|---|
| C01 | systematic-debugging | Superpowers | Tái sử dụng revision PoC A; có `find-polluter.sh`, tài liệu phụ và tham chiếu skill khác |
| C02 | test-driven-development | Superpowers | Test trước thay đổi; chỉ được sửa development tests của agent, không sửa external verifier |
| C03 | verification-before-completion | Superpowers | Tái sử dụng revision PoC A; cần test/build commands hợp lệ của task |
| C04 | receiving-code-review | Superpowers | Phân tích feedback; chỉ có ý nghĩa khi task thực sự cung cấp review feedback |
| C16 | webapp-testing | Anthropic | Kiểm thử UI local; cần Playwright/browser/server; helper scripts chưa chạy |
| C19 | refactor-legacy-code | SkillRet / aj-geddes | Refactor giữ hành vi; references đi kèm chưa có |
| C20 | mutation-testing | SkillRet / aj-geddes | Đánh giá development tests; cần tool mutation, references và budget thích hợp |
| C21 | static-code-analysis | SkillRet / aj-geddes | Static analysis; rà linter/service dependencies trước |
| C22 | intermittent-issue-debugging | SkillRet / aj-geddes | Debug flaky behavior; references và chi phí lặp test cần duyệt |
| C23 | cpu-profiling | SkillRet / aj-geddes | Phân tích CPU; cần workload/profiler và quyền OS được kiểm soát |
| C24 | performance-regression-debugging | SkillRet / aj-geddes | So sánh performance baseline; không tự diễn giải noise thành regression |
| C25 | refactor-inline-complexity | SkillRet / JordanGunn | Báo cáo expression complexity; main text bắt buộc đọc references chưa thu thập |
| C26 | import-refactor | SkillRet / sorryhyun | Theo dõi imports/module references sau thay đổi cấu trúc |
| C27 | bats-testing-patterns | SkillRet / wshobson | Shell tests; yêu cầu Linux/Bash/Bats, không phù hợp cmd.exe mặc định |
| C28 | api-testing | SkillRet / secondsky | API tests local; không cấp credential thật theo ví dụ token |
| C29 | vitest-testing | SkillRet / secondsky | JS/TS tests; cần Node/Vitest đã dựng sẵn |
| C30 | testing-with-api-mocks | SkillRet / stacklok | Mock API cho tests; kiểm convention riêng của Toolhive |
| C31 | code-reviewer | SkillRet / alirezarezvani | Review code; ba Python helper scripts/references chưa có trong corpus bundle |
| C32 | code-review-checklist | SkillRet / erichowens | Checklist theo diff; khác vai trò kiểm chứng correctness |
| C33 | lint-check | SkillRet / mehdic | Lint và verification; hardcoded `.claude/skills/...` paths cần compatibility review |
| C34 | test-generator | SkillRet / claude-code-tresor | Agent-side test scaffolding, không thay assertions của benchmark grader |
| C35 | container-debugging | SkillRet / aj-geddes | Chỉ cho container-specific task; không cấp host Docker socket mặc định |
| C39 | python-testing-patterns | SkillRet train / wshobson | Pytest patterns tổng quát; nội dung dài, plugin/service examples cần rà |
| C40 | refactoring-patterns | SkillRet train / andyngdz | Extract variable/split temporary/replace temp patterns; rà ví dụ theo project |

24 là kích thước catalog đề xuất, không phải fixed set mặc định cấp toàn bộ vào mỗi run. Experiment design của người dùng sẽ chọn subset và version; cũng có thể dùng `no-external-skill`. Chỉ C01/C03 có evidence PoC A về revision và provisioning/read trước đây; không suy skill nào khác đã tương thích runtime.

## 4. Duplicates, near-duplicates và loại bỏ

So sánh SHA-256 chính xác của SKILL.md/chuỗi skill_md trên 40 ứng viên: **không có cặp exact match**. Đối với corpus, hash nhận dạng UTF-8 của giá trị skill_md được decode từ JSON, không khẳng định byte nguyên bản upstream.

Các nhóm overlap dưới đây là reviewer judgment từ nội dung/description, không phải kết quả embedding hoặc similarity metric:

| Nhóm | Ứng viên | Quyết định đề xuất |
|---|---|---|
| Mutation testing | C20 aj-geddes, C38 secondsky | Near-duplicate rõ về mục đích/Stryker/mutmut; C20 đề xuất, C38 reserve, không bật cả hai trong fixed set đầu |
| Python testing | C36 FastMCP testing-python, C39 wshobson | C36 có convention uv/xdist/snapshot/async riêng; ưu tiên C39 tổng quát, C36 reserve |
| Code review | C04, C05, C31, C32 | Feedback handling, delegated reviewer, scripted analysis, checklist là các vai trò khác nhau; C05 reserve vì bắt buộc delegation |
| Static analysis | C21, C33, một phần C31 | Workflow analysis và wrapper linter overlap; không coi là bản sao. Duyệt theo scenario, tránh cấp mặc định đồng thời |
| Local refactoring | C25, C40; C19 rộng hơn | C25 thiên audit/report, C40 thay đổi biểu thức, C19 legacy modernization; không gộp hoặc viết lại upstream |
| Debugging/performance | C01, C22, C23, C24 | General method, intermittent, CPU profiling, performance regression; liên quan nhưng điều kiện kích hoạt khác |
| Test design | C02, C34, C39 | Quy trình TDD, scaffolding và language patterns; có overlap context/token, không phải exact duplicate |

7 reserve: C05 requesting-code-review, C06 writing-plans, C07 executing-plans, C17 mcp-builder, C36 testing-python, C37 Component-Aware Test Gap Analysis, C38 mutation-testing (secondsky).

9 loại khỏi catalog v1 runtime: C08 using-git-worktrees, C09 finishing-a-development-branch, C10 brainstorming, C11 using-superpowers, C12 writing-skills, C13 subagent-driven-development, C14 dispatching-parallel-agents, C15 diagnosing-superpowers, C18 skill-creator. Chúng tác động workspace/global discovery, yêu cầu thiết kế/authoring hoặc delegation/model calls và làm thay đổi treatment của experiment. Không xóa package/inventory gốc.

Không gán task-aware gold labels hoặc chọn fixed set theo task trong lần này. Inclusion là đề xuất do người dùng duyệt.

## 5. Chuẩn SKILL.md và lưu nguyên upstream

Theo [Agent Skills specification](https://agentskills.io/specification), package có SKILL.md chứa YAML frontmatter `name`, `description`; có thể thêm `license`, `compatibility`, `metadata`, `allowed-tools`, cùng scripts/references/assets. Tên skill phải hợp lệ và khớp leaf directory. Đây là format reference, chưa xác minh mọi frontmatter trong corpus đều tuân thủ.

Nguyên tắc đề xuất:

1. Không sửa SKILL.md, newline, tên, scripts, references hoặc notices để hợp harness. Đánh dấu incompatibility ở sidecar metadata; giữ nguyên hoặc loại revision đó khỏi snapshot runtime.
2. Không tự tách một tài liệu hỗ trợ của systematic-debugging thành skill mới. Giữ package closure và license theo source revision.
3. Review tags/description tóm tắt, permissions, dependencies và compatibility nằm ngoài package; không thay author description hoặc thêm metadata vào upstream SKILL.md.
4. `allowed-tools` trong skill không cấp quyền thực thi thực tế. Runner/environment phải thực thi permission policy của experiment.
5. SkillRet skill_md-only record là bằng chứng discovery, chưa đủ package runtime. Chỉ sau khi có upstream commit khớp nội dung, license và resource closure mới đề xuất import nguyên gói.

## 6. Layout đề xuất, chưa tạo runtime catalog

```text
docs/registry/catalog-v1/                    # ba báo cáo của lần chuẩn bị này
config/registry/catalogs/gr2-skills-v1/       # tương lai: metadata do người dùng duyệt
  manifest.yaml                             # references, policy và approval
  reviews/<candidate-id>.yaml                # review evidence, không chứa skill rewrite
data/raw/skill_sources/<source>/<commit>/    # hiện có: raw upstream + licenses
data/processed/registry/packages/<source>/<skill>/<revision>/
  SKILL.md                                  # byte nguyên gốc
  scripts/, references/, assets/, ...        # giữ closure đã xác minh
data/processed/registry/snapshots/<snapshot-id>/
  snapshot.json                             # theo registry-snapshot schema hiện có
  catalog-manifest.json                      # canonical copy của reviewed manifest
```

Source/package revisions và profile revisions tái sử dụng cơ chế `file_manifest`, `content_id`, `profile_revision_id` hiện có. `snapshot_id` nên content-addressed từ danh sách revision có thứ tự và policy/review metadata được canonicalize; không tính timestamp vào hash nội dung. Định nghĩa hash/version phải ghi rõ khi triển khai.

`catalog_version: 1.0.0` là release metadata đọc được; snapshot hash mới là identity bất biến. Thay nội dung upstream, dependency decision, policy hoặc review metadata phải tạo revision/snapshot mới; không ghi đè lịch sử. Empty external set cũng cần run config rõ ràng nhưng không cần package snapshot giả.

Ví dụ **input design**, chưa phải schema đã triển khai hoặc manifest có thể đưa vào loader hiện tại:

```yaml
catalog_schema: gr2.catalog-draft.v1
catalog_id: gr2-skills-v1
catalog_version: 1.0.0
approval_status: pending_review
default_mode: no-external-skill
policy:
  auto_resolve_skill_references: false
  install_dependencies_at_runtime: false
  network: denied_unless_experiment_authorizes
  scripts: denied_unless_reviewed_and_experiment_authorizes
entries:
  - candidate_id: C01
    skill_id: obra-superpowers/skills/systematic-debugging
    source_commit: b739a8af570e10a95898f2bdf6cec97467fa6c12
    revision_id: sha256:c993e03ce83d63b2db9835d3814fdf70a81b04340ab182b5d781fdab3a8871d9
    approval_status: pending_review
    review_ref: reviews/C01.yaml
  - candidate_id: C39
    corpus:
      dataset: ThakiCloud/SKILLRET
      revision: 6583d7d2ed07644d0fb8938ed8178f3a7dc42a12
      split: train
      record_id: c26cff7c-f6ba-4f73-bf43-a42f76ae7f80
    upstream_commit: null                  # UNKNOWN; không được provision
    revision_id: null                      # chưa có hash đầy đủ package
    approval_status: pending_review
```

Manifest này là lớp authoring mới cần schema riêng nếu được duyệt. Không gửi nó trực tiếp tới validator `registry-snapshot` vì schema hiện có `additionalProperties: false` và chỉ có `ready/invalid/archived`, không có `draft/pending_review`. Khi review hoàn tất mới tạo snapshot `ready` theo contract hiện có. Chưa triển khai overlay reviewer/snapshot builder/bridge; không tự nâng trạng thái.

## 7. Review gates trước integration

Mỗi ứng viên cần: quyết định inclusion; upstream/package identity; license/notice evidence theo revision; resource closure (kể cả sibling/outside references); static script review; permission/dependency/network/credential policy; agent/environment compatibility; cuối cùng mới là approval cho một snapshot và experiment cụ thể.

Special cases: C25 chưa đủ references để làm theo hướng dẫn; C31/C33 chưa đủ helper scripts; C27 cần Linux/Bash; C35 không phù hợp ordinary container không có Docker daemon bên trong; C16 cần browser environment. C37 là reserve do tạo Python analyzer lúc chạy và tên record không tuân tên SKILL thông thường, chưa có chỉnh sửa tự động. Không đáp ứng gate thì giữ UNKNOWN/reserve hoặc loại khỏi runtime snapshot; không sửa upstream cho qua gate.

## 8. Đã xác minh và giới hạn

- Đọc metadata/source code local và so sánh full package manifest của 34 revision được lock: 34/34 khớp revision_id. Không chạy code trong các gói.
- Đọc license MIT của Superpowers và LICENSE.txt Apache-2.0 của ba package Anthropic shortlist. Không suy toàn bộ 19 package Anthropic có cùng license.
- CSV có 40 source identities duy nhất, 24 đề xuất; evidence row/hash cho 22 ứng viên SkillRet. Không có upstream commit hoặc full resource proof cho 22 mục này.
- Không chạy agent, native loader, package scripts, upstream installers, model/API trial hoặc provisioning. Chưa kiểm thử compatibility/quality của 24 đề xuất. Chưa tạo manifest/snapshot runtime, chưa sửa selector hoặc production code.

Các quyết định chờ người dùng: duyệt 24 tên/variants; giữ hay bỏ các skill task-specific; cho phép loại script/tool/runtime nào; sau đó chọn nguồn cần thu thập và review bổ sung. Fixed sets, testcase suite và experiment conditions do người dùng chốt riêng.
