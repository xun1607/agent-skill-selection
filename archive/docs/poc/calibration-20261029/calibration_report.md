# GR2 calibration — Harbor / SymPy / C01–C03

Ngày: 29/10/2026. Quyết định: **Harbor blocked trong môi trường hiện tại**. Chưa có bằng chứng runtime để kết luận Harbor feasible hoặc verifier đã calibration thành công.

Docker Linux daemon không truy cập được ngay cả ngoài tool sandbox; WSL2 `Ubuntu` và `docker-desktop` đều Stopped. Harbor chưa được cài. Theo điều kiện dừng của người dùng, không tự khởi động Docker Desktop/WSL, cài môi trường hoặc tiếp tục task execution. Những phần độc lập đã hoàn tất: pin metadata chính xác, khảo sát source ở commit đã pin, review tĩnh C01/C03, bảo toàn code và báo cáo/evidence.

## 1. Phạm vi và Git

- Branch: `sprint1/evaluation-pilot`; HEAD `d3cfcea83585039dfd579065d37b516f0b1f8127`.
- Working tree lúc đầu đã có ba file untracked: `docs/registry/catalog-v1/catalog_design.md`, `provisioning_audit.md`, `skill_catalog_candidates.csv`. Không ghi đè chúng.
- Trong lúc khảo sát, `.gitignore` xuất hiện thay đổi bên ngoài phần file tạo bởi lượt này: thêm rule `docs/*`. Rule này khiến cả báo cáo mới và các file catalog trước đó trở thành ignored. Đã đọc `git diff -- .gitignore` và `git check-ignore -v` để ghi nhận, không sửa/revert rule đó. Working tree cuối có `.gitignore` modified; không nhận thay đổi đó là output calibration.
- Giữ nguyên `scripts/agent_skill_poc.py`, `scripts/run_mini_skill_poc.py`, MockSelector, verifier assertions, PoC review/registry lock và ba file catalog. [Hash trước/sau](../../../artifacts/calibration/gr2-harbor-20261029/protected_files_integrity.json) xác nhận 9 file đã theo dõi trong audit không đổi.
- Không run agent/Harbor nop/oracle utility class, không gọi model inference, không chạy skill scripts, prepare/provision, full benchmark hay registry sync. Các HTTP GET công khai dùng để đọc package metadata và source, được liệt kê riêng trong fetch manifests; không dùng model API hoặc credential.

## 2. Environment preflight: kết quả thực chạy

Evidence gốc gồm exit code, stdout/stderr đã decode và raw bytes tại [environment_commands.json](../../../artifacts/calibration/gr2-harbor-20261029/environment_commands.json) và `artifacts/calibration/gr2-harbor-20261029/commands/`.

| ID | Lệnh thực chạy | Kết quả |
|---|---|---|
| ENV-01 | `git status --short --untracked-files=all` | exit 0; ba catalog files nêu trên |
| ENV-02 | `git branch --show-current` | exit 0; branch pilot |
| ENV-03 | `git rev-parse HEAD` | exit 0; SHA ở mục 1 |
| ENV-04 | `docker version` | exit 1; client 28.3.3, windows/amd64, context desktop-linux; named pipe dockerDesktopLinuxEngine không tồn tại |
| ENV-05 | `docker context show` | exit 0; desktop-linux |
| ENV-06 | `wsl --status` | exit 0; default Ubuntu, version 2 |
| ENV-07 | `wsl --list --verbose` | exit 0; Ubuntu và docker-desktop Stopped, version 2 |
| ENV-08 | `.venv\Scripts\python.exe --version` | exit 0; Python 3.11.1 |
| ENV-09 | `.venv\Scripts\python.exe -m pip show harbor` | exit 1; package not found trong project venv |
| ENV-10 | `uv tool list` | exit 0; No tools installed |

Đã kiểm tra `Get-Command docker,wsl,harbor,uv,python`: Docker/WSL/uv/Python có executable, Harbor không được resolve qua PATH. Lượt kiểm tra ban đầu trong sandbox bị Access denied khi đọc Docker config/WSL; lượt read-only ngoài sandbox ở bảng trên loại trừ việc chỉ bị sandbox chặn. Không kết luận lỗi cần quyền admin: pipe không tồn tại và WSL Docker distro dừng là blocker thực thấy.

Các thao tác đọc bổ sung: `rg`, `Get-Content`, Python stdlib đọc metadata/hashes. Một lần in skill Unicode ra console cp1252 gây UnicodeEncodeError; đọc lại bằng JSON ASCII để khảo sát, không thay file. `uv python list --only-installed` trong sandbox bị lỗi quyền cache; không dùng kết quả đó để kết luận máy không có Python >=3.12. Chỉ project venv 3.11.1 được xác nhận.

## 3. Harbor pin: đã lưu, chưa cài

[harbor-pin.json](harbor-pin.json) ghi:

- Package requirement: `harbor==0.25.0`.
- Tag `v0.25.0`; annotated tag đã dereference tới commit `fdba28fc411e47e8765420a1a063b4918fce3def`.
- PyPI metadata yêu cầu Python `>=3.12`; project venv 3.11.1 không đáp ứng. Adapter README có prerequisite Python >=3.13, nên cần xác minh runtime riêng của adapter khi tiếp tục; không nâng Python/dependencies của runner GR2 tại đây.
- Wheel SHA-256 do PyPI công bố: `51923ac567fc57b03279e93468b105f689628bcac2cd3d541d4e44aa5c0ec309`; chưa tải wheel để tái tính hash hoặc install.
- Dataset revision và task image digest: `null`/UNKNOWN; chưa có generated task, image hoặc environment dependency lock.

Đây là pin cho source/package được khảo sát, không phải runtime installation hoặc full transitive environment lock. Không dùng latest/main để mô tả verifier/trajectory trong các phần dưới.

Nguồn: [PyPI version 0.25.0](https://pypi.org/project/harbor/0.25.0/), [release tag](https://github.com/harbor-framework/harbor/releases/tag/v0.25.0), [commit](https://github.com/harbor-framework/harbor/commit/fdba28fc411e47e8765420a1a063b4918fce3def). Bản metadata/source tải có URL và SHA-256 trong [public_fetches.json](../../../artifacts/calibration/gr2-harbor-20261029/public_fetches.json), [static_fetches.json](../../../artifacts/calibration/gr2-harbor-20261029/static_fetches.json), [adapter_source_fetches.json](../../../artifacts/calibration/gr2-harbor-20261029/adapter_source_fetches.json), [verifier_static_fetches.json](../../../artifacts/calibration/gr2-harbor-20261029/verifier_static_fetches.json). Chỉ đọc một số file source cần thiết, không tải benchmark/image/package wheel và không execute source đó.

## 4. SymPy task và grader: static findings / runtime chưa chạy

Target duy nhất là `sympy__sympy-20590`, SWE-bench Verified. Sau preflight fail, task loading, Docker isolation, no-op control và reference-solution control đều **NOT_RUN_ENVIRONMENT_BLOCKED**. Không tạo patch/result/reward giả hoặc lấy kết quả lịch sử thay calibration mới.

Khảo sát tĩnh adapter pin cho thấy:

1. `SWEBenchLoader` gọi `load_dataset("princeton-nlp/SWE-bench_Verified")["test"]` mà không truyền dataset revision. Đường adapter này load metadata toàn split trước khi chọn một ID. Chưa gọi loader. Khi tiếp tục phải chốt một task package/dataset revision và image digest; Harbor version pin một mình chưa đủ.
2. Generated task có `tests/config.json` chứa datum, `tests/test.sh`, environment Dockerfile và solution/solve.sh. Chưa tạo task hoặc kiểm tra datum thực tế của SymPy.
3. Source test.sh pin inline verifier dependency `swebench==4.0.3`, `datasets==2.16.1`, `fastcore<1.11`; dùng `uv run parser.py`. Có thể phát sinh download dependency bên trong verifier environment. README adapter nêu swebench>=4.1.0 cho setup host, khác với inline parser; cần giữ rõ hai môi trường thay vì suy một version duy nhất.
4. Helper sinh lệnh apply test patch/run tests và capture LOG_FILE; không đổi assertions trong audit. Chưa chạy lệnh này.

Sources pin: [adapter.py](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/adapters/swebench/src/swebench_adapter/adapter.py), [utils.py](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/adapters/swebench/src/swebench_adapter/utils.py), [test.sh](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/adapters/swebench/src/swebench_adapter/task-template/tests/test.sh). Bản local source trong `artifacts/calibration/gr2-harbor-20261029/static/harbor/adapters/swebench/` chỉ để đọc.

### Verifier có phải chỉ trả reward tổng?

Theo source pin, **có đường xuất thêm report**, không chỉ reward: parser gọi `get_logs_eval`, tạo reference lists từ `test_spec.FAIL_TO_PASS`/`PASS_TO_PASS`, gọi `get_eval_tests_report`, rồi ghi `/logs/verifier/report.json` với `tests_status` khi nhận diện được test log. Sau đó test.sh ghi `/logs/verifier/reward.txt`.

| Dữ liệu | Source cho thấy | Kết quả thực tế trên task này |
|---|---|---|
| Reward tổng | test.sh ghi reward.txt | UNKNOWN — chưa run |
| F2P/P2P reference lists | Lấy từ test_spec và đưa vào grading | UNKNOWN — chưa load datum |
| tests_status report | Có khi `get_logs_eval` trả found=true | UNKNOWN — chưa có report.json |
| Full raw per-test status map | `eval_status_map` dùng nội bộ, không thấy được dump riêng ở template | UNKNOWN — chưa đối chiếu library/schema/runtime |
| JUnit XML | Không có yêu cầu sinh XML trong template đã đọc | UNKNOWN nếu upstream test runner tự sinh |
| Log test gốc | LOG_FILE + capture stdout/stderr của Harbor | UNKNOWN về vị trí/thành công collection thực chạy |

Không đánh đồng việc có `tests_status` trong source với đã có đầy đủ mọi test ID/skip/error/before-after ở artifact. Một attempt đọc `swebench/harness/grading.py` ở Git tag v4.0.3 trả 404, được giữ trong fetch log; không dùng source main thay cho exact installed dependency. Chi tiết schema test-status của library pinned chưa kiểm chứng. Nếu parser không nhận diện log hoặc fail trước write thì report/reward có thể thiếu; cần kiểm tra failure paths trong calibration runtime sau này.

## 5. Raw trajectory / ATIF paths

Source pin [TrialPaths](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/models/trial/paths.py) định nghĩa, tính từ trial directory:

```text
config.json, lock.json, result.json
agent/                      <-> /logs/agent/
verifier/                   <-> /logs/verifier/
  test-stdout.txt
  test-stderr.txt
  reward.txt hoặc reward.json
  report.json               # SWE-bench template tạo nếu tới bước đó
artifacts/manifest.json
```

[Mini adapter pin](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/agents/installed/mini_swe_agent.py) định nghĩa raw native `agent/mini-swe-agent.trajectory.json`, derived ATIF `agent/trajectory.json`, console log `agent/mini-swe-agent.txt`. Lệnh adapter combine stdout/stderr bằng `2>&1` trước tee nên console log không chứng minh tách riêng hai stream. Conversion chạy post-run; thiếu raw file hoặc conversion error có thể không có ATIF.

ATIF là derived data: source có fallback sinh tool-call ID khi upstream thiếu ID, mặc định một số missing usage thành 0 và phân bổ cost theo completion-token share. Không dùng các giá trị đó như observed raw timestamps/IDs/usage/cost. Raw index/evidence pointer cần đối chiếu từ native trajectory; chưa chứng minh ATIF giữ đủ event index/unknown events cho GR2.

[Codex adapter pin](https://github.com/harbor-framework/harbor/blob/fdba28fc411e47e8765420a1a063b4918fce3def/src/harbor/agents/installed/codex.py) có session JSONL collection và ATIF `agent/trajectory.json`; chưa execute adapter, chưa xác minh native session completeness. Không dùng phiên Codex hiện tại hoặc trajectory cũ để làm evidence của Harbor.

Không có agent trial mới nên actual tool-call/result linking, timestamps, usage/cost, raw preservation, unknown-event handling, ATIF generation, termination và artifact collection đều chưa được kiểm chứng runtime. No-op/reference control cũng sẽ không chứng minh model trajectory đầy đủ.

## 6. Review C01 và C03 — kết quả tĩnh

Chi tiết machine-readable, manifest từng file, hash, license và closure: [skill_review_C01_C03.json](skill_review_C01_C03.json). Không thay candidate CSV, PoC review, registry status hoặc source content.

| Nội dung | C01 systematic-debugging | C03 verification-before-completion |
|---|---|---|
| Source commit | b739a8af570e10a95898f2bdf6cec97467fa6c12 | Cùng commit |
| Số file | 11 | 1 SKILL.md |
| Full package revision | sha256:c993e03ce83d63b2db9835d3814fdf70a81b04340ab182b5d781fdab3a8871d9 | sha256:5eeb7d00c1d12c39155f4452da37a7ed354d69d5b2b250412f9dcdb39578bcf6 |
| Integrity | Khớp registry, PoC review, candidate SKILL hash và raw source | Cùng các checks, đều khớp |
| License | MIT, raw source root LICENSE, giữ notice ngoài package theo loader | Cùng license |
| Package-local closure | Referenced docs/helper/example có đủ | Không thấy local resource còn thiếu |
| Cross-skill closure | Tham chiếu TDD ngoài C01/C03; C03 trong cặp | Không thấy mandatory cross-skill ref |
| Script/runtime | find-polluter.sh, TypeScript example; không execute | Không có bundled script |
| Existing loader | Allowlist/source/revision khớp, cặp nằm trong k=2 | Tương tự |

12/12 file của hai package khớp byte với raw source đã lock; không có symlink trong hai package. Đây là kiểm tra local integrity, không xác thực lại toàn archive remote.

`find-polluter.sh` dùng Bash/find/sort/wc/tr và `npm test`, loop tuần tự; suppress test output/failure bằng `|| true`. Exit của helper nói về tìm pollution, không phải external correctness oracle. Nó cũng split filenames theo whitespace. Không phù hợp trực tiếp với SymPy Python task hoặc cmd.exe; cần permission và runtime riêng nếu sau này sử dụng.

C01 có ví dụ environment/signing/keychain access; ví dụ không cấp quyền đọc secret, credentials hoặc host state. Pressure/academic files được giữ nguyên như upstream và không được trở thành trial instruction ngoài ý muốn. Không tự thêm TDD để đóng cross-skill closure trong lần chỉ review C01/C03 này.

C03 cần task-specific verification commands và quyền thực thi tests trong sandbox; nó không cung cấp grading rubric cho experiment. Native loading và actual skill adherence vẫn UNKNOWN. `review_allowlist_matches=true` chỉ là compatibility tĩnh với loader PoC; không gọi selected_packages/prepare hoặc provision để chứng minh bằng execution. Hai registry profiles vẫn `needs_review`.

Khuyến nghị scope sau review: C03 có package closure đơn giản hơn; C01 cần giải quyết policy cho external TDD reference và helper scripts trước strict closed-set experiment. Chưa approval hoặc provision skill nào.

## 7. File changes và evidence

Ba file báo cáo mới trên disk, hiện bị rule `docs/*` bỏ qua; người dùng quyết định tracking sau:

- `docs/poc/calibration-20261029/calibration_report.md`
- `docs/poc/calibration-20261029/harbor-pin.json`
- `docs/poc/calibration-20261029/skill_review_C01_C03.json`

Evidence mới dưới `artifacts/calibration/gr2-harbor-20261029/` bị `.gitignore` bỏ qua như các run artifacts hiện có. Gồm command outputs, public source/metadata snapshots và fetch hashes, pre/post hashes, pin. Đây là **audit evidence**, không phải successful Harbor trial artifacts. Nếu cần chia sẻ/tái lập, phải giữ kèm evidence folder hoặc lưu archive riêng; tracking report không tự chứa các artifact ignored.

Lượt calibration không sửa tracked source, selector/verifier, dependencies hoặc assertions; không provision workspace/skill, build/pull image, chạy container hoặc agent/model trial. Diff `.gitignore` mới phát hiện được giữ nguyên như đã nêu ở mục 1.

## 8. Điều kiện tiếp tục

1. Người dùng chuẩn bị Docker Desktop Linux engine/WSL2 chạy được; `docker version` phải có Server. Chưa tự thay đổi trạng thái hệ thống vì yêu cầu dừng khi thiếu môi trường cô lập.
2. Chuẩn bị runtime Harbor riêng đáp ứng Python requirement; giữ nguyên GR2 venv/runner hiện tại. Cài từ pin và kiểm tra CLI/version sau khi có môi trường thích hợp.
3. Pin task package/dataset revision/image digest; chỉ materialize SymPy target. Kiểm tra mounts/network và grader dependency setup trước execution.
4. Calibration gồm fresh base/no-op và fresh reference-patch environments, cùng unchanged verifier. Vì yêu cầu không chạy agent, thực hiện controls ở mức environment/grader; không tự dùng Harbor `-a nop`/`-a oracle` utility classes khi chưa làm rõ quyền này. Không cần model để áp gold patch trong sandbox.
5. Khi controls chạy được, thu thực tế config/test logs/report/reward, đối chiếu test IDs/F2P/P2P và failures; chưa chạy coding agent. Chỉ sau một authorization riêng mới kiểm chứng raw/ATIF bằng agent trial.

**Quyết định cuối: Harbor blocked — environment prerequisite.** Chưa có căn cứ kết luận framework không tương thích. Full environment/task pin và GR2 evidence mapping là các điểm cần adaptation sau khi vượt preflight; chưa triển khai chúng trong lần này.
